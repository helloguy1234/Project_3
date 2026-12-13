package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.pipeline.staking.PabFoldScanner;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.mem.MemoryAccessException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import java.util.OptionalLong;

/**
 * Pure-Java backward scanner and thin Ghidra {@link Instruction} adapter detecting RV32
 * unsigned local upper-bound guards ({@code bltu}/{@code bgeu}) within 256 bytes before a
 * {@code BRANCHIND} site.
 */
public final class LocalGuardDetector {

    public static final int MAX_SCAN_BYTES = 256;
    public static final int MAX_SCAN_INSNS = 128;
    public static final int MAX_BOUND = 65536;

    private LocalGuardDetector() {}

    public enum InsnKind {
        BLTU,
        BGEU,
        LI,
        ADDI,
        LUI,
        MV,
        BARRIER,
        CALL,
        OTHER
    }

    /**
     * Lightweight pure-Java instruction view for unit testing without Ghidra.
     */
    public record InsnView(
            long addr,
            int length,
            InsnKind kind,
            int rd,
            int rs1,
            int rs2,
            long imm,
            long branchTarget,
            boolean isBarrier,
            boolean isCall) {

        public static InsnView bltu(long addr, int length, String rs1, String rs2, long target) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.BLTU, 0,
                    PabFoldScanner.regIndex(rs1), PabFoldScanner.regIndex(rs2),
                    0L, target & 0xFFFFFFFFL, false, false);
        }

        public static InsnView bgeu(long addr, int length, String rs1, String rs2, long target) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.BGEU, 0,
                    PabFoldScanner.regIndex(rs1), PabFoldScanner.regIndex(rs2),
                    0L, target & 0xFFFFFFFFL, false, false);
        }

        public static InsnView li(long addr, int length, String rd, long imm) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.LI,
                    PabFoldScanner.regIndex(rd), 0, 0, imm, 0L, false, false);
        }

        public static InsnView addi(long addr, int length, String rd, String rs1, long imm12) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.ADDI,
                    PabFoldScanner.regIndex(rd), PabFoldScanner.regIndex(rs1), 0,
                    imm12, 0L, false, false);
        }

        public static InsnView lui(long addr, int length, String rd, long imm20) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.LUI,
                    PabFoldScanner.regIndex(rd), 0, 0, imm20, 0L, false, false);
        }

        public static InsnView mv(long addr, int length, String rd, String rs1) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.MV,
                    PabFoldScanner.regIndex(rd), PabFoldScanner.regIndex(rs1), 0,
                    0L, 0L, false, false);
        }

        public static InsnView unconditionalJump(long addr, int length) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.BARRIER, 0, 0, 0, 0L, 0L, true, false);
        }

        public static InsnView call(long addr, int length) {
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.CALL, 1, 0, 0, 0L, 0L, false, true);
        }

        public static InsnView other(long addr, int length, String mnemonic, String rdOrNull) {
            int rd = rdOrNull == null ? 0 : PabFoldScanner.regIndex(rdOrNull);
            return new InsnView(
                    addr & 0xFFFFFFFFL, length, InsnKind.OTHER, rd, 0, 0, 0L, 0L, false, false);
        }
    }

    /**
     * Resolves required instruction alignment: {@code 2} for RV32C ({@code minAlignment <= 2} or
     * any 2-byte instruction present), {@code 4} for pure RV32I.
     */
    public static int resolveInstructionAlignment(int minLanguageAlignment, boolean hasTwoByteInstruction) {
        return (minLanguageAlignment <= 2 || hasTwoByteInstruction) ? 2 : 4;
    }

    public static int resolveInstructionAlignment(
            int minLanguageAlignment, Iterable<Integer> instructionLengths) {
        if (minLanguageAlignment <= 2) {
            return 2;
        }
        if (instructionLengths != null) {
            for (int len : instructionLengths) {
                if (len == 2) {
                    return 2;
                }
            }
        }
        return 4;
    }

    /**
     * Detects a local unsigned upper-bound guard ({@code bltu}/{@code bgeu}) from an ascending
     * list of instructions preceding {@code siteAddr}.
     */
    public static Optional<LocalGuard> detect(
            long siteAddr, long minBoundAddr, List<InsnView> precedingAsc) {
        if (precedingAsc == null || precedingAsc.isEmpty()) {
            return Optional.empty();
        }
        long site = siteAddr & 0xFFFFFFFFL;
        long floor = minBoundAddr & 0xFFFFFFFFL;

        int scanned = 0;
        for (int i = precedingAsc.size() - 1; i >= 0 && scanned < MAX_SCAN_INSNS; i--) {
            InsnView ins = precedingAsc.get(i);
            long addr = ins.addr() & 0xFFFFFFFFL;
            if (Long.compareUnsigned(addr, site) >= 0) {
                continue;
            }
            if (Long.compareUnsigned(addr, floor) < 0) {
                break;
            }
            long dist = (site - addr) & 0xFFFFFFFFL;
            if (Long.compareUnsigned(dist, MAX_SCAN_BYTES) > 0) {
                break;
            }
            scanned++;

            if (ins.isBarrier()) {
                // Allow a dispatch-guard branch immediately before `j default` if it jumps over the barrier into (branchAddr, site].
                if (i > 0) {
                    InsnView prev = precedingAsc.get(i - 1);
                    if ((prev.kind() == InsnKind.BLTU || prev.kind() == InsnKind.BGEU)
                            && Long.compareUnsigned(prev.branchTarget(), addr) > 0
                            && Long.compareUnsigned(prev.branchTarget(), site) <= 0) {
                        Optional<LocalGuard> guard = tryExtractGuard(prev, i - 1, site, floor, precedingAsc);
                        if (guard.isPresent()) {
                            return guard;
                        }
                    }
                }
                break;
            }

            if (ins.kind() == InsnKind.BLTU || ins.kind() == InsnKind.BGEU) {
                Optional<LocalGuard> guard = tryExtractGuard(ins, i, site, floor, precedingAsc);
                if (guard.isPresent()) {
                    return guard;
                }
            }
        }
        return Optional.empty();
    }

    /**
     * Thin Ghidra {@link Instruction} adapter scanning up to {@value #MAX_SCAN_BYTES} bytes before
     * {@code siteIns} (clamped at {@code minFuncAddr} if provided).
     */
    public static Optional<LocalGuard> detectFromGhidra(Instruction siteIns, Long minFuncAddr) {
        if (siteIns == null) {
            return Optional.empty();
        }
        long siteAddr = siteIns.getAddress().getOffset() & 0xFFFFFFFFL;
        long floor = minFuncAddr != null
                ? (minFuncAddr & 0xFFFFFFFFL)
                : ((siteAddr >= MAX_SCAN_BYTES) ? (siteAddr - MAX_SCAN_BYTES) : 0L);

        List<InsnView> collectedDesc = new ArrayList<>();
        Instruction cursor = siteIns.getPrevious();
        long expectedNextAddr = siteAddr;
        while (cursor != null && collectedDesc.size() < MAX_SCAN_INSNS) {
            long addr = cursor.getAddress().getOffset() & 0xFFFFFFFFL;
            if (Long.compareUnsigned(addr, floor) < 0) {
                break;
            }
            long dist = (siteAddr - addr) & 0xFFFFFFFFL;
            if (Long.compareUnsigned(dist, MAX_SCAN_BYTES) > 0) {
                break;
            }
            long curEnd = (addr + cursor.getLength()) & 0xFFFFFFFFL;
            if (curEnd != expectedNextAddr) {
                break;
            }
            byte[] bytes;
            try {
                bytes = cursor.getBytes();
            } catch (MemoryAccessException e) {
                break;
            }
            InsnView view = fromBytes(addr, bytes);
            if (view == null) {
                break;
            }
            collectedDesc.add(view);
            expectedNextAddr = addr;
            cursor = cursor.getPrevious();
        }
        Collections.reverse(collectedDesc);
        return detect(siteAddr, floor, collectedDesc);
    }

    /**
     * Decodes raw RV32I/RV32C instruction bytes into an {@link InsnView} for guard detection.
     */
    public static InsnView fromBytes(long addr, byte[] bytes) {
        if (bytes == null || bytes.length < 2) {
            return null;
        }
        long uAddr = addr & 0xFFFFFFFFL;
        int loHalf = (bytes[0] & 0xFF) | ((bytes[1] & 0xFF) << 8);
        if ((loHalf & 0x3) != 0x3) {
            return decodeCompressedView(uAddr, loHalf);
        }
        if (bytes.length < 4) {
            return null;
        }
        int word = (bytes[0] & 0xFF)
                | ((bytes[1] & 0xFF) << 8)
                | ((bytes[2] & 0xFF) << 16)
                | ((bytes[3] & 0xFF) << 24);
        return decode32View(uAddr, word);
    }

    private static Optional<LocalGuard> tryExtractGuard(
            InsnView branch, int branchIdx, long siteAddr, long floor, List<InsnView> insns) {
        long branchAddr = branch.addr() & 0xFFFFFFFFL;
        long target = branch.branchTarget() & 0xFFFFFFFFL;
        boolean isDispatch = Long.compareUnsigned(target, branchAddr) > 0
                && Long.compareUnsigned(target, siteAddr) <= 0;

        OptionalLong rs1Const = resolveConstOperand(branch.rs1(), branchIdx - 1, branchAddr, floor, insns);
        OptionalLong rs2Const = resolveConstOperand(branch.rs2(), branchIdx - 1, branchAddr, floor, insns);

        if (rs1Const.isPresent() == rs2Const.isPresent()) {
            // Either neither operand is constant or both are constant; cannot form index-vs-const guard.
            return Optional.empty();
        }

        long constVal;
        boolean constIsRs1;
        if (rs2Const.isPresent()) {
            constVal = rs2Const.getAsLong();
            constIsRs1 = false;
        } else {
            constVal = rs1Const.getAsLong();
            constIsRs1 = true;
        }

        long upperBound;
        String opName;
        if (branch.kind() == InsnKind.BLTU) {
            opName = "BLTU";
            if (constIsRs1 && !isDispatch) {
                // bltu constC, idx, default  => idx <= C => upperBound = C + 1
                upperBound = constVal + 1L;
            } else if (!constIsRs1 && isDispatch) {
                // bltu idx, constC, dispatch => idx < C  => upperBound = C
                upperBound = constVal;
            } else {
                return Optional.empty();
            }
        } else if (branch.kind() == InsnKind.BGEU) {
            opName = "BGEU";
            if (!constIsRs1 && !isDispatch) {
                // bgeu idx, constC, default  => idx < C  => upperBound = C
                upperBound = constVal;
            } else if (constIsRs1 && isDispatch) {
                // bgeu constC, idx, dispatch => idx <= C => upperBound = C + 1
                upperBound = constVal + 1L;
            } else {
                return Optional.empty();
            }
        } else {
            return Optional.empty();
        }

        if (upperBound <= 0L || upperBound > MAX_BOUND) {
            return Optional.empty();
        }
        return Optional.of(new LocalGuard((int) upperBound, branchAddr, opName));
    }

    private static OptionalLong resolveConstOperand(
            int targetReg, int startIdx, long branchAddr, long floor, List<InsnView> insns) {
        if (targetReg == 0) {
            return OptionalLong.of(0L);
        }
        int trackedReg = targetReg;
        long accumulatedOffset = 0L;
        int steps = 0;

        for (int i = startIdx; i >= 0 && steps < 64; i--) {
            InsnView ins = insns.get(i);
            long addr = ins.addr() & 0xFFFFFFFFL;
            if (Long.compareUnsigned(addr, floor) < 0) {
                break;
            }
            if (Long.compareUnsigned((branchAddr - addr) & 0xFFFFFFFFL, MAX_SCAN_BYTES) > 0) {
                break;
            }
            if (ins.isBarrier()) {
                break;
            }
            if (ins.isCall() && isCallerSaved(trackedReg)) {
                return OptionalLong.empty();
            }
            steps++;

            if (ins.rd() != trackedReg) {
                continue;
            }
            switch (ins.kind()) {
                case LI -> {
                    return OptionalLong.of((ins.imm() + accumulatedOffset) & 0xFFFFFFFFL);
                }
                case LUI -> {
                    return OptionalLong.of(((ins.imm() << 12) + accumulatedOffset) & 0xFFFFFFFFL);
                }
                case ADDI -> {
                    accumulatedOffset += ins.imm();
                    if (ins.rs1() == 0) {
                        return OptionalLong.of(accumulatedOffset & 0xFFFFFFFFL);
                    }
                    trackedReg = ins.rs1();
                }
                case MV -> {
                    if (ins.rs1() == 0) {
                        return OptionalLong.of(accumulatedOffset & 0xFFFFFFFFL);
                    }
                    trackedReg = ins.rs1();
                }
                default -> {
                    return OptionalLong.empty();
                }
            }
        }
        return OptionalLong.empty();
    }

    private static boolean isCallerSaved(int reg) {
        return reg == 1 || (reg >= 5 && reg <= 7) || (reg >= 10 && reg <= 17) || (reg >= 28 && reg <= 31);
    }

    private static InsnView decode32View(long addr, int word) {
        int opcode = word & 0x7F;
        int rd = (word >>> 7) & 0x1F;
        int funct3 = (word >>> 12) & 0x7;
        int rs1 = (word >>> 15) & 0x1F;
        int rs2 = (word >>> 20) & 0x1F;

        return switch (opcode) {
            case 0x63 -> { // BRANCH
                int imm13 = ((word >> 31) << 12)
                        | (((word >>> 7) & 0x1) << 11)
                        | (((word >>> 25) & 0x3F) << 5)
                        | (((word >>> 8) & 0xF) << 1);
                long target = (addr + imm13) & 0xFFFFFFFFL;
                if (funct3 == 6) {
                    yield new InsnView(addr, 4, InsnKind.BLTU, 0, rs1, rs2, 0L, target, false, false);
                }
                if (funct3 == 7) {
                    yield new InsnView(addr, 4, InsnKind.BGEU, 0, rs1, rs2, 0L, target, false, false);
                }
                yield new InsnView(addr, 4, InsnKind.OTHER, 0, 0, 0, 0L, target, false, false);
            }
            case 0x37 -> { // LUI
                int imm20 = word >> 12;
                yield new InsnView(addr, 4, InsnKind.LUI, rd, 0, 0, imm20, 0L, false, false);
            }
            case 0x13 -> { // OP-IMM
                int imm12 = word >> 20;
                if (funct3 == 0) {
                    yield new InsnView(addr, 4, InsnKind.ADDI, rd, rs1, 0, imm12, 0L, false, false);
                }
                yield new InsnView(addr, 4, InsnKind.OTHER, rd, 0, 0, 0L, 0L, false, false);
            }
            case 0x6F -> { // JAL
                boolean isCall = (rd == 1 || rd == 5);
                yield new InsnView(addr, 4, isCall ? InsnKind.CALL : InsnKind.BARRIER, rd, 0, 0, 0L, 0L, !isCall, isCall);
            }
            case 0x67 -> { // JALR
                boolean isCall = (rd == 1 || rd == 5);
                yield new InsnView(addr, 4, isCall ? InsnKind.CALL : InsnKind.BARRIER, rd, rs1, 0, 0L, 0L, !isCall, isCall);
            }
            case 0x03, 0x17, 0x2F, 0x33, 0x73 ->
                new InsnView(addr, 4, InsnKind.OTHER, rd, 0, 0, 0L, 0L, false, false);
            default -> new InsnView(addr, 4, InsnKind.OTHER, 0, 0, 0, 0L, 0L, false, false);
        };
    }

    private static InsnView decodeCompressedView(long addr, int half) {
        int op = half & 0x3;
        int funct3 = (half >>> 13) & 0x7;
        int rd = (half >>> 7) & 0x1F;
        int rdPrime = 8 + ((half >>> 2) & 0x7);
        int rs1Prime = 8 + ((half >>> 7) & 0x7);

        if (op == 0) {
            return switch (funct3) {
                case 0 -> (half == 0)
                        ? new InsnView(addr, 2, InsnKind.BARRIER, 0, 0, 0, 0L, 0L, true, false)
                        : new InsnView(addr, 2, InsnKind.OTHER, rdPrime, 0, 0, 0L, 0L, false, false);
                case 2 -> new InsnView(addr, 2, InsnKind.OTHER, rdPrime, 0, 0, 0L, 0L, false, false);
                default -> new InsnView(addr, 2, InsnKind.OTHER, 0, 0, 0, 0L, 0L, false, false);
            };
        }
        if (op == 1) {
            return switch (funct3) {
                case 0 -> { // C.ADDI
                    int imm = signExtend6((((half >>> 12) & 0x1) << 5) | ((half >>> 2) & 0x1F));
                    yield new InsnView(addr, 2, InsnKind.ADDI, rd, rd, 0, imm, 0L, false, false);
                }
                case 1 -> new InsnView(addr, 2, InsnKind.CALL, 1, 0, 0, 0L, 0L, false, true);
                case 2 -> { // C.LI
                    int imm = signExtend6((((half >>> 12) & 0x1) << 5) | ((half >>> 2) & 0x1F));
                    yield new InsnView(addr, 2, InsnKind.LI, rd, 0, 0, imm, 0L, false, false);
                }
                case 3 -> {
                    if (rd == 2) {
                        yield new InsnView(addr, 2, InsnKind.OTHER, 2, 0, 0, 0L, 0L, false, false);
                    }
                    int imm = signExtend6((((half >>> 12) & 0x1) << 5) | ((half >>> 2) & 0x1F));
                    yield (rd != 0 && imm != 0)
                            ? new InsnView(addr, 2, InsnKind.LUI, rd, 0, 0, imm, 0L, false, false)
                            : new InsnView(addr, 2, InsnKind.OTHER, 0, 0, 0, 0L, 0L, false, false);
                }
                case 4 -> new InsnView(addr, 2, InsnKind.OTHER, rs1Prime, 0, 0, 0L, 0L, false, false);
                case 5 -> new InsnView(addr, 2, InsnKind.BARRIER, 0, 0, 0, 0L, 0L, true, false);
                default -> new InsnView(addr, 2, InsnKind.OTHER, 0, 0, 0, 0L, 0L, false, false);
            };
        }
        if (op == 2) {
            int rs2 = (half >>> 2) & 0x1F;
            return switch (funct3) {
                case 0, 2 -> new InsnView(addr, 2, InsnKind.OTHER, rd, 0, 0, 0L, 0L, false, false);
                case 4 -> {
                    boolean bit12 = ((half >>> 12) & 0x1) != 0;
                    if (!bit12 && rs2 == 0) {
                        yield new InsnView(addr, 2, InsnKind.BARRIER, 0, 0, 0, 0L, 0L, true, false); // C.JR
                    }
                    if (!bit12) {
                        yield new InsnView(addr, 2, InsnKind.MV, rd, rs2, 0, 0L, 0L, false, false); // C.MV
                    }
                    if (rs2 == 0) {
                        yield (rd == 0)
                                ? new InsnView(addr, 2, InsnKind.BARRIER, 0, 0, 0, 0L, 0L, true, false)
                                : new InsnView(addr, 2, InsnKind.CALL, 1, 0, 0, 0L, 0L, false, true);
                    }
                    yield new InsnView(addr, 2, InsnKind.OTHER, rd, 0, 0, 0L, 0L, false, false);
                }
                default -> new InsnView(addr, 2, InsnKind.OTHER, 0, 0, 0, 0L, 0L, false, false);
            };
        }
        return null;
    }

    private static int signExtend6(int bits6) {
        return (bits6 << 26) >> 26;
    }
}
