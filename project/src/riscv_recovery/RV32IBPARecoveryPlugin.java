// RV32I Indirect Jump Target Recovery via Finite-Set Backward Value Analysis (v1)
//@category RISCV_Recovery
//@importpackage riscv.recovery
//@keybinding
//@menupath
//@toolbar

import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryAccessException;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.pcode.HighFunction;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.PcodeOpAST;
import ghidra.program.model.pcode.Varnode;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.SourceType;
import riscv.recovery.EvaluationResult;
import riscv.recovery.EvaluationStatus;
import riscv.recovery.FiniteSetEvaluator;
import riscv.recovery.RefuseException;
import riscv.recovery.RodataMemory;
import riscv.recovery.UnifiedGraph;
import riscv.recovery.UnifiedGraph.Node;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;

public class RV32IBPARecoveryPlugin extends GhidraScript {

    private static class IndirectJumpSite {
        final Address addr;
        final Instruction instr;
        final Varnode targetVn;

        IndirectJumpSite(Address addr, Instruction instr, Varnode targetVn) {
            this.addr = addr;
            this.instr = instr;
            this.targetVn = targetVn;
        }
    }

    private final class GhidraRodataMemory implements RodataMemory {
        private final Memory mem = currentProgram.getMemory();

        @Override
        public long readWord(long addr, int alignment) {
            if (Long.remainderUnsigned(addr, alignment) != 0) {
                throw new RefuseException("RV32_ALIGNMENT");
            }
            Address ghidraAddr = toAddr(addr);
            MemoryBlock block = mem.getBlock(ghidraAddr);
            if (block == null || !block.isRead() || block.isWrite()) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
            try {
                // RV32I is little-endian: read 32-bit word with little-endian ordering
                int word = mem.getInt(ghidraAddr, false);
                return Integer.toUnsignedLong(word);
            } catch (MemoryAccessException e) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
        }
    }

    private UnifiedGraph buildUnifiedGraph(Varnode root, int requiredAlignment) {
        Map<Varnode, Integer> ids = new HashMap<>();
        List<Node> nodes = new ArrayList<>();
        int rootId = convertVarnode(root, ids, nodes);
        return new UnifiedGraph(requiredAlignment, rootId, nodes);
    }

    private int convertVarnode(Varnode vn, Map<Varnode, Integer> ids, List<Node> nodes) {
        Integer existing = ids.get(vn);
        if (existing != null) {
            return existing;
        }
        int id = ids.size();
        ids.put(vn, id);

        int size = vn.getSize();
        if (vn.isConstant()) {
            nodes.add(Node.constant(id, size, vn.toString(), vn.getOffset()));
            return id;
        }

        PcodeOp def = vn.getDef();
        if (def == null) {
            Address addr = vn.getAddress();
            String storage = (addr != null && addr.isMemoryAddress())
                    ? String.format("(ram, 0x%x, %d)", addr.getOffset(), size)
                    : (addr != null ? vn.toString() : "(unknown)");
            nodes.add(Node.input(id, size, storage));
            return id;
        }

        List<Integer> inputIds = new ArrayList<>(def.getNumInputs());
        for (Varnode input : def.getInputs()) {
            inputIds.add(convertVarnode(input, ids, nodes));
        }
        nodes.add(Node.op(id, size, def.getMnemonic(), vn.toString(), inputIds));
        return id;
    }

    @Override
    public void run() throws Exception {
        println("================================================================================");
        println("[RV32I-BPA] Starting RV32I BPA-Lite Recovery Plugin on: " + currentProgram.getName());
        println("================================================================================");

        int minAlignment = currentProgram.getLanguage().getInstructionAlignment();
        int requiredAlignment = (minAlignment <= 2) ? 2 : 4;
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();
        RodataMemory rodataMemory = new GhidraRodataMemory();

        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);

        int totalSitesFound = 0;
        int totalSitesRecovered = 0;

        try {
            for (Function func : currentProgram.getFunctionManager().getFunctions(true)) {
                println("[RV32I-BPA] Decompiling function: " + func.getName() + " at " + func.getEntryPoint());

                DecompileResults res1 = decomp.decompileFunction(func, 60, monitor);
                if (!res1.decompileCompleted()) {
                    println("[RV32I-BPA] Initial decompile failed for " + func.getName() + ": " + res1.getErrorMessage());
                    continue;
                }

                HighFunction hf = res1.getHighFunction();
                if (hf == null) {
                    continue;
                }

                List<IndirectJumpSite> sites = new ArrayList<>();
                Set<Address> seenBranchAddrs = new HashSet<>();
                Iterator<PcodeOpAST> ops = hf.getPcodeOps();
                while (ops.hasNext()) {
                    PcodeOpAST op = ops.next();
                    int opc = op.getOpcode();
                    if (opc == PcodeOp.BRANCHIND || opc == PcodeOp.CALLIND) {
                        Address bAddr = op.getSeqnum().getTarget();
                        Instruction instr = getInstructionAt(bAddr);
                        boolean isBranch = (opc == PcodeOp.BRANCHIND);
                        if (!isBranch && instr != null) {
                            for (PcodeOp raw : instr.getPcode()) {
                                if (raw.getOpcode() == PcodeOp.BRANCHIND) {
                                    isBranch = true;
                                    break;
                                }
                            }
                        }
                        if (isBranch && seenBranchAddrs.add(bAddr)) {
                            sites.add(new IndirectJumpSite(bAddr, instr, op.getInput(0)));
                        }
                    }
                }

                if (sites.isEmpty()) {
                    println("[RV32I-BPA] No indirect jumps detected in " + func.getName());
                    continue;
                }

                println("[RV32I-BPA] Found " + sites.size() + " indirect jump site(s) in " + func.getName());
                totalSitesFound += sites.size();

                boolean functionModified = false;

                for (IndirectJumpSite site : sites) {
                    println("[RV32I-BPA] Inspecting site " + site.addr + " (target varnode: " + site.targetVn + ")");
                    UnifiedGraph graph = buildUnifiedGraph(site.targetVn, requiredAlignment);
                    EvaluationResult eval = evaluator.evaluate(graph, rodataMemory);

                    if (eval.status == EvaluationStatus.FINITE_UNDER_MODEL) {
                        println("[RV32I-BPA] [RECOVERED] BPA-Lite recovered " + eval.targets.size() +
                                " target(s) for site " + site.addr + ": " + eval.formatTargets() +
                                " (visited=" + eval.visited + " nodes)");

                        ArrayList<Address> destList = new ArrayList<>();
                        for (Long t : eval.targets) {
                            destList.add(toAddr(t));
                        }

                        int txId = currentProgram.startTransaction("RV32I BPA JumpTable Override");
                        boolean commit = false;
                        try {
                            // 1. Add COMPUTED_JUMP reference on instruction
                            if (site.instr != null) {
                                int opIdx = site.instr.getNumOperands() > 0 ? 0 : CodeUnit.MNEMONIC;
                                for (Address destAddr : destList) {
                                    if (opIdx >= 0) {
                                        site.instr.addOperandReference(opIdx, destAddr, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
                                    } else {
                                        site.instr.addMnemonicReference(destAddr, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
                                    }
                                    println("[RV32I-BPA] -> Added COMPUTED_JUMP reference: " + site.addr + " -> " + destAddr);
                                }
                            }

                            // 2. Write JumpTable override
                            JumpTable jumpTab = new JumpTable(site.addr, destList, true, 0);
                            jumpTab.writeOverride(func);
                            println("[RV32I-BPA] -> Wrote JumpTable override for switch at " + site.addr);

                            // 3. Fixup function body
                            CreateFunctionCmd.fixupFunctionBody(currentProgram, func, monitor);
                            println("[RV32I-BPA] -> Executed fixupFunctionBody for " + func.getName());

                            commit = true;
                            functionModified = true;
                            totalSitesRecovered++;
                        } catch (Exception e) {
                            printerr("[RV32I-BPA] -> Error applying override at " + site.addr + ": " + e.getMessage());
                        } finally {
                            currentProgram.endTransaction(txId, commit);
                        }
                    } else {
                        println("[RV32I-BPA] [REFUSED] BPA-Lite refused site " + site.addr +
                                ": reason=" + eval.reason + " (visited=" + eval.visited + " nodes)");
                    }
                }

                // If function was modified, re-decompile and verify
                if (functionModified) {
                    decomp.flushCache();
                    DecompileResults res2 = decomp.decompileFunction(func, 60, monitor);
                    if (res2.decompileCompleted() && res2.getDecompiledFunction() != null) {
                        String cCode = res2.getDecompiledFunction().getC();
                        println("--------------------------------------------------------------------------------");
                        println("[RV32I-BPA] Decompiled C code after BPA recovery (pass 2):");
                        println("--------------------------------------------------------------------------------");
                        println(cCode);
                        println("--------------------------------------------------------------------------------");

                        boolean hasWarning = cCode.contains("Could not recover jumptable") ||
                                             cCode.contains("Too many branches") ||
                                             cCode.contains("UNRECOVERED_JUMPTABLE");
                        if (!hasWarning) {
                            println("[RV32I-BPA] [VERIFIED] Clean decompiler output: 'Could not recover jumptable' / 'Too many branches' eliminated!");
                        } else {
                            printerr("[RV32I-BPA] [WARNING] Decompiler output still contains warnings!");
                        }
                    }
                }
            }
        } finally {
            decomp.dispose();
        }

        println("================================================================================");
        println("[RV32I-BPA] Finished recovery plugin. Total sites: " + totalSitesFound +
                ", Successfully recovered: " + totalSitesRecovered);
        println("================================================================================");
    }
}
