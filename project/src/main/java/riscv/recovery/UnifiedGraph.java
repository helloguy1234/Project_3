package riscv.recovery;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Unified Def-Use Graph input consumed by {@link FiniteSetEvaluator}.
 */
public final class UnifiedGraph {

    public static final class Node {
        public final int id;
        public final int size;
        public final String opcode;
        public final Long constant;
        public final String storage;
        public final List<Integer> inputs;

        public Node(int id, int size, String opcode, Long constant, String storage, List<Integer> inputs) {
            this.id = id;
            this.size = size;
            this.opcode = opcode;
            this.constant = constant;
            this.storage = storage;
            this.inputs = inputs == null ? List.of() : List.copyOf(inputs);
        }

        public static Node constant(int id, int size, long value) {
            return new Node(id, size, null, value, null, List.of());
        }

        public static Node constant(int id, int size, String storage, long value) {
            return new Node(id, size, null, value, storage, List.of());
        }

        public static Node input(int id, int size, String storage) {
            return new Node(id, size, "INPUT", null, storage, List.of());
        }

        public static Node op(int id, int size, String opcode, List<Integer> inputs) {
            return new Node(id, size, opcode, null, null, inputs);
        }

        public static Node op(int id, int size, String opcode, String storage, List<Integer> inputs) {
            return new Node(id, size, opcode, null, storage, inputs);
        }
    }

    public final int alignment;
    public final int root;
    public final List<Node> nodes;
    public final LocalGuard localGuard;
    public final OracleContext oracleContext;
    private final Map<Integer, Node> nodeIndex;

    public UnifiedGraph(int alignment, int root, List<Node> nodes) {
        this(alignment, root, nodes, null, null);
    }

    public UnifiedGraph(
            int alignment,
            int root,
            List<Node> nodes,
            LocalGuard localGuard,
            OracleContext oracleContext) {
        if (alignment != 2 && alignment != 4) {
            throw new IllegalArgumentException("alignment must be 2 or 4, got: " + alignment);
        }
        this.alignment = alignment;
        this.root = root;
        this.nodes = List.copyOf(nodes);
        this.localGuard = localGuard;
        this.oracleContext = oracleContext;
        Map<Integer, Node> idx = new LinkedHashMap<>();
        for (Node n : this.nodes) {
            idx.put(n.id, n);
        }
        this.nodeIndex = Collections.unmodifiableMap(idx);
    }

    public Node node(int id) {
        Node n = nodeIndex.get(id);
        if (n == null) {
            throw new IllegalArgumentException("Unknown node id: " + id);
        }
        return n;
    }

    public Optional<LocalGuard> localGuard() {
        return Optional.ofNullable(localGuard);
    }

    public Optional<OracleContext> oracleContext() {
        return Optional.ofNullable(oracleContext);
    }
}
