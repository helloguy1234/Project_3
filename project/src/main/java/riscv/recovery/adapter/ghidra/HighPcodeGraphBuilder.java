package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import ghidra.program.model.address.Address;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.Varnode;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import riscv.recovery.domain.model.UnifiedGraph.Node;

/**
 * Converts a Ghidra High P-code SSA {@link Varnode} (or lightweight {@link SsaVarnode} view)
 * rooted at {@code BRANCHIND} input 0 into a {@link UnifiedGraph} using cycle-safe
 * {@link IdentityHashMap} traversal capped at {@value #MAX_GRAPH_NODES} nodes.
 */
public final class HighPcodeGraphBuilder {

    public static final int MAX_GRAPH_NODES = 500;

    private HighPcodeGraphBuilder() {}

    /**
     * Lightweight pure-Java SSA varnode abstraction for unit testing without Ghidra.
     */
    public interface SsaVarnode {
        int size();

        boolean isConstant();

        long constantOffset();

        String storage();

        String defMnemonic();

        List<? extends SsaVarnode> defInputs();
    }

    /**
     * Builds a {@link UnifiedGraph} from a Ghidra High P-code {@link Varnode} root.
     */
    public static UnifiedGraph build(
            Varnode root,
            int alignment,
            LocalGuard localGuard,
            OracleContext oracleContext) {
        if (root == null) {
            throw new IllegalArgumentException("root Varnode must not be null");
        }
        IdentityHashMap<Varnode, SsaVarnode> wrapped = new IdentityHashMap<>();
        SsaVarnode rootView = wrapGhidraVarnode(root, wrapped);
        return build(rootView, alignment, localGuard, oracleContext);
    }

    /**
     * Builds a {@link UnifiedGraph} from a pure-Java {@link SsaVarnode} root using BFS and
     * {@link IdentityHashMap} cycle/DAG deduplication.
     */
    public static UnifiedGraph build(
            SsaVarnode root,
            int alignment,
            LocalGuard localGuard,
            OracleContext oracleContext) {
        if (root == null) {
            throw new IllegalArgumentException("root SsaVarnode must not be null");
        }
        IdentityHashMap<SsaVarnode, Integer> ids = new IdentityHashMap<>();
        ArrayDeque<SsaVarnode> queue = new ArrayDeque<>();
        List<Node> nodes = new ArrayList<>();
        boolean truncated = false;
        final int truncSentinelId = MAX_GRAPH_NODES - 1;

        ids.put(root, 0);
        queue.add(root);

        while (!queue.isEmpty()) {
            SsaVarnode vn = queue.poll();
            int id = ids.get(vn);
            int size = Math.max(1, vn.size());

            if (vn.isConstant()) {
                nodes.add(new Node(id, size, null, vn.constantOffset(), vn.storage(), List.of()));
                continue;
            }

            String op = vn.defMnemonic();
            if (op == null) {
                nodes.add(new Node(id, size, "INPUT", null, vn.storage(), List.of()));
                continue;
            }

            List<? extends SsaVarnode> rawInputs = vn.defInputs();
            List<Integer> inputIds = new ArrayList<>(rawInputs != null ? rawInputs.size() : 0);
            if (rawInputs != null) {
                for (SsaVarnode inVn : rawInputs) {
                    Integer existingId = ids.get(inVn);
                    if (existingId != null) {
                        inputIds.add(existingId);
                    } else if (ids.size() < MAX_GRAPH_NODES - 1) {
                        int newId = ids.size();
                        ids.put(inVn, newId);
                        queue.add(inVn);
                        inputIds.add(newId);
                    } else {
                        truncated = true;
                        inputIds.add(truncSentinelId);
                    }
                }
            }
            nodes.add(new Node(id, size, op, null, vn.storage(), inputIds));
        }

        if (truncated) {
            nodes.add(new Node(truncSentinelId, 4, "TRUNCATED", null, "truncated", List.of()));
        }

        return new UnifiedGraph(alignment, 0, nodes, localGuard, oracleContext);
    }

    private static SsaVarnode wrapGhidraVarnode(
            Varnode vn, IdentityHashMap<Varnode, SsaVarnode> cache) {
        SsaVarnode existing = cache.get(vn);
        if (existing != null) {
            return existing;
        }
        GhidraVarnodeAdapter adapter = new GhidraVarnodeAdapter(vn, cache);
        cache.put(vn, adapter);
        return adapter;
    }

    private static final class GhidraVarnodeAdapter implements SsaVarnode {
        private final Varnode vn;
        private final IdentityHashMap<Varnode, SsaVarnode> cache;
        private List<SsaVarnode> inputs;

        GhidraVarnodeAdapter(Varnode vn, IdentityHashMap<Varnode, SsaVarnode> cache) {
            this.vn = vn;
            this.cache = cache;
        }

        @Override
        public int size() {
            return vn.getSize();
        }

        @Override
        public boolean isConstant() {
            return vn.isConstant();
        }

        @Override
        public long constantOffset() {
            return vn.getOffset();
        }

        @Override
        public String storage() {
            Address addr = vn.getAddress();
            if (addr != null && addr.isMemoryAddress()) {
                return String.format("(ram, 0x%x, %d)", addr.getOffset(), vn.getSize());
            }
            return addr != null ? vn.toString() : "(unknown)";
        }

        @Override
        public String defMnemonic() {
            PcodeOp def = vn.getDef();
            return def != null ? def.getMnemonic() : null;
        }

        @Override
        public List<? extends SsaVarnode> defInputs() {
            if (inputs != null) {
                return inputs;
            }
            PcodeOp def = vn.getDef();
            if (def == null) {
                inputs = List.of();
                return inputs;
            }
            Varnode[] raw = def.getInputs();
            List<SsaVarnode> out = new ArrayList<>(raw.length);
            for (Varnode inVn : raw) {
                out.add(wrapGhidraVarnode(inVn, cache));
            }
            inputs = out;
            return inputs;
        }
    }
}
