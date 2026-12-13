package riscv.recovery.domain.pipeline.audit;

import riscv.recovery.domain.model.OracleContext;
import java.util.Collection;
import java.util.List;

/**
 * Pure-Java predicate deciding whether an indirect-jump site already has a clean Ghidra
 * jump-table recovery that must be deferred to without interference.
 */
public final class JumpTableDeferral {

    private static final List<String> JUMP_TABLE_WARNINGS = List.of(
            "Could not recover jumptable",
            "Too many branches",
            "UNRECOVERED_JUMPTABLE",
            "Treating indirect jump as call");

    private JumpTableDeferral() {}

    /**
     * Returns {@code true} if {@code decompilerOutput} contains any known unrecovered jump-table
     * warning marker.
     */
    public static boolean hasJumpTableWarning(String decompilerOutput) {
        if (decompilerOutput == null) {
            return false;
        }
        for (String marker : JUMP_TABLE_WARNINGS) {
            if (decompilerOutput.contains(marker)) {
                return true;
            }
        }
        return false;
    }

    /**
     * Returns {@code true} iff Ghidra already has a non-empty {@code JumpTable} at the site AND
     * the decompiler output is present with none of the jump-table warning markers.
     */
    public static boolean shouldDeferCleanSite(boolean hasNonEmptyJumpTable, String decompilerOutput) {
        return hasNonEmptyJumpTable && decompilerOutput != null && !hasJumpTableWarning(decompilerOutput);
    }

    /**
     * Decides whether a site that became clean after Pass B/C infra recovery should be accepted as
     * {@code CLEANED_BY_INFRA}. When {@code auditFunctionBounds} is {@code false} (infra-only mode),
     * preserves baseline Ghidra deferral behavior; when {@code true} (full mode), rejects any newly
     * synthesized table containing targets outside {@code oracleContext}'s function bounds so
     * it falls through to Stage 2/3 recovery and {@code CrossFunctionGuard}.
     */
    public static boolean shouldAcceptInfraCleanSite(
            boolean auditFunctionBounds,
            Collection<Long> jumpTableTargets,
            String decompilerOutput,
            OracleContext oracleContext) {
        boolean hasTargets = jumpTableTargets != null && !jumpTableTargets.isEmpty();
        if (!shouldDeferCleanSite(hasTargets, decompilerOutput)) {
            return false;
        }
        if (!auditFunctionBounds) {
            return true;
        }
        return JumpTableAuditor.audit(jumpTableTargets, oracleContext).clean();
    }
}
