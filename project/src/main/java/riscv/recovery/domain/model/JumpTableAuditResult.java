package riscv.recovery.domain.model;

import java.util.List;

/**
 * Audit report classifying recovered jump-table targets into in-function and cross-function sets.
 */
public record JumpTableAuditResult(
        boolean clean,
        List<Long> inFunctionTargets,
        List<Long> crossFunctionTargets) {

    public JumpTableAuditResult {
        inFunctionTargets = inFunctionTargets == null ? List.of() : List.copyOf(inFunctionTargets);
        crossFunctionTargets = crossFunctionTargets == null ? List.of() : List.copyOf(crossFunctionTargets);
    }
}
