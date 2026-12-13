package riscv.recovery.domain.pipeline.audit;

import riscv.recovery.domain.model.JumpTableAuditResult;
import riscv.recovery.domain.model.OracleContext;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Cross-Function False Edge Audit Gate verifying that every recovered target lies strictly inside
 * {@code [prevFuncEntry, nextFuncEntry)}.
 */
public final class JumpTableAuditor {

    private JumpTableAuditor() {}

    /**
     * Audits {@code targets} against the function boundaries in {@code oracleContext}.
     *
     * <p>Every target outside {@code [prevFuncEntry, nextFuncEntry)} (unsigned) is reported in
     * {@link JumpTableAuditResult#crossFunctionTargets()}; {@code clean} is {@code true} iff no
     * cross-function targets exist.
     */
    public static JumpTableAuditResult audit(Collection<Long> targets, OracleContext oracleContext) {
        if (targets == null || targets.isEmpty()) {
            return new JumpTableAuditResult(true, List.of(), List.of());
        }

        Set<Long> deduped = new HashSet<>(targets.size());
        for (Long target : targets) {
            if (target != null) {
                deduped.add(target);
            }
        }
        List<Long> sorted = new ArrayList<>(deduped);
        sorted.sort(Long::compareUnsigned);

        boolean hasBounds = oracleContext != null
                && Long.compareUnsigned(oracleContext.prevFuncEntry(), oracleContext.nextFuncEntry()) < 0;
        if (!hasBounds) {
            return new JumpTableAuditResult(true, sorted, List.of());
        }

        long prev = oracleContext.prevFuncEntry();
        long next = oracleContext.nextFuncEntry();
        List<Long> inFunc = new ArrayList<>();
        List<Long> crossFunc = new ArrayList<>();
        for (long target : sorted) {
            if (Long.compareUnsigned(target, prev) < 0 || Long.compareUnsigned(target, next) >= 0) {
                crossFunc.add(target);
            } else {
                inFunc.add(target);
            }
        }
        return new JumpTableAuditResult(crossFunc.isEmpty(), inFunc, crossFunc);
    }
}
