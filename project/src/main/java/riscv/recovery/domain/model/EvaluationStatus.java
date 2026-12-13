package riscv.recovery.domain.model;

/**
 * Outcome status of evaluating an indirect-jump target expression under the finite-set model.
 */
public enum EvaluationStatus {
    FINITE_UNDER_MODEL,
    REFUSED
}
