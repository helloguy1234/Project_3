package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.pipeline.staking.DualStakingIndex;
import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.RefuseException;
import riscv.recovery.domain.port.RodataMemory;
import riscv.recovery.domain.model.UnifiedGraph;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.OptionalLong;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import riscv.recovery.domain.pipeline.solver.TablePointerExtractor.TablePointerInfo;
import riscv.recovery.domain.model.UnifiedGraph.Node;

/**
 * Pure-Java Finite-Set Backward Evaluator (v1) over {@link UnifiedGraph}.
 */
public final class FiniteSetEvaluator {

    private static final Pattern RAM_STORAGE_PATTERN =
            Pattern.compile("^\\(ram,\\s*(0x[0-9a-fA-F]+|\\d+),\\s*(\\d+)\\)$");

    private static final Set<String> SUPPORTED_OPS = Set.of(
            "COPY", "CAST", "MULTIEQUAL",
            "INT_ADD", "INT_SUB", "INT_MULT", "INT_AND", "INT_OR", "INT_XOR",
            "INT_LEFT", "INT_RIGHT", "INT_SRIGHT",
            "INT_ZEXT", "INT_SEXT",
            "INT_NOTEQUAL", "INT_EQUAL",
            "PTRADD", "PTRSUB",
            "SUBPIECE", "LOAD");

    private static final Set<String> FALLBACK_REASONS = Set.of(
            "UNSUPPORTED_INPUT",
            "UNSUPPORTED_CALL",
            "UNSUPPORTED_INDIRECT",
            "CYCLE",
            "SET_LIMIT",
            "BUDGET");

    public static final int DEFAULT_K = 8;
    public static final int DEFAULT_K_PHI = DEFAULT_K;
    public static final int DEFAULT_K_TABLE = 256;
    public static final int DEFAULT_BUDGET = 200;
    public static final int DEFAULT_MAX_DEPTH = 100;

    private record EvalSet(Set<Long> values, boolean fromTable) {}

    private final int kPhi;
    private final int kTable;
    private final int budget;
    private final int maxDepth;

    public FiniteSetEvaluator() {
        this(DEFAULT_K_PHI, DEFAULT_K_TABLE, DEFAULT_BUDGET, DEFAULT_MAX_DEPTH);
    }

    public FiniteSetEvaluator(int k, int budget, int maxDepth) {
        this(k, DEFAULT_K_TABLE, budget, maxDepth);
    }

    public FiniteSetEvaluator(int kPhi, int kTable, int budget, int maxDepth) {
        if (kPhi < 1 || kTable < 1 || budget < 1 || maxDepth < 1) {
            throw new IllegalArgumentException("kPhi, kTable, budget, and maxDepth must be positive");
        }
        this.kPhi = kPhi;
        this.kTable = kTable;
        this.budget = budget;
        this.maxDepth = maxDepth;
    }

    public EvaluationResult evaluate(UnifiedGraph graph, RodataMemory memory) {
        RodataMemory mem = memory != null ? memory : RodataMemory.empty();
        Session session = new Session(graph, mem);
        int totalVisits = 0;
        try {
            EvalSet rootSet;
            try {
                rootSet = session.visit(graph.root, 0);
                totalVisits = session.visits;
            } catch (RefuseException exactErr) {
                totalVisits = session.visits;
                if (!FALLBACK_REASONS.contains(exactErr.getReason()) || !canActivateTableFallback(graph)) {
                    throw exactErr;
                }
                FallbackOutcome outcome = evalStage3(
                        graph,
                        mem,
                        graph.root,
                        Stage3Projection.IDENTITY,
                        exactErr,
                        new HashSet<>(),
                        totalVisits);
                rootSet = outcome.evalSet();
                totalVisits = outcome.totalVisits();
            }

            for (long val : rootSet.values()) {
                if (Long.remainderUnsigned(val, graph.alignment) != 0) {
                    throw new RefuseException("RV32_ALIGNMENT");
                }
            }
            List<Long> sorted = new ArrayList<>(rootSet.values());
            sorted.sort(Long::compareUnsigned);
            return new EvaluationResult(EvaluationStatus.FINITE_UNDER_MODEL, sorted, null, totalVisits);
        } catch (RefuseException e) {
            return new EvaluationResult(EvaluationStatus.REFUSED, List.of(), e.getReason(), totalVisits);
        }
    }

    private record FallbackOutcome(EvalSet evalSet, int totalVisits) {}

    @FunctionalInterface
    private interface Stage3Step {
        void apply(long inputVal, Set<Long> out);
    }

    private static final class Stage3Projection {
        static final Stage3Projection IDENTITY = new Stage3Projection(null, null, 1L);

        private final Stage3Step innerStep;
        private final Stage3Projection outer;
        private final long constCardinality;

        private Stage3Projection(Stage3Step innerStep, Stage3Projection outer, long constCardinality) {
            this.innerStep = innerStep;
            this.outer = outer;
            this.constCardinality = constCardinality;
        }

        Stage3Projection withInnerStep(Stage3Step step, long stepCardinality, int kTable) {
            long newCard;
            if (stepCardinality <= 1L) {
                newCard = this.constCardinality;
            } else if (this.constCardinality > (kTable + 1L) / stepCardinality) {
                newCard = kTable + 1L;
            } else {
                newCard = this.constCardinality * stepCardinality;
            }
            return new Stage3Projection(step, this, newCard);
        }

        long constCardinality() {
            return constCardinality;
        }

        Set<Long> apply(long rawVal) {
            if (innerStep == null) {
                return Set.of(rawVal);
            }
            Set<Long> stepOut = new HashSet<>();
            innerStep.apply(rawVal, stepOut);
            if (outer == null || outer.innerStep == null) {
                return stepOut;
            }
            Set<Long> finalOut = new HashSet<>();
            for (long v : stepOut) {
                finalOut.addAll(outer.apply(v));
            }
            return finalOut;
        }
    }

    private FallbackOutcome evalStage3(
            UnifiedGraph graph,
            RodataMemory mem,
            int nodeId,
            Stage3Projection outerProjection,
            RefuseException origErr,
            Set<Integer> active,
            int totalVisits) {
        if (!active.add(nodeId)) {
            throw origErr;
        }
        try {
            Node node = graph.node(nodeId);
            String op = node.opcode;
            if (node.constant != null || op == null) {
                throw origErr;
            }
            int outWidth = node.size * 8;
            long outMask = widthMask(outWidth);
            return switch (op) {
                case "COPY", "CAST", "INT_ZEXT" -> {
                    if (node.inputs.isEmpty()) {
                        throw origErr;
                    }
                    Stage3Projection nextProj = outerProjection.withInnerStep(
                            (v, out) -> out.add(v & outMask), 1L, kTable);
                    yield evalStage3(graph, mem, node.inputs.get(0), nextProj, origErr, active, totalVisits);
                }
                case "INT_SEXT" -> {
                    if (node.inputs.isEmpty()) {
                        throw origErr;
                    }
                    int inBits = graph.node(node.inputs.get(0)).size * 8;
                    Stage3Projection nextProj = outerProjection.withInnerStep(
                            (v, out) -> out.add(signExtend(v, inBits) & outMask), 1L, kTable);
                    yield evalStage3(graph, mem, node.inputs.get(0), nextProj, origErr, active, totalVisits);
                }
                case "INT_ADD", "PTRSUB", "INT_SUB", "INT_LEFT", "INT_MULT", "SUBPIECE", "PTRADD" ->
                        evalStage3BinaryOrTernary(
                                graph, mem, node, op, outWidth, outMask, outerProjection, origErr, active, totalVisits);
                case "MULTIEQUAL" -> evalStage3Multiequal(
                        graph, mem, node, outerProjection, origErr, active, totalVisits);
                case "LOAD" -> {
                    Set<Long> scanned = scanTable(graph, mem, node, outerProjection);
                    yield new FallbackOutcome(new EvalSet(Set.copyOf(scanned), true), totalVisits);
                }
                default -> throw origErr;
            };
        } finally {
            active.remove(nodeId);
        }
    }

    private FallbackOutcome evalStage3BinaryOrTernary(
            UnifiedGraph graph,
            RodataMemory mem,
            Node node,
            String op,
            int outWidth,
            long outMask,
            Stage3Projection outerProjection,
            RefuseException origErr,
            Set<Integer> active,
            int totalVisits) {
        if (node.inputs.size() < 2) {
            throw origErr;
        }
        int arity = "PTRADD".equals(op) ? Math.min(node.inputs.size(), 3) : 2;
        EvalSet[] exactChildren = new EvalSet[arity];
        int dynIdx = -1;
        RefuseException dynErr = null;
        int visitsAcc = totalVisits;

        for (int i = 0; i < arity; i++) {
            int childId = node.inputs.get(i);
            Session childSession = new Session(graph, mem);
            try {
                EvalSet childRes = childSession.visit(childId, 0);
                visitsAcc += childSession.visits;
                exactChildren[i] = childRes;
            } catch (RefuseException childErr) {
                visitsAcc += childSession.visits;
                if (!FALLBACK_REASONS.contains(childErr.getReason())) {
                    throw childErr;
                }
                if (dynIdx >= 0) {
                    throw new RefuseException("STAGE3_MULTI_DYNAMIC");
                }
                dynIdx = i;
                dynErr = childErr;
            }
        }

        if (dynIdx < 0) {
            throw origErr;
        }

        long constProduct = 1L;
        for (int i = 0; i < arity; i++) {
            if (i == dynIdx) {
                continue;
            }
            if (exactChildren[i].fromTable()) {
                throw origErr;
            }
            long sz = exactChildren[i].values().size();
            if (sz > 0L && constProduct > (long) kPhi / sz) {
                throw new RefuseException("SET_LIMIT");
            }
            constProduct *= sz;
        }
        if (constProduct > kPhi) {
            throw new RefuseException("SET_LIMIT");
        }

        if (("INT_LEFT".equals(op) || "SUBPIECE".equals(op)) && dynIdx != 0) {
            throw origErr;
        }
        if ("PTRADD".equals(op) && dynIdx != 0 && dynIdx != 1) {
            throw origErr;
        }

        Stage3Step step;
        long stepCard;
        if ("PTRADD".equals(op)) {
            Set<Long> elems = (arity > 2) ? exactChildren[2].values() : Set.of(1L);
            if (dynIdx == 0) {
                Set<Long> idxs = exactChildren[1].values();
                Set<Long> offsets = new HashSet<>();
                for (long idx : idxs) {
                    for (long el : elems) {
                        offsets.add(idx * el);
                    }
                }
                Set<Long> fixedOffsets = Set.copyOf(offsets);
                step = (v, out) -> {
                    for (long off : fixedOffsets) {
                        out.add((v + off) & outMask);
                    }
                };
                stepCard = fixedOffsets.size();
            } else {
                Set<Long> bases = exactChildren[0].values();
                step = (v, out) -> {
                    for (long b : bases) {
                        for (long el : elems) {
                            out.add((b + v * el) & outMask);
                        }
                    }
                };
                stepCard = (long) bases.size() * elems.size();
            }
        } else {
            Set<Long> consts = exactChildren[1 - dynIdx].values();
            final boolean dynIsLeft = (dynIdx == 0);
            step = (v, out) -> {
                for (long c : consts) {
                    long res = dynIsLeft
                            ? evalBinary(op, v, c, outWidth)
                            : evalBinary(op, c, v, outWidth);
                    out.add(res & outMask);
                }
            };
            stepCard = consts.size();
        }

        Stage3Projection nextProj = outerProjection.withInnerStep(step, stepCard, kTable);
        return evalStage3(graph, mem, node.inputs.get(dynIdx), nextProj, dynErr, active, visitsAcc);
    }

    private FallbackOutcome evalStage3Multiequal(
            UnifiedGraph graph,
            RodataMemory mem,
            Node node,
            Stage3Projection outerProjection,
            RefuseException origErr,
            Set<Integer> active,
            int totalVisits) {
        if (node.inputs.isEmpty()) {
            throw new RefuseException("EMPTY_NO_REACHABILITY_PROOF");
        }
        Set<Long> combined = new HashSet<>();
        boolean anyFromTable = false;
        int visitsAcc = totalVisits;
        for (int branchId : node.inputs) {
            Session branchSession = new Session(graph, mem);
            try {
                EvalSet exactBranch = branchSession.visit(branchId, 0);
                visitsAcc += branchSession.visits;
                anyFromTable = anyFromTable || exactBranch.fromTable();
                for (long v : exactBranch.values()) {
                    for (long projected : outerProjection.apply(v)) {
                        Session.addBounded(combined, projected, kTable);
                    }
                }
            } catch (RefuseException branchErr) {
                visitsAcc += branchSession.visits;
                if (!FALLBACK_REASONS.contains(branchErr.getReason())) {
                    throw branchErr;
                }
                FallbackOutcome branch = evalStage3(
                        graph, mem, branchId, outerProjection, branchErr, active, visitsAcc);
                visitsAcc = branch.totalVisits();
                anyFromTable = anyFromTable || branch.evalSet().fromTable();
                for (long v : branch.evalSet().values()) {
                    Session.addBounded(combined, v, kTable);
                }
            }
        }
        if (!anyFromTable) {
            throw origErr;
        }
        if (combined.size() > kTable) {
            throw new RefuseException("SET_LIMIT");
        }
        return new FallbackOutcome(new EvalSet(Set.copyOf(combined), true), visitsAcc);
    }

    private enum TargetVerdict {
        ACCEPT,
        SKIP,
        STOP
    }

    private static boolean canActivateTableFallback(UnifiedGraph graph) {
        if (graph.localGuard != null) {
            return true;
        }
        OracleContext oracle = graph.oracleContext;
        return oracle != null
                && (!oracle.validTextRanges().isEmpty()
                        || Long.compareUnsigned(oracle.prevFuncEntry(), oracle.nextFuncEntry()) < 0);
    }

    private Set<Long> scanTable(
            UnifiedGraph graph, RodataMemory mem, Node loadNode, Stage3Projection stage3Project) {
        if (loadNode.size != 1 && loadNode.size != 2 && loadNode.size != 4) {
            throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
        }
        if (loadNode.inputs.isEmpty()) {
            throw new RefuseException("UNSAFE_MEMORY_LOAD");
        }
        boolean guarded = graph.localGuard != null;
        long anchorCard = stage3Project.constCardinality();
        int maxEntries;
        if (guarded) {
            maxEntries = Math.min(graph.localGuard.upperBound(), kTable);
            if (anchorCard > 1L && maxEntries > (long) kTable / anchorCard) {
                throw new RefuseException("SET_LIMIT");
            }
        } else {
            if (anchorCard > kTable) {
                throw new RefuseException("SET_LIMIT");
            }
            maxEntries = (anchorCard > 1L) ? (int) (kTable / anchorCard) : kTable;
        }

        int ptrNodeId = loadNode.inputs.size() > 1 ? loadNode.inputs.get(1) : loadNode.inputs.get(0);
        List<TablePointerInfo> pointerInfos = TablePointerExtractor.extract(
                graph,
                ptrNodeId,
                loadNode.size,
                mem,
                kPhi,
                id -> evalSingleConst(graph, mem, id));

        long mask = widthMask(loadNode.size * 8);
        OracleContext oracle = graph.oracleContext;
        Set<Long> validTargets = new HashSet<>();

        for (TablePointerInfo info : pointerInfos) {
            long startAddr = resolveStartAddr(
                    graph, mem, loadNode.size, mask, info, stage3Project, oracle, guarded);
            Long rodataStop = findNextRodataStop(oracle, startAddr);
            int zeroStreak = 0;
            for (int i = 0; i < maxEntries; i++) {
                long entryAddr = (startAddr + (long) i * info.stride()) & 0xFFFFFFFFL;
                long entryEnd = entryAddr + loadNode.size;
                if (rodataStop != null && Long.compareUnsigned(entryEnd, rodataStop) > 0) {
                    break;
                }
                long rawVal;
                try {
                    rawVal = mem.readEntry(entryAddr, loadNode.size) & mask;
                } catch (RefuseException readErr) {
                    if (!guarded
                            && ("UNSAFE_MEMORY_LOAD".equals(readErr.getReason())
                                    || "RV32_ALIGNMENT".equals(readErr.getReason()))) {
                        break;
                    }
                    throw readErr;
                }

                Set<Long> projected = stage3Project.apply(rawVal);
                if (!guarded) {
                    if (rawVal == 0L) {
                        zeroStreak++;
                        if (zeroStreak >= 2) {
                            break;
                        }
                        if (oracle != null
                                && oracle.siteAddr() != 0L
                                && projected.contains(oracle.siteAddr())) {
                            break;
                        }
                    } else {
                        zeroStreak = 0;
                    }
                }

                List<Long> accepted = new ArrayList<>(projected.size());
                boolean stopTable = false;
                for (long target : projected) {
                    TargetVerdict verdict = classifyTableTarget(graph, oracle, target, guarded);
                    if (verdict == TargetVerdict.STOP) {
                        stopTable = true;
                        break;
                    }
                    if (verdict == TargetVerdict.ACCEPT) {
                        accepted.add(target);
                    }
                }
                if (stopTable) {
                    break;
                }
                for (long target : accepted) {
                    Session.addBounded(validTargets, target, kTable);
                }
            }
        }
        int minTargets = guarded ? 1 : 2;
        if (validTargets.size() < minTargets) {
            throw new RefuseException("EMPTY_OR_DEGENERATE_TABLE");
        }
        return validTargets;
    }

    private static long resolveStartAddr(
            UnifiedGraph graph,
            RodataMemory mem,
            int entrySize,
            long mask,
            TablePointerInfo info,
            Stage3Projection stage3Project,
            OracleContext oracle,
            boolean guarded) {
        if (guarded || info.dispOffset() >= 0) {
            return info.effectiveBase();
        }
        long probeRaw;
        try {
            probeRaw = mem.readEntry(info.effectiveBase(), entrySize) & mask;
        } catch (RefuseException e) {
            return info.pabBase();
        }
        Set<Long> probeTargets = stage3Project.apply(probeRaw);
        if (probeTargets.isEmpty()) {
            return info.pabBase();
        }
        for (long target : probeTargets) {
            if (Long.remainderUnsigned(target, graph.alignment) != 0) {
                return info.pabBase();
            }
            if (oracle != null
                    && !oracle.validTextRanges().isEmpty()
                    && !DualStakingIndex.isInRanges(target, oracle.validTextRanges())) {
                return info.pabBase();
            }
            if (oracle != null) {
                long prev = oracle.prevFuncEntry();
                long next = oracle.nextFuncEntry();
                if (Long.compareUnsigned(prev, next) < 0
                        && (Long.compareUnsigned(target, prev) < 0
                                || Long.compareUnsigned(target, next) >= 0)) {
                    return info.pabBase();
                }
            }
        }
        return info.effectiveBase();
    }

    private static Long findNextRodataStop(OracleContext oracle, long startAddr) {
        if (oracle == null || oracle.rodataStakes().isEmpty()) {
            return null;
        }
        Long minStop = null;
        for (long stake : oracle.rodataStakes()) {
            if (Long.compareUnsigned(stake, startAddr) > 0
                    && (minStop == null || Long.compareUnsigned(stake, minStop) < 0)) {
                minStop = stake;
            }
        }
        return minStop;
    }

    private static TargetVerdict classifyTableTarget(
            UnifiedGraph graph, OracleContext oracle, long target, boolean guarded) {
        if (Long.remainderUnsigned(target, graph.alignment) != 0) {
            if (guarded) {
                throw new RefuseException("INVALID_TABLE_TARGET");
            }
            return TargetVerdict.STOP;
        }
        if (oracle != null && !oracle.validTextRanges().isEmpty()
                && !DualStakingIndex.isInRanges(target, oracle.validTextRanges())) {
            if (guarded) {
                throw new RefuseException("INVALID_TABLE_TARGET");
            }
            return TargetVerdict.STOP;
        }
        if (oracle != null) {
            long prev = oracle.prevFuncEntry();
            long next = oracle.nextFuncEntry();
            if (Long.compareUnsigned(prev, next) < 0) {
                if (target == next) {
                    return TargetVerdict.SKIP;
                }
                if (Long.compareUnsigned(target, prev) < 0 || Long.compareUnsigned(target, next) > 0) {
                    if (guarded) {
                        throw new RefuseException("CROSS_FUNCTION_TARGET");
                    }
                    return TargetVerdict.STOP;
                }
            }
        }
        return TargetVerdict.ACCEPT;
    }

    private OptionalLong evalSingleConst(UnifiedGraph graph, RodataMemory mem, int nodeId) {
        Session constSession = new Session(graph, mem);
        try {
            EvalSet res = constSession.visit(nodeId, 0);
            if (res.values().size() == 1) {
                return OptionalLong.of(res.values().iterator().next());
            }
            return OptionalLong.empty();
        } catch (RefuseException e) {
            return OptionalLong.empty();
        }
    }

    private static long widthMask(int width) {
        if (width <= 0) {
            return 0L;
        }
        return (width >= 64) ? -1L : ((1L << width) - 1L);
    }

    private static long signExtend(long value, int inBits) {
        if (inBits <= 0 || inBits >= 64) {
            return value;
        }
        long signBit = 1L << (inBits - 1);
        long inMask = widthMask(inBits);
        long masked = value & inMask;
        return ((masked & signBit) != 0) ? (masked - (1L << inBits)) : masked;
    }

    private static long evalBinary(String op, long a, long b, int width) {
        return switch (op) {
            case "INT_ADD", "PTRSUB" -> a + b;
            case "INT_SUB" -> a - b;
            case "INT_MULT" -> a * b;
            case "INT_AND" -> a & b;
            case "INT_OR" -> a | b;
            case "INT_XOR" -> a ^ b;
            case "INT_NOTEQUAL" -> (a != b) ? 1L : 0L;
            case "INT_EQUAL" -> (a == b) ? 1L : 0L;
            case "INT_LEFT" -> Long.compareUnsigned(b, width) >= 0 ? 0L : (a << (int) b);
            case "INT_RIGHT" -> Long.compareUnsigned(b, width) >= 0 ? 0L : (a >>> (int) b);
            case "INT_SRIGHT" -> {
                long signedVal = signExtend(a, width);
                if (Long.compareUnsigned(b, width) >= 0) {
                    yield (signedVal < 0) ? -1L : 0L;
                }
                yield signedVal >> (int) b;
            }
            case "SUBPIECE" -> Long.compareUnsigned(b, 8L) >= 0 ? 0L : (a >>> (int) (b * 8L));
            default -> throw new RefuseException("UNSUPPORTED_" + op);
        };
    }

    private final class Session {
        private final UnifiedGraph graph;
        private final RodataMemory memory;
        private final Set<Integer> active = new HashSet<>();
        private final Map<Integer, EvalSet> cache = new HashMap<>();
        private int visits = 0;

        Session(UnifiedGraph graph, RodataMemory memory) {
            this.graph = graph;
            this.memory = memory;
        }

        EvalSet visit(int nodeId, int depth) {
            if (active.contains(nodeId)) {
                throw new RefuseException("CYCLE");
            }
            EvalSet cached = cache.get(nodeId);
            if (cached != null) {
                return cached;
            }
            visits++;
            if (visits > budget || depth > maxDepth) {
                throw new RefuseException("BUDGET");
            }

            Node node = graph.node(nodeId);
            int width = node.size * 8;
            long mask = widthMask(width);

            Set<Long> values = new HashSet<>();
            boolean fromTable = false;
            int limit = kPhi;
            if (node.constant != null) {
                values.add(node.constant & mask);
            } else {
                String op = node.opcode != null ? node.opcode : "INPUT";
                if ("INPUT".equals(op)) {
                    values.add(evalRamInput(node.storage, mask));
                } else {
                    if (!SUPPORTED_OPS.contains(op)) {
                        throw new RefuseException("UNSUPPORTED_" + op);
                    }
                    active.add(nodeId);
                    List<EvalSet> args = new ArrayList<>();
                    try {
                        for (int inputId : node.inputs) {
                            args.add(visit(inputId, depth + 1));
                        }
                    } finally {
                        active.remove(nodeId);
                    }

                    switch (op) {
                        case "COPY", "CAST", "INT_ZEXT" -> {
                            EvalSet inSet = args.get(0);
                            fromTable = inSet.fromTable();
                            limit = fromTable ? kTable : kPhi;
                            values.addAll(inSet.values());
                        }
                        case "INT_SEXT" -> {
                            EvalSet inSet = args.get(0);
                            fromTable = inSet.fromTable();
                            limit = fromTable ? kTable : kPhi;
                            int inBits = graph.node(node.inputs.get(0)).size * 8;
                            for (long v : inSet.values()) {
                                values.add(signExtend(v, inBits) & mask);
                            }
                        }
                        case "MULTIEQUAL" -> {
                            fromTable = anyFromTable(args);
                            limit = fromTable ? kTable : kPhi;
                            for (EvalSet branch : args) {
                                for (long v : branch.values()) {
                                    addBounded(values, v, limit);
                                }
                            }
                        }
                        case "LOAD" -> {
                            fromTable = true;
                            limit = kTable;
                            int ptrIdx = args.size() > 1 ? 1 : 0;
                            for (long ptrAddr : args.get(ptrIdx).values()) {
                                addBounded(values, memory.readEntry(ptrAddr, node.size) & mask, limit);
                            }
                        }
                        case "PTRADD" -> {
                            fromTable = anyFromTable(args);
                            limit = fromTable ? kTable : kPhi;
                            guardCartesianSize(args, limit);
                            Set<Long> setA = args.get(0).values();
                            Set<Long> setB = args.get(1).values();
                            Set<Long> setC = args.size() > 2 ? args.get(2).values() : Set.of(1L);
                            for (long a : setA) {
                                for (long b : setB) {
                                    for (long c : setC) {
                                        addBounded(values, (a + b * c) & mask, limit);
                                    }
                                }
                            }
                        }
                        default -> {
                            fromTable = anyFromTable(args);
                            limit = fromTable ? kTable : kPhi;
                            guardCartesianSize(args, limit);
                            Set<Long> setA = args.get(0).values();
                            Set<Long> setB = args.get(1).values();
                            for (long a : setA) {
                                for (long b : setB) {
                                    addBounded(values, evalBinary(op, a, b, width) & mask, limit);
                                }
                            }
                        }
                    }
                }
            }

            Set<Long> masked = new HashSet<>();
            for (long val : values) {
                masked.add(val & mask);
            }
            if (masked.isEmpty()) {
                throw new RefuseException("EMPTY_NO_REACHABILITY_PROOF");
            }
            if (masked.size() > limit) {
                throw new RefuseException("SET_LIMIT");
            }
            EvalSet result = new EvalSet(Set.copyOf(masked), fromTable);
            cache.put(nodeId, result);
            return result;
        }

        private long evalRamInput(String storage, long mask) {
            if (storage == null) {
                throw new RefuseException("UNSUPPORTED_INPUT");
            }
            Matcher m = RAM_STORAGE_PATTERN.matcher(storage.trim());
            if (!m.matches()) {
                throw new RefuseException("UNSUPPORTED_INPUT");
            }
            String addrToken = m.group(1);
            long addr = addrToken.startsWith("0x") || addrToken.startsWith("0X")
                    ? Long.parseUnsignedLong(addrToken.substring(2), 16)
                    : Long.parseUnsignedLong(addrToken);
            int ramSize;
            try {
                ramSize = Integer.parseInt(m.group(2));
            } catch (NumberFormatException e) {
                throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
            }
            return memory.readEntry(addr, ramSize) & mask;
        }

        private static boolean anyFromTable(List<EvalSet> args) {
            for (EvalSet arg : args) {
                if (arg.fromTable()) {
                    return true;
                }
            }
            return false;
        }

        private static void guardCartesianSize(List<EvalSet> args, int limit) {
            long est = 1L;
            for (EvalSet arg : args) {
                long sz = arg.values().size();
                if (sz == 0L) {
                    return;
                }
                if (est > (long) limit / sz) {
                    throw new RefuseException("SET_LIMIT");
                }
                est *= sz;
            }
            if (est > limit) {
                throw new RefuseException("SET_LIMIT");
            }
        }

        private static void addBounded(Set<Long> values, long value, int limit) {
            values.add(value);
            if (values.size() > limit) {
                throw new RefuseException("SET_LIMIT");
            }
        }
    }
}
