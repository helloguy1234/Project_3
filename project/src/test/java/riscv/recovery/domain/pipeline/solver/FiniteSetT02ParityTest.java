package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class FiniteSetT02ParityTest {

    @Test
    void supports1ByteOddAnd2Byte2AlignedRodataWithSextAndZextUnderAlignment4() {
        InMemoryRodata memory = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {
                        (byte) 0xFC, // 0x11000: -4 (1B signed)
                        0x04,        // 0x11001: +4 (1B odd address)
                        (byte) 0xF8, (byte) 0xFF, // 0x11002: -8 (2B signed, 2-aligned)
                        0x08, 0x00,               // 0x11004: +8 (2B)
                        0x10, 0x00,               // 0x11006: +16 (2B)
                        0x20, 0x00,               // 0x11008: +32 (2B)
                        (byte) 0xF0               // 0x1100A: 0xF0 (1B unsigned)
                })
                .build();
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1B odd-addr & even-addr with INT_SEXT under alignment=4
        UnifiedGraph sext1B = new UnifiedGraph(
                4,
                5,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11000L),
                        Node.constant(2, 4, 0x11001L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 2)),
                        Node.op(4, 1, "LOAD", List.of(0, 3)),
                        Node.op(6, 4, "INT_SEXT", List.of(4)),
                        Node.constant(7, 4, 0x10080L),
                        Node.op(5, 4, "INT_ADD", List.of(7, 6))));
        EvaluationResult sext1BRes = evaluator.evaluate(sext1B, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, sext1BRes.status);
        assertEquals(List.of(0x1007CL, 0x10084L), sext1BRes.targets);

        // 1B odd-addr with INT_ZEXT under alignment=4 (0x10000 + 0xF0 = 0x100F0)
        UnifiedGraph zext1B = new UnifiedGraph(
                4,
                4,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x1100AL),
                        Node.op(2, 1, "LOAD", List.of(0, 1)),
                        Node.op(3, 4, "INT_ZEXT", List.of(2)),
                        Node.constant(5, 4, 0x10000L),
                        Node.op(4, 4, "INT_ADD", List.of(5, 3))));
        EvaluationResult zext1BRes = evaluator.evaluate(zext1B, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, zext1BRes.status);
        assertEquals(List.of(0x100F0L), zext1BRes.targets);

        // 2B 2-aligned with INT_SEXT under alignment=4
        UnifiedGraph sext2B = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11002L),
                        Node.constant(2, 4, 0x11004L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 2)),
                        Node.op(4, 2, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_SEXT", List.of(4)),
                        Node.constant(6, 4, 0x10080L),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5))));
        EvaluationResult sext2BRes = evaluator.evaluate(sext2B, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, sext2BRes.status);
        assertEquals(List.of(0x10078L, 0x10088L), sext2BRes.targets);

        // 2B 2-aligned with INT_ZEXT under alignment=4
        UnifiedGraph zext2B = new UnifiedGraph(
                4,
                7,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11006L),
                        Node.constant(2, 4, 0x11008L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 2)),
                        Node.op(4, 2, "LOAD", List.of(0, 3)),
                        Node.op(5, 4, "INT_ZEXT", List.of(4)),
                        Node.constant(6, 4, 0x10000L),
                        Node.op(7, 4, "INT_ADD", List.of(6, 5))));
        EvaluationResult zext2BRes = evaluator.evaluate(zext2B, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, zext2BRes.status);
        assertEquals(List.of(0x10010L, 0x10020L), zext2BRes.targets);

        // (ram, addr, size) INPUT respects ram size (1B odd address succeeds)
        UnifiedGraph ram1B = new UnifiedGraph(
                4,
                3,
                List.of(
                        Node.input(0, 1, "(ram, 0x11001, 1)"),
                        Node.op(1, 4, "INT_ZEXT", List.of(0)),
                        Node.constant(2, 4, 0x10080L),
                        Node.op(3, 4, "INT_ADD", List.of(2, 1))));
        EvaluationResult ram1BRes = evaluator.evaluate(ram1B, memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ram1BRes.status);
        assertEquals(List.of(0x10084L), ram1BRes.targets);
    }

    @Test
    void enforcesTier1AlignmentTier2TargetAlignmentAndUnsupportedLoadSize() {
        InMemoryRodata memory = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {0x02, 0x00, 0x04, 0x00, 0x08, 0x00, 0x0C, 0x00})
                .build();
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // Tier-1 alignment: 2B LOAD at odd addr fails RV32_ALIGNMENT
        UnifiedGraph unaligned2B = new UnifiedGraph(
                2,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11001L),
                        Node.op(2, 2, "LOAD", List.of(0, 1))));
        EvaluationResult unaligned2BRes = evaluator.evaluate(unaligned2B, memory);
        assertEquals(EvaluationStatus.REFUSED, unaligned2BRes.status);
        assertEquals("RV32_ALIGNMENT", unaligned2BRes.reason);

        // Tier-1 alignment: 4B LOAD at 2-aligned addr fails RV32_ALIGNMENT even when graph.alignment=2
        UnifiedGraph unaligned4B = new UnifiedGraph(
                2,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11002L),
                        Node.op(2, 4, "LOAD", List.of(0, 1))));
        EvaluationResult unaligned4BRes = evaluator.evaluate(unaligned4B, memory);
        assertEquals(EvaluationStatus.REFUSED, unaligned4BRes.status);
        assertEquals("RV32_ALIGNMENT", unaligned4BRes.reason);

        // Tier-2 target alignment: 1B LOAD of 0x02 + 0x10080 -> 0x10082 passes at alignment=2, fails at alignment=4
        List<Node> tier2Nodes = List.of(
                Node.constant(0, 4, 0L),
                Node.constant(1, 4, 0x11000L),
                Node.op(2, 1, "LOAD", List.of(0, 1)),
                Node.op(3, 4, "INT_ZEXT", List.of(2)),
                Node.constant(4, 4, 0x10080L),
                Node.op(5, 4, "INT_ADD", List.of(4, 3)));
        assertEquals(
                List.of(0x10082L),
                evaluator.evaluate(new UnifiedGraph(2, 5, tier2Nodes), memory).targets);
        EvaluationResult tier2Fail = evaluator.evaluate(new UnifiedGraph(4, 5, tier2Nodes), memory);
        assertEquals(EvaluationStatus.REFUSED, tier2Fail.status);
        assertEquals("RV32_ALIGNMENT", tier2Fail.reason);

        // UNSUPPORTED_LOAD_SIZE for LOAD size=3 and (ram, ..., 3)
        UnifiedGraph badLoadSize = new UnifiedGraph(
                4,
                2,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x11000L),
                        Node.op(2, 3, "LOAD", List.of(0, 1))));
        EvaluationResult badLoadRes = evaluator.evaluate(badLoadSize, memory);
        assertEquals(EvaluationStatus.REFUSED, badLoadRes.status);
        assertEquals("UNSUPPORTED_LOAD_SIZE", badLoadRes.reason);

        UnifiedGraph badRamSize = new UnifiedGraph(
                4, 0, List.of(Node.input(0, 3, "(ram, 0x11000, 3)")));
        EvaluationResult badRamRes = evaluator.evaluate(badRamSize, memory);
        assertEquals(EvaluationStatus.REFUSED, badRamRes.status);
        assertEquals("UNSUPPORTED_LOAD_SIZE", badRamRes.reason);
    }

    @Test
    void evaluatesFpicMergedRxRodataAndRefusesDataAndBssFromElfBytes() {
        byte[] image = new byte[0x400];
        // .text at 0x10000 (offset 0x100), .rodata at 0x10010 (offset 0x110): {0x10040, 0x10044}
        byte[] ro = new byte[] {0x40, 0x00, 0x01, 0x00, 0x44, 0x00, 0x01, 0x00};
        System.arraycopy(ro, 0, image, 0x110, ro.length);
        // .data at 0x12000 (offset 0x200)
        image[0x200] = 0x50;
        image[0x202] = 0x01;

        ByteBuffer buf = ByteBuffer.wrap(new byte[0x400]).order(ByteOrder.LITTLE_ENDIAN);
        System.arraycopy(image, 0, buf.array(), 0, image.length);
        buf.put((byte) 0x7F).put((byte) 'E').put((byte) 'L').put((byte) 'F');
        buf.put((byte) 1).put((byte) 1).put((byte) 1);
        buf.putShort(16, (short) 2).putShort(18, (short) 243).putInt(20, 1);
        buf.putInt(28, 52).putInt(32, 0x300);
        buf.putShort(40, (short) 52).putShort(42, (short) 32).putShort(44, (short) 2);
        buf.putShort(46, (short) 40).putShort(48, (short) 5);
        // Phdr 0: merged RX [0x10000, 0x10018), Phdr 1: RW [0x12000, 0x12004/0x12040)
        putPhdr(buf, 52, 1, 0x100, 0x10000, 0x18, 0x18, 5);
        putPhdr(buf, 84, 1, 0x200, 0x12000, 4, 0x40, 6);
        // Shdr 0..4
        putShdr(buf, 0x300 + 40, 1, 6, 0x10000, 0x100, 4);   // .text
        putShdr(buf, 0x300 + 80, 1, 2, 0x10010, 0x110, 8);   // .rodata
        putShdr(buf, 0x300 + 120, 1, 3, 0x12000, 0x200, 4);  // .data
        putShdr(buf, 0x300 + 160, 8, 3, 0x12004, 0x204, 0x3C); // .bss

        InMemoryRodata mem = InMemoryRodata.fromElfBytes(buf.array());
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        UnifiedGraph roGraph = new UnifiedGraph(
                4,
                4,
                List.of(
                        Node.constant(0, 4, 0L),
                        Node.constant(1, 4, 0x10010L),
                        Node.constant(2, 4, 0x10014L),
                        Node.op(3, 4, "MULTIEQUAL", List.of(1, 2)),
                        Node.op(4, 4, "LOAD", List.of(0, 3))));
        EvaluationResult roRes = evaluator.evaluate(roGraph, mem);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, roRes.status);
        assertEquals(List.of(0x10040L, 0x10044L), roRes.targets);

        UnifiedGraph dataGraph = new UnifiedGraph(
                4, 2, List.of(Node.constant(0, 4, 0L), Node.constant(1, 4, 0x12000L), Node.op(2, 4, "LOAD", List.of(0, 1))));
        assertEquals("UNSAFE_MEMORY_LOAD", evaluator.evaluate(dataGraph, mem).reason);

        UnifiedGraph bssGraph = new UnifiedGraph(
                4, 2, List.of(Node.constant(0, 4, 0L), Node.constant(1, 4, 0x12020L), Node.op(2, 4, "LOAD", List.of(0, 1))));
        assertEquals("UNSAFE_MEMORY_LOAD", evaluator.evaluate(bssGraph, mem).reason);
    }

    @Test
    void enforcesDefaultAndConfigurableKPhiLimitsOnPhiAndCartesianProduct() {
        assertEquals(8, FiniteSetEvaluator.DEFAULT_K_PHI);
        assertEquals(256, FiniteSetEvaluator.DEFAULT_K_TABLE);
        assertThrows(IllegalArgumentException.class, () -> new FiniteSetEvaluator(8, 0, 200, 100));

        // T9_set_limit: 9 constant branches in MULTIEQUAL refuses with k_phi=8, 8 passes
        List<Node> nodes9 = new ArrayList<>();
        List<Integer> inputs9 = new ArrayList<>();
        for (int i = 0; i < 9; i++) {
            nodes9.add(Node.constant(i, 4, 0x10000L + i * 4L));
            inputs9.add(i);
        }
        nodes9.add(Node.op(9, 4, "MULTIEQUAL", inputs9));
        UnifiedGraph graph9 = new UnifiedGraph(4, 9, nodes9);
        assertEquals("SET_LIMIT", new FiniteSetEvaluator().evaluate(graph9, InMemoryRodata.empty()).reason);

        // 3 x 4 Cartesian product: refuses under k_phi=8, passes under k_phi=16
        List<Node> prodNodes = List.of(
                Node.constant(0, 4, 0x10000L),
                Node.constant(1, 4, 0x10010L),
                Node.constant(2, 4, 0x10020L),
                Node.op(3, 4, "MULTIEQUAL", List.of(0, 1, 2)), // size 3
                Node.constant(4, 4, 0L),
                Node.constant(5, 4, 4L),
                Node.constant(6, 4, 8L),
                Node.constant(7, 4, 12L),
                Node.op(8, 4, "MULTIEQUAL", List.of(4, 5, 6, 7)), // size 4
                Node.op(9, 4, "INT_ADD", List.of(3, 8)));
        UnifiedGraph prodGraph = new UnifiedGraph(4, 9, prodNodes);
        assertEquals("SET_LIMIT", new FiniteSetEvaluator().evaluate(prodGraph, InMemoryRodata.empty()).reason);

        EvaluationResult pass16 = new FiniteSetEvaluator(16, 256, 200, 100)
                .evaluate(prodGraph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, pass16.status);
        assertEquals(12, pass16.targets.size());
    }

    @Test
    void allows85And256EntryTablesRefuses257GuardsCartesianO1AndMergesDualTables() {
        // Build .rodata containing:
        // - 0x11000..0x1107C: 32 pointer values (0x12000 + 32*i) for composing 256-entry pointer set
        // - 0x12000..0x12400: 257 distinct 4-byte targets (0x20000 + 4*i)
        byte[] ptrTable = new byte[32 * 4];
        ByteBuffer ptrBuf = ByteBuffer.wrap(ptrTable).order(ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < 32; i++) {
            ptrBuf.putInt(0x12000 + i * 32);
        }
        byte[] targetTable = new byte[257 * 4];
        ByteBuffer tgtBuf = ByteBuffer.wrap(targetTable).order(ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < 257; i++) {
            tgtBuf.putInt(0x20000 + i * 4);
        }
        InMemoryRodata memory = InMemoryRodata.builder()
                .rodataBlock(0x11000L, ptrTable)
                .rodataBlock(0x12000L, targetTable)
                .build();
        FiniteSetEvaluator evaluator = new FiniteSetEvaluator();

        // 1) Dual-table MULTIEQUAL merge (> 8 entries: 6 + 6 = 12)
        int nextId = 0;
        List<Node> dualNodes = new ArrayList<>();
        int memZero = nextId++;
        dualNodes.add(Node.constant(memZero, 4, 0L));
        int phiA = addConstLoadGroup(dualNodes, memZero, 0x12000L, 6, nextId);
        nextId += 8;
        int phiB = addConstLoadGroup(dualNodes, memZero, 0x12018L, 6, nextId);
        nextId += 8;
        int dualRoot = nextId;
        dualNodes.add(Node.op(dualRoot, 4, "MULTIEQUAL", List.of(phiA, phiB)));
        EvaluationResult dualRes = evaluator.evaluate(new UnifiedGraph(4, dualRoot, dualNodes), memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, dualRes.status);
        assertEquals(12, dualRes.targets.size());

        // 2) 85-entry .rodata table passes (k_table=256)
        List<Node> nodes85 = new ArrayList<>();
        int z85 = 0;
        nodes85.add(Node.constant(z85, 4, 0L));
        int id85 = 1;
        List<Integer> parts85 = new ArrayList<>();
        for (int offset = 0; offset < 85; offset += 8) {
            int count = Math.min(8, 85 - offset);
            int loadId = addConstLoadGroup(nodes85, z85, 0x12000L + offset * 4L, count, id85);
            parts85.add(loadId);
            id85 += count + 2;
        }
        int root85 = id85;
        nodes85.add(Node.op(root85, 4, "MULTIEQUAL", parts85));
        EvaluationResult res85 = evaluator.evaluate(new UnifiedGraph(4, root85, nodes85), memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res85.status);
        assertEquals(85, res85.targets.size());

        // 3) 256-entry .rodata table passes (k_table=256)
        List<Node> nodes256 = new ArrayList<>();
        int ptrSet256Id = build256PtrSet(nodes256);
        int root256 = nodes256.size();
        nodes256.add(Node.op(root256, 4, "LOAD", List.of(0, ptrSet256Id)));
        EvaluationResult res256 = evaluator.evaluate(new UnifiedGraph(4, root256, nodes256), memory);
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, res256.status);
        assertEquals(256, res256.targets.size());

        // 4) 257-entry refuses with SET_LIMIT
        List<Node> nodes257 = new ArrayList<>(nodes256);
        int extraAddr = nodes257.size();
        nodes257.add(Node.constant(extraAddr, 4, 0x12000L + 256 * 4L));
        int extraLoad = nodes257.size();
        nodes257.add(Node.op(extraLoad, 4, "LOAD", List.of(0, extraAddr)));
        int root257 = nodes257.size();
        nodes257.add(Node.op(root257, 4, "MULTIEQUAL", List.of(root256, extraLoad)));
        EvaluationResult res257 = evaluator.evaluate(new UnifiedGraph(4, root257, nodes257), memory);
        assertEquals(EvaluationStatus.REFUSED, res257.status);
        assertEquals("SET_LIMIT", res257.reason);

        // 5) O(1) Cartesian guard on 50 x 50 (even with INT_EQUAL whose value space is {0, 1})
        List<Node> nodes50x50 = new ArrayList<>();
        nodes50x50.add(Node.constant(0, 4, 0L));
        int id50 = 1;
        List<Integer> parts50 = new ArrayList<>();
        for (int offset = 0; offset < 50; offset += 8) {
            int count = Math.min(8, 50 - offset);
            int loadId = addConstLoadGroup(nodes50x50, 0, 0x12000L + offset * 4L, count, id50);
            parts50.add(loadId);
            id50 += count + 2;
        }
        int set50 = id50++;
        nodes50x50.add(Node.op(set50, 4, "MULTIEQUAL", parts50));
        int eq50 = id50;
        nodes50x50.add(Node.op(eq50, 4, "INT_EQUAL", List.of(set50, set50)));
        EvaluationResult res50x50 = evaluator.evaluate(new UnifiedGraph(4, eq50, nodes50x50), memory);
        assertEquals(EvaluationStatus.REFUSED, res50x50.status);
        assertEquals("SET_LIMIT", res50x50.reason);

        // 6) O(1) Cartesian guard on 256 x 256 (even with INT_EQUAL whose value space is {0, 1})
        List<Node> nodes256x256 = new ArrayList<>(nodes256);
        int eq256 = nodes256x256.size();
        nodes256x256.add(Node.op(eq256, 4, "INT_EQUAL", List.of(root256, root256)));
        EvaluationResult res256x256 = evaluator.evaluate(new UnifiedGraph(4, eq256, nodes256x256), memory);
        assertEquals(EvaluationStatus.REFUSED, res256x256.status);
        assertEquals("SET_LIMIT", res256x256.reason);
    }

    private static int addConstLoadGroup(
            List<Node> nodes, int memZeroId, long startAddr, int count, int firstId) {
        List<Integer> ptrInputs = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            int cid = firstId + i;
            nodes.add(Node.constant(cid, 4, startAddr + i * 4L));
            ptrInputs.add(cid);
        }
        int phiId = firstId + count;
        nodes.add(Node.op(phiId, 4, "MULTIEQUAL", ptrInputs));
        int loadId = phiId + 1;
        nodes.add(Node.op(loadId, 4, "LOAD", List.of(memZeroId, phiId)));
        return loadId;
    }

    private static int build256PtrSet(List<Node> nodes) {
        nodes.add(Node.constant(0, 4, 0L));
        int id = 1;
        List<Integer> baseLoadIds = new ArrayList<>();
        for (int g = 0; g < 4; g++) {
            int loadId = addConstLoadGroup(nodes, 0, 0x11000L + g * 32L, 8, id);
            baseLoadIds.add(loadId);
            id += 10;
        }
        int base32Id = id++;
        nodes.add(Node.op(base32Id, 4, "MULTIEQUAL", baseLoadIds));

        List<Integer> offsetConsts = new ArrayList<>();
        for (int j = 0; j < 8; j++) {
            int cid = id++;
            nodes.add(Node.constant(cid, 4, j * 4L));
            offsetConsts.add(cid);
        }
        int offsets8Id = id++;
        nodes.add(Node.op(offsets8Id, 4, "MULTIEQUAL", offsetConsts));

        int ptrSet256Id = id;
        nodes.add(Node.op(ptrSet256Id, 4, "INT_ADD", List.of(base32Id, offsets8Id)));
        return ptrSet256Id;
    }

    private static void putPhdr(
            ByteBuffer buf, int off, int type, int offset, int vaddr, int filesz, int memsz, int flags) {
        buf.putInt(off, type);
        buf.putInt(off + 4, offset);
        buf.putInt(off + 8, vaddr);
        buf.putInt(off + 12, vaddr);
        buf.putInt(off + 16, filesz);
        buf.putInt(off + 20, memsz);
        buf.putInt(off + 24, flags);
        buf.putInt(off + 28, 4);
    }

    private static void putShdr(
            ByteBuffer buf, int off, int type, int flags, int addr, int offset, int size) {
        buf.putInt(off + 4, type);
        buf.putInt(off + 8, flags);
        buf.putInt(off + 12, addr);
        buf.putInt(off + 16, offset);
        buf.putInt(off + 20, size);
    }
}
