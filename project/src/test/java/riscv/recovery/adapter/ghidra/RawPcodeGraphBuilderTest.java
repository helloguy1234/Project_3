package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.domain.pipeline.solver.FiniteSetEvaluator;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;

import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.adapter.ghidra.RawPcodeGraphBuilder.PredBlock;
import riscv.recovery.adapter.ghidra.RawPcodeGraphBuilder.RawInsn;
import riscv.recovery.adapter.ghidra.RawPcodeGraphBuilder.RawOp;
import riscv.recovery.adapter.ghidra.RawPcodeGraphBuilder.RawVarnode;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class RawPcodeGraphBuilderTest {

    @Test
    void clearsUniqueAcrossInstructionBoundariesMapsZeroRegAndInvalidatesCallerSavedOnCall() {
        // Insn 0 (0x10000): unique u0 = COPY 0xdeadbeef  (MUST NOT leak into Insn 1!)
        // Insn 1 (0x10004): s0 = INT_ADD zero, 0x10080   (s0 is callee-saved, zero -> 0L)
        // Insn 2 (0x10008): a0 = COPY 0x10060            (a0 is caller-saved!)
        // Insn 3 (0x1000c): CALL (invalidates a0, preserves s0!)
        // Insn 4 (0x10010): t0 = INT_ADD s0, u0(uninitialized in Insn 4 if used!) -> let's test:
        //   Sub-test A: unique u0 defined in Insn 0 must NOT satisfy u0 used in Insn 4
        //   Sub-test B: CALL at Insn 3 invalidates a0, preserves s0
        RawVarnode u0 = RawVarnode.unique(4, 0x1000L);
        RawVarnode s0 = RawVarnode.register(4, "s0");
        RawVarnode a0 = RawVarnode.register(4, "a0");
        RawVarnode t0 = RawVarnode.register(4, "t0");
        RawVarnode zero = RawVarnode.zeroReg(4);

        // Case 1: s0 preserved across CALL, zero mapped to 0
        List<RawInsn> preservedCase = List.of(
                new RawInsn(0x10000L, false, List.of(
                        new RawOp("COPY", u0, List.of(RawVarnode.constant(4, 0xdeadbeefL))))),
                new RawInsn(0x10004L, false, List.of(
                        new RawOp("INT_ADD", s0, List.of(zero, RawVarnode.constant(4, 0x10080L))))),
                new RawInsn(0x10008L, true, List.of()), // CALL
                new RawInsn(0x1000cL, false, List.of(
                        new RawOp("COPY", t0, List.of(s0)),
                        new RawOp("BRANCHIND", null, List.of(t0)))));

        LocalGuard guard = new LocalGuard(3, 0x10000L, "BLTU");
        OracleContext ctx = new OracleContext(0x1000cL, 0x10000L, 0x10100L, List.of(), List.of());
        UnifiedGraph g1 = RawPcodeGraphBuilder.buildFromRaw(
                preservedCase, 1, List.of(), true, 4, guard, ctx);

        assertSame(guard, g1.localGuard().orElseThrow());
        assertSame(ctx, g1.oracleContext().orElseThrow());
        EvaluationResult r1 = new FiniteSetEvaluator().evaluate(g1, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, r1.status);
        assertEquals(List.of(0x10080L), r1.targets);

        // Case 2: a0 invalidated across CALL -> remains INPUT -> UNSUPPORTED_INPUT
        List<RawInsn> callerInvalidated = List.of(
                new RawInsn(0x10004L, false, List.of(
                        new RawOp("COPY", a0, List.of(RawVarnode.constant(4, 0x10060L))))),
                new RawInsn(0x10008L, true, List.of()), // CALL wipes caller-saved a0
                new RawInsn(0x1000cL, false, List.of(
                        new RawOp("BRANCHIND", null, List.of(a0)))));
        UnifiedGraph g2 = RawPcodeGraphBuilder.buildFromRaw(
                callerInvalidated, 0, List.of(), true, 4, null, null);
        EvaluationResult r2 = new FiniteSetEvaluator().evaluate(g2, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, r2.status);
        assertEquals("UNSUPPORTED_INPUT", r2.reason);

        // Case 3: unique u0 in Insn 0 must NOT cross instruction boundary into Insn 1
        List<RawInsn> uniqueBoundary = List.of(
                new RawInsn(0x10000L, false, List.of(
                        new RawOp("COPY", u0, List.of(RawVarnode.constant(4, 0x10060L))))),
                new RawInsn(0x10004L, false, List.of(
                        new RawOp("BRANCHIND", null, List.of(u0)))));
        UnifiedGraph g3 = RawPcodeGraphBuilder.buildFromRaw(
                uniqueBoundary, 0, List.of(), true, 4, null, null);
        EvaluationResult r3 = new FiniteSetEvaluator().evaluate(g3, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, r3.status);
        assertEquals("UNSUPPORTED_INPUT", r3.reason);
    }

    @Test
    void resolvesPredecessorCfgPureConstDefsAndMergesDistinctWithMultiequal() {
        RawVarnode a0 = RawVarnode.register(4, "a0");
        RawVarnode zero = RawVarnode.zeroReg(4);
        RawVarnode uTmp = RawVarnode.unique(4, 0x200L);

        // Two predecessors defining distinct pure-const values for a0:
        // Pred 1: lui a0, 0x10 -> 0x10000; addi a0, a0, 0x60 -> 0x10060
        PredBlock pred1 = new PredBlock(0x10000L, List.of(
                new RawInsn(0x10000L, false, List.of(
                        new RawOp("INT_LEFT", uTmp, List.of(RawVarnode.constant(4, 0x10L), RawVarnode.constant(4, 12L))),
                        new RawOp("COPY", a0, List.of(uTmp)))),
                new RawInsn(0x10004L, false, List.of(
                        new RawOp("INT_ADD", a0, List.of(a0, RawVarnode.constant(4, 0x60L)))))),
                List.of());

        // Pred 2: addi a0, zero, 0x10080 (via lui+addi or constant)
        PredBlock pred2 = new PredBlock(0x10010L, List.of(
                new RawInsn(0x10010L, false, List.of(
                        new RawOp("INT_ADD", a0, List.of(zero, RawVarnode.constant(4, 0x10080L)))))),
                List.of());

        List<RawInsn> siteBlock = List.of(
                new RawInsn(0x10020L, false, List.of(
                        new RawOp("BRANCHIND", null, List.of(a0)))));

        UnifiedGraph merged = RawPcodeGraphBuilder.buildFromRaw(
                siteBlock, 0, List.of(pred1, pred2), true, 4, null, null);

        EvaluationResult res = new FiniteSetEvaluator().evaluate(merged, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertEquals(List.of(0x10060L, 0x10080L), res.targets);
    }

    @Test
    void evaluatesPureConstSubDagWithSextNegateAndShift() {
        // INT_SEXT(0xFE, size=1 -> 0xFFFFFFFE = -2) + 0x10082 -> 0x10080
        List<Node> nodes = List.of(
                Node.op(0, 4, "INT_ADD", List.of(1, 3)),
                Node.op(1, 4, "INT_SEXT", List.of(2)),
                Node.constant(2, 1, 0xFEL),
                Node.constant(3, 4, 0x10082L));
        assertEquals(0x10080L, RawPcodeGraphBuilder.evalConstSubDag(nodes, 0));

        // INT_NEGATE(0) & 0xFF -> 0xFF
        List<Node> negNodes = List.of(
                Node.op(0, 4, "INT_AND", List.of(1, 3)),
                Node.op(1, 4, "INT_NEGATE", List.of(2)),
                Node.constant(2, 4, 0L),
                Node.constant(3, 4, 0xFFL));
        assertEquals(0xFFL, RawPcodeGraphBuilder.evalConstSubDag(negNodes, 0));

        // Cycle returns null safely
        List<Node> cycleNodes = List.of(Node.op(0, 4, "COPY", List.of(0)));
        assertNull(RawPcodeGraphBuilder.evalConstSubDag(cycleNodes, 0));
    }
}
