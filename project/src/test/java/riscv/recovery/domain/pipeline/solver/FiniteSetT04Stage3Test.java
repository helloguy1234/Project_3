package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.port.RodataMemory;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class FiniteSetT04Stage3Test {

    private static final class CountingRodataMemory implements RodataMemory {
        private final RodataMemory delegate;
        final AtomicInteger readEntryCalls = new AtomicInteger();
        final AtomicInteger readWordCalls = new AtomicInteger();
        final AtomicInteger isRodataCalls = new AtomicInteger();

        CountingRodataMemory(RodataMemory delegate) {
            this.delegate = delegate;
        }

        @Override
        public long readEntry(long addr, int size) {
            readEntryCalls.incrementAndGet();
            return delegate.readEntry(addr, size);
        }

        @Override
        public boolean isRodataAddr(long addr) {
            isRodataCalls.incrementAndGet();
            return delegate.isRodataAddr(addr);
        }

        @Override
        public long readWord(long addr, int alignment) {
            readWordCalls.incrementAndGet();
            return delegate.readWord(addr, alignment);
        }
    }

    @Test
    void recoversClass0Relative1B2BAnd4BTablesWithSextPabAnchorAndScaledZext() {
        ByteBuffer buf2B = ByteBuffer.allocate(6).order(ByteOrder.LITTLE_ENDIAN);
        buf2B.putShort((short) -0xFA0);
        buf2B.putShort((short) -0xF80);
        buf2B.putShort((short) -0xF60);

        ByteBuffer buf4B = ByteBuffer.allocate(12).order(ByteOrder.LITTLE_ENDIAN);
        buf4B.putInt(0x10);
        buf4B.putInt(0x30);
        buf4B.putInt(-0x10);

        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x100C0L, new byte[] {(byte) 0xA0, (byte) 0xC0, (byte) 0xE0})
                .rodataBlock(0x11000L, buf2B.array())
                .rodataBlock(0x11020L, buf4B.array())
                .rodataBlock(0x11040L, new byte[] {0x00, 0x10, 0x20})
                .writableRange(0x12000L, 0x13000L)
                .build();

        LocalGuard guard3 = new LocalGuard(3, 0x10010L, "BLTU");
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x100C0L, 0x100C3L, 0x11000L, 0x11006L, 0x11020L, 0x1102CL, 0x11040L, 0x11043L),
                List.of(new TextRange(0x10000L, 0x10200L)));
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1) 1B Class-0 with pabBase 0x100C0 reused as Stage-3 anchor + negative INT_SEXT
        UnifiedGraph graph1B = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x100C0L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_SEXT", List.of(4)),
                        Node.op(6, 4, "COPY", List.of(5)),
                        Node.op(7, 4, "INT_ADD", List.of(2, 6))),
                guard3,
                oracle);
        EvaluationResult res1B = evaluator.evaluate(graph1B, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res1B.status);
        assertNull(res1B.reason);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), res1B.targets);

        // 2) 2B Class-0 with pabBase 0x11000 reused as Stage-3 anchor + negative INT_SEXT
        UnifiedGraph graph2B = new UnifiedGraph(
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
                        Node.op(8, 4, "INT_ADD", List.of(7, 4))),
                guard3,
                oracle);
        EvaluationResult res2B = evaluator.evaluate(graph2B, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res2B.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), res2B.targets);

        // 3) 4B Class-0 with anchor 0x10050 + signed 4B offset
        UnifiedGraph graph4B = new UnifiedGraph(
                4,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11020L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.constant(7, 4, 0x10050L),
                        Node.op(8, 4, "INT_ADD", List.of(7, 6))),
                guard3,
                oracle);
        EvaluationResult res4B = evaluator.evaluate(graph4B, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res4B.status);
        assertEquals(List.of(0x10040L, 0x10060L, 0x10080L), res4B.targets);

        // 4) 1B unsigned INT_ZEXT + INT_LEFT(1) scaled offset + PTRSUB anchor 0x10060
        UnifiedGraph graphScaled = new UnifiedGraph(
                4,
                9,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11040L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 1L),
                        Node.op(7, 4, "INT_LEFT", List.of(5, 6)),
                        Node.constant(8, 4, 0x10060L),
                        Node.op(9, 4, "PTRSUB", List.of(8, 7))),
                guard3,
                oracle);
        EvaluationResult resScaled = evaluator.evaluate(graphScaled, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, resScaled.status);
        assertEquals(List.of(0x10060L, 0x10080L, 0x100A0L), resScaled.targets);
    }

    @Test
    void supportsStage3IntSubIntMultSubpieceCastAndPtraddInBothDynamicPositions() {
        // 4B words at 0x11000: 0x00001000, 0x00002000 (byte 1 via SUBPIECE(1) = {0x10, 0x20})
        // 1B bytes at 0x11020: 0x04, 0x08
        ByteBuffer buf4B = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN);
        buf4B.putInt(0x00001000);
        buf4B.putInt(0x00002000);
        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, buf4B.array())
                .rodataBlock(0x11020L, new byte[] {0x04, 0x08})
                .build();
        LocalGuard guard2 = new LocalGuard(2, 0x10010L, "BLTU");
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1) SUBPIECE(LOAD4B, 1) -> 1B -> INT_ZEXT -> 2 * expr (const * expr) -> PTRADD(0x10060, ..., 2)
        //    raw {0x1000, 0x2000} -> byte1 {0x10, 0x20} -> *2 {0x20, 0x40} -> 0x10060 + {0x20, 0x40}*2 = {0x100A0, 0x100E0}
        UnifiedGraph subpieceMultPtradd = new UnifiedGraph(
                4,
                12,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 2L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, 0x11000L),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 4, "LOAD", List.of(0, 5)),
                        Node.constant(7, 4, 1L),
                        Node.op(8, 1, "SUBPIECE", List.of(6, 7)),
                        Node.op(9, 4, "INT_ZEXT", List.of(8)),
                        Node.op(10, 4, "INT_MULT", List.of(2, 9)),
                        Node.constant(11, 4, 0x10060L),
                        Node.op(12, 4, "PTRADD", List.of(11, 10, 2))),
                guard2,
                null);
        EvaluationResult res1 = evaluator.evaluate(subpieceMultPtradd, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res1.status);
        assertEquals(List.of(0x100A0L, 0x100E0L), res1.targets);

        // 2) INT_SUB both forms + CAST + PTRADD(dynBase, constIdx, constElem)
        //    LOAD1B({4, 8}) -> INT_ZEXT -> INT_MULT(expr, 4) -> {16, 32}
        //    -> INT_SUB(0x100A0, expr) -> {0x10090, 0x10080}
        //    -> PTRADD(expr, 2, 4) -> {0x10098, 0x10088}
        //    -> INT_SUB(expr, 8) -> {0x10090, 0x10080}
        UnifiedGraph subAndPtraddBase = new UnifiedGraph(
                4,
                13,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11020L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "CAST", List.of(4)),
                        Node.constant(6, 4, 4L),
                        Node.op(7, 4, "INT_MULT", List.of(5, 6)),
                        Node.constant(8, 4, 0x100A0L),
                        Node.op(9, 4, "INT_SUB", List.of(8, 7)),
                        Node.constant(10, 4, 2L),
                        Node.op(11, 4, "PTRADD", List.of(9, 10, 6)),
                        Node.constant(12, 4, 8L),
                        Node.op(13, 4, "INT_SUB", List.of(11, 12))),
                guard2,
                null);
        EvaluationResult res2 = evaluator.evaluate(subAndPtraddBase, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res2.status);
        assertEquals(List.of(0x10080L, 0x10090L), res2.targets);
    }

    @Test
    void supportsMultiAnchorConstantSetAndEnforcesMultiAnchorSetLimit() {
        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {0x00, 0x04, 0x08, 0x0C})
                .build();
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L, 0x11004L),
                List.of(new TextRange(0x10000L, 0x10200L)));

        // Anchor set {0x10040, 0x10100} (A = 2) + 2 entries {0x00, 0x04} -> 4 targets
        List<Node> nodes = List.of(
                Node.constant(0, 4, 0L),
                Node.input(1, 4, "(register, 0x2028, 4)"),
                Node.constant(2, 4, 0x11000L),
                Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                Node.op(4, 1, "LOAD", List.of(0, 3)),
                Node.op(5, 4, "INT_ZEXT", List.of(4)),
                Node.constant(6, 4, 0x10040L),
                Node.constant(7, 4, 0x10100L),
                Node.op(8, 4, "MULTIEQUAL", List.of(6, 7)),
                Node.op(9, 4, "INT_ADD", List.of(8, 5)));

        UnifiedGraph okGraph = new UnifiedGraph(4, 9, nodes, new LocalGuard(2, 0x10010L, "BLTU"), oracle);
        EvaluationResult ok = new FiniteSetEvaluator().evaluate(okGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ok.status);
        assertEquals(List.of(0x10040L, 0x10044L, 0x10100L, 0x10104L), ok.targets);

        // Multi-anchor bound: maxEntries=4, A=2 -> 4 * 2 = 8 > kTable=6 -> SET_LIMIT (with 0 table reads)
        CountingRodataMemory counting = new CountingRodataMemory(mem);
        UnifiedGraph boundExceeded = new UnifiedGraph(
                4, 9, nodes, new LocalGuard(4, 0x10010L, "BLTU"), oracle);
        EvaluationResult limited = new FiniteSetEvaluator(8, 6, 200, 100).evaluate(boundExceeded, counting);
        assertEquals(EvaluationStatus.REFUSED, limited.status);
        assertEquals("SET_LIMIT", limited.reason);
        assertEquals(0, counting.readEntryCalls.get());
        assertEquals(0, counting.readWordCalls.get());
    }

    @Test
    void mergesIndependentStage3TablesInMultiequalAndEnforcesKTableAndPreservesT9SetLimit() {
        // Table 1 (1B, 5 entries at 0x11000): offsets {0x00, 0x04, 0x08, 0x0C, 0x10} + 0x10040 -> 0x10040..0x10050
        // Table 2 (2B, 5 entries at 0x11020): offsets {-0x100, -0xFC, -0xF8, -0xF4, -0xF0} + 0x10180 -> 0x10080..0x10090
        // Total merged = 10 targets (> kPhi=8, <= kTable=256)
        ByteBuffer buf2B = ByteBuffer.allocate(10).order(ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < 5; i++) {
            buf2B.putShort((short) (-0x100 + i * 4));
        }
        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {0x00, 0x04, 0x08, 0x0C, 0x10})
                .rodataBlock(0x11020L, buf2B.array())
                .build();
        LocalGuard guard5 = new LocalGuard(5, 0x10010L, "BLTU");
        OracleContext oracle = new OracleContext(
                0x10020L,
                0x10000L,
                0x10200L,
                List.of(0x11000L, 0x11005L, 0x11020L, 0x1102AL),
                List.of(new TextRange(0x10000L, 0x10200L)));

        UnifiedGraph mergedGraph = new UnifiedGraph(
                4,
                16,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11000L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 0x10040L),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5)),

                        Node.constant(8, 4, 1L),
                        Node.op(9, 4, "INT_LEFT", List.of(1, 8)),
                        Node.constant(10, 4, 0x11020L),
                        Node.op(11, 4, "INT_ADD", List.of(10, 9)),
                        Node.op(12, 2, "LOAD", List.of(0, 11)),
                        Node.op(13, 4, "INT_SEXT", List.of(12)),
                        Node.constant(14, 4, 0x10180L),
                        Node.op(15, 4, "INT_ADD", List.of(14, 13)),

                        Node.op(16, 4, "MULTIEQUAL", List.of(7, 15))),
                guard5,
                oracle);
        EvaluationResult ok = new FiniteSetEvaluator().evaluate(mergedGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ok.status);
        assertEquals(
                List.of(
                        0x10040L, 0x10044L, 0x10048L, 0x1004CL, 0x10050L,
                        0x10080L, 0x10084L, 0x10088L, 0x1008CL, 0x10090L),
                ok.targets);

        // Total merged > kTable (9) -> SET_LIMIT
        EvaluationResult overTable = new FiniteSetEvaluator(8, 9, 200, 100).evaluate(mergedGraph, mem);
        assertEquals(EvaluationStatus.REFUSED, overTable.status);
        assertEquals("SET_LIMIT", overTable.reason);

        // T9_set_limit (9 constant branches in MULTIEQUAL, NO .rodata table) even with LocalGuard -> SET_LIMIT
        List<Node> t9Nodes = new ArrayList<>();
        List<Integer> t9Inputs = new ArrayList<>();
        for (int i = 0; i < 9; i++) {
            t9Nodes.add(Node.constant(i, 4, 0x10040L + i * 4L));
            t9Inputs.add(i);
        }
        t9Nodes.add(Node.op(9, 4, "MULTIEQUAL", t9Inputs));
        UnifiedGraph t9WithGuard = new UnifiedGraph(4, 9, t9Nodes, guard5, oracle);
        EvaluationResult t9Res = new FiniteSetEvaluator().evaluate(t9WithGuard, mem);
        assertEquals(EvaluationStatus.REFUSED, t9Res.status);
        assertEquals("SET_LIMIT", t9Res.reason);
    }

    @Test
    void refusesMultiDynamicUnknownsImmediatelyWithZeroRodataReadsAndRefusesUnsupportedOps() {
        InMemoryRodata baseMem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {0x04, 0x08, 0x0C, 0x10})
                .rodataBlock(0x11020L, new byte[] {0x14, 0x18, 0x1C, 0x20})
                .build();
        LocalGuard guard = new LocalGuard(4, 0x10010L, "BLTU");
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1) INT_ADD(unknownReg, LOAD(ptr)) -> STAGE3_MULTI_DYNAMIC with 0 table reads
        CountingRodataMemory mem1 = new CountingRodataMemory(baseMem);
        UnifiedGraph regPlusLoad = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11000L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.input(6, 4, "(register, 0x202c, 4)"),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5))),
                guard,
                null);
        EvaluationResult res1 = evaluator.evaluate(regPlusLoad, mem1);
        assertEquals(EvaluationStatus.REFUSED, res1.status);
        assertEquals("STAGE3_MULTI_DYNAMIC", res1.reason);
        assertEquals(0, mem1.readEntryCalls.get());
        assertEquals(0, mem1.readWordCalls.get());

        // 2) INT_ADD(LOAD(ptr1), LOAD(ptr2)) -> STAGE3_MULTI_DYNAMIC with 0 table reads
        CountingRodataMemory mem2 = new CountingRodataMemory(baseMem);
        UnifiedGraph loadPlusLoad = new UnifiedGraph(
                4,
                11,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11000L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.input(6, 4, "(register, 0x202c, 4)"),
                        Node.constant(7, 4, 0x11020L),
                        Node.op(8, 4, "INT_ADD", List.of(7, 6)),
                        Node.op(9, 1, "LOAD", List.of(0, 8)),
                        Node.op(10, 4, "INT_ZEXT", List.of(9)),
                        Node.op(11, 4, "INT_ADD", List.of(5, 10))),
                guard,
                null);
        EvaluationResult res2 = evaluator.evaluate(loadPlusLoad, mem2);
        assertEquals(EvaluationStatus.REFUSED, res2.status);
        assertEquals("STAGE3_MULTI_DYNAMIC", res2.reason);
        assertEquals(0, mem2.readEntryCalls.get());
        assertEquals(0, mem2.readWordCalls.get());

        // 3) Unsupported op above LOAD (INT_XOR(0x10, LOAD(ptr))) -> Sound Refusal with 0 table reads
        CountingRodataMemory mem3 = new CountingRodataMemory(baseMem);
        UnifiedGraph xorLoad = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 0x11000L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 0x10L),
                        Node.op(7, 4, "INT_XOR", List.of(6, 5))),
                guard,
                null);
        EvaluationResult res3 = evaluator.evaluate(xorLoad, mem3);
        assertEquals(EvaluationStatus.REFUSED, res3.status);
        assertEquals("UNSUPPORTED_INPUT", res3.reason);
        assertEquals(0, mem3.readEntryCalls.get());
        assertEquals(0, mem3.readWordCalls.get());
    }

    @Test
    void validatesProjectedClass0TargetsDuringScanAndPreservesUnguardedRefusal() {
        // Anchor 0x10080 + INT_SEXT(1B entry)
        // - valid: -0x20 (0xE0) -> 0x10060
        // - unaligned (for alignment=4): 0x02 -> 0x10082 -> INVALID_TABLE_TARGET
        // - outside .text: -0x90 (0x70 = +0x70 -> 0x100F0 ok; wait: +0x7F -> 0x100FF; use 2B for large offset!)
        ByteBuffer badAlignBuf = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN);
        badAlignBuf.putShort((short) -0x20); // 0x10060
        badAlignBuf.putShort((short) 0x02);  // 0x10082 (unaligned under 4, valid under 2)

        ByteBuffer outsideTextBuf = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN);
        outsideTextBuf.putShort((short) -0x20); // 0x10060
        outsideTextBuf.putShort((short) 0x200); // 0x10280 (outside .text [0x10000, 0x10200))

        ByteBuffer crossFuncBuf = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN);
        crossFuncBuf.putShort((short) -0x20); // 0x10060
        crossFuncBuf.putShort((short) 0x84);  // 0x10104 (> nextFuncEntry -> CROSS_FUNCTION_TARGET)

        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, badAlignBuf.array())
                .rodataBlock(0x11010L, outsideTextBuf.array())
                .rodataBlock(0x11020L, crossFuncBuf.array())
                .build();
        LocalGuard guard2 = new LocalGuard(2, 0x10050L, "BLTU");
        OracleContext oracle = new OracleContext(
                0x10058L,
                0x10040L,
                0x10100L,
                List.of(0x11000L, 0x11004L, 0x11010L, 0x11014L, 0x11020L, 0x11024L),
                List.of(new TextRange(0x10000L, 0x10200L)));
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // Helper graph builder for 2B table at addr + anchor 0x10080
        // 1. Unaligned projected target -> INVALID_TABLE_TARGET (alignment=4), passes under alignment=2
        UnifiedGraph badAlign4 = build2BRelGraph(4, 0x11000L, 0x10080L, guard2, oracle);
        EvaluationResult badAlignRes = evaluator.evaluate(badAlign4, mem);
        assertEquals(EvaluationStatus.REFUSED, badAlignRes.status);
        assertEquals("INVALID_TABLE_TARGET", badAlignRes.reason);

        UnifiedGraph badAlign2 = build2BRelGraph(2, 0x11000L, 0x10080L, guard2, oracle);
        EvaluationResult okAlign2 = evaluator.evaluate(badAlign2, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, okAlign2.status);
        assertEquals(List.of(0x10060L, 0x10082L), okAlign2.targets);

        // 2. Projected target outside .text -> INVALID_TABLE_TARGET
        UnifiedGraph outsideText = build2BRelGraph(4, 0x11010L, 0x10080L, guard2, oracle);
        EvaluationResult outsideRes = evaluator.evaluate(outsideText, mem);
        assertEquals(EvaluationStatus.REFUSED, outsideRes.status);
        assertEquals("INVALID_TABLE_TARGET", outsideRes.reason);

        // 3. Projected target outside [prevFuncEntry, nextFuncEntry) -> CROSS_FUNCTION_TARGET
        UnifiedGraph crossFunc = build2BRelGraph(4, 0x11020L, 0x10080L, guard2, oracle);
        EvaluationResult crossRes = evaluator.evaluate(crossFunc, mem);
        assertEquals(EvaluationStatus.REFUSED, crossRes.status);
        assertEquals("CROSS_FUNCTION_TARGET", crossRes.reason);

        // 4. localGuard == null AND oracle == null still re-raises original refusal (safety gate)
        UnifiedGraph unguarded = build2BRelGraph(4, 0x11000L, 0x10080L, null, null);
        EvaluationResult unguardedRes = evaluator.evaluate(unguarded, mem);
        assertEquals(EvaluationStatus.REFUSED, unguardedRes.status);
        assertEquals("UNSUPPORTED_INPUT", unguardedRes.reason);
    }

    private static UnifiedGraph build2BRelGraph(
            int alignment, long tableAddr, long anchor, LocalGuard guard, OracleContext oracle) {
        return new UnifiedGraph(
                alignment,
                8,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.input(1, 4, "(register, 0x2028, 4)"),
                        Node.constant(2, 4, 1L),
                        Node.op(3, 4, "INT_LEFT", List.of(1, 2)),
                        Node.constant(4, 4, tableAddr),
                        Node.op(5, 4, "INT_ADD", List.of(4, 3)),
                        Node.op(6, 2, "LOAD", List.of(0, 5)),
                        Node.op(7, 4, "INT_SEXT", List.of(6)),
                        Node.constant(9, 4, anchor),
                        Node.op(8, 4, "INT_ADD", List.of(9, 7))),
                guard,
                oracle);
    }
}
