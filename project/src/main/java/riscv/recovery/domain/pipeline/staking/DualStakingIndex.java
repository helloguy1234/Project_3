package riscv.recovery.domain.pipeline.staking;

import riscv.recovery.domain.model.OracleContext;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.OptionalLong;
import riscv.recovery.domain.model.OracleContext.TextRange;

/**
 * Pure-Java Dual-Staking index holding deduplicated unsigned-sorted function entry stakes
 * ({@code F_stakes}), read-only data stakes ({@code R_stakes}), and valid executable
 * {@code .text} ranges.
 */
public final class DualStakingIndex {

    private static final long MAX_U32_EXCLUSIVE = 1L << 32;

    private final long[] fStakes;
    private final long[] callFStakes;
    private final long[] rStakes;
    private final List<Long> rStakesList;
    private final List<TextRange> validTextRanges;

    public DualStakingIndex(
            long[] fStakes,
            long[] rStakes,
            List<TextRange> validTextRanges) {
        this(fStakes, fStakes, rStakes, validTextRanges);
    }

    public DualStakingIndex(
            long[] fStakes,
            long[] callFStakes,
            long[] rStakes,
            List<TextRange> validTextRanges) {
        this.fStakes = dedupUnsignedSort(fStakes);
        this.callFStakes = dedupUnsignedSort(callFStakes);
        this.rStakes = dedupUnsignedSort(rStakes);
        List<Long> rList = new ArrayList<>(this.rStakes.length);
        for (long r : this.rStakes) {
            rList.add(r);
        }
        this.rStakesList = Collections.unmodifiableList(rList);
        this.validTextRanges = validTextRanges == null ? List.of() : List.copyOf(validTextRanges);
    }

    public static DualStakingIndex of(
            List<Long> fStakes,
            List<Long> rStakes,
            List<TextRange> validTextRanges) {
        return of(fStakes, fStakes, rStakes, validTextRanges);
    }

    public static DualStakingIndex of(
            List<Long> fStakes,
            List<Long> callFStakes,
            List<Long> rStakes,
            List<TextRange> validTextRanges) {
        return new DualStakingIndex(
                toArray(fStakes), toArray(callFStakes), toArray(rStakes), validTextRanges);
    }

    /**
     * Builds an {@link OracleContext} for an indirect-jump site using unsigned binary search over
     * {@code F_stakes}: {@code prevFuncEntry = max { f <= siteAddr }} and
     * {@code nextFuncEntry = min { f > siteAddr }}.
     */
    public OracleContext buildContextForSite(long siteAddr) {
        return buildContextForSite(siteAddr, fStakes);
    }

    /**
     * Builds an {@link OracleContext} bounded strictly by ISA-proven {@code callFStakes} (direct
     * {@code JAL}/{@code C.JAL}/{@code AUIPC+JALR} targets and executable section bounds),
     * excluding heuristic {@code FunctionManager} entries that can fragment stripped functions.
     */
    public OracleContext buildCallStakedContextForSite(long siteAddr) {
        return buildContextForSite(siteAddr, callFStakes);
    }

    private OracleContext buildContextForSite(long siteAddr, long[] stakes) {
        long site = siteAddr & 0xFFFFFFFFL;
        int upperIdx = upperBoundUnsigned(stakes, site);
        long prevFuncEntry = (upperIdx > 0) ? stakes[upperIdx - 1] : 0L;
        long nextFuncEntry = (upperIdx < stakes.length) ? stakes[upperIdx] : MAX_U32_EXCLUSIVE;
        return new OracleContext(site, prevFuncEntry, nextFuncEntry, rStakesList, validTextRanges);
    }

    /**
     * Returns the smallest {@code R_stake} strictly greater than {@code addr} (unsigned), if any.
     */
    public OptionalLong nextRodataStakeAfter(long addr) {
        long target = addr & 0xFFFFFFFFL;
        int idx = upperBoundUnsigned(rStakes, target);
        if (idx >= rStakes.length) {
            return OptionalLong.empty();
        }
        return OptionalLong.of(rStakes[idx]);
    }

    public long[] fStakes() {
        return fStakes.clone();
    }

    public long[] callFStakes() {
        return callFStakes.clone();
    }

    public long[] rStakes() {
        return rStakes.clone();
    }

    public List<TextRange> validTextRanges() {
        return validTextRanges;
    }

    /**
     * Checks whether {@code addr} falls within any half-open {@code [start, end)} range.
     */
    public static boolean isInRanges(long addr, List<TextRange> ranges) {
        if (ranges == null || ranges.isEmpty()) {
            return false;
        }
        long uAddr = addr & 0xFFFFFFFFL;
        for (TextRange range : ranges) {
            if (Long.compareUnsigned(uAddr, range.start()) >= 0
                    && Long.compareUnsigned(uAddr, range.end()) < 0) {
                return true;
            }
        }
        return false;
    }

    private static int upperBoundUnsigned(long[] sorted, long key) {
        int lo = 0;
        int hi = sorted.length;
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (Long.compareUnsigned(sorted[mid], key) <= 0) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        return lo;
    }

    private static long[] dedupUnsignedSort(long[] raw) {
        if (raw == null || raw.length == 0) {
            return new long[0];
        }
        Long[] boxed = new Long[raw.length];
        for (int i = 0; i < raw.length; i++) {
            boxed[i] = normalizeStake(raw[i]);
        }
        Arrays.sort(boxed, Long::compareUnsigned);
        long[] tmp = new long[boxed.length];
        int count = 0;
        for (int i = 0; i < boxed.length; i++) {
            long v = boxed[i];
            if (count == 0 || v != tmp[count - 1]) {
                tmp[count++] = v;
            }
        }
        return Arrays.copyOf(tmp, count);
    }

    private static long normalizeStake(long addr) {
        return (addr == MAX_U32_EXCLUSIVE) ? MAX_U32_EXCLUSIVE : (addr & 0xFFFFFFFFL);
    }

    private static long[] toArray(List<Long> list) {
        if (list == null || list.isEmpty()) {
            return new long[0];
        }
        long[] arr = new long[list.size()];
        for (int i = 0; i < list.size(); i++) {
            arr[i] = list.get(i);
        }
        return arr;
    }
}
