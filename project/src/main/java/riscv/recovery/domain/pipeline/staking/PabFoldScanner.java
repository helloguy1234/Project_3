package riscv.recovery.domain.pipeline.staking;

import riscv.recovery.domain.model.OracleContext;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import riscv.recovery.domain.model.OracleContext.TextRange;

/**
 * Pure-Java Pointer-Arithmetic-Base (PAB) scanner that folds RV32 {@code auipc}/{@code lui} +
 * {@code addi}/load-store immediate pairs {@code (base + imm12) & 0xFFFFFFFFL} falling inside
 * read-only {@code .rodata} ranges.
 */
public final class PabFoldScanner {

    private static final int MAX_PAIR_GAP_BYTES = 128;

    private static final Map<String, Integer> ABI_TO_REG = buildRegMap();
    private static final Set<Integer> CALLER_SAVED_REGS = Set.of(
            1, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 17, 28, 29, 30, 31);

    private PabFoldScanner() {}

    public enum StepKind {
        AUIPC,
        LUI,
        ADDI,
        LOAD,
        STORE,
        MOVE,
        WRITE_REG,
        CALL,
        BARRIER
    }

    /**
     * Lightweight pure-Java instruction step for unit testing and non-Ghidra callers.
     */
    public record Step(
            long addr,
            int length,
            StepKind kind,
            int rd,
            int rs1,
            long imm) {

        public static Step auipc(long addr, String rd, int imm20) {
            return new Step(addr & 0xFFFFFFFFL, 4, StepKind.AUIPC, regIndex(rd), 0, imm20);
        }

        public static Step lui(long addr, String rd, int imm20) {
            return new Step(addr & 0xFFFFFFFFL, 4, StepKind.LUI, regIndex(rd), 0, imm20);
        }

        public static Step addi(long addr, String rd, String rs1, int imm12) {
            return new Step(addr & 0xFFFFFFFFL, 4, StepKind.ADDI, regIndex(rd), regIndex(rs1), imm12);
        }

        public static Step loadStore(long addr, String rdOrNull, String rs1, int imm12) {
            int rdIdx = rdOrNull == null ? 0 : regIndex(rdOrNull);
            StepKind kind = rdOrNull == null ? StepKind.STORE : StepKind.LOAD;
            return new Step(addr & 0xFFFFFFFFL, 4, kind, rdIdx, regIndex(rs1), imm12);
        }

        public static Step writeReg(long addr, String rd) {
            return new Step(addr & 0xFFFFFFFFL, 4, StepKind.WRITE_REG, regIndex(rd), 0, 0);
        }

        public static Step barrier(long addr) {
            return new Step(addr & 0xFFFFFFFFL, 4, StepKind.BARRIER, 0, 0, 0);
        }
    }

    /**
     * Lightweight raw RV32I/RV32C instruction bytes at a 32-bit address.
     */
    public record RawInstruction(long addr, byte[] bytes) {}

    private record UpperBase(long baseAddr, long defAddr) {}

    /**
     * Scans a sequence of decoded {@link Step}s and returns unsigned-sorted, deduplicated
     * {@code .rodata} addresses produced by {@code auipc}/{@code lui} + {@code addi}/load-store pairs.
     */
    public static List<Long> scanSteps(List<Step> steps, List<TextRange> rodataRanges) {
        if (steps == null || steps.isEmpty() || rodataRanges == null || rodataRanges.isEmpty()) {
            return List.of();
        }
        TreeSet<Long> found = new TreeSet<>(Long::compareUnsigned);
        Map<Integer, UpperBase> upperByReg = new HashMap<>();
        long expectedNextAddr = -1L;

        for (Step step : steps) {
            long addr = step.addr() & 0xFFFFFFFFL;
            if (expectedNextAddr >= 0 && addr != expectedNextAddr) {
                upperByReg.clear();
            }
            expectedNextAddr = (addr + Math.max(2, step.length())) & 0xFFFFFFFFL;

            switch (step.kind()) {
                case AUIPC -> {
                    if (step.rd() > 0) {
                        long base = (addr + (step.imm() << 12)) & 0xFFFFFFFFL;
                        upperByReg.put(step.rd(), new UpperBase(base, addr));
                    }
                }
                case LUI -> {
                    if (step.rd() > 0) {
                        long base = (step.imm() << 12) & 0xFFFFFFFFL;
                        upperByReg.put(step.rd(), new UpperBase(base, addr));
                    }
                }
                case ADDI, LOAD, STORE -> {
                    UpperBase upper = upperByReg.get(step.rs1());
                    if (upper != null && withinWindow(addr, upper.defAddr())) {
                        long folded = (upper.baseAddr() + step.imm()) & 0xFFFFFFFFL;
                        if (DualStakingIndex.isInRanges(folded, rodataRanges)) {
                            found.add(folded);
                        }
                    }
                    if (step.kind() != StepKind.STORE && step.rd() > 0) {
                        upperByReg.remove(step.rd());
                    }
                }
                case MOVE -> {
                    if (step.rd() > 0) {
                        UpperBase src = upperByReg.get(step.rs1());
                        if (src != null && withinWindow(addr, src.defAddr())) {
                            upperByReg.put(step.rd(), src);
                        } else {
                            upperByReg.remove(step.rd());
                        }
                    }
                }
                case WRITE_REG -> {
                    if (step.rd() > 0) {
                        upperByReg.remove(step.rd());
                    }
                }
                case CALL -> {
                    for (Integer callerReg : CALLER_SAVED_REGS) {
                        upperByReg.remove(callerReg);
                    }
                }
                case BARRIER -> upperByReg.clear();
            }
        }
        return List.copyOf(found);
    }

    /**
     * Decodes raw RV32I/RV32C instruction bytes and scans for folded {@code .rodata} PAB stakes.
     */
    public static List<Long> scanRawInstructions(
            List<RawInstruction> instructions, List<TextRange> rodataRanges) {
        if (instructions == null || instructions.isEmpty() || rodataRanges == null || rodataRanges.isEmpty()) {
            return List.of();
        }
        List<Step> steps = new ArrayList<>(instructions.size());
        for (RawInstruction raw : instructions) {
            Step decoded = decodeRaw(raw.addr(), raw.bytes());
            if (decoded != null) {
                steps.add(decoded);
            }
        }
        return scanSteps(steps, rodataRanges);
    }

    /**
     * Decodes a single RV32I (4-byte) or RV32C (2-byte) little-endian instruction into a {@link Step}.
     */
    public static Step decodeRaw(long addr, byte[] bytes) {
        if (bytes == null || bytes.length < 2) {
            return null;
        }
        long uAddr = addr & 0xFFFFFFFFL;
        int loHalf = (bytes[0] & 0xFF) | ((bytes[1] & 0xFF) << 8);
        if ((loHalf & 0x3) != 0x3) {
            return decodeCompressed(uAddr, loHalf);
        }
        if (bytes.length < 4) {
            return null;
        }
        int word = (bytes[0] & 0xFF)
                | ((bytes[1] & 0xFF) << 8)
                | ((bytes[2] & 0xFF) << 16)
                | ((bytes[3] & 0xFF) << 24);
        return decode32(uAddr, word);
    }

    private static Step decode32(long addr, int word) {
        int opcode = word & 0x7F;
        int rd = (word >>> 7) & 0x1F;
        int funct3 = (word >>> 12) & 0x7;
        int rs1 = (word >>> 15) & 0x1F;

        return switch (opcode) {
            case 0x17 -> { // AUIPC
                int imm20 = word >> 12;
                yield new Step(addr, 4, StepKind.AUIPC, rd, 0, imm20);
            }
            case 0x37 -> { // LUI
                int imm20 = word >> 12;
                yield new Step(addr, 4, StepKind.LUI, rd, 0, imm20);
            }
            case 0x13 -> { // OP-IMM
                int imm12 = word >> 20;
                if (funct3 == 0) { // ADDI
                    yield new Step(addr, 4, StepKind.ADDI, rd, rs1, imm12);
                }
                yield new Step(addr, 4, StepKind.WRITE_REG, rd, 0, 0);
            }
            case 0x03 -> { // LOAD
                int imm12 = word >> 20;
                yield new Step(addr, 4, StepKind.LOAD, rd, rs1, imm12);
            }
            case 0x23 -> { // STORE
                int rawImm = ((word >> 25) << 5) | ((word >>> 7) & 0x1F);
                int imm12 = (rawImm << 20) >> 20;
                yield new Step(addr, 4, StepKind.STORE, 0, rs1, imm12);
            }
            case 0x6F -> { // JAL
                boolean isCall = (rd == 1 || rd == 5);
                yield new Step(addr, 4, isCall ? StepKind.CALL : StepKind.BARRIER, rd, 0, 0);
            }
            case 0x67 -> { // JALR
                boolean isCall = (rd == 1 || rd == 5);
                yield new Step(addr, 4, isCall ? StepKind.CALL : StepKind.BARRIER, rd, rs1, 0);
            }
            case 0x63 -> new Step(addr, 4, StepKind.WRITE_REG, 0, 0, 0); // BRANCH: fallthrough keeps hoisted upper
            case 0x33, 0x2F, 0x73 -> new Step(addr, 4, StepKind.WRITE_REG, rd, 0, 0);
            default -> new Step(addr, 4, StepKind.WRITE_REG, 0, 0, 0);
        };
    }

    private static Step decodeCompressed(long addr, int half) {
        int op = half & 0x3;
        int funct3 = (half >>> 13) & 0x7;
        int rd = (half >>> 7) & 0x1F;
        int rdPrime = 8 + ((half >>> 2) & 0x7);
        int rs1Prime = 8 + ((half >>> 7) & 0x7);

        if (op == 0) {
            return switch (funct3) {
                case 0 -> (half == 0)
                        ? new Step(addr, 2, StepKind.BARRIER, 0, 0, 0)
                        : new Step(addr, 2, StepKind.WRITE_REG, rdPrime, 0, 0); // C.ADDI4SPN
                case 2 -> { // C.LW
                    int uimm = (((half >>> 5) & 0x1) << 6)
                            | (((half >>> 10) & 0x7) << 3)
                            | (((half >>> 6) & 0x1) << 2);
                    yield new Step(addr, 2, StepKind.LOAD, rdPrime, rs1Prime, uimm);
                }
                case 6 -> { // C.SW
                    int uimm = (((half >>> 5) & 0x1) << 6)
                            | (((half >>> 10) & 0x7) << 3)
                            | (((half >>> 6) & 0x1) << 2);
                    yield new Step(addr, 2, StepKind.STORE, 0, rs1Prime, uimm);
                }
                default -> new Step(addr, 2, StepKind.WRITE_REG, 0, 0, 0);
            };
        }
        if (op == 1) {
            return switch (funct3) {
                case 0 -> { // C.NOP / C.ADDI
                    int imm = signExtend6((((half >>> 12) & 0x1) << 5) | ((half >>> 2) & 0x1F));
                    yield new Step(addr, 2, StepKind.ADDI, rd, rd, imm);
                }
                case 1 -> new Step(addr, 2, StepKind.CALL, 1, 0, 0); // C.JAL (RV32C)
                case 2 -> new Step(addr, 2, StepKind.WRITE_REG, rd, 0, 0); // C.LI
                case 3 -> {
                    if (rd == 2) {
                        yield new Step(addr, 2, StepKind.WRITE_REG, 2, 0, 0); // C.ADDI16SP
                    }
                    int imm = signExtend6((((half >>> 12) & 0x1) << 5) | ((half >>> 2) & 0x1F));
                    yield (rd != 0 && imm != 0)
                            ? new Step(addr, 2, StepKind.LUI, rd, 0, imm)
                            : new Step(addr, 2, StepKind.WRITE_REG, 0, 0, 0);
                }
                case 4 -> new Step(addr, 2, StepKind.WRITE_REG, rs1Prime, 0, 0); // C.SRLI/SRAI/ANDI/SUB/XOR/OR/AND
                case 5 -> new Step(addr, 2, StepKind.BARRIER, 0, 0, 0); // C.J
                case 6, 7 -> new Step(addr, 2, StepKind.WRITE_REG, 0, 0, 0); // C.BEQZ / C.BNEZ
                default -> new Step(addr, 2, StepKind.WRITE_REG, 0, 0, 0);
            };
        }
        if (op == 2) {
            int rs2 = (half >>> 2) & 0x1F;
            return switch (funct3) {
                case 0, 2 -> new Step(addr, 2, StepKind.WRITE_REG, rd, 0, 0); // C.SLLI / C.LWSP
                case 4 -> {
                    boolean bit12 = ((half >>> 12) & 0x1) != 0;
                    if (!bit12 && rs2 == 0) {
                        yield new Step(addr, 2, StepKind.BARRIER, 0, 0, 0); // C.JR
                    }
                    if (!bit12) {
                        yield new Step(addr, 2, StepKind.MOVE, rd, rs2, 0); // C.MV
                    }
                    if (rs2 == 0) {
                        yield (rd == 0)
                                ? new Step(addr, 2, StepKind.BARRIER, 0, 0, 0) // C.EBREAK
                                : new Step(addr, 2, StepKind.CALL, 1, 0, 0); // C.JALR
                    }
                    yield new Step(addr, 2, StepKind.WRITE_REG, rd, 0, 0); // C.ADD
                }
                default -> new Step(addr, 2, StepKind.WRITE_REG, 0, 0, 0);
            };
        }
        return null;
    }

    private static int signExtend6(int bits6) {
        return (bits6 << 26) >> 26;
    }

    private static boolean withinWindow(long useAddr, long defAddr) {
        long diff = (useAddr - defAddr) & 0xFFFFFFFFL;
        return diff > 0 && diff <= MAX_PAIR_GAP_BYTES;
    }

    public static int regIndex(String name) {
        if (name == null) {
            return 0;
        }
        Integer idx = ABI_TO_REG.get(name.trim().toLowerCase(Locale.ROOT));
        if (idx == null) {
            throw new IllegalArgumentException("Unknown RV32 register name: " + name);
        }
        return idx;
    }

    private static Map<String, Integer> buildRegMap() {
        Map<String, Integer> m = new HashMap<>();
        String[] abi = {
                "zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2",
                "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
                "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7",
                "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6"
        };
        for (int i = 0; i < 32; i++) {
            m.put("x" + i, i);
            m.put(abi[i], i);
        }
        m.put("fp", 8);
        return Map.copyOf(m);
    }
}
