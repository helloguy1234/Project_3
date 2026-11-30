package riscv.recovery;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.OptionalLong;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import riscv.recovery.TablePointerExtractor.TablePointerInfo;
import riscv.recovery.UnifiedGraph.Node;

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
        RodataMemory mem = memory != null ? memory : InMemoryRodata.empty();
        Session session = new Session(graph, mem);
        int totalVisits = 0;
        try {
            EvalSet rootSet;
            try {
                rootSet = session.visit(graph.root, 0);
                totalVisits = session.visits;
            } catch (RefuseException exactErr) {
                totalVisits = session.visits;
                if (!FALLBACK_REASONS.contains(exactErr.getReason()) || graph.localGuard == null) {
                    throw exactErr;
                }
                FallbackOutcome outcome = evalWithBlockFallback(
                        graph, mem, graph.root, exactErr, new HashSet<>(), totalVisits);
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

    private FallbackOutcome evalWithBlockFallback(
            UnifiedGraph graph,
            RodataMemory mem,
            int nodeId,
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
            return switch (op) {
                case "COPY", "CAST", "INT_ZEXT" -> {
                    if (node.inputs.isEmpty()) {
                        throw origErr;
                    }
                    FallbackOutcome inner = evalWithBlockFallback(
                            graph, mem, node.inputs.get(0), origErr, active, totalVisits);
                    long mask = widthMask(node.size * 8);
                    Set<Long> masked = new HashSet<>();
                    for (long v : inner.evalSet().values()) {
                        masked.add(v & mask);
                    }
                    yield new FallbackOutcome(new EvalSet(Set.copyOf(masked), inner.evalSet().fromTable()), inner.totalVisits());
                }
                case "MULTIEQUAL" -> {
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
                            int limit = anyFromTable ? kTable : kPhi;
                            for (long v : exactBranch.values()) {
                                Session.addBounded(combined, v, limit);
                            }
                        } catch (RefuseException branchErr) {
                            visitsAcc += branchSession.visits;
                            if (!FALLBACK_REASONS.contains(branchErr.getReason())) {
                                throw branchErr;
                            }
                            FallbackOutcome fbBranch = evalWithBlockFallback(
                                    graph, mem, branchId, branchErr, active, visitsAcc);
                            visitsAcc = fbBranch.totalVisits();
                            anyFromTable = anyFromTable || fbBranch.evalSet().fromTable();
                            int limit = anyFromTable ? kTable : kPhi;
                            for (long v : fbBranch.evalSet().values()) {
                                Session.addBounded(combined, v, limit);
                            }
                        }
                    }
                    int finalLimit = anyFromTable ? kTable : kPhi;
                    if (combined.size() > finalLimit) {
                        throw new RefuseException("SET_LIMIT");
                    }
                    yield new FallbackOutcome(new EvalSet(Set.copyOf(combined), anyFromTable), visitsAcc);
                }
                case "LOAD" -> {
                    Set<Long> scanned = scanGuardedTable(graph, mem, node);
                    yield new FallbackOutcome(new EvalSet(Set.copyOf(scanned), true), totalVisits);
                }
                default -> throw origErr;
            };
        } finally {
            active.remove(nodeId);
        }
    }

    private Set<Long> scanGuardedTable(UnifiedGraph graph, RodataMemory mem, Node loadNode) {
        if (loadNode.size != 1 && loadNode.size != 2 && loadNode.size != 4) {
            throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
        }
        if (loadNode.inputs.isEmpty()) {
            throw new RefuseException("UNSAFE_MEMORY_LOAD");
        }
        int ptrNodeId = loadNode.inputs.size() > 1 ? loadNode.inputs.get(1) : loadNode.inputs.get(0);
        List<TablePointerInfo> pointerInfos = TablePointerExtractor.extract(
                graph,
                ptrNodeId,
                loadNode.size,
                mem,
                kPhi,
                id -> evalSingleConst(graph, mem, id));

        int maxEntries = Math.min(graph.localGuard.upperBound(), kTable);
        long mask = widthMask(loadNode.size * 8);
        OracleContext oracle = graph.oracleContext;
        Set<Long> validTargets = new HashSet<>();

        for (TablePointerInfo info : pointerInfos) {
            long startAddr = info.effectiveBase();
            Long rodataStop = findNextRodataStop(oracle, startAddr);
            for (int i = 0; i < maxEntries; i++) {
                long entryAddr = (startAddr + (long) i * info.stride()) & 0xFFFFFFFFL;
                long entryEnd = entryAddr + loadNode.size;
                if (rodataStop != null && Long.compareUnsigned(entryEnd, rodataStop) > 0) {
                    break;
                }
                long rawVal = mem.readEntry(entryAddr, loadNode.size);
                long target = rawVal & mask;
                validateTableTarget(graph, oracle, target);
                Session.addBounded(validTargets, target, kTable);
            }
        }
        if (validTargets.isEmpty()) {
            throw new RefuseException("EMPTY_OR_DEGENERATE_TABLE");
        }
        return validTargets;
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

    private static void validateTableTarget(UnifiedGraph graph, OracleContext oracle, long target) {
        if (Long.remainderUnsigned(target, graph.alignment) != 0) {
            throw new RefuseException("INVALID_TABLE_TARGET");
        }
        if (oracle != null && !oracle.validTextRanges().isEmpty()
                && !DualStakingIndex.isInRanges(target, oracle.validTextRanges())) {
            throw new RefuseException("INVALID_TABLE_TARGET");
        }
        if (oracle != null) {
            long prev = oracle.prevFuncEntry();
            long next = oracle.nextFuncEntry();
            if (Long.compareUnsigned(prev, next) < 0
                    && (Long.compareUnsigned(target, prev) < 0 || Long.compareUnsigned(target, next) >= 0)) {
                throw new RefuseException("CROSS_FUNCTION_TARGET");
            }
        }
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
