package riscv.recovery.domain.pipeline.staking;

import riscv.recovery.domain.model.OracleContext;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.pipeline.staking.PabFoldScanner.RawInstruction;

/**
 * Pure-Java ISA scanner collecting direct-call destination stakes from RV32I/RV32C machine code
 * without relying on Ghidra heuristic function boundaries: {@code JAL rd!=0}, {@code C.JAL}, and
 * adjacent {@code AUIPC rd; JALR ra, imm(rd)}.
 */
public final class CallStakeScanner {

    private CallStakeScanner() {}

    /**
     * Scans raw {@code .text} instructions and returns unsigned-sorted, deduplicated call targets
     * falling inside {@code validTextRanges}.
     */
    public static List<Long> scanRawInstructions(
            List<RawInstruction> instructions, List<TextRange> validTextRanges) {
        if (instructions == null || instructions.isEmpty()) {
            return List.of();
        }

        Set<Long> stakes = new TreeSet<>(Long::compareUnsigned);
        boolean prevAuipcValid = false;
        long prevAuipcAddr = 0L;
        int prevAuipcRd = 0;
        long prevAuipcBase = 0L;

        for (RawInstruction ins : instructions) {
            if (ins == null || ins.bytes() == null) {
                prevAuipcValid = false;
                continue;
            }
            byte[] bytes = ins.bytes();
            long addr = ins.addr() & 0xFFFFFFFFL;

            if (bytes.length == 2) {
                int hw = (bytes[0] & 0xFF) | ((bytes[1] & 0xFF) << 8);
                if ((hw & 0xE003) == 0x2001) {
                    int imm = (((hw >>> 12) & 1) << 11)
                            | (((hw >>> 8) & 1) << 10)
                            | (((hw >>> 9) & 3) << 8)
                            | (((hw >>> 6) & 1) << 7)
                            | (((hw >>> 7) & 1) << 6)
                            | (((hw >>> 2) & 1) << 5)
                            | (((hw >>> 11) & 1) << 4)
                            | (((hw >>> 3) & 7) << 1);
                    if ((imm & (1 << 11)) != 0) {
                        imm -= (1 << 12);
                    }
                    long target = (addr + imm) & 0xFFFFFFFFL;
                    if (DualStakingIndex.isInRanges(target, validTextRanges)) {
                        stakes.add(target);
                    }
                }
                prevAuipcValid = false;
            } else if (bytes.length == 4) {
                int w = (bytes[0] & 0xFF)
                        | ((bytes[1] & 0xFF) << 8)
                        | ((bytes[2] & 0xFF) << 16)
                        | ((bytes[3] & 0xFF) << 24);
                int opcode = w & 0x7F;
                int rd = (w >>> 7) & 0x1F;

                if (opcode == 0x6F && rd != 0) {
                    int imm = (((w >>> 31) & 1) << 20)
                            | (((w >>> 12) & 0xFF) << 12)
                            | (((w >>> 20) & 1) << 11)
                            | (((w >>> 21) & 0x3FF) << 1);
                    if ((imm & (1 << 20)) != 0) {
                        imm -= (1 << 21);
                    }
                    long target = (addr + imm) & 0xFFFFFFFFL;
                    if (DualStakingIndex.isInRanges(target, validTextRanges)) {
                        stakes.add(target);
                    }
                    prevAuipcValid = false;
                } else if (opcode == 0x17) {
                    long immU = w & 0xFFFFF000L;
                    prevAuipcValid = true;
                    prevAuipcAddr = addr;
                    prevAuipcRd = rd;
                    prevAuipcBase = (addr + immU) & 0xFFFFFFFFL;
                } else if (opcode == 0x67 && rd == 1) {
                    int rs1 = (w >>> 15) & 0x1F;
                    int immI = w >> 20;
                    if (prevAuipcValid
                            && addr == ((prevAuipcAddr + 4L) & 0xFFFFFFFFL)
                            && prevAuipcRd == rs1) {
                        long target = ((prevAuipcBase + immI) & ~1L) & 0xFFFFFFFFL;
                        if (DualStakingIndex.isInRanges(target, validTextRanges)) {
                            stakes.add(target);
                        }
                    }
                    prevAuipcValid = false;
                } else {
                    prevAuipcValid = false;
                }
            } else {
                prevAuipcValid = false;
            }
        }

        return List.copyOf(stakes);
    }
}
