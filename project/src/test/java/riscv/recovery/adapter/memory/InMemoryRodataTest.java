package riscv.recovery.adapter.memory;

import riscv.recovery.domain.model.RefuseException;
import riscv.recovery.domain.port.RodataMemory;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.List;
import org.junit.jupiter.api.Test;

class InMemoryRodataTest {

    @Test
    void readsLittleEndian1And2And4ByteEntriesWithTier1AlignmentAndLegacyWordFallback() {
        InMemoryRodata memory = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {
                        (byte) 0xFC, (byte) 0x80, 0x34, 0x12,
                        0x78, 0x56, (byte) 0xFE, (byte) 0xFF
                })
                .word(0x11020L, 0xAABBCCDDL)
                .rodataBlock(0x14000L, new byte[] {1, 2, 3, 4})
                .writableRange(0x12000L, 0x12010L)
                .writableRange(0x14002L, 0x14010L)
                .build();

        // 1-byte reads at odd and even addresses
        assertEquals(0xFCL, memory.readEntry(0x11000L, 1));
        assertEquals(0x80L, memory.readEntry(0x11001L, 1));
        assertEquals(0x34L, memory.readEntry(0x11002L, 1));
        assertEquals(0x12L, memory.readEntry(0x11003L, 1));

        // 2-byte reads at 2-aligned addresses
        assertEquals(0x80FCL, memory.readEntry(0x11000L, 2));
        assertEquals(0x1234L, memory.readEntry(0x11002L, 2));
        assertEquals(0xFFFEL, memory.readEntry(0x11006L, 2));

        // 4-byte reads at 4-aligned addresses
        assertEquals(0x123480FCL, memory.readEntry(0x11000L, 4));
        assertEquals(0xFFFE5678L, memory.readEntry(0x11004L, 4));

        // Legacy words map fallback for 4B, 2B, and 1B sub-entries
        assertEquals(0xAABBCCDDL, memory.readEntry(0x11020L, 4));
        assertEquals(0xCCDDL, memory.readEntry(0x11020L, 2));
        assertEquals(0xAABBL, memory.readEntry(0x11022L, 2));
        assertEquals(0xDDL, memory.readEntry(0x11020L, 1));
        assertEquals(0xCCL, memory.readEntry(0x11021L, 1));
        assertEquals(0xBBL, memory.readEntry(0x11022L, 1));
        assertEquals(0xAAL, memory.readEntry(0x11023L, 1));

        // Backward-compatible readWord
        assertEquals(0x123480FCL, memory.readWord(0x11000L, 4));
        assertEquals(0xAABBCCDDL, memory.readWord(0x11020L, 4));

        // Unsupported load sizes
        for (int badSize : new int[] {0, 3, 5, 8, -1}) {
            RefuseException ex = assertThrows(RefuseException.class, () -> memory.readEntry(0x11000L, badSize));
            assertEquals("UNSUPPORTED_LOAD_SIZE", ex.getReason());
        }

        // Tier-1 alignment violations (size=2 at odd, size=4 at 2-aligned)
        assertEquals("RV32_ALIGNMENT",
                assertThrows(RefuseException.class, () -> memory.readEntry(0x11001L, 2)).getReason());
        assertEquals("RV32_ALIGNMENT",
                assertThrows(RefuseException.class, () -> memory.readEntry(0x11002L, 4)).getReason());
        assertEquals("RV32_ALIGNMENT",
                assertThrows(RefuseException.class, () -> memory.readWord(0x11002L, 4)).getReason());

        // Writable range overlap (including multi-byte overlap even when start addr is in rodata)
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> memory.readEntry(0x12000L, 1)).getReason());
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> memory.readEntry(0x14000L, 4)).getReason());
        // Byte 0..1 at 0x14000 does NOT overlap [0x14002, 0x14010)
        assertEquals(0x0201L, memory.readEntry(0x14000L, 2));

        // Unmapped address
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> memory.readEntry(0x13000L, 1)).getReason());
    }

    @Test
    void parsesFpicMergedRxRodataAndWritableDataBssFromElf32Bytes() {
        byte[] textData = new byte[] {0x13, 0x00, 0x00, 0x00};
        byte[] rodataData = new byte[] {
                (byte) 0xFC, (byte) 0xFF, 0x34, 0x12,
                0x60, 0x00, 0x01, 0x00
        };
        byte[] rwData = new byte[] {0x11, 0x22, 0x33, 0x44};

        // Merged RX segment [0x10000, 0x10018) at file offset 0x100
        // RW segment [0x12000, 0x12004 file / 0x12100 memsz) at file offset 0x200
        byte[] image = new byte[0x400];
        System.arraycopy(textData, 0, image, 0x100, textData.length);
        System.arraycopy(rodataData, 0, image, 0x110, rodataData.length);
        System.arraycopy(rwData, 0, image, 0x200, rwData.length);

        List<Phdr> phdrs = List.of(
                new Phdr(1, 0x100, 0x10000, 0x18, 0x18, 5 /* PF_R | PF_X */),
                new Phdr(1, 0x200, 0x12000, 0x4, 0x100, 6 /* PF_R | PF_W */));
        List<Shdr> shdrs = List.of(
                new Shdr(0, 0, 0, 0, 0), // SHT_NULL
                new Shdr(1 /* PROGBITS */, 6 /* ALLOC|EXECINSTR */, 0x10000, 0x100, 4),
                new Shdr(1 /* PROGBITS */, 2 /* ALLOC */, 0x10010, 0x110, 8),
                new Shdr(1 /* PROGBITS */, 3 /* ALLOC|WRITE */, 0x12000, 0x200, 4),
                new Shdr(8 /* NOBITS */, 3 /* ALLOC|WRITE */, 0x12004, 0x204, 0xFC));

        byte[] elf = buildElf32(image, phdrs, shdrs);
        InMemoryRodata mem = InMemoryRodata.fromElfBytes(elf);

        // .rodata inside merged RX segment is readable at 1B, 2B, 4B
        assertEquals(0xFCL, mem.readEntry(0x10010L, 1));
        assertEquals(0xFFFCL, mem.readEntry(0x10010L, 2));
        assertEquals(0x1234L, mem.readEntry(0x10012L, 2));
        assertEquals(0x10060L, mem.readEntry(0x10014L, 4));

        // .text, .data, and .bss (NOBITS beyond p_filesz) are refused
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> mem.readEntry(0x10000L, 4)).getReason());
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> mem.readEntry(0x12000L, 4)).getReason());
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> mem.readEntry(0x12080L, 4)).getReason());
    }

    @Test
    void fallsBackToPfRNonExecPhdrsWhenSectionHeadersAbsentAndRejectsInvalidElf() {
        byte[] image = new byte[0x400];
        byte[] roBytes = new byte[] {(byte) 0x80, 0x00, 0x01, 0x00, (byte) 0xFE, 0x00};
        System.arraycopy(roBytes, 0, image, 0x100, roBytes.length);
        image[0x200] = 0x55;

        List<Phdr> phdrs = List.of(
                new Phdr(1, 0x080, 0x10000, 0x20, 0x20, 5 /* PF_R | PF_X */),
                new Phdr(1, 0x100, 0x11000, 6, 6, 4 /* PF_R only */),
                new Phdr(1, 0x200, 0x12000, 4, 0x40, 6 /* PF_R | PF_W */));
        byte[] strippedElf = buildElf32(image, phdrs, List.of());

        InMemoryRodata mem = InMemoryRodata.fromElfBytes(strippedElf);
        assertEquals(0x10080L, mem.readEntry(0x11000L, 4));
        assertEquals(0x00FEL, mem.readEntry(0x11004L, 2));
        assertEquals(0xFEL, mem.readEntry(0x11004L, 1));
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> mem.readEntry(0x10000L, 4)).getReason());
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> mem.readEntry(0x12020L, 4)).getReason());

        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class, () -> InMemoryRodata.fromElfBytes(null).readEntry(0x11000L, 4))
                        .getReason());
        assertEquals("UNSAFE_MEMORY_LOAD",
                assertThrows(RefuseException.class,
                        () -> InMemoryRodata.fromElfBytes(new byte[] {1, 2, 3}).readEntry(0x11000L, 4))
                        .getReason());
    }

    @Test
    void checksIsRodataAddrWithoutThrowingAcrossBlocksWordsWritableAndDefaultImpl() {
        InMemoryRodata mem = InMemoryRodata.builder()
                .rodataBlock(0x11000L, new byte[] {0x10, 0x20, 0x30, 0x40})
                .word(0x11020L, 0xAABBCCDDL)
                .rodataBlock(0x14000L, new byte[] {1, 2, 3, 4})
                .writableRange(0x12000L, 0x12010L)
                .writableRange(0x14002L, 0x14010L)
                .build();

        assertEquals(true, mem.isRodataAddr(0x11000L));
        assertEquals(true, mem.isRodataAddr(0x11003L));
        assertEquals(false, mem.isRodataAddr(0x11004L));
        assertEquals(true, mem.isRodataAddr(0x11020L));
        assertEquals(true, mem.isRodataAddr(0x11022L));
        assertEquals(false, mem.isRodataAddr(0x12000L));
        assertEquals(true, mem.isRodataAddr(0x14001L));
        assertEquals(false, mem.isRodataAddr(0x14002L));
        assertEquals(false, mem.isRodataAddr(0x15000L));

        RodataMemory stub = (addr, size) -> {
            if (addr == 0x20000L && size == 1) {
                return 0x42L;
            }
            throw new RefuseException("UNSAFE_MEMORY_LOAD");
        };
        assertEquals(true, stub.isRodataAddr(0x20000L));
        assertEquals(false, stub.isRodataAddr(0x20004L));
    }

    private record Phdr(int type, int offset, int vaddr, int filesz, int memsz, int flags) {}

    private record Shdr(int type, int flags, int addr, int offset, int size) {}

    private static byte[] buildElf32(byte[] baseImage, List<Phdr> phdrs, List<Shdr> shdrs) {
        int phoff = 52;
        int shoff = shdrs.isEmpty() ? 0 : 0x300;
        int totalLen = Math.max(baseImage.length, shoff + shdrs.size() * 40);
        byte[] out = new byte[totalLen];
        System.arraycopy(baseImage, 0, out, 0, baseImage.length);

        ByteBuffer buf = ByteBuffer.wrap(out).order(ByteOrder.LITTLE_ENDIAN);
        buf.put((byte) 0x7F).put((byte) 'E').put((byte) 'L').put((byte) 'F');
        buf.put((byte) 1); // EI_CLASS = ELFCLASS32
        buf.put((byte) 1); // EI_DATA = ELFDATA2LSB
        buf.put((byte) 1); // EI_VERSION
        buf.putShort(16, (short) 2); // ET_EXEC
        buf.putShort(18, (short) 243); // EM_RISCV
        buf.putInt(20, 1);
        buf.putInt(28, phoff);
        buf.putInt(32, shoff);
        buf.putShort(40, (short) 52);
        buf.putShort(42, (short) 32);
        buf.putShort(44, (short) phdrs.size());
        buf.putShort(46, (short) 40);
        buf.putShort(48, (short) shdrs.size());

        for (int i = 0; i < phdrs.size(); i++) {
            Phdr p = phdrs.get(i);
            int off = phoff + i * 32;
            buf.putInt(off, p.type);
            buf.putInt(off + 4, p.offset);
            buf.putInt(off + 8, p.vaddr);
            buf.putInt(off + 12, p.vaddr);
            buf.putInt(off + 16, p.filesz);
            buf.putInt(off + 20, p.memsz);
            buf.putInt(off + 24, p.flags);
            buf.putInt(off + 28, 4);
        }
        for (int i = 0; i < shdrs.size(); i++) {
            Shdr s = shdrs.get(i);
            int off = shoff + i * 40;
            buf.putInt(off + 4, s.type);
            buf.putInt(off + 8, s.flags);
            buf.putInt(off + 12, s.addr);
            buf.putInt(off + 16, s.offset);
            buf.putInt(off + 20, s.size);
        }
        return out;
    }
}
