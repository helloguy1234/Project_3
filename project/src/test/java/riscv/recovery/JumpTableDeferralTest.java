package riscv.recovery;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class JumpTableDeferralTest {

    @Test
    void defersOnlyWhenSiteHasNonEmptyJumpTableAndNoDecompilerWarnings() {
        String cleanC = """
                void foo(int x) {
                  switch (x) {
                    case 0: return;
                    case 1: return;
                  }
                }
                """;
        assertTrue(JumpTableDeferral.shouldDeferCleanSite(true, cleanC));

        // Empty or absent JumpTable must NOT defer
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(false, cleanC));
        // Null decompiler output must NOT defer
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(true, null));
    }

    @Test
    void doesNotDeferWhenAnyJumpTableWarningAppearsInDecompilerOutput() {
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(
                true, "/* WARNING: Could not recover jumptable at 0x0001002c */"));
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(
                true, "/* WARNING: Too many branches */"));
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(
                true, "/* UNRECOVERED_JUMPTABLE */"));
        assertFalse(JumpTableDeferral.shouldDeferCleanSite(
                true, "/* WARNING: Treating indirect jump as call */"));
    }
}
