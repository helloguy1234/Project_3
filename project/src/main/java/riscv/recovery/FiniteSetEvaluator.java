package riscv.recovery;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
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
        try {
            EvalSet rootSet = session.visit(graph.root, 0);
            for (long val : rootSet.values()) {
                if (Long.remainderUnsigned(val, graph.alignment) != 0) {
                    throw new RefuseException("RV32_ALIGNMENT");
                }
            }
            List<Long> sorted = new ArrayList<>(rootSet.values());
            sorted.sort(Long::compareUnsigned);
            return new EvaluationResult(EvaluationStatus.FINITE_UNDER_MODEL, sorted, null, session.visits);
        } catch (RefuseException e) {
            return new EvaluationResult(EvaluationStatus.REFUSED, List.of(), e.getReason(), session.visits);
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
