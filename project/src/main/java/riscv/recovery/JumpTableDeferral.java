package riscv.recovery;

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
}
