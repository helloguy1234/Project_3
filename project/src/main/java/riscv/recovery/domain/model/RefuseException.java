package riscv.recovery.domain.model;

/**
 * Signals a sound refusal when evaluating a UnifiedGraph exceeds model bounds or safety invariants.
 */
public class RefuseException extends RuntimeException {

    public RefuseException(String reason) {
        super(reason);
    }

    public String getReason() {
        return getMessage();
    }
}
