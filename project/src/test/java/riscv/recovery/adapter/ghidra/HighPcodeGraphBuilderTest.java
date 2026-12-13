package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.domain.pipeline.solver.FiniteSetEvaluator;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.adapter.ghidra.HighPcodeGraphBuilder.SsaVarnode;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class HighPcodeGraphBuilderTest {

    private static final class TestVarnode implements SsaVarnode {
        final int size;
        final boolean constant;
        final long constantOffset;
        final String storage;
        String opMnemonic;
        final List<SsaVarnode> inputs = new ArrayList<>();

        private TestVarnode(int size, boolean constant, long constantOffset, String storage, String opMnemonic) {
            this.size = size;
            this.constant = constant;
            this.constantOffset = constantOffset;
            this.storage = storage;
            this.opMnemonic = opMnemonic;
        }

        static TestVarnode constant(int size, long value) {
            return new TestVarnode(size, true, value, "(const, 0x" + Long.toHexString(value) + ", " + size + ")", null);
        }

        static TestVarnode input(int size, String storage) {
            return new TestVarnode(size, false, 0L, storage, null);
        }

        static TestVarnode op(int size, String mnemonic, SsaVarnode... args) {
            TestVarnode vn = new TestVarnode(size, false, 0L, "(unique, 0x100, " + size + ")", mnemonic);
            for (SsaVarnode arg : args) {
                vn.inputs.add(arg);
            }
            return vn;
        }

        @Override
        public int size() {
            return size;
        }

        @Override
        public boolean isConstant() {
            return constant;
        }

        @Override
        public long constantOffset() {
            return constantOffset;
        }

        @Override
        public String storage() {
            return storage;
        }

        @Override
        public String defMnemonic() {
            return opMnemonic;
        }

        @Override
        public List<? extends SsaVarnode> defInputs() {
            return inputs;
        }
    }

    @Test
    void convertsSsaDagWithIdentityDeduplicationAndAttachesMetadata() {
        TestVarnode shared = TestVarnode.constant(4, 0x10060L);
        TestVarnode offset = TestVarnode.constant(4, 0x20L);
        TestVarnode add = TestVarnode.op(4, "INT_ADD", shared, offset);
        TestVarnode root = TestVarnode.op(4, "MULTIEQUAL", shared, add);

        LocalGuard guard = new LocalGuard(3, 0x10010L, "BLTU");
        OracleContext ctx = new OracleContext(
                0x1002cL, 0x10000L, 0x10100L, List.of(0x11000L), List.of(new TextRange(0x10000L, 0x10100L)));

        UnifiedGraph graph = HighPcodeGraphBuilder.build(root, 4, guard, ctx);

        assertEquals(4, graph.alignment);
        assertEquals(0, graph.root);
        assertSame(guard, graph.localGuard().orElseThrow());
        assertSame(ctx, graph.oracleContext().orElseThrow());
        // Root (0), shared (1), add (2), offset (3) => shared deduplicated to 4 nodes
        assertEquals(4, graph.nodes.size());

        EvaluationResult eval = new FiniteSetEvaluator().evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, eval.status);
        assertEquals(List.of(0x10060L, 0x10080L), eval.targets);
    }

    @Test
    void handlesCyclesSafelyViaIdentityAndCapsAtMaxGraphNodes() {
        // Cyclic SSA node: root -> COPY(root)
        TestVarnode cyclic = TestVarnode.op(4, "COPY");
        cyclic.inputs.add(cyclic);

        UnifiedGraph cyclicGraph = HighPcodeGraphBuilder.build(cyclic, 2, null, null);
        assertEquals(1, cyclicGraph.nodes.size());
        assertEquals("CYCLE", new FiniteSetEvaluator().evaluate(cyclicGraph, InMemoryRodata.empty()).reason);

        // Chain > 500 distinct nodes -> capped at MAX_GRAPH_NODES (500) with TRUNCATED sentinel at 499
        TestVarnode cur = TestVarnode.constant(4, 0x10000L);
        for (int i = 0; i < 520; i++) {
            cur = TestVarnode.op(4, "COPY", cur);
        }
        UnifiedGraph capped = HighPcodeGraphBuilder.build(cur, 4, null, null);
        assertEquals(HighPcodeGraphBuilder.MAX_GRAPH_NODES, capped.nodes.size());
        Node sentinel = capped.node(HighPcodeGraphBuilder.MAX_GRAPH_NODES - 1);
        assertEquals("TRUNCATED", sentinel.opcode);
        EvaluationResult refused = new FiniteSetEvaluator(8, 1000, 1000)
                .evaluate(capped, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, refused.status);
        assertEquals("UNSUPPORTED_TRUNCATED", refused.reason);
    }
}
