package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class FiniteSetT03FallbackTest {

    private static InMemoryRodata tableMemory(long baseAddr, long... words) {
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
    void exactFirstPreservesSmallFiniteTableWithoutScanningPastExactIndicesWhenLocalGuardPresent() {
        // Table has 4 valid entries, Exact-First index is MULTIEQUAL(0, 1) -> only first 2 targets,
        // even though LocalGuard has upperBound=4.
        InMemoryRodata mem = tableMemory(0x11000L, 0x10060L, 0x10080L, 0x100A0L, 0x100C0L);
        UnifiedGraph graph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 1L),
                        Node.op(2, 4, "MULTIEQUAL", List.of(0, 1)),
                        Node.constant(3, 4, 2L),
                        Node.op(4, 4, "INT_LEFT", List.of(2, 3)),
                        Node.constant(5, 4, 0x11000L),
                        Node.op(6, 4, "INT_ADD", List.of(5, 4)),
                        Node.op(7, 4, "LOAD", List.of(0, 6))),
                new LocalGuard(4, 0x10010L, "BLTU"),
                new OracleContext(
                        0x10020L,
                        0x10000L,
                        0x10200L,
                        List.of(0x11000L, 0x11010L),
                        List.of(new TextRange(0x10000L, 0x10200L))));

        EvaluationResult res = new FiniteSetEvaluator().evaluate(graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertNull(res.reason);
        assertEquals(List.of(0x10060L, 0x10080L), res.targets);
    }

    @Test
    void nonLoadRootsAndUnguardedDynamicLoadsPreserveOriginalRefusal() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();
        LocalGuard guard = new LocalGuard(3, 0x10010L, "BLTU");

        // jr a0 (INPUT) even with LocalGuard -> UNSUPPORTED_INPUT
        UnifiedGraph jrA0 = new UnifiedGraph(
                4, 0, List.of(Node.input(0, 4, "(register, 0x2028, 4)")), guard, null);
        EvaluationResult jrRes = evaluator.evaluate(jrA0, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, jrRes.status);
        assertEquals("UNSUPPORTED_INPUT", jrRes.reason);

        // CALL/INDIRECT/CYCLE/SET_LIMIT/BUDGET on non-LOAD root preserve original refusal
        UnifiedGraph callRoot = new UnifiedGraph(
                4, 0, List.of(Node.op(0, 4, "CALL", List.of())), guard, null);
        assertEquals("UNSUPPORTED_CALL", evaluator.evaluate(callRoot, InMemoryRodata.empty()).reason);

        UnifiedGraph indirectRoot = new UnifiedGraph(
                4, 0, List.of(Node.op(0, 4, "INDIRECT", List.of())), guard, null);
        assertEquals("UNSUPPORTED_INDIRECT", evaluator.evaluate(indirectRoot, InMemoryRodata.empty()).reason);

        UnifiedGraph cycleRoot = new UnifiedGraph(
                4, 0, List.of(Node.op(0, 4, "COPY", List.of(0))), guard, null);
        assertEquals("CYCLE", evaluator.evaluate(cycleRoot, InMemoryRodata.empty()).reason);

        // Unguarded LOAD with dynamic index -> preserves UNSUPPORTED_INPUT (T03 does not scan unguarded)
        InMemoryRodata mem = tableMemory(0x11000L, 0x10060L, 0x10080L, 0x100A0L);
        UnifiedGraph unguarded = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))));
        EvaluationResult unguardedRes = evaluator.evaluate(unguarded, mem);
        assertEquals(EvaluationStatus.REFUSED, unguardedRes.status);
        assertEquals("UNSUPPORTED_INPUT", unguardedRes.reason);
    }

    @Test
    void guardedLoadWithDynamicInputFallsBackAndRecoversSortedRodataTargets() {
        InMemoryRodata mem = tableMemory(0x11000L, 0x100A0L, 0x10060L, 0x10080L, 0x99999L);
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
                new LocalGuard(3, 0x10010L, "BLTU"),
                new OracleContext(
                        0x10020L,
                        0x10000L,
                        0x10100L,
                        List.of(0x11000L, 0x11010L),
                        List.of(new TextRange(0x10000L, 0x10100L))));

        EvaluationResult res = new FiniteSetEvaluator().evaluate(graph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertNull(res.reason);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), res.targets);
    }

    @Test
    void guardedLoadCoversAllFallbackReasonsTransparentWrappersAndMultiequalBranches() {
        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {
                        0x60, 0x00, 0x01, 0x00, // 0x10060
                        (byte) 0x80, 0x00, 0x01, 0x00, // 0x10080
                        (byte) 0xA0, 0x00, 0x01, 0x00  // 0x100A0
                })
                .rodataBlock(0x11040L, new byte[] {
                        (byte) 0xC0, 0x00, 0x01, 0x00  // 0x100C0
                })
                .build();
        LocalGuard guard2 = new LocalGuard(2, 0x10010L, "BGEU");
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L, 0x11008L, 0x11040L, 0x11044L),
                List.of(new TextRange(0x10000L, 0x10200L)));
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // CALL, INDIRECT, CYCLE, SET_LIMIT, BUDGET as dynamic index inside LOAD
        List<List<Node>> fallbackIndexCases = List.of(
                // UNSUPPORTED_CALL
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.op(1, 4, "CALL", List.of()),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.op(7, 4, "COPY", List.of(6)),
                        Node.op(8, 4, "CAST", List.of(7)),
                        Node.op(9, 4, "INT_ZEXT", List.of(8))),
                // UNSUPPORTED_INDIRECT
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.op(1, 4, "INDIRECT", List.of()),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.op(7, 4, "COPY", List.of(6)),
                        Node.op(8, 4, "COPY", List.of(7)),
                        Node.op(9, 4, "COPY", List.of(8))),
                // CYCLE
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.op(1, 4, "COPY", List.of(1)),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.op(7, 4, "COPY", List.of(6)),
                        Node.op(8, 4, "COPY", List.of(7)),
                        Node.op(9, 4, "COPY", List.of(8))));

        for (List<Node> nodes : fallbackIndexCases) {
            EvaluationResult res = evaluator.evaluate(
                    new UnifiedGraph(4, 9, nodes, guard2, oracle), mem);
            assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
            assertEquals(List.of(0x10060L, 0x10080L), res.targets);
        }

        // SET_LIMIT inside index (kPhi=2, 3 constant index candidates -> Exact-First SET_LIMIT -> fallback)
        UnifiedGraph setLimitIdxGraph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 1L),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(0, 1, 2)),
                        Node.constant(4, 4, 2L),
                        Node.op(5, 4, "INT_LEFT", List.of(3, 4)),
                        Node.constant(6, 4, 0x11000L),
                        Node.op(8, 4, "INT_ADD", List.of(6, 5)),
                        Node.op(7, 4, "LOAD", List.of(0, 8))),
                new LocalGuard(3, 0x10010L, "BLTU"),
                null);
        EvaluationResult setLimitFb = new FiniteSetEvaluator(2, 256, 200, 100)
                .evaluate(setLimitIdxGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, setLimitFb.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), setLimitFb.targets);

        // BUDGET inside index (long COPY chain exceeding maxDepth=3 -> fallback recovers)
        UnifiedGraph budgetIdxGraph = new UnifiedGraph(
                4,
                9,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.op(1, 4, "COPY", List.of(0)),
                        Node.op(2, 4, "COPY", List.of(1)),
                        Node.op(3, 4, "COPY", List.of(2)),
                        Node.op(4, 4, "COPY", List.of(3)),
                        Node.constant(5, 4, 2L),
                        Node.op(6, 4, "INT_LEFT", List.of(4, 5)),
                        Node.constant(7, 4, 0x11000L),
                        Node.op(8, 4, "INT_ADD", List.of(7, 6)),
                        Node.op(9, 4, "LOAD", List.of(0, 8))),
                guard2,
                oracle);
        EvaluationResult budgetFb = new FiniteSetEvaluator(8, 256, 200, 3)
                .evaluate(budgetIdxGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, budgetFb.status);
        assertEquals(List.of(0x10060L, 0x10080L), budgetFb.targets);

        // MULTIEQUAL combining Exact-First branch (0x100C0 at 0x11040) + Guarded LOAD branch (0x11000)
        UnifiedGraph mixedPhi = new UnifiedGraph(
                4,
                9,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.constant(7, 4, 0x11040L),
                        Node.op(8, 4, "LOAD", List.of(0, 7)),
                        Node.op(9, 4, "MULTIEQUAL", List.of(6, 8))),
                guard2,
                oracle);
        EvaluationResult mixedRes = evaluator.evaluate(mixedPhi, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, mixedRes.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100C0L), mixedRes.targets);
    }

    @Test
    void refusesUnsafeMemoryLoadForWritableHeapOrParamPointerLoadWithoutRodataBase() {
        InMemoryRodata mem = tableMemory(0x11000L, 0x10060L, 0x10080L);
        LocalGuard guard = new LocalGuard(2, 0x10010L, "BLTU");
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1. Param-pointer LOAD: *(a0)
        UnifiedGraph paramPtrLoad = new UnifiedGraph(
                4,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.op(2, 4, "LOAD", List.of(0, 1))),
                guard,
                null);
        EvaluationResult paramRes = evaluator.evaluate(paramPtrLoad, mem);
        assertEquals(EvaluationStatus.REFUSED, paramRes.status);
        assertEquals("UNSAFE_MEMORY_LOAD", paramRes.reason);

        // 2. Writable .data table pointer: *(0x12000 + idx * 4)
        UnifiedGraph dataTableLoad = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x12000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                guard,
                null);
        assertEquals("UNSAFE_MEMORY_LOAD", evaluator.evaluate(dataTableLoad, mem).reason);

        // 3. Unmapped heap pointer: *(0x30000 + idx * 4)
        UnifiedGraph heapTableLoad = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x30000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                guard,
                null);
        assertEquals("UNSAFE_MEMORY_LOAD", evaluator.evaluate(heapTableLoad, mem).reason);
    }

    @Test
    void handlesNonZeroDispOffsetAuipcAddiSubtreeStridesRodataStopKTableAndDegenerateTable() {
        // 0x11000..0x1101C: 7 words; table A at 0x11008 (pabBase 0x11000 + dispOffset 8),
        // table B at 0x11014 (pabBase 0x11018 - dispOffset 4).
        InMemoryRodata mem = tableMemory(
                0x11000L,
                0x99999L, 0x99999L,
                0x10060L, 0x10080L, 0x100A0L,
                0x100C0L, 0x100E0L);
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1. Non-zero positive dispOffset (+8) via INT_ADD + INT_MULT stride=4 + rodataStop at 0x11014
        UnifiedGraph posDisp = new UnifiedGraph(
                4,
                9,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 4L),
                        Node.op(3, 4, "INT_MULT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.constant(5, 4, 8L),
                        Node.op(6, 4, "INT_ADD", List.of(4, 5)),
                        Node.op(7, 4, "INT_ADD", List.of(6, 3)),
                        Node.op(9, 4, "LOAD", List.of(0, 7))),
                new LocalGuard(6, 0x10010L, "BLTU"),
                new OracleContext(
                        0x10020L,
                        0x10000L,
                        0x10200L,
                        List.of(0x11000L, 0x11014L, 0x1101CL),
                        List.of(new TextRange(0x10000L, 0x10200L))));
        EvaluationResult posRes = evaluator.evaluate(posDisp, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, posRes.status);
        // Stops at rodataStop 0x11014 -> 3 entries (0x11008, 0x1100C, 0x11010)
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), posRes.targets);

        // 2. Non-zero negative dispOffset (-4 via INT_SUB) + auipc/lui+addi (0x10000 + 0x1018 = 0x11018)
        // + PTRADD(..., elem=4) -> effectiveBase = 0x11014
        UnifiedGraph negDispAuipc = new UnifiedGraph(
                4,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x10000L), // auipc/lui part (not .rodata)
                        Node.constant(3, 4, 0x1018L),  // addi part (not .rodata)
                        Node.op(4, 4, "INT_ADD", List.of(2, 3)), // 0x11018 (is .rodata!)
                        Node.constant(5, 4, 4L),
                        Node.op(6, 4, "INT_SUB", List.of(4, 5)), // effectiveBase = 0x11014
                        Node.op(7, 4, "PTRADD", List.of(6, 1, 5)),
                        Node.op(8, 4, "LOAD", List.of(0, 7))),
                new LocalGuard(2, 0x10010L, "BLTU"),
                null);
        EvaluationResult negRes = evaluator.evaluate(negDispAuipc, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, negRes.status);
        assertEquals(List.of(0x100C0L, 0x100E0L), negRes.targets);

        // 3. Default stride = loadNode.size (no shift/mult) + min(upperBound, kTable) cap
        UnifiedGraph defaultStrideGraph = new UnifiedGraph(
                4,
                5,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11008L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(5, 4, "LOAD", List.of(0, 3))),
                new LocalGuard(10, 0x10010L, "BLTU"),
                null);
        EvaluationResult capRes = new FiniteSetEvaluator(8, 3, 200, 100)
                .evaluate(defaultStrideGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, capRes.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), capRes.targets);

        // 4. upperBound == 0 -> EMPTY_OR_DEGENERATE_TABLE
        UnifiedGraph zeroGuardGraph = new UnifiedGraph(
                4, 5, defaultStrideGraph.nodes, new LocalGuard(0, 0x10010L, "BLTU"), null);
        EvaluationResult emptyRes = evaluator.evaluate(zeroGuardGraph, mem);
        assertEquals(EvaluationStatus.REFUSED, emptyRes.status);
        assertEquals("EMPTY_OR_DEGENERATE_TABLE", emptyRes.reason);
    }

    @Test
    void enforcesOracleInvalidTableTargetAndCrossFunctionTargetUnderLocalGuard() {
        InMemoryRodata memBadAlign = tableMemory(0x11000L, 0x10060L, 0x10062L);
        InMemoryRodata memOutsideText = tableMemory(0x11000L, 0x10060L, 0x20080L);
        InMemoryRodata memCrossFuncLow = tableMemory(0x11000L, 0x10060L, 0x10010L);
        InMemoryRodata memCrossFuncHigh = tableMemory(0x11000L, 0x10060L, 0x10104L);

        List<Node> nodes = List.of(
                Node.constant(0, 4, 0L),
                Node.input(1, 4, "(register, 0x2028, 4)"),
                Node.constant(2, 4, 2L),
                Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                Node.constant(4, 4, 0x11000L),
                Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                Node.op(6, 4, "LOAD", List.of(0, 5)));
        LocalGuard guard = new LocalGuard(2, 0x10050L, "BLTU");
        OracleContext oracle = new OracleContext(
                0x10058L,
                0x10040L,
                0x10100L,
                List.of(0x11000L, 0x11008L),
                List.of(new TextRange(0x10000L, 0x10200L)));
        UnifiedGraph rv32iGraph = new UnifiedGraph(4, 6, nodes, guard, oracle);
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // Unaligned to alignment=4 -> INVALID_TABLE_TARGET (passes under alignment=2)
        EvaluationResult unalignedRes = evaluator.evaluate(rv32iGraph, memBadAlign);
        assertEquals(EvaluationStatus.REFUSED, unalignedRes.status);
        assertEquals("INVALID_TABLE_TARGET", unalignedRes.reason);

        UnifiedGraph rv32cGraph = new UnifiedGraph(2, 6, nodes, guard, oracle);
        assertEquals(List.of(0x10060L, 0x10062L), evaluator.evaluate(rv32cGraph, memBadAlign).targets);

        // Outside validTextRanges -> INVALID_TABLE_TARGET
        EvaluationResult outsideTextRes = evaluator.evaluate(rv32iGraph, memOutsideText);
        assertEquals(EvaluationStatus.REFUSED, outsideTextRes.status);
        assertEquals("INVALID_TABLE_TARGET", outsideTextRes.reason);

        // Outside [prevFuncEntry, nextFuncEntry) -> CROSS_FUNCTION_TARGET
        assertEquals("CROSS_FUNCTION_TARGET", evaluator.evaluate(rv32iGraph, memCrossFuncLow).reason);
        assertEquals("CROSS_FUNCTION_TARGET", evaluator.evaluate(rv32iGraph, memCrossFuncHigh).reason);
    }

    @Test
    void handlesCyclicMultiequalInPointerIndexWithRodataBaseAndRefusesCyclicPointerWithoutRodataBase() {
        InMemoryRodata mem = tableMemory(0x11000L, 0x10060L, 0x10080L, 0x100A0L);
        LocalGuard guard = new LocalGuard(3, 0x10010L, "BLTU");
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1. INT_ADD(0x11000, cyclic_phi) where cyclic_phi = MULTIEQUAL(0, INT_ADD(cyclic_phi, 4))
        // No INT_LEFT -> stride defaults to loadNode.size (4).
        UnifiedGraph cyclicIdxGraph = new UnifiedGraph(
                4,
                6,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 4L),
                        Node.op(2, 4, "MULTIEQUAL", List.of(0, 3)),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 2)),
                        Node.op(6, 4, "LOAD", List.of(0, 5))),
                guard,
                null);
        EvaluationResult ok = evaluator.evaluate(cyclicIdxGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ok.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), ok.targets);

        // 2. Cyclic MULTIEQUAL as the pointer itself without an outer .rodata pabBase -> UNSAFE_MEMORY_LOAD
        UnifiedGraph cyclicPtrOnly = new UnifiedGraph(
                4,
                4,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11000L),
                        Node.constant(2, 4, 4L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 5)),
                        Node.op(5, 4, "INT_ADD", List.of(3, 2)),
                        Node.op(4, 4, "LOAD", List.of(0, 3))),
                guard,
                null);
        EvaluationResult unsafe = evaluator.evaluate(cyclicPtrOnly, mem);
        assertEquals(EvaluationStatus.REFUSED, unsafe.status);
        assertEquals("UNSAFE_MEMORY_LOAD", unsafe.reason);
    }
}
