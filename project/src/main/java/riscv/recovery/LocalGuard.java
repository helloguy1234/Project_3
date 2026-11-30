package riscv.recovery;

import java.util.List;

/**
 * Optional local unsigned upper-bound guard metadata attached to an indirect-jump site.
 */
public record LocalGuard(int upperBound, long condAddr, String op) {}
