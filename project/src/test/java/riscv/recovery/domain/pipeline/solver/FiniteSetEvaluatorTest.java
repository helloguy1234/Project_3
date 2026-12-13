package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class FiniteSetEvaluatorTest {

    @Test
    void evaluatesConstantsCopyCastZextMultiequalIntAddAndEnforcesSetLimit() {
        UnifiedGraph graph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0x10000L),
                        Node.op(1, 4, "COPY", List.of(0)),
                        Node.op(2, 4, "CAST", List.of(1)),
                        Node.constant(3, 2, 0x0004L),
                        Node.op(4, 4, "INT_ZEXT", List.of(3)),
                        Node.op(5, 4, "MULTIEQUAL", List.of(2, 4)),
                        Node.constant(6, 4, 0x10004L),
                        Node.op(7, 4, "INT_ADD", List.of(5, 6))));

        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();
        EvaluationResult result = evaluator.evaluate(graph, InMemoryRodata.empty());

        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, result.status);
        assertNull(result.reason);
        assertEquals(List.of(0x10008L, 0x20004L), result.targets);
        assertEquals("[0x10008, 0x20004]", result.formatTargets());

        FiniteSetEvaluator tight = new FiniteSetEvaluator(1, 200, 100);
        EvaluationResult limited = tight.evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, limited.status);
        assertEquals("SET_LIMIT", limited.reason);
        assertEquals(List.of(), limited.targets);
    }

    @Test
    void refusesUnsupportedInputCycleBudgetEmptyProofAndUnsupportedOp() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // UNSUPPORTED_INPUT (non-RAM register input)
        UnifiedGraph inputGraph = new UnifiedGraph(
                4, 0, List.of(Node.input(0, 4, "(register, 0x2014, 4)")));
        EvaluationResult inputRes = evaluator.evaluate(inputGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, inputRes.status);
        assertEquals("UNSUPPORTED_INPUT", inputRes.reason);

        // CYCLE
        UnifiedGraph cycleGraph = new UnifiedGraph(
                4, 0, List.of(Node.op(0, 4, "COPY", List.of(0))));
        EvaluationResult cycleRes = evaluator.evaluate(cycleGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, cycleRes.status);
        assertEquals("CYCLE", cycleRes.reason);

        // BUDGET via visit limit
        UnifiedGraph chainGraph = new UnifiedGraph(
                4,
                2,
                List.of(
                        Node.constant(0, 4, 0x10000L),
                        Node.op(1, 4, "COPY", List.of(0)),
                        Node.op(2, 4, "COPY", List.of(1))));
        EvaluationResult visitBudgetRes = new FiniteSetEvaluator(8, 2, 100)
                .evaluate(chainGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, visitBudgetRes.status);
        assertEquals("BUDGET", visitBudgetRes.reason);

        // BUDGET via maxDepth
        EvaluationResult depthBudgetRes = new FiniteSetEvaluator(8, 200, 1)
                .evaluate(chainGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, depthBudgetRes.status);
        assertEquals("BUDGET", depthBudgetRes.reason);

        // EMPTY_NO_REACHABILITY_PROOF (empty MULTIEQUAL)
        UnifiedGraph emptyPhiGraph = new UnifiedGraph(
                4, 0, List.of(Node.op(0, 4, "MULTIEQUAL", List.of())));
        EvaluationResult emptyRes = evaluator.evaluate(emptyPhiGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, emptyRes.status);
        assertEquals("EMPTY_NO_REACHABILITY_PROOF", emptyRes.reason);

        // UNSUPPORTED_<OP> (checked before recursing into inputs)
        UnifiedGraph unsupportedOpGraph = new UnifiedGraph(
                4,
                1,
                List.of(
                        Node.input(0, 4, "(register, 0x2014, 4)"),
                        Node.op(1, 4, "FLOAT_ADD", List.of(0))));
        EvaluationResult opRes = evaluator.evaluate(unsupportedOpGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, opRes.status);
        assertEquals("UNSUPPORTED_FLOAT_ADD", opRes.reason);
    }

    @Test
    void evaluatesArithmeticBitwiseShiftComparisonAndPointerOps() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // INT_SEXT (-4 from 1-byte 0xfc -> 0xfffffffc) + PTRADD(0x10080, -4, 4) -> 0x10070
        // PTRSUB(0x10070, 0x10) -> 0x10080
        // INT_SUB(0x10080, 0x20) -> 0x10060
        UnifiedGraph ptrGraph = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 1, 0xFCL),
                        Node.op(1, 4, "INT_SEXT", List.of(0)),
                        Node.constant(2, 4, 0x10080L),
                        Node.constant(3, 4, 4L),
                        Node.op(4, 4, "PTRADD", List.of(2, 1, 3)),
                        Node.constant(5, 4, 0x10L),
                        Node.op(6, 4, "PTRSUB", List.of(4, 5)),
                        Node.op(7, 4, "INT_SUB", List.of(6, 5))));
        // 0x10080 + (-4)*4 = 0x10070; + 0x10 = 0x10080; - 0x10 = 0x10070
        assertEquals(
                List.of(0x10070L),
                evaluator.evaluate(ptrGraph, InMemoryRodata.empty()).targets);

        // Bitwise: INT_AND, INT_OR, INT_XOR, INT_MULT
        // (0xF0 & 0x3C) = 0x30; (0x30 | 0x04) = 0x34; (0x34 ^ 0x10) = 0x24; 0x24 * 1 = 0x24 + 0x10000 = 0x10024
        UnifiedGraph bitwiseGraph = new UnifiedGraph(
                4,
                10,
                List.of(
                        Node.constant(0, 4, 0xF0L),
                        Node.constant(1, 4, 0x3CL),
                        Node.op(2, 4, "INT_AND", List.of(0, 1)),
                        Node.constant(3, 4, 0x04L),
                        Node.op(4, 4, "INT_OR", List.of(2, 3)),
                        Node.constant(5, 4, 0x10L),
                        Node.op(6, 4, "INT_XOR", List.of(4, 5)),
                        Node.constant(7, 4, 1L),
                        Node.op(8, 4, "INT_MULT", List.of(6, 7)),
                        Node.constant(9, 4, 0x10000L),
                        Node.op(10, 4, "INT_ADD", List.of(9, 8))));
        assertEquals(
                List.of(0x10024L),
                evaluator.evaluate(bitwiseGraph, InMemoryRodata.empty()).targets);

        // Shifts:
        // INT_LEFT(1, 2) = 4; INT_LEFT(1, 32) = 0 (width=32 -> b >= width -> 0)
        // INT_RIGHT(0x80000000L, 29) = 4; INT_RIGHT(0x80000000L, 32) = 0
        // INT_SRIGHT(0xFFFFFFF0L (-16), 2) = 0xFFFFFFFCL (-4) -> + 0x10080 = 0x1007C
        UnifiedGraph shiftGraph = new UnifiedGraph(
                4,
                14,
                List.of(
                        Node.constant(0, 4, 1L),
                        Node.constant(1, 4, 2L),
                        Node.constant(2, 4, 32L),
                        Node.op(3, 4, "INT_LEFT", List.of(0, 1)),   // 4
                        Node.op(4, 4, "INT_LEFT", List.of(0, 2)),   // 0
                        Node.constant(5, 4, 0x80000000L),
                        Node.constant(6, 4, 29L),
                        Node.op(7, 4, "INT_RIGHT", List.of(5, 6)),  // 4
                        Node.op(8, 4, "INT_RIGHT", List.of(5, 2)),  // 0
                        Node.constant(9, 4, 0xFFFFFFF0L),
                        Node.op(10, 4, "INT_SRIGHT", List.of(9, 1)), // -4 (0xFFFFFFFC)
                        Node.op(11, 4, "MULTIEQUAL", List.of(3, 4, 7, 8, 10)), // {0, 4, -4}
                        Node.constant(12, 4, 0x10080L),
                        Node.op(14, 4, "INT_ADD", List.of(12, 11))));
        assertEquals(
                List.of(0x1007CL, 0x10080L, 0x10084L),
                evaluator.evaluate(shiftGraph, InMemoryRodata.empty()).targets);

        // Comparisons: INT_EQUAL and INT_NOTEQUAL
        // phi(0, 1) != 0 -> {0, 1}; (phi(0, 1) == 1) -> {0, 1}; sum * 4 + 0x10060 -> {0x10060, 0x10068}
        UnifiedGraph cmpGraph = new UnifiedGraph(
                4,
                9,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 1L),
                        Node.op(2, 4, "MULTIEQUAL", List.of(0, 1)),
                        Node.op(3, 1, "INT_NOTEQUAL", List.of(2, 0)), // 0!=0->0, 1!=0->1
                        Node.op(4, 1, "INT_EQUAL", List.of(2, 1)),    // 0==1->0, 1==1->1
                        Node.op(5, 4, "INT_ZEXT", List.of(3)),
                        Node.op(6, 4, "INT_ZEXT", List.of(4)),
                        Node.op(7, 4, "INT_ADD", List.of(5, 6)),      // {0, 1, 2}
                        Node.constant(8, 4, 4L),
                        Node.op(10, 4, "INT_MULT", List.of(7, 8)),
                        Node.constant(11, 4, 0x10060L),
                        Node.op(9, 4, "INT_ADD", List.of(11, 10))));
        assertEquals(
                List.of(0x10060L, 0x10064L, 0x10068L),
                evaluator.evaluate(cmpGraph, InMemoryRodata.empty()).targets);
    }

    @Test
    void evaluatesSubpieceExtractionAndOutOfRangeOffset() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // Low byte (offset=0, size=1) of {0x12345678, 0x1234567C} -> {0x78, 0x7C}
        // High halfword (offset=2, size=2) of 0x12345678 -> 0x1234
        // Out-of-range offset=8 (8*8 >= 64) -> 0
        // Combine: (0x10000 + {0x78, 0x7C}) and (0x10000 + (0x1234 & 0x1234) - 0x1234 + 0)
        UnifiedGraph graph = new UnifiedGraph(
                4,
                13,
                List.of(
                        Node.constant(0, 4, 0x12345678L),
                        Node.constant(1, 4, 0x1234567CL),
                        Node.op(2, 4, "MULTIEQUAL", List.of(0, 1)),
                        Node.constant(3, 4, 0L),
                        Node.op(4, 1, "SUBPIECE", List.of(2, 3)),      // {0x78, 0x7C}
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 2L),
                        Node.op(7, 2, "SUBPIECE", List.of(0, 6)),      // 0x1234
                        Node.constant(8, 4, 8L),
                        Node.op(9, 4, "SUBPIECE", List.of(0, 8)),      // 0
                        Node.op(10, 4, "INT_ZEXT", List.of(7)),
                        Node.constant(11, 4, 0x10000L),
                        Node.op(12, 4, "INT_ADD", List.of(11, 5)),     // {0x10078, 0x1007C}
                        Node.op(14, 4, "INT_ADD", List.of(12, 9)),
                        Node.constant(15, 4, 0x1234L),
                        Node.op(16, 4, "INT_SUB", List.of(10, 15)),    // 0
                        Node.op(13, 4, "INT_ADD", List.of(14, 16))));

        EvaluationResult res = evaluator.evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res.status);
        assertEquals(List.of(0x10078L, 0x1007CL), res.targets);

        EvaluationResult limited = new FiniteSetEvaluator(1, 200, 100)
                .evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, limited.status);
        assertEquals("SET_LIMIT", limited.reason);
    }

    @Test
    void evaluatesLoadAndRamInputAgainstRodataMemoryAndEnforcesSafetyAndAlignment() {
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1. LOAD from .rodata block (little-endian bytes) and word map
        byte[] rodataBytes = new byte[] {
                0x60, 0x00, 0x01, 0x00, // 0x10060
                (byte) 0x80, 0x00, 0x01, 0x00 // 0x10080
        };
        InMemoryRodata memory = InMemoryRodata.builder()
                .rodataBlock(0x11000L, rodataBytes)
                .word(0x11020L, 0x100A0L)
                .writableRange(0x12000L, 0x13000L)
                .build();

        UnifiedGraph loadGraph = new UnifiedGraph(
                4,
                4,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11000L),
                        Node.constant(2, 4, 0x11004L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 2)),
                        Node.op(4, 4, "LOAD", List.of(0, 3))));
        EvaluationResult loadRes = evaluator.evaluate(loadGraph, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, loadRes.status);
        assertEquals(List.of(0x10060L, 0x10080L), loadRes.targets);

        // LOAD with k=1 -> SET_LIMIT
        EvaluationResult loadLimitRes = new FiniteSetEvaluator(1, 200, 100).evaluate(loadGraph, memory);
        assertEquals(EvaluationStatus.REFUSED, loadLimitRes.status);
        assertEquals("SET_LIMIT", loadLimitRes.reason);

        // 2. (ram, addr, size) INPUT node from .rodata
        UnifiedGraph ramInputGraph = new UnifiedGraph(
                4,
                0,
                List.of(Node.input(0, 4, "(ram, 0x11020, 4)")));
        EvaluationResult ramRes = evaluator.evaluate(ramInputGraph, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ramRes.status);
        assertEquals(List.of(0x100A0L), ramRes.targets);

        // 3. UNSAFE_MEMORY_LOAD on writable range and unmapped address
        UnifiedGraph writableLoad = new UnifiedGraph(
                4,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x12000L),
                        Node.op(2, 4, "LOAD", List.of(0, 1))));
        EvaluationResult writableRes = evaluator.evaluate(writableLoad, memory);
        assertEquals(EvaluationStatus.REFUSED, writableRes.status);
        assertEquals("UNSAFE_MEMORY_LOAD", writableRes.reason);

        UnifiedGraph unmappedInput = new UnifiedGraph(
                4,
                0,
                List.of(Node.input(0, 4, "(ram, 0x14000, 4)")));
        EvaluationResult unmappedRes = evaluator.evaluate(unmappedInput, memory);
        assertEquals(EvaluationStatus.REFUSED, unmappedRes.status);
        assertEquals("UNSAFE_MEMORY_LOAD", unmappedRes.reason);

        // 4. RV32_ALIGNMENT: 0x10062 passes under alignment=2 (RV32C), fails under alignment=4 (RV32I)
        UnifiedGraph rvcTargetGraph = new UnifiedGraph(
                2,
                2,
                List.of(
                        Node.constant(0, 4, 0x10060L),
                        Node.constant(1, 4, 2L),
                        Node.op(2, 4, "INT_ADD", List.of(0, 1))));
        EvaluationResult rvcOk = evaluator.evaluate(rvcTargetGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, rvcOk.status);
        assertEquals(List.of(0x10062L), rvcOk.targets);

        UnifiedGraph rv32iTargetGraph = new UnifiedGraph(4, 2, rvcTargetGraph.nodes);
        EvaluationResult rv32iBad = evaluator.evaluate(rv32iTargetGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, rv32iBad.status);
        assertEquals("RV32_ALIGNMENT", rv32iBad.reason);

        // Unaligned LOAD address 0x11001 fails RV32_ALIGNMENT even for alignment=2
        UnifiedGraph unalignedLoad = new UnifiedGraph(
                2,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11001L),
                        Node.op(2, 4, "LOAD", List.of(0, 1))));
        EvaluationResult unalignedLoadRes = evaluator.evaluate(unalignedLoad, memory);
        assertEquals(EvaluationStatus.REFUSED, unalignedLoadRes.status);
        assertEquals("RV32_ALIGNMENT", unalignedLoadRes.reason);
    }
}
