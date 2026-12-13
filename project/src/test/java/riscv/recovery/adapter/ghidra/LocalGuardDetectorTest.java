package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.LocalGuard;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import riscv.recovery.adapter.ghidra.LocalGuardDetector.InsnView;

class LocalGuardDetectorTest {

    @Test
    void detectsAllFourUnsignedBoundVariantsWithConstantResolution() {
        // 1. bgeu idx, constC, default -> upperBound = C
        //   0x10000: li a5, 12
        //   0x10004: bgeu a0, a5, 0x10090 (default outside (branchAddr, siteAddr])
        //   0x10020: jr t0 (siteAddr)
        Optional<LocalGuard> g1 = LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(
                        InsnView.li(0x10000L, 4, "a5", 12),
                        InsnView.bgeu(0x10004L, 4, "a0", "a5", 0x10090L),
                        InsnView.other(0x10008L, 4, "slli", "a0")));
        assertEquals(Optional.of(new LocalGuard(12, 0x10004L, "BGEU")), g1);

        // 2. bltu constC, idx, default -> upperBound = C + 1
        //   0x10000: addi a5, zero, 5
        //   0x10004: bltu a5, a0, 0x10090
        Optional<LocalGuard> g2 = LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(
                        InsnView.addi(0x10000L, 4, "a5", "zero", 5),
                        InsnView.bltu(0x10004L, 4, "a5", "a0", 0x10090L)));
        assertEquals(Optional.of(new LocalGuard(6, 0x10004L, "BLTU")), g2);

        // 3. bltu idx, constC, dispatch (with lui+addi constant & j default) -> upperBound = C
        //   0x10000: lui a5, 1          -> 0x1000 = 4096
        //   0x10004: addi a5, a5, -96   -> 4000
        //   0x10008: bltu a0, a5, 0x10010 (inside (0x10008, 0x10020])
        //   0x1000c: j 0x10090
        Optional<LocalGuard> g3 = LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(
                        InsnView.lui(0x10000L, 4, "a5", 1),
                        InsnView.addi(0x10004L, 4, "a5", "a5", -96),
                        InsnView.bltu(0x10008L, 4, "a0", "a5", 0x10010L),
                        InsnView.unconditionalJump(0x1000cL, 4)));
        assertEquals(Optional.of(new LocalGuard(4000, 0x10008L, "BLTU")), g3);

        // 4. bgeu constC, idx, dispatch (with x0/zero as constC=0) -> upperBound = 0 + 1 = 1
        Optional<LocalGuard> g4 = LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(InsnView.bgeu(0x10008L, 4, "zero", "a0", 0x10020L)));
        assertEquals(Optional.of(new LocalGuard(1, 0x10008L, "BGEU")), g4);
    }

    @Test
    void rejectsOutOfWindowBarriersNonUpperBoundsAndImplausibleBounds() {
        // Beyond 256-byte window -> empty
        assertTrue(LocalGuardDetector.detect(
                0x10200L,
                0x10000L,
                List.of(
                        InsnView.li(0x100f0L, 4, "a5", 10),
                        InsnView.bgeu(0x100f4L, 4, "a0", "a5", 0x10300L)))
                .isEmpty());

        // Stopped by unconditional barrier before reaching bgeu
        assertTrue(LocalGuardDetector.detect(
                0x10040L,
                0x10000L,
                List.of(
                        InsnView.li(0x10000L, 4, "a5", 10),
                        InsnView.bgeu(0x10004L, 4, "a0", "a5", 0x10100L),
                        InsnView.unconditionalJump(0x10008L, 4)))
                .isEmpty());

        // Lower-bound check (bltu idx, C, default) is NOT an upper bound -> empty
        assertTrue(LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(
                        InsnView.li(0x10000L, 4, "a5", 10),
                        InsnView.bltu(0x10004L, 4, "a0", "a5", 0x10100L)))
                .isEmpty());

        // Non-positive (bgeu idx, 0, default -> 0) and > 65536 (65537) rejected
        assertTrue(LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(InsnView.bgeu(0x10004L, 4, "a0", "x0", 0x10100L)))
                .isEmpty());
        assertTrue(LocalGuardDetector.detect(
                0x10020L,
                0x10000L,
                List.of(
                        InsnView.lui(0x10000L, 4, "a5", 0x10),
                        InsnView.addi(0x10004L, 4, "a5", "a5", 1),
                        InsnView.bgeu(0x10008L, 4, "a0", "a5", 0x10100L)))
                .isEmpty());

        // Boundary 65536 is accepted
        assertEquals(
                Optional.of(new LocalGuard(65536, 0x10004L, "BGEU")),
                LocalGuardDetector.detect(
                        0x10020L,
                        0x10000L,
                        List.of(
                                InsnView.lui(0x10000L, 4, "a5", 0x10),
                                InsnView.bgeu(0x10004L, 4, "a0", "a5", 0x10100L))));
    }

    @Test
    void resolvesRv32cTwoByteVsRv32iFourByteAlignment() {
        assertEquals(4, LocalGuardDetector.resolveInstructionAlignment(4, false));
        assertEquals(2, LocalGuardDetector.resolveInstructionAlignment(2, false));
        assertEquals(2, LocalGuardDetector.resolveInstructionAlignment(4, true));
        assertEquals(4, LocalGuardDetector.resolveInstructionAlignment(4, List.of(4, 4, 4)));
        assertEquals(2, LocalGuardDetector.resolveInstructionAlignment(4, List.of(4, 2, 4)));
    }
}
