// RV32I Indirect Jump Target Recovery via Finite-Set Backward Value Analysis (v1)
//@category RISCV_Recovery
//@importpackage riscv.recovery
//@keybinding
//@menupath
//@toolbar

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressRange;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryAccessException;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.pcode.HighFunction;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.PcodeOpAST;
import ghidra.program.model.pcode.Varnode;
import ghidra.program.model.symbol.FlowType;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;
import ghidra.util.exception.CancelledException;
import riscv.recovery.DualStakingIndex;
import riscv.recovery.EvaluationResult;
import riscv.recovery.EvaluationStatus;
import riscv.recovery.FiniteSetEvaluator;
import riscv.recovery.GhidraDualStakingCollector;
import riscv.recovery.HighPcodeGraphBuilder;
import riscv.recovery.JumpTableDeferral;
import riscv.recovery.LocalGuard;
import riscv.recovery.LocalGuardDetector;
import riscv.recovery.OracleContext;
import riscv.recovery.RawPcodeGraphBuilder;
import riscv.recovery.RecoveryOptions;
import riscv.recovery.RecoveryOptions.Mode;
import riscv.recovery.RecoveryReport;
import riscv.recovery.RecoveryReport.SiteTelemetry;
import riscv.recovery.RefuseException;
import riscv.recovery.RiscvInstructionFilter;
import riscv.recovery.RodataMemory;
import riscv.recovery.UnifiedGraph;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class RV32IBPARecoveryPlugin extends GhidraScript {

    private static final int DECOMPILE_TIMEOUT_SEC = 60;
    private static final Pattern WARNING_ADDR_PATTERN = Pattern.compile("\\bat\\s+0x([0-9a-fA-F]+)\\b");

    private static final class SiteState {
        final Address addr;
        final long offset;
        final Instruction instr;
        final String source;
        boolean ghidraCleanBefore;
        boolean ghidraCleanAfter;
        String action;
        List<String> targets = List.of();
        String reason;

        SiteState(Address addr, Instruction instr, String source) {
            this.addr = addr;
            this.offset = addr.getOffset();
            this.instr = instr;
            this.source = source;
        }

        SiteTelemetry toTelemetry() {
            return new SiteTelemetry(
                    formatHexAddr(offset),
                    source,
                    ghidraCleanBefore,
                    ghidraCleanAfter,
                    action,
                    targets,
                    reason);
        }
    }

    private static final class BackwardWalkResult {
        final Address entryAddr;
        final Function adjacentFallthroughFunc;

        BackwardWalkResult(Address entryAddr, Function adjacentFallthroughFunc) {
            this.entryAddr = entryAddr;
            this.adjacentFallthroughFunc = adjacentFallthroughFunc;
        }
    }

    private static final class DecompiledFunctionView {
        final HighFunction hf;
        final String cCode;
        final Map<Long, List<String>> jumpTablesBySite;
        final Map<Long, PcodeOpAST> branchOpsBySite;

        DecompiledFunctionView(
                HighFunction hf,
                String cCode,
                Map<Long, List<String>> jumpTablesBySite,
                Map<Long, PcodeOpAST> branchOpsBySite) {
            this.hf = hf;
            this.cCode = cCode;
            this.jumpTablesBySite = jumpTablesBySite;
            this.branchOpsBySite = branchOpsBySite;
        }
    }

    private final class GhidraRodataMemory implements RodataMemory {
        private final Memory mem = currentProgram.getMemory();

        @Override
        public boolean isRodataAddr(long addr) {
            Address ghidraAddr = toAddr(addr & 0xFFFFFFFFL);
            if (ghidraAddr == null) {
                return false;
            }
            MemoryBlock block = mem.getBlock(ghidraAddr);
            return block != null && block.isRead() && !block.isWrite() && block.isInitialized();
        }

        @Override
        public long readEntry(long addr, int size) {
            if (size != 1 && size != 2 && size != 4) {
                throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
            }
            if (Long.remainderUnsigned(addr, size) != 0) {
                throw new RefuseException("RV32_ALIGNMENT");
            }
            for (int i = 0; i < size; i++) {
                long byteAddr = addr + i;
                if (Long.compareUnsigned(byteAddr, addr) < 0 || !isRodataAddr(byteAddr)) {
                    throw new RefuseException("UNSAFE_MEMORY_LOAD");
                }
            }
            Address ghidraAddr = toAddr(addr);
            try {
                // RV32I is little-endian: read 1/2/4-byte unsigned entry with little-endian ordering
                return switch (size) {
                    case 1 -> Byte.toUnsignedLong(mem.getByte(ghidraAddr));
                    case 2 -> Short.toUnsignedLong(mem.getShort(ghidraAddr, false));
                    case 4 -> Integer.toUnsignedLong(mem.getInt(ghidraAddr, false));
                    default -> throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
                };
            } catch (MemoryAccessException e) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
        }
    }

    private static String formatHexAddr(long offset) {
        return "0x" + Long.toHexString(offset);
    }

    private static List<String> formatHexTargets(List<Long> targets) {
        List<String> out = new ArrayList<>(targets.size());
        for (Long target : targets) {
            out.add(formatHexAddr(target));
        }
        return out;
    }

    private static boolean hasRawBranchInd(Instruction ins) {
        if (ins == null) {
            return false;
        }
        for (PcodeOp raw : ins.getPcode()) {
            if (raw.getOpcode() == PcodeOp.BRANCHIND) {
                return true;
            }
        }
        return false;
    }

    private static int branchOpPriority(int opcode) {
        if (opcode == PcodeOp.BRANCHIND) {
            return 2;
        }
        if (opcode == PcodeOp.CALLIND) {
            return 1;
        }
        return 0;
    }

    private DecompiledFunctionView decompileFunctionView(
            DecompInterface decomp, Function func, Set<Long> wantedOffsets) {
        DecompileResults res = decomp.decompileFunction(func, DECOMPILE_TIMEOUT_SEC, monitor);
        if (res == null || !res.decompileCompleted()) {
            String err = (res != null) ? res.getErrorMessage() : "null results";
            println("[RV32I-BPA] Decompile failed for " + func.getName() + ": " + err);
            return new DecompiledFunctionView(null, null, Map.of(), Map.of());
        }

        HighFunction hf = res.getHighFunction();
        String cCode = (res.getDecompiledFunction() != null) ? res.getDecompiledFunction().getC() : null;
        if (hf == null) {
            return new DecompiledFunctionView(null, cCode, Map.of(), Map.of());
        }

        Map<Long, List<String>> jtMap = extractJumpTablesBySite(hf);
        Map<Long, PcodeOpAST> matchedOps = matchBranchOps(hf, wantedOffsets);
        return new DecompiledFunctionView(hf, cCode, jtMap, matchedOps);
    }

    private Map<Long, List<String>> extractJumpTablesBySite(HighFunction hf) {
        Map<Long, List<String>> jtMap = new HashMap<>();
        for (JumpTable jt : hf.getJumpTables()) {
            Address swAddr = jt.getSwitchAddress();
            Address[] cases = jt.getCases();
            if (swAddr == null || cases == null || cases.length == 0) {
                continue;
            }
            Set<Long> seen = new LinkedHashSet<>();
            List<Long> sorted = new ArrayList<>();
            for (Address target : cases) {
                if (target != null && seen.add(target.getOffset())) {
                    sorted.add(target.getOffset());
                }
            }
            if (!sorted.isEmpty()) {
                sorted.sort(Long::compareUnsigned);
                jtMap.put(swAddr.getOffset(), formatHexTargets(sorted));
            }
        }
        return jtMap;
    }

    private Map<Long, PcodeOpAST> matchBranchOps(HighFunction hf, Set<Long> wantedOffsets) {
        Map<Long, PcodeOpAST> matchedOps = new HashMap<>();
        Iterator<PcodeOpAST> ops = hf.getPcodeOps();
        while (ops.hasNext()) {
            PcodeOpAST op = ops.next();
            int opc = op.getOpcode();
            int prio = branchOpPriority(opc);
            if (prio == 0) {
                continue;
            }
            Address bAddr = op.getSeqnum().getTarget();
            if (bAddr == null) {
                continue;
            }
            long off = bAddr.getOffset();
            if (wantedOffsets != null && !wantedOffsets.contains(off)) {
                continue;
            }
            if (opc == PcodeOp.CALLIND && !hasRawBranchInd(getInstructionAt(bAddr))) {
                continue;
            }
            PcodeOpAST prev = matchedOps.get(off);
            if (prev == null || prio > branchOpPriority(prev.getOpcode())) {
                matchedOps.put(off, op);
            }
        }
        return matchedOps;
    }

    private static String scopeDecompilerOutputForSite(
            String cCode,
            long siteOffset,
            Set<Long> funcSiteOffsets,
            Map<Long, PcodeOpAST> matchedOps) {
        if (cCode == null || funcSiteOffsets == null || funcSiteOffsets.size() <= 1) {
            return cCode;
        }
        boolean otherCallIndExists = false;
        if (matchedOps != null) {
            for (Map.Entry<Long, PcodeOpAST> entry : matchedOps.entrySet()) {
                if (entry.getKey() != siteOffset
                        && entry.getValue() != null
                        && entry.getValue().getOpcode() == PcodeOp.CALLIND) {
                    otherCallIndExists = true;
                    break;
                }
            }
        }
        PcodeOpAST selfOp = matchedOps != null ? matchedOps.get(siteOffset) : null;
        boolean selfIsCallInd = (selfOp != null && selfOp.getOpcode() == PcodeOp.CALLIND);

        StringBuilder filtered = new StringBuilder(cCode.length());
        Long lastAddressedSite = null;
        for (String line : cCode.split("\\r?\\n", -1)) {
            Matcher m = WARNING_ADDR_PATTERN.matcher(line);
            if (m.find()) {
                try {
                    long parsed = Long.parseUnsignedLong(m.group(1), 16);
                    lastAddressedSite = parsed;
                    if (funcSiteOffsets.contains(parsed) && parsed != siteOffset) {
                        continue;
                    }
                } catch (NumberFormatException ignored) {
                    lastAddressedSite = null;
                }
            } else if (line.contains("Treating indirect jump as call")) {
                if (lastAddressedSite != null
                        && funcSiteOffsets.contains(lastAddressedSite)
                        && lastAddressedSite != siteOffset) {
                    continue;
                }
                if (lastAddressedSite == null && !selfIsCallInd && otherCallIndExists) {
                    continue;
                }
            }
            filtered.append(line).append('\n');
        }
        return filtered.toString();
    }

    private static Set<Long> collectOffsets(List<SiteState> sites) {
        Set<Long> offsets = new LinkedHashSet<>(sites.size());
        for (SiteState site : sites) {
            offsets.add(site.offset);
        }
        return offsets;
    }

    private void runCompensatoryDisassembly(
            Listing listing, Memory memory, int requiredAlignment) throws CancelledException {
        int txId = currentProgram.startTransaction("RV32I Compensatory Disassembly");
        boolean commit = false;
        try {
            for (MemoryBlock block : memory.getBlocks()) {
                if (monitor.isCancelled()) {
                    break;
                }
                if (!block.isExecute() || !block.isInitialized()) {
                    continue;
                }
                AddressSet blockSet = new AddressSet(block.getStart(), block.getEnd());
                List<AddressRange> undefinedRanges = new ArrayList<>();
                for (AddressRange range : listing.getUndefinedRanges(blockSet, true, monitor)) {
                    undefinedRanges.add(range);
                }
                for (AddressRange range : undefinedRanges) {
                    if (monitor.isCancelled()) {
                        break;
                    }
                    sweepUndefinedRange(listing, memory, blockSet, range, requiredAlignment);
                }
            }
            commit = true;
        } finally {
            currentProgram.endTransaction(txId, commit);
        }
    }

    private void sweepUndefinedRange(
            Listing listing,
            Memory memory,
            AddressSet blockSet,
            AddressRange range,
            int requiredAlignment) {
        Address cursor = range.getMinAddress();
        Address rangeEnd = range.getMaxAddress();
        long rem = Long.remainderUnsigned(cursor.getOffset(), requiredAlignment);
        if (rem != 0L) {
            long advance = requiredAlignment - rem;
            if (rangeEnd.subtract(cursor) < advance) {
                return;
            }
            cursor = cursor.add(advance);
        }

        while (cursor != null && cursor.compareTo(rangeEnd) <= 0 && !monitor.isCancelled()) {
            Instruction existing = listing.getInstructionContaining(cursor);
            if (existing != null) {
                Address next = existing.getMaxAddress().next();
                if (next == null || next.compareTo(cursor) <= 0) {
                    break;
                }
                cursor = next;
                continue;
            }

            long availLong = rangeEnd.subtract(cursor) + 1L;
            int availableBytes = (int) Math.min(availLong, 8L);
            if (availableBytes < 2) {
                break;
            }

            int half;
            try {
                int lo = memory.getByte(cursor) & 0xFF;
                int hi = memory.getByte(cursor.add(1)) & 0xFF;
                half = lo | (hi << 8);
            } catch (MemoryAccessException e) {
                break;
            }

            if (!RiscvInstructionFilter.isValidCandidate(half, availableBytes, requiredAlignment)) {
                if (rangeEnd.subtract(cursor) < requiredAlignment) {
                    break;
                }
                cursor = cursor.add(requiredAlignment);
                continue;
            }

            DisassembleCommand cmd = new DisassembleCommand(cursor, blockSet, true);
            cmd.enableCodeAnalysis(false);
            cmd.applyTo(currentProgram, monitor);

            Instruction created = listing.getInstructionContaining(cursor);
            if (created != null) {
                Address next = created.getMaxAddress().next();
                if (next == null || next.compareTo(cursor) <= 0) {
                    break;
                }
                cursor = next;
            } else {
                if (rangeEnd.subtract(cursor) < requiredAlignment) {
                    break;
                }
                cursor = cursor.add(requiredAlignment);
            }
        }
    }

    private static boolean isZeroHalfword(Memory memory, Address addr) {
        try {
            return memory.getByte(addr) == 0 && memory.getByte(addr.add(1)) == 0;
        } catch (MemoryAccessException e) {
            return false;
        }
    }

    private BackwardWalkResult walkBackwardToFunctionEntry(
            Instruction siteIns,
            MemoryBlock block,
            Memory memory,
            FunctionManager fm) {
        Instruction entryIns = siteIns;
        Function adjacentFallthroughFunc = null;
        while (!monitor.isCancelled()) {
            Instruction prev = entryIns.getPrevious();
            if (prev == null || !block.contains(prev.getAddress())) {
                break;
            }
            Address prevEndNext = prev.getAddress().add(prev.getLength());
            if (!prevEndNext.equals(entryIns.getAddress())) {
                break;
            }
            if (isZeroHalfword(memory, prev.getAddress())) {
                break;
            }
            FlowType flow = prev.getFlowType();
            if (flow.isTerminal() || (flow.isJump() && !flow.isConditional())) {
                break;
            }
            Address fallThrough = prev.getFallThrough();
            if (fallThrough == null || !fallThrough.equals(entryIns.getAddress())) {
                break;
            }
            Function prevFunc = fm.getFunctionContaining(prev.getAddress());
            if (prevFunc != null) {
                adjacentFallthroughFunc = prevFunc;
                break;
            }
            entryIns = prev;
        }
        return new BackwardWalkResult(entryIns.getAddress(), adjacentFallthroughFunc);
    }

    private Function findIncomingFlowFunction(Address targetAddr, FunctionManager fm) {
        for (Reference ref : currentProgram.getReferenceManager().getReferencesTo(targetAddr)) {
            RefType rt = ref.getReferenceType();
            if (!rt.isFlow() || rt.isCall()) {
                continue;
            }
            Function srcFunc = fm.getFunctionContaining(ref.getFromAddress());
            if (srcFunc != null) {
                return srcFunc;
            }
        }
        return null;
    }

    private int frameOrphanSites(List<SiteState> sites, Memory memory, FunctionManager fm)
            throws CancelledException {
        int createdCount = 0;
        for (SiteState site : sites) {
            if (monitor.isCancelled()) {
                break;
            }
            if (fm.getFunctionContaining(site.addr) != null) {
                continue;
            }
            MemoryBlock block = memory.getBlock(site.addr);
            if (block == null || !block.isExecute()) {
                continue;
            }
            BackwardWalkResult walk = walkBackwardToFunctionEntry(site.instr, block, memory, fm);

            if (walk.adjacentFallthroughFunc != null) {
                fixupExistingFunctionBody(walk.adjacentFallthroughFunc, "RV32I Fixup Adjacent Function Body");
            }
            if (fm.getFunctionContaining(site.addr) == null) {
                Function refFunc = findIncomingFlowFunction(walk.entryAddr, fm);
                if (refFunc == null) {
                    refFunc = findIncomingFlowFunction(site.addr, fm);
                }
                if (refFunc != null) {
                    fixupExistingFunctionBody(refFunc, "RV32I Fixup Referenced Function Body");
                }
            }
            if (fm.getFunctionContaining(site.addr) == null) {
                int txId = currentProgram.startTransaction("RV32I Create Orphan Function");
                boolean commit = false;
                try {
                    CreateFunctionCmd cmd = new CreateFunctionCmd(walk.entryAddr, true);
                    cmd.applyTo(currentProgram, monitor);
                    Function created = fm.getFunctionContaining(walk.entryAddr);
                    if (created != null && fm.getFunctionContaining(site.addr) == null) {
                        CreateFunctionCmd.fixupFunctionBody(currentProgram, created, monitor);
                    }
                    commit = true;
                } finally {
                    currentProgram.endTransaction(txId, commit);
                }
                if (fm.getFunctionContaining(site.addr) != null) {
                    createdCount++;
                    println("[RV32I-BPA] -> Created orphan function at " + walk.entryAddr
                            + " for site " + site.addr);
                }
            }
        }
        return createdCount;
    }

    private void fixupExistingFunctionBody(Function func, String txLabel) throws CancelledException {
        int txId = currentProgram.startTransaction(txLabel);
        boolean commit = false;
        try {
            CreateFunctionCmd.fixupFunctionBody(currentProgram, func, monitor);
            commit = true;
        } finally {
            currentProgram.endTransaction(txId, commit);
        }
    }

    private void addComputedJumpReferences(SiteState site, List<Address> destList) {
        if (site.instr == null) {
            return;
        }
        int opIdx = site.instr.getNumOperands() > 0 ? 0 : CodeUnit.MNEMONIC;
        for (Address destAddr : destList) {
            if (opIdx >= 0) {
                site.instr.addOperandReference(
                        opIdx, destAddr, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
            } else {
                site.instr.addMnemonicReference(
                        destAddr, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
            }
            println("[RV32I-BPA] -> Added COMPUTED_JUMP reference: "
                    + site.addr + " -> " + destAddr);
        }
    }

    private boolean applyComputedJumpRefsOnly(SiteState site, List<Long> targets) {
        ArrayList<Address> destList = new ArrayList<>(targets.size());
        for (Long t : targets) {
            destList.add(toAddr(t));
        }
        int txId = currentProgram.startTransaction("RV32I BPA Computed Jump Refs");
        boolean commit = false;
        try {
            addComputedJumpReferences(site, destList);
            commit = true;
            return true;
        } catch (Exception e) {
            printerr("[RV32I-BPA] -> Error adding references at " + site.addr + ": " + e.getMessage());
            site.ghidraCleanAfter = false;
            site.action = "OVERRIDE_FAILED";
            site.reason = e.getMessage();
            return false;
        } finally {
            currentProgram.endTransaction(txId, commit);
        }
    }

    private boolean applyJumpTableOverride(Function func, SiteState site, List<Long> targets) {
        ArrayList<Address> destList = new ArrayList<>(targets.size());
        for (Long t : targets) {
            destList.add(toAddr(t));
        }

        int txId = currentProgram.startTransaction("RV32I BPA JumpTable Override");
        boolean commit = false;
        try {
            addComputedJumpReferences(site, destList);

            JumpTable jumpTab = new JumpTable(site.addr, destList, true, 0);
            jumpTab.writeOverride(func);
            println("[RV32I-BPA] -> Wrote JumpTable override for switch at " + site.addr);

            CreateFunctionCmd.fixupFunctionBody(currentProgram, func, monitor);
            println("[RV32I-BPA] -> Executed fixupFunctionBody for " + func.getName());

            commit = true;
            return true;
        } catch (Exception e) {
            printerr("[RV32I-BPA] -> Error applying override at " + site.addr + ": " + e.getMessage());
            site.ghidraCleanAfter = false;
            site.action = "OVERRIDE_FAILED";
            site.reason = e.getMessage();
            return false;
        } finally {
            currentProgram.endTransaction(txId, commit);
        }
    }

    private boolean evaluateAndRecoverSite(
            Function func,
            SiteState site,
            DecompiledFunctionView view,
            DualStakingIndex dualStakingIndex,
            int requiredAlignment,
            FiniteSetEvaluator evaluator,
            RodataMemory rodataMemory) throws CancelledException {
        OracleContext oracleCtx = dualStakingIndex.buildContextForSite(site.offset);
        LocalGuard localGuard = LocalGuardDetector
                .detectFromGhidra(site.instr, oracleCtx.prevFuncEntry())
                .orElse(null);

        PcodeOpAST highOp = (view != null && view.hf != null)
                ? view.branchOpsBySite.get(site.offset)
                : null;
        String graphSource;
        UnifiedGraph graph;

        if (view != null && view.hf != null && highOp != null && highOp.getInput(0) != null) {
            graphSource = "high_pcode";
            graph = HighPcodeGraphBuilder.build(
                    highOp.getInput(0), requiredAlignment, localGuard, oracleCtx);
        } else {
            graphSource = "raw_pcode";
            Optional<UnifiedGraph> rawGraph = RawPcodeGraphBuilder.build(
                    currentProgram, site.instr, func, requiredAlignment, localGuard, oracleCtx, monitor);
            if (rawGraph.isEmpty()) {
                site.ghidraCleanAfter = false;
                if (func == null) {
                    site.action = "NO_FUNCTION";
                    site.reason = "NO_FUNCTION";
                } else {
                    site.action = "NO_HIGH_PCODE";
                    site.reason = (view == null || view.hf == null)
                            ? "DECOMPILE_FAILED"
                            : "NO_BRANCHIND_OP";
                }
                return false;
            }
            graph = rawGraph.get();
        }

        String guardSummary = (localGuard != null)
                ? (localGuard.op() + "(" + localGuard.upperBound() + "@" + formatHexAddr(localGuard.condAddr()) + ")")
                : "none";
        println("[RV32I-BPA] Inspecting site " + site.addr
                + " (graph=" + graphSource
                + ", guard=" + guardSummary
                + ", funcBounds=[" + formatHexAddr(oracleCtx.prevFuncEntry())
                + ", " + formatHexAddr(oracleCtx.nextFuncEntry()) + "))");

        EvaluationResult eval = evaluator.evaluate(graph, rodataMemory);
        if (eval.status == EvaluationStatus.FINITE_UNDER_MODEL) {
            println("[RV32I-BPA] [RECOVERED] BPA-Lite recovered " + eval.targets.size()
                    + " target(s) for site " + site.addr + " via " + graphSource
                    + ": " + eval.formatTargets() + " (visited=" + eval.visited + " nodes)");
            boolean applied = (func != null)
                    ? applyJumpTableOverride(func, site, eval.targets)
                    : applyComputedJumpRefsOnly(site, eval.targets);
            if (applied) {
                site.action = "RECOVERED_BY_SOLVER";
                site.targets = formatHexTargets(eval.targets);
                site.reason = null;
                if (func == null) {
                    site.ghidraCleanAfter = false;
                }
                return true;
            }
            return false;
        }

        println("[RV32I-BPA] [REFUSED] BPA-Lite refused site " + site.addr
                + " (" + graphSource + "): reason=" + eval.reason
                + " (visited=" + eval.visited + " nodes)");
        site.ghidraCleanAfter = false;
        site.action = "REFUSED_BY_SOLVER";
        site.reason = eval.reason;
        return false;
    }

    private void writeReportIfRequested(RecoveryOptions options, RecoveryReport report) throws IOException {
        if (options.jsonOut().isEmpty()) {
            return;
        }
        Path outPath = options.jsonOut().get();
        Path parent = outPath.getParent();
        if (parent != null) {
            Files.createDirectories(parent);
        }
        Files.writeString(outPath, report.toJson(), StandardCharsets.UTF_8);
        println("[RV32I-BPA] Wrote telemetry JSON report to: " + outPath.toAbsolutePath());
    }

    @Override
    public void run() throws Exception {
        RecoveryOptions options = RecoveryOptions.parse(getScriptArgs());
        int minAlignment = currentProgram.getLanguage().getInstructionAlignment();
        int requiredAlignment = (minAlignment <= 2) ? 2 : 4;

        println("================================================================================");
        println("[RV32I-BPA] Starting RV32I BPA-Lite Recovery Plugin on: " + currentProgram.getName()
                + " (mode=" + options.mode().cliValue() + ", alignment=" + requiredAlignment + ")");
        println("================================================================================");

        Listing listing = currentProgram.getListing();
        Memory memory = currentProgram.getMemory();
        FunctionManager fm = currentProgram.getFunctionManager();

        // Pass A (Baseline Snapshot): snapshot baseline instructions and classify clean Ghidra sites.
        Set<Long> baselineInstructionAddrs = new HashSet<>();
        Map<Address, SiteState> sitesByAddr = new LinkedHashMap<>();
        Map<Function, List<SiteState>> baselineFuncSites = new LinkedHashMap<>();
        boolean hasTwoByteInsn = false;

        for (Instruction ins : listing.getInstructions(true)) {
            if (monitor.isCancelled()) {
                break;
            }
            if (ins.getLength() == 2) {
                hasTwoByteInsn = true;
            }
            Address addr = ins.getAddress();
            baselineInstructionAddrs.add(addr.getOffset());
            if (!hasRawBranchInd(ins)) {
                continue;
            }
            Function func = fm.getFunctionContaining(addr);
            String source = (func != null) ? "baseline" : "orphan_unframed";
            SiteState site = new SiteState(addr, ins, source);
            sitesByAddr.put(addr, site);
            if (func != null) {
                baselineFuncSites.computeIfAbsent(func, k -> new ArrayList<>()).add(site);
            }
        }
        requiredAlignment = LocalGuardDetector.resolveInstructionAlignment(minAlignment, hasTwoByteInsn);

        int baselineCleanSitesSkipped = 0;
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);

        try {
            for (Map.Entry<Function, List<SiteState>> entry : baselineFuncSites.entrySet()) {
                if (monitor.isCancelled()) {
                    break;
                }
                Function func = entry.getKey();
                List<SiteState> funcSites = entry.getValue();
                Set<Long> funcOffsets = collectOffsets(funcSites);
                DecompiledFunctionView view = decompileFunctionView(decomp, func, funcOffsets);

                for (SiteState site : funcSites) {
                    List<String> jtTargets = view.jumpTablesBySite.getOrDefault(site.offset, List.of());
                    String scopedC = scopeDecompilerOutputForSite(
                            view.cCode, site.offset, funcOffsets, view.branchOpsBySite);
                    boolean isClean = (view.hf != null)
                            && JumpTableDeferral.shouldDeferCleanSite(!jtTargets.isEmpty(), scopedC);
                    site.ghidraCleanBefore = isClean;
                    if (isClean) {
                        site.ghidraCleanAfter = true;
                        site.action = "SKIPPED_BASELINE_CLEAN";
                        site.targets = jtTargets;
                        baselineCleanSitesSkipped++;
                        println("[RV32I-BPA] [SKIP] Baseline clean jump table at "
                                + site.addr + " (" + jtTargets.size() + " targets)");
                    }
                }
            }

            // Pass B (Compensatory Disassembly in .text)
            runCompensatoryDisassembly(listing, memory, requiredAlignment);

            int orphanInstructionsDisassembled = 0;
            int orphanSitesDisassembled = 0;
            for (Instruction ins : listing.getInstructions(true)) {
                if (monitor.isCancelled()) {
                    break;
                }
                if (ins.getLength() == 2) {
                    hasTwoByteInsn = true;
                }
                Address addr = ins.getAddress();
                if (baselineInstructionAddrs.contains(addr.getOffset())) {
                    continue;
                }
                orphanInstructionsDisassembled++;
                if (hasRawBranchInd(ins)) {
                    orphanSitesDisassembled++;
                    sitesByAddr.computeIfAbsent(
                            addr, k -> new SiteState(addr, ins, "orphan_disassembled"));
                }
            }
            requiredAlignment = LocalGuardDetector.resolveInstructionAlignment(minAlignment, hasTwoByteInsn);

            List<SiteState> allSites = new ArrayList<>(sitesByAddr.values());
            allSites.sort(Comparator.comparing(s -> s.addr));

            // Pass C (Orphan Function Framing)
            int orphanFunctionsCreated = frameOrphanSites(allSites, memory, fm);

            // Build Dual-Staking Index once per program after Pass C (no func.getBody() truncation)
            DualStakingIndex dualStakingIndex = GhidraDualStakingCollector.collect(currentProgram, monitor);
            println("[RV32I-BPA] Built DualStakingIndex: F_stakes=" + dualStakingIndex.fStakes().length
                    + ", R_stakes=" + dualStakingIndex.rStakes().length
                    + ", text_ranges=" + dualStakingIndex.validTextRanges().size());

            // Pass D (Default Ghidra Re-decompile & Mode Switch)
            decomp.flushCache();

            Map<Function, List<SiteState>> allSitesByFunc = new LinkedHashMap<>();
            Map<Function, List<SiteState>> nonBaselineCleanByFunc = new LinkedHashMap<>();
            List<SiteState> residualNoFuncSites = new ArrayList<>();
            int sitesCleanedByInfraOnly = 0;
            int residualNonCleanSites = 0;
            int sitesRecoveredBySolver = 0;

            for (SiteState site : allSites) {
                Function func = fm.getFunctionContaining(site.addr);
                if (func != null) {
                    allSitesByFunc.computeIfAbsent(func, k -> new ArrayList<>()).add(site);
                }
                if (!site.ghidraCleanBefore) {
                    if (func == null) {
                        residualNonCleanSites++;
                        site.ghidraCleanAfter = false;
                        site.action = (options.mode() == Mode.INFRA_ONLY)
                                ? "INFRA_ONLY_RESIDUAL"
                                : "NO_FUNCTION";
                        site.reason = "NO_FUNCTION";
                        residualNoFuncSites.add(site);
                    } else {
                        nonBaselineCleanByFunc.computeIfAbsent(func, k -> new ArrayList<>()).add(site);
                    }
                }
            }

            Map<Function, List<SiteState>> residualByFunc = new LinkedHashMap<>();
            Map<Function, DecompiledFunctionView> passDViews = new HashMap<>();

            for (Map.Entry<Function, List<SiteState>> entry : nonBaselineCleanByFunc.entrySet()) {
                if (monitor.isCancelled()) {
                    break;
                }
                Function func = entry.getKey();
                List<SiteState> funcSites = entry.getValue();
                Set<Long> allFuncOffsets = collectOffsets(allSitesByFunc.getOrDefault(func, funcSites));
                DecompiledFunctionView view = decompileFunctionView(decomp, func, allFuncOffsets);
                passDViews.put(func, view);

                for (SiteState site : funcSites) {
                    List<String> jtTargets = view.jumpTablesBySite.getOrDefault(site.offset, List.of());
                    String scopedC = scopeDecompilerOutputForSite(
                            view.cCode, site.offset, allFuncOffsets, view.branchOpsBySite);
                    boolean cleanAfterInfra = (view.hf != null)
                            && JumpTableDeferral.shouldDeferCleanSite(!jtTargets.isEmpty(), scopedC);
                    if (cleanAfterInfra) {
                        sitesCleanedByInfraOnly++;
                        site.ghidraCleanAfter = true;
                        site.action = "CLEANED_BY_INFRA";
                        site.targets = jtTargets;
                        site.reason = null;
                        println("[RV32I-BPA] [INFRA-CLEAN] Site " + site.addr
                                + " became clean via default Ghidra after infra recovery ("
                                + jtTargets.size() + " targets)");
                    } else {
                        residualNonCleanSites++;
                        residualByFunc.computeIfAbsent(func, k -> new ArrayList<>()).add(site);
                    }
                }
            }

            if (options.mode() == Mode.INFRA_ONLY) {
                for (Map.Entry<Function, List<SiteState>> entry : residualByFunc.entrySet()) {
                    DecompiledFunctionView view = passDViews.get(entry.getKey());
                    for (SiteState site : entry.getValue()) {
                        site.ghidraCleanAfter = false;
                        site.action = "INFRA_ONLY_RESIDUAL";
                        if (view == null || view.hf == null) {
                            site.reason = "DECOMPILE_FAILED";
                        } else if (view.branchOpsBySite.get(site.offset) == null) {
                            site.reason = "NO_BRANCHIND_OP";
                        } else {
                            site.reason = null;
                        }
                    }
                }
            } else {
                FiniteSetEvaluator evaluator = new FiniteSetEvaluator();
                RodataMemory rodataMemory = new GhidraRodataMemory();

                for (Map.Entry<Function, List<SiteState>> entry : residualByFunc.entrySet()) {
                    if (monitor.isCancelled()) {
                        break;
                    }
                    Function func = entry.getKey();
                    List<SiteState> residualSites = entry.getValue();
                    DecompiledFunctionView view = passDViews.get(func);
                    Set<Long> allFuncOffsets = collectOffsets(allSitesByFunc.getOrDefault(func, residualSites));

                    boolean functionModified = false;
                    List<SiteState> recoveredInFunc = new ArrayList<>();

                    for (SiteState site : residualSites) {
                        if (evaluateAndRecoverSite(
                                func,
                                site,
                                view,
                                dualStakingIndex,
                                requiredAlignment,
                                evaluator,
                                rodataMemory)) {
                            functionModified = true;
                            sitesRecoveredBySolver++;
                            recoveredInFunc.add(site);
                        }
                    }

                    if (functionModified) {
                        decomp.flushCache();
                        DecompiledFunctionView pass2 = decompileFunctionView(decomp, func, allFuncOffsets);
                        if (pass2.cCode != null) {
                            println("--------------------------------------------------------------------------------");
                            println("[RV32I-BPA] Decompiled C code after BPA recovery (pass 2):");
                            println("--------------------------------------------------------------------------------");
                            println(pass2.cCode);
                            println("--------------------------------------------------------------------------------");
                        }
                        for (SiteState site : recoveredInFunc) {
                            List<String> jt2 = pass2.jumpTablesBySite.getOrDefault(site.offset, List.of());
                            String scopedC2 = scopeDecompilerOutputForSite(
                                    pass2.cCode, site.offset, allFuncOffsets, pass2.branchOpsBySite);
                            boolean clean2 = (pass2.hf != null)
                                    && JumpTableDeferral.shouldDeferCleanSite(!jt2.isEmpty(), scopedC2);
                            site.ghidraCleanAfter = clean2;
                            if (clean2) {
                                println("[RV32I-BPA] [VERIFIED] Clean decompiler output for " + site.addr
                                        + ": jump-table warnings eliminated!");
                            } else {
                                printerr("[RV32I-BPA] [WARNING] Decompiler output still contains warnings for "
                                        + site.addr + "!");
                            }
                        }
                    }
                }

                for (SiteState site : residualNoFuncSites) {
                    if (monitor.isCancelled()) {
                        break;
                    }
                    if (evaluateAndRecoverSite(
                            null,
                            site,
                            null,
                            dualStakingIndex,
                            requiredAlignment,
                            evaluator,
                            rodataMemory)) {
                        sitesRecoveredBySolver++;
                    }
                }
            }

            List<SiteTelemetry> siteTelemetries = new ArrayList<>(allSites.size());
            for (SiteState site : allSites) {
                siteTelemetries.add(site.toTelemetry());
            }

            RecoveryReport report = new RecoveryReport(
                    currentProgram.getName(),
                    options.mode().cliValue(),
                    requiredAlignment,
                    baselineCleanSitesSkipped,
                    orphanInstructionsDisassembled,
                    orphanSitesDisassembled,
                    orphanFunctionsCreated,
                    sitesCleanedByInfraOnly,
                    residualNonCleanSites,
                    sitesRecoveredBySolver,
                    siteTelemetries);

            writeReportIfRequested(options, report);

            println("================================================================================");
            println("[RV32I-BPA] Finished recovery plugin (mode=" + options.mode().cliValue()
                    + "): baseline_clean_skipped=" + baselineCleanSitesSkipped
                    + ", orphan_insns=" + orphanInstructionsDisassembled
                    + ", orphan_sites=" + orphanSitesDisassembled
                    + ", orphan_funcs=" + orphanFunctionsCreated
                    + ", infra_cleaned=" + sitesCleanedByInfraOnly
                    + ", residual=" + residualNonCleanSites
                    + ", solver_recovered=" + sitesRecoveredBySolver);
            println("================================================================================");
        } finally {
            decomp.dispose();
        }
    }
}
