package riscv.recovery.domain.model;

import java.util.List;

/**
 * Result produced by {@link FiniteSetEvaluator}.
 */
public final class EvaluationResult {

    public final EvaluationStatus status;
    public final List<Long> targets;
    public final String reason;
    public final int visited;

    public EvaluationResult(EvaluationStatus status, List<Long> targets, String reason, int visited) {
        this.status = status;
        this.targets = List.copyOf(targets);
        this.reason = reason;
        this.visited = visited;
    }

    public String formatTargets() {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < targets.size(); i++) {
            if (i > 0) {
                sb.append(", ");
            }
            sb.append(String.format("0x%x", targets.get(i)));
        }
        sb.append("]");
        return sb.toString();
    }
}
