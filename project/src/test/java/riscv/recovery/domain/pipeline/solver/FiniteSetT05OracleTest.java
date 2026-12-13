package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.JumpTableAuditResult;
import riscv.recovery.domain.pipeline.audit.JumpTableAuditor;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class FiniteSetT05OracleTest {

    private static InMemoryRodata wordsMemory(long baseAddr, long... words) {
        byte[] bytes = new byte[words.length * 4];
        ByteBuffer buf = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
        for (long w : words) {
            buf.putInt((int) (w & 0xFFFFFFFFL));
        }
        return InMemoryRodata.builder()
                .rodataBlock(baseAddr, bytes)
                .writableRange(0x12000L, 0x13000L)
                .build();
    }

    @Test
    void propagatemarkNegativeDispClampsToPabBaseSkipsUnreachableHolesAndStopsCleanly() {
        // Simulates Lua lgc.c propagatemark:
        // - Upper function freeobj occupies [0x10000, 0x10100)
        // - Current function propagatemark occupies [0x10100, 0x10300)
        // - Next function sweepstep starts at 0x10300 (== nextFuncEntry)
        // - Table ptr is lw -20(a1) where pabBase = 0x11020, dispOffset = -20 -> effectiveBase = 0x1100C.
        // - Entries before pabBase (0x1100C..0x1101C) belong to freeobj (0x10040..0x10080 < prevFuncEntry).
        // - At pabBase (0x11020): valid case, Unreachable Hole (== nextFuncEntry 0x10300), valid case,
        //   Unreachable Hole (== nextFuncEntry 0x10300), valid case, then next function body (0x10340 > nextFuncEntry).
        InMemoryRodata mem = wordsMemory(
                0x1100CL,
                // 0x1100C..0x1101C (5 words before pabBase = 0x11020, pointing into freeobj)
                0x10040L, 0x10050L, 0x10060L, 0x10070L, 0x10080L,
                // 0x11020 (pabBase): propagatemark table with Unreachable Holes (0x10300)
                0x10140L,
                0x10300L, // SKIP (== nextFuncEntry)
                0x10180L,
                0x10300L, // SKIP (== nextFuncEntry)
                0x10200L,
                0x10340L, // STOP (> nextFuncEntry, inside next function body)
                0x10240L  // Must NOT be scanned after STOP
        );

        OracleContext oracle = new OracleContext(
                0x10120L,
                0x10100L,
                0x10300L,
                List.of(0x1100CL, 0x11020L),
                List.of(new TextRange(0x10000L, 0x10600L)));

        // ptr = INT_SUB(INT_ADD(0x11020, idx << 2), 20) -> pabBase=0x11020, dispOffset=-20, effectiveBase=0x1100C
        UnifiedGraph graph = new UnifiedGraph(
                4,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11020L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.constant(6, 4, 20L),
                        Node.op(7, 4, "INT_SUB", List.of(5, 6)),
                        Node.op(8, 4, "LOAD", List.of(0, 7))),
                null,
                oracle);

        EvaluationResult res = new FiniteSetEvaluator().evaluate(graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertNull(res.reason);
        assertEquals(List.of(0x10140L, 0x10180L, 0x10200L), res.targets);

        JumpTableAuditResult audit = JumpTableAuditor.audit(res.targets, oracle);
        assertTrue(audit.clean());
        assertEquals(List.of(), audit.crossFunctionTargets());
    }

    @Test
    void negativeDispStartsAtEffectiveBaseWhenProbeIsValidInFunctionTarget() {
        // When dispOffset = -8 and effectiveBase (0x11008) ALREADY holds a valid in-function target,
        // unguarded scan does NOT clamp to pabBase (0x11010).
        InMemoryRodata mem = wordsMemory(
                0x11008L,
                0x10120L, // 0x11008 (effectiveBase, valid!)
                0x10140L, // 0x1100C
                0x10160L, // 0x11010 (pabBase)
                0x00000L  // STOP (outside .text)
        );
        OracleContext oracle = new OracleContext(
                0x10110L,
                0x10100L,
                0x10200L,
                List.of(0x11008L),
                List.of(new TextRange(0x10000L, 0x10400L)));

        UnifiedGraph graph = new UnifiedGraph(
                4,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11010L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.constant(6, 4, 8L),
                        Node.op(7, 4, "INT_SUB", List.of(5, 6)),
                        Node.op(8, 4, "LOAD", List.of(0, 7))),
                null,
                oracle);

        EvaluationResult res = new FiniteSetEvaluator().evaluate(graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertEquals(List.of(0x10120L, 0x10140L, 0x10160L), res.targets);
    }

    @Test
    void adjacentTablesInSameFunctionStopAtRodataStakeWithoutBleedingIntoTable2() {
        // Simulates picojpeg pattern: Table 1 at 0x11000 (3 entries) immediately followed by
        // Table 2 at 0x1100C (3 entries), both targeting valid addresses inside the same function [0x10000, 0x10300).
        InMemoryRodata mem = wordsMemory(
                0x11000L,
                // Table 1 (0x11000..0x1100C)
                0x10040L, 0x10060L, 0x10080L,
                // Table 2 (0x1100C..0x11018) — same function!
                0x10100L, 0x10120L, 0x10140L);

        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10300L,
                List.of(0x11000L, 0x1100CL, 0x11018L),
                List.of(new TextRange(0x10000L, 0x10300L)));

        UnifiedGraph table1Graph = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                null,
                oracle);

        EvaluationResult res = new FiniteSetEvaluator().evaluate(table1Graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertEquals(List.of(0x10040L, 0x10060L, 0x10080L), res.targets);
    }

    @Test
    void neutralizesZeroTailPaddingOnClass0Class1AndHandWrittenTextAnchor() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1) Class 0 (anchor == pabBase in .rodata): 0x00 projects to pabBase (outside .text) -> STOP
        ByteBuffer class0Buf = ByteBuffer.allocate(10).order(ByteOrder.LITTLE_ENDIAN);
        class0Buf.putShort((short) -0xFA0); // 0x11000 - 0xFA0 = 0x10060
        class0Buf.putShort((short) -0xF80); // 0x10080
        class0Buf.putShort((short) 0x0000); // 0x11000 (in .rodata, outside .text -> STOP)
        class0Buf.putShort((short) -0xF60); // 0x100A0 (must NOT be reached)
        class0Buf.putShort((short) -0xF40);

        // 2) Class 1 (absolute 4B targets): 0x00000000 outside .text -> STOP
        ByteBuffer class1Buf = ByteBuffer.allocate(16).order(ByteOrder.LITTLE_ENDIAN);
        class1Buf.putInt(0x10060);
        class1Buf.putInt(0x10080);
        class1Buf.putInt(0x00000000); // STOP
        class1Buf.putInt(0x100A0);    // must NOT be reached

        // 3) Hand-written .text anchor (0x10080 != siteAddr 0x10020):
        //    entries: +0x20 (0x100A0), 0x00 (valid case 0x10080, zeroStreak=1),
        //             +0x40 (0x100C0, zeroStreak resets to 0),
        //             0x00 (zeroStreak=1), 0x00 (zeroStreak=2 -> STOP),
        //             +0x60 (0x100E0, must NOT be reached)
        byte[] textAnchorBytes = new byte[] {0x20, 0x00, 0x40, 0x00, 0x00, 0x60};

        // 4) Hand-written .text anchor == siteAddr (0x10020):
        //    entries: +0x40 (0x10060), +0x60 (0x10080), 0x00 (projects to siteAddr 0x10020 -> STOP!),
        //             +0x80 (0x100A0, must NOT be reached)
        byte[] siteAnchorBytes = new byte[] {0x40, 0x60, 0x00, (byte) 0x80};

        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, class0Buf.array())
                .rodataBlock(0x11020L, class1Buf.array())
                .rodataBlock(0x11040L, textAnchorBytes)
                .rodataBlock(0x11060L, siteAnchorBytes)
                .build();

        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L, 0x11020L, 0x11040L, 0x11060L),
                List.of(new TextRange(0x10000L, 0x10200L)));

        // Class 0
        UnifiedGraph class0Graph = new UnifiedGraph(
                4,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 1L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 2, "LOAD", List.of(0, 5)),
                        Node.op(7, 4, "INT_SEXT", List.of(6)),
                        Node.op(8, 4, "INT_ADD", List.of(4, 7))),
                null,
                oracle);
        EvaluationResult c0Res = evaluator.evaluate(class0Graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, c0Res.status);
        assertEquals(List.of(0x10060L, 0x10080L), c0Res.targets);

        // Class 1
        UnifiedGraph class1Graph = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11020L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                null,
                oracle);
        EvaluationResult c1Res = evaluator.evaluate(class1Graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, c1Res.status);
        assertEquals(List.of(0x10060L, 0x10080L), c1Res.targets);

        // Hand-written .text anchor (0x10080) with 0x00, 0x00 streak
        UnifiedGraph textAnchorGraph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11040L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 0x10080L),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5))),
                null,
                oracle);
        EvaluationResult taRes = evaluator.evaluate(textAnchorGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, taRes.status);
        assertEquals(List.of(0x10080L, 0x100A0L, 0x100C0L), taRes.targets);

        // Hand-written .text anchor == siteAddr (0x10020) stops on first 0x00
        UnifiedGraph siteAnchorGraph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11060L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 0x10020L),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5))),
                null,
                oracle);
        EvaluationResult saRes = evaluator.evaluate(siteAnchorGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, saRes.status);
        assertEquals(List.of(0x10060L, 0x10080L), saRes.targets);
    }

    @Test
    void enforcesMinimumTargetThresholdsForUnguardedAndGuardedScans() {
        // 0 valid targets (only hole == nextFuncEntry + out-of-text), 1 valid target, and 2 valid targets
        InMemoryRodata memZero = wordsMemory(0x11000L, 0x10200L, 0x99999L);
        InMemoryRodata memOne = wordsMemory(0x11000L, 0x10060L, 0x99999L);
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L),
                List.of(new TextRange(0x10000L, 0x10400L)));

        List<Node> nodes = List.of(
                Node.constant(0, 4, 0L),
                Node.input(1, 4, "(register, 0x2028, 4)"),
                Node.constant(2, 4, 2L),
                Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                Node.constant(4, 4, 0x11000L),
                Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                Node.op(6, 4, "LOAD", List.of(0, 5)));

        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // Unguarded with 0 valid targets -> EMPTY_OR_DEGENERATE_TABLE
        EvaluationResult unguarded0 = evaluator.evaluate(new UnifiedGraph(4, 6, nodes, null, oracle), memZero);
        assertEquals(EvaluationStatus.REFUSED, unguarded0.status);
        assertEquals("EMPTY_OR_DEGENERATE_TABLE", unguarded0.reason);

        // Unguarded with 1 valid target (< minTargets 2) -> EMPTY_OR_DEGENERATE_TABLE
        EvaluationResult unguarded1 = evaluator.evaluate(new UnifiedGraph(4, 6, nodes, null, oracle), memOne);
        assertEquals(EvaluationStatus.REFUSED, unguarded1.status);
        assertEquals("EMPTY_OR_DEGENERATE_TABLE", unguarded1.reason);

        // Guarded with 0 valid targets (guard=1 on hole == nextFuncEntry) -> EMPTY_OR_DEGENERATE_TABLE
        EvaluationResult guarded0 = evaluator.evaluate(
                new UnifiedGraph(4, 6, nodes, new LocalGuard(1, 0x10010L, "BLTU"), oracle), memZero);
        assertEquals(EvaluationStatus.REFUSED, guarded0.status);
        assertEquals("EMPTY_OR_DEGENERATE_TABLE", guarded0.reason);

        // Guarded with 1 valid target (>= minTargets 1) -> FINITE_UNDER_MODEL
        EvaluationResult guarded1 = evaluator.evaluate(
                new UnifiedGraph(4, 6, nodes, new LocalGuard(1, 0x10010L, "BLTU"), oracle), memOne);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, guarded1.status);
        assertEquals(List.of(0x10060L), guarded1.targets);

        // Safety gate: localGuard == null AND oracleContext == null -> preserves original UNSUPPORTED_INPUT
        EvaluationResult noOracle = evaluator.evaluate(new UnifiedGraph(4, 6, nodes, null, null), memOne);
        assertEquals(EvaluationStatus.REFUSED, noOracle.status);
        assertEquals("UNSUPPORTED_INPUT", noOracle.reason);
    }

    @Test
    void stopsCleanlyAtEndOfRodataBlockDuringUnguardedScan() {
        // Only 2 words in .rodata block (no trailing rodataStake); reading word 3 throws UNSAFE_MEMORY_LOAD -> STOP
        InMemoryRodata mem = wordsMemory(0x11000L, 0x10060L, 0x10080L);
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L),
                List.of(new TextRange(0x10000L, 0x10400L)));

        UnifiedGraph graph = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                null,
                oracle);

        EvaluationResult res = new FiniteSetEvaluator().evaluate(graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertEquals(List.of(0x10060L, 0x10080L), res.targets);
    }
}
