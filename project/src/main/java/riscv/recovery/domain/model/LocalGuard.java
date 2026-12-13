package riscv.recovery.domain.model;

/**
 * Optional local unsigned upper-bound guard metadata attached to an indirect-jump site.
 */
public record LocalGuard(int upperBound, long condAddr, String op) {

    public LocalGuard {
        if (upperBound < 0) {
            throw new IllegalArgumentException("upperBound must be non-negative: " + upperBound);
        }
        if (!"BLTU".equals(op) && !"BGEU".equals(op)) {
            throw new IllegalArgumentException("LocalGuard op must be BLTU or BGEU, got: " + op);
        }
    }
}
