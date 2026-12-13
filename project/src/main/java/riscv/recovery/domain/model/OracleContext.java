package riscv.recovery.domain.model;

import java.util.List;

/**
 * Optional Dual-Staking and Table Boundary Oracle context attached to a UnifiedGraph.
 */
public record OracleContext(
        long siteAddr,
        long prevFuncEntry,
        long nextFuncEntry,
        List<Long> rodataStakes,
        List<TextRange> validTextRanges) {

    /**
     * Immutable half-open executable text address range {@code [start, end)}.
     */
    public record TextRange(long start, long end) {}

    public OracleContext {
        rodataStakes = rodataStakes == null ? List.of() : List.copyOf(rodataStakes);
        validTextRanges = validTextRanges == null ? List.of() : List.copyOf(validTextRanges);
    }
}
