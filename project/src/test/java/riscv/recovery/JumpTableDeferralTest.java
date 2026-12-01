package riscv.recovery;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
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

    @Test
    void fullModeRejectsCrossFunctionInfraTablesWhileInfraOnlyPreservesDeferral() {
        String cleanSwitch = """
                void modbus_ev_handler(int x) {
                  switch (x) {
                    case 0: break;
                    case 1: break;
                  }
                }
                """;
        OracleContext boundedCtx = new OracleContext(
                0x80010ca0L,
                0x80010bf8L,
                0x80011000L,
                List.of(),
                List.of(new OracleContext.TextRange(0x80000000L, 0x80030000L)));
        List<Long> validTargets = List.of(0x80010ca4L, 0x80010d14L);
        List<Long> crossFuncTargets = List.of(0x80010ca4L, 0x8001c154L);

        // Mode.INFRA_ONLY retains clean-looking tables even with cross-function edges (Tier 1).
        assertTrue(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.INFRA_ONLY, crossFuncTargets, cleanSwitch, boundedCtx));

        // Mode.FULL accepts in-function tables and null/unbounded contexts, rejects cross-function ones.
        assertTrue(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.FULL, validTargets, cleanSwitch, boundedCtx));
        assertTrue(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.FULL, crossFuncTargets, cleanSwitch, null));
        assertFalse(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.FULL, crossFuncTargets, cleanSwitch, boundedCtx));

        // Empty targets, null targets, or warning outputs are rejected in both modes.
        assertFalse(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.INFRA_ONLY, List.of(), cleanSwitch, boundedCtx));
        assertFalse(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.FULL, null, cleanSwitch, boundedCtx));
        assertFalse(JumpTableDeferral.shouldAcceptInfraCleanSite(
                RecoveryOptions.Mode.FULL,
                validTargets,
                "/* WARNING: Could not recover jumptable at 0x80010ca0 */",
                boundedCtx));
    }
}
