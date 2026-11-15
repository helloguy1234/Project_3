// RV32I Indirect Jump Target Recovery via Finite-Set Backward Value Analysis (BPA-Lite)
//@category RISCV_Recovery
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

import java.util.*;

public class RV32IBPARecoveryPlugin extends GhidraScript {

    public static final int K_LIMIT = 8;
    public static final int BUDGET_LIMIT = 200;
    public static final int DEPTH_LIMIT = 100;

    public static class RefuseException extends RuntimeException {
        public RefuseException(String reason) {
            super(reason);
        }
    }

    public enum EvaluationStatus {
        FINITE_UNDER_MODEL,
        REFUSED
    }

    public static class EvaluationResult {
        public final EvaluationStatus status;
        public final List<Long> targets;
        public final String reason;
        public final int visited;

        public EvaluationResult(EvaluationStatus status, List<Long> targets, String reason, int visited) {
            this.status = status;
            this.targets = targets;
            this.reason = reason;
            this.visited = visited;
        }

        public String formatTargets() {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < targets.size(); i++) {
                if (i > 0) {
                    sb.append(", ");
                }
                sb.append(String.format("0x%x", targets.get(i)));
            }
            sb.append("]");
            return sb.toString();
        }
    }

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

    public class BPALiteSolver {
        private int visits = 0;
        private final Set<Varnode> active = new HashSet<>();
        private final Map<Varnode, Set<Long>> cache = new HashMap<>();

        public EvaluationResult evaluate(Varnode root) {
            visits = 0;
            active.clear();
            cache.clear();

            try {
                Set<Long> rawResult = visit(root, 0);
                int minAlignment = currentProgram.getLanguage().getLanguageDescription().getInstructionAlignment();
                int requiredAlignment = (minAlignment <= 2) ? 2 : 4;
                for (long val : rawResult) {
                    if ((val % requiredAlignment) != 0) {
                        throw new RefuseException("RV32_ALIGNMENT");
                    }
                }
                List<Long> sortedTargets = new ArrayList<>(rawResult);
                Collections.sort(sortedTargets);
                return new EvaluationResult(EvaluationStatus.FINITE_UNDER_MODEL, sortedTargets, null, visits);
            } catch (RefuseException e) {
                return new EvaluationResult(EvaluationStatus.REFUSED, Collections.emptyList(), e.getMessage(), visits);
            }
        }

        private long readWord(long addr) {
            int minAlignment = currentProgram.getLanguage().getLanguageDescription().getInstructionAlignment();
            int requiredAlignment = (minAlignment <= 2) ? 2 : 4;
            if ((addr % requiredAlignment) != 0) {
                throw new RefuseException("RV32_ALIGNMENT");
            }
            Address ghidraAddr = toAddr(addr);
            Memory mem = currentProgram.getMemory();
            MemoryBlock block = mem.getBlock(ghidraAddr);
            if (block == null) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
            // Immutable static block M_rodata: readable and NOT writable
            if (!block.isRead() || block.isWrite()) {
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

        private Set<Long> visit(Varnode vn, int depth) {
            if (active.contains(vn)) {
                throw new RefuseException("CYCLE");
            }
            if (cache.containsKey(vn)) {
                return cache.get(vn);
            }

            visits++;
            if (visits > BUDGET_LIMIT || depth > DEPTH_LIMIT) {
                throw new RefuseException("BUDGET");
            }

            int width = vn.getSize() * 8;
            long mask = (width >= 64) ? -1L : ((1L << width) - 1L);

            Set<Long> values = new HashSet<>();

            if (vn.isConstant()) {
                values.add(vn.getOffset() & mask);
            } else if (vn.getDef() == null) {
                Address addr = vn.getAddress();
                if (addr != null && addr.isMemoryAddress() && currentProgram.getMemory().contains(addr)) {
                    long val = readWord(addr.getOffset());
                    values.add(val & mask);
                } else {
                    throw new RefuseException("UNSUPPORTED_INPUT");
                }
            } else {
                PcodeOp def = vn.getDef();
                int op = def.getOpcode();

                switch (op) {
                    case PcodeOp.COPY:
                    case PcodeOp.CAST:
                    case PcodeOp.INT_ZEXT:
                    case PcodeOp.INT_SEXT:
                    case PcodeOp.MULTIEQUAL:
                    case PcodeOp.INT_ADD:
                    case PcodeOp.INT_SUB:
                    case PcodeOp.INT_MULT:
                    case PcodeOp.INT_AND:
                    case PcodeOp.INT_OR:
                    case PcodeOp.INT_XOR:
                    case PcodeOp.INT_LEFT:
                    case PcodeOp.INT_RIGHT:
                    case PcodeOp.INT_SRIGHT:
                    case PcodeOp.INT_NOTEQUAL:
                    case PcodeOp.INT_EQUAL:
                    case PcodeOp.PTRADD:
                    case PcodeOp.PTRSUB:
                    case PcodeOp.LOAD:
                        break;
                    default:
                        throw new RefuseException("UNSUPPORTED_" + def.getMnemonic());
                }

                active.add(vn);
                List<Set<Long>> args = new ArrayList<>();
                try {
                    for (Varnode input : def.getInputs()) {
                        args.add(visit(input, depth + 1));
                    }
                } finally {
                    active.remove(vn);
                }

                if (op == PcodeOp.COPY || op == PcodeOp.CAST || op == PcodeOp.INT_ZEXT) {
                    values.addAll(args.get(0));
                } else if (op == PcodeOp.INT_SEXT) {
                    int inBits = def.getInput(0).getSize() * 8;
                    long inSignBit = 1L << (inBits - 1);
                    for (long v : args.get(0)) {
                        long signedVal = ((v & inSignBit) != 0) ? (v - (1L << inBits)) : v;
                        values.add(signedVal & mask);
                    }
                } else if (op == PcodeOp.MULTIEQUAL) {
                    for (Set<Long> branchSet : args) {
                        values.addAll(branchSet);
                    }
                } else if (op == PcodeOp.LOAD) {
                    int ptrIdx = (def.getNumInputs() > 1) ? 1 : 0;
                    Set<Long> ptrAddrs = args.get(ptrIdx);
                    for (long ptrAddr : ptrAddrs) {
                        long val = readWord(ptrAddr);
                        values.add(val & mask);
                        if (values.size() > K_LIMIT) {
                            throw new RefuseException("SET_LIMIT");
                        }
                    }
                } else if (op == PcodeOp.PTRADD) {
                    Set<Long> setA = args.get(0);
                    Set<Long> setB = args.get(1);
                    Set<Long> setC = args.size() > 2 ? args.get(2) : Collections.singleton(1L);
                    for (long a : setA) {
                        for (long b : setB) {
                            for (long c : setC) {
                                long v = a + b * c;
                                values.add(v & mask);
                                if (values.size() > K_LIMIT) {
                                    throw new RefuseException("SET_LIMIT");
                                }
                            }
                        }
                    }
                } else {
                    Set<Long> setA = args.get(0);
                    Set<Long> setB = args.get(1);
                    for (long a : setA) {
                        for (long b : setB) {
                            long v;
                            switch (op) {
                                case PcodeOp.INT_ADD:
                                case PcodeOp.PTRSUB:
                                    v = a + b;
                                    break;
                                case PcodeOp.INT_SUB:
                                    v = a - b;
                                    break;
                                case PcodeOp.INT_MULT:
                                    v = a * b;
                                    break;
                                case PcodeOp.INT_AND:
                                    v = a & b;
                                    break;
                                case PcodeOp.INT_OR:
                                    v = a | b;
                                    break;
                                case PcodeOp.INT_XOR:
                                    v = a ^ b;
                                    break;
                                case PcodeOp.INT_NOTEQUAL:
                                    v = (a != b) ? 1L : 0L;
                                    break;
                                case PcodeOp.INT_EQUAL:
                                    v = (a == b) ? 1L : 0L;
                                    break;
                                case PcodeOp.INT_LEFT:
                                    v = (b >= width) ? 0L : (a << (int) b);
                                    break;
                                case PcodeOp.INT_RIGHT:
                                    v = (b >= width) ? 0L : (a >>> (int) b);
                                    break;
                                case PcodeOp.INT_SRIGHT: {
                                    long signBit = 1L << (width - 1);
                                    long signedVal = ((a & signBit) != 0) ? (a - (1L << width)) : a;
                                    int shift = (int) Math.min(b, (long) width);
                                    v = signedVal >> shift;
                                    break;
                                }
                                default:
                                    throw new RefuseException("UNSUPPORTED_" + def.getMnemonic());
                            }
                            values.add(v & mask);
                            if (values.size() > K_LIMIT) {
                                throw new RefuseException("SET_LIMIT");
                            }
                        }
                    }
                }
            }

            Set<Long> maskedValues = new HashSet<>();
            for (long val : values) {
                maskedValues.add(val & mask);
            }
            values = maskedValues;

            if (values.isEmpty()) {
                throw new RefuseException("EMPTY_NO_REACHABILITY_PROOF");
            }
            if (values.size() > K_LIMIT) {
                throw new RefuseException("SET_LIMIT");
            }

            cache.put(vn, values);
            return values;
        }
    }

    @Override
    public void run() throws Exception {
        println("================================================================================");
        println("[RV32I-BPA] Starting RV32I BPA-Lite Recovery Plugin on: " + currentProgram.getName());
        println("================================================================================");

        BPALiteSolver solver = new BPALiteSolver();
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
                    EvaluationResult eval = solver.evaluate(site.targetVn);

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
