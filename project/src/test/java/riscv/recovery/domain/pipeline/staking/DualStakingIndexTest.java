package riscv.recovery.domain.pipeline.staking;

import riscv.recovery.domain.model.OracleContext;
import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;

class DualStakingIndexTest {

    @Test
    void deduplicatesUnsignedSortsStakesAndBuildsContextForSite() {
        DualStakingIndex index = new DualStakingIndex(
                new long[] {0x80000200L, 0x80000000L, 0x80000100L, 0x80000100L, 0x10000000L},
                new long[] {0x800047e0L, 0x800047a0L, 0x800047a0L, 0x11000L},
                List.of(new TextRange(0x10000000L, 0x10001000L), new TextRange(0x80000000L, 0x80001000L)));

        assertArrayEquals(
                new long[] {0x10000000L, 0x80000000L, 0x80000100L, 0x80000200L},
                index.fStakes());
        assertArrayEquals(
                new long[] {0x11000L, 0x800047a0L, 0x800047e0L},
                index.rStakes());

        // Site inside [0x80000100, 0x80000200)
        OracleContext mid = index.buildContextForSite(0x80000148L);
        assertEquals(0x80000148L, mid.siteAddr());
        assertEquals(0x80000100L, mid.prevFuncEntry());
        assertEquals(0x80000200L, mid.nextFuncEntry());
        assertEquals(List.of(0x11000L, 0x800047a0L, 0x800047e0L), mid.rodataStakes());
        assertEquals(2, mid.validTextRanges().size());

        // Site exactly on function entry -> prev == site, next == strictly greater
        OracleContext exact = index.buildContextForSite(0x80000100L);
        assertEquals(0x80000100L, exact.prevFuncEntry());
        assertEquals(0x80000200L, exact.nextFuncEntry());

        // Site above highest stake -> next == 0x1_0000_0000L (unsigned 32-bit exclusive upper bound)
        OracleContext top = index.buildContextForSite(0x80000300L);
        assertEquals(0x80000200L, top.prevFuncEntry());
        assertEquals(0x100000000L, top.nextFuncEntry());

        // Site below lowest stake -> prev == 0L
        OracleContext low = index.buildContextForSite(0x00010000L);
        assertEquals(0L, low.prevFuncEntry());
        assertEquals(0x10000000L, low.nextFuncEntry());

        // Next .rodata stake lookup
        assertEquals(0x800047e0L, index.nextRodataStakeAfter(0x800047a0L).orElseThrow());
        assertTrue(index.nextRodataStakeAfter(0x800047e0L).isEmpty());
    }

    @Test
    void foldsAuipcAndLuiWithAddiAndLoadStoreIntoRodataStakes() {
        List<TextRange> rodataRanges = List.of(
                new TextRange(0x11000L, 0x11200L),
                new TextRange(0x80004000L, 0x80005000L));

        // 1) Synthetic high-level instruction sequence:
        //   0x80001b30: auipc t4 (x29), 0x3        -> base 0x80004b30
        //   0x80001b34: addi  t4 (x29), t4, 0x600  -> 0x80005130 (outside rodata, ignored)
        //   0x80001b40: auipc t4 (x29), 0x3        -> base 0x80004b40
        //   0x80001b44: addi  t4 (x29), t4, -0x3a0 -> 0x800047a0 (inside rodata!)
        //   0x80001b50: lui   a0 (x10), 0x11       -> base 0x11000
        //   0x80001b54: lw    a1 (x11), 0x40(a0)   -> 0x11040 (inside rodata, a0 kept)
        //   0x80001b58: lw    a2 (x12), 0x80(a0)   -> 0x11080 (inside rodata, a0 reused!)
        //   0x80001b5c: addi  a0 (x10), zero, 5    -> overwrites a0
        //   0x80001b60: lw    a3 (x13), 0x90(a0)   -> must NOT fold old base 0x11000!
        List<Long> folded = PabFoldScanner.scanSteps(
                List.of(
                        PabFoldScanner.Step.auipc(0x80001b30L, "x29", 0x3),
                        PabFoldScanner.Step.addi(0x80001b34L, "x29", "x29", 0x600),
                        PabFoldScanner.Step.auipc(0x80001b40L, "x29", 0x3),
                        PabFoldScanner.Step.addi(0x80001b44L, "x29", "x29", -0x3a0),
                        PabFoldScanner.Step.lui(0x80001b50L, "x10", 0x11),
                        PabFoldScanner.Step.loadStore(0x80001b54L, "x11", "x10", 0x40),
                        PabFoldScanner.Step.loadStore(0x80001b58L, "x12", "x10", 0x80),
                        PabFoldScanner.Step.addi(0x80001b5cL, "x10", "x0", 5),
                        PabFoldScanner.Step.loadStore(0x80001b60L, "x13", "x10", 0x90)),
                rodataRanges);

        assertEquals(List.of(0x11040L, 0x11080L, 0x800047a0L), folded);
    }

    @Test
    void decodesRawRv32AuipcAddiAndLuiLoadMachineWordsIntoRodataStakes() {
        List<TextRange> rodataRanges = List.of(new TextRange(0x80004000L, 0x80005000L));

        // Real picojpeg-style sequence at 0x80001b30:
        //   0x80001b30: auipc t4 (x29), 0x3        => 0x00003e97 -> base 0x80004b30
        //   0x80001b34: addi  t4 (x29), t4, -0x390 => 0xc70eae93 -> 0x80004b30 - 0x390 = 0x800047a0
        //   0x80001b38: lui   a5 (x15), 0x80005    => 0x800057b7 -> base 0x80005000
        //   0x80001b3c: lw    a5 (x15), -0x100(a5) => 0xf007a783 -> 0x80005000 - 0x100 = 0x80004f00
        int auipc = (0x3 << 12) | (29 << 7) | 0x17;
        int addi = ((-0x390 & 0xFFF) << 20) | (29 << 15) | (0 << 12) | (29 << 7) | 0x13;
        int lui = (0x80005 << 12) | (15 << 7) | 0x37;
        int lw = ((-0x100 & 0xFFF) << 20) | (15 << 15) | (2 << 12) | (15 << 7) | 0x03;

        List<PabFoldScanner.RawInstruction> raw = List.of(
                new PabFoldScanner.RawInstruction(0x80001b30L, le32(auipc)),
                new PabFoldScanner.RawInstruction(0x80001b34L, le32(addi)),
                new PabFoldScanner.RawInstruction(0x80001b38L, le32(lui)),
                new PabFoldScanner.RawInstruction(0x80001b3cL, le32(lw)));

        List<Long> folded = PabFoldScanner.scanRawInstructions(raw, rodataRanges);
        assertEquals(List.of(0x800047a0L, 0x80004f00L), folded);
    }

    @Test
    void buildCallStakedContextUsesCallFStakesIgnoringHeuristicEntries() {
        DualStakingIndex index = DualStakingIndex.of(
                List.of(0x80001000L, 0x80001120L, 0x80001138L, 0x80002000L),
                List.of(0x80001000L, 0x80002000L),
                List.of(0x80004000L),
                List.of(new TextRange(0x80001000L, 0x80003000L)));

        assertArrayEquals(new long[] {0x80001000L, 0x80002000L}, index.callFStakes());

        OracleContext heuristicCtx = index.buildContextForSite(0x8000112cL);
        assertEquals(0x80001120L, heuristicCtx.prevFuncEntry());
        assertEquals(0x80001138L, heuristicCtx.nextFuncEntry());

        OracleContext callCtx = index.buildCallStakedContextForSite(0x8000112cL);
        assertEquals(0x80001000L, callCtx.prevFuncEntry());
        assertEquals(0x80002000L, callCtx.nextFuncEntry());
    }

    private static byte[] le32(int insn) {
        return new byte[] {
                (byte) (insn & 0xFF),
                (byte) ((insn >>> 8) & 0xFF),
                (byte) ((insn >>> 16) & 0xFF),
                (byte) ((insn >>> 24) & 0xFF)
        };
    }
}
