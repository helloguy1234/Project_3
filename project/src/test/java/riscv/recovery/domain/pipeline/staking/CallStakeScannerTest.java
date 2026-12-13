package riscv.recovery.domain.pipeline.staking;

import riscv.recovery.domain.model.OracleContext;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.pipeline.staking.PabFoldScanner.RawInstruction;

class CallStakeScannerTest {

    private static RawInstruction insn32(long addr, int word) {
        return new RawInstruction(addr, new byte[] {
            (byte) (word & 0xFF),
            (byte) ((word >>> 8) & 0xFF),
            (byte) ((word >>> 16) & 0xFF),
            (byte) ((word >>> 24) & 0xFF),
        });
    }

    private static RawInstruction insn16(long addr, int half) {
        return new RawInstruction(addr, new byte[] {
            (byte) (half & 0xFF),
            (byte) ((half >>> 8) & 0xFF),
        });
    }

    private static int encodeJal(int rd, int offset) {
        int imm20 = (offset >>> 20) & 1;
        int imm10_1 = (offset >>> 1) & 0x3FF;
        int imm11 = (offset >>> 11) & 1;
        int imm19_12 = (offset >>> 12) & 0xFF;
        return (imm20 << 31)
                | (imm10_1 << 21)
                | (imm11 << 20)
                | (imm19_12 << 12)
                | ((rd & 0x1F) << 7)
                | 0x6F;
    }

    private static int encodeCJal(int offset) {
        int imm11 = (offset >>> 11) & 1;
        int imm4 = (offset >>> 4) & 1;
        int imm9_8 = (offset >>> 8) & 0x3;
        int imm10 = (offset >>> 10) & 1;
        int imm6 = (offset >>> 6) & 1;
        int imm7 = (offset >>> 7) & 1;
        int imm3_1 = (offset >>> 1) & 0x7;
        int imm5 = (offset >>> 5) & 1;
        return (0x1 << 13)
                | (imm11 << 12)
                | (imm4 << 11)
                | (imm9_8 << 9)
                | (imm10 << 8)
                | (imm6 << 7)
                | (imm7 << 6)
                | (imm3_1 << 3)
                | (imm5 << 2)
                | 0x1;
    }

    private static int encodeAuipc(int rd, int hi20Signed) {
        return (hi20Signed << 12) | ((rd & 0x1F) << 7) | 0x17;
    }

    private static int encodeJalr(int rd, int rs1, int imm12) {
        return ((imm12 & 0xFFF) << 20) | ((rs1 & 0x1F) << 15) | ((rd & 0x1F) << 7) | 0x67;
    }

    @Test
    void scansDirectJalCJalAndAdjacentAuipcJalrCallsWhileIgnoringJumpsAndOutOfRange() {
        List<TextRange> textRanges = List.of(new TextRange(0x80000000L, 0x80020000L));

        // 0x80001000: jal ra, +0x100 -> 0x80001100 (staked)
        // 0x80001004: jal t0 (x5), +0x200 -> 0x80001204 (millicode call, staked)
        // 0x80001008: jal x0, +0x300 -> 0x80001308 (unconditional jump, NOT staked)
        // 0x8000100c: c.jal +0x40 -> 0x8000104c (staked)
        // 0x8000100e: c.jal -0x0e -> 0x80001000 (negative offset, staked)
        // 0x80001010: auipc ra, 0x1; 0x80001014: jalr ra, -0x10(ra) -> 0x80002000 (adjacent, staked)
        // 0x80001018: auipc t1(x6), 0x2; 0x8000101c: jalr ra, +0x10(t1) -> 0x80003028 (LSB masked to 0x80003028, staked)
        // 0x80001020: auipc t1(x6), 0x4; 0x80001024: nop(addi x0,x0,0); 0x80001028: jalr ra, 0(t1) (non-adjacent, ignored)
        // 0x8000102c: auipc t1(x6), 0x5; 0x80001030: jalr x0, 0(t1) (tail jump rd=0, ignored)
        // 0x80001034: jal ra, -0x2000 -> 0x7ffff034 (out of validTextRanges, ignored)
        List<RawInstruction> insns = List.of(
                insn32(0x80001000L, encodeJal(1, 0x100)),
                insn32(0x80001004L, encodeJal(5, 0x200)),
                insn32(0x80001008L, encodeJal(0, 0x300)),
                insn16(0x8000100cL, encodeCJal(0x40)),
                insn16(0x8000100eL, encodeCJal(-0x0e)),
                insn32(0x80001010L, encodeAuipc(1, 0x1)),
                insn32(0x80001014L, encodeJalr(1, 1, -0x10)),
                insn32(0x80001018L, encodeAuipc(6, 0x2)),
                insn32(0x8000101cL, encodeJalr(1, 6, 0x11)),
                insn32(0x80001020L, encodeAuipc(6, 0x4)),
                insn32(0x80001024L, 0x00000013),
                insn32(0x80001028L, encodeJalr(1, 6, 0)),
                insn32(0x8000102cL, encodeAuipc(6, 0x5)),
                insn32(0x80001030L, encodeJalr(0, 6, 0)),
                insn32(0x80001034L, encodeJal(1, -0x2000)));

        List<Long> stakes = CallStakeScanner.scanRawInstructions(insns, textRanges);
        assertEquals(
                List.of(
                        0x80001000L,
                        0x8000104cL,
                        0x80001100L,
                        0x80001204L,
                        0x80002000L,
                        0x80003028L),
                stakes);
        assertFalse(stakes.contains(0x80001308L));
        assertFalse(stakes.contains(0x80005020L));
        assertFalse(stakes.contains(0x8000602cL));
        assertFalse(stakes.contains(0x7ffff034L));
        assertTrue(CallStakeScanner.scanRawInstructions(List.of(), textRanges).isEmpty());
    }
}
