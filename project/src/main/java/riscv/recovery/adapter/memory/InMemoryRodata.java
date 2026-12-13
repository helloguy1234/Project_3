package riscv.recovery.adapter.memory;

import riscv.recovery.domain.model.RefuseException;
import riscv.recovery.domain.port.RodataMemory;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * In-memory {@link RodataMemory} implementation enforcing Block Memory Model safety invariants.
 */
public final class InMemoryRodata implements RodataMemory {

    private record RodataBlock(long start, byte[] data) {}

    private record AddrRange(long start, long end) {
        boolean overlaps(long addr, int size) {
            if (Long.compareUnsigned(start, end) >= 0) {
                return false;
            }
            if (Long.compareUnsigned(addr, end) >= 0) {
                return false;
            }
            long readEnd = addr + size;
            return Long.compareUnsigned(readEnd, addr) < 0
                    || Long.compareUnsigned(readEnd, start) > 0;
        }
    }

    private static final InMemoryRodata EMPTY = builder().build();

    private final Map<Long, Long> words;
    private final List<RodataBlock> rodataBlocks;
    private final List<AddrRange> writableRanges;

    private InMemoryRodata(
            Map<Long, Long> words,
            List<RodataBlock> rodataBlocks,
            List<AddrRange> writableRanges) {
        this.words = Map.copyOf(words);
        this.rodataBlocks = List.copyOf(rodataBlocks);
        this.writableRanges = List.copyOf(writableRanges);
    }

    public static InMemoryRodata empty() {
        return EMPTY;
    }

    public static Builder builder() {
        return new Builder();
    }

    /**
     * Parses an ELF32 little-endian image into read-only blocks and writable ranges.
     */
    public static InMemoryRodata fromElfBytes(byte[] elfData) {
        if (elfData == null || elfData.length < 52
                || elfData[0] != 0x7F || elfData[1] != 'E' || elfData[2] != 'L' || elfData[3] != 'F'
                || elfData[4] != 1 || elfData[5] != 1) {
            return EMPTY;
        }
        ByteBuffer buf = ByteBuffer.wrap(elfData).order(ByteOrder.LITTLE_ENDIAN);
        long phoff = Integer.toUnsignedLong(buf.getInt(28));
        long shoff = Integer.toUnsignedLong(buf.getInt(32));
        int phentsize = Short.toUnsignedInt(buf.getShort(42));
        int phnum = Short.toUnsignedInt(buf.getShort(44));
        int shentsize = Short.toUnsignedInt(buf.getShort(46));
        int shnum = Short.toUnsignedInt(buf.getShort(48));

        boolean hasSectionHeaders = shoff > 0 && shnum > 0 && shentsize >= 40
                && shoff + (long) shnum * shentsize <= elfData.length;

        Builder builder = builder();
        if (phoff > 0 && phnum > 0 && phentsize >= 32) {
            for (int idx = 0; idx < phnum; idx++) {
                long p = phoff + (long) idx * phentsize;
                if (p + 32 > elfData.length) {
                    break;
                }
                int off = (int) p;
                long ptype = Integer.toUnsignedLong(buf.getInt(off));
                if (ptype != 1L) { // PT_LOAD
                    continue;
                }
                long poffset = Integer.toUnsignedLong(buf.getInt(off + 4));
                long pvaddr = Integer.toUnsignedLong(buf.getInt(off + 8));
                long pfilesz = Integer.toUnsignedLong(buf.getInt(off + 16));
                long pmemsz = Integer.toUnsignedLong(buf.getInt(off + 20));
                long pflags = Integer.toUnsignedLong(buf.getInt(off + 24));
                if ((pflags & 2L) != 0) { // PF_W
                    long span = Math.max(pfilesz, pmemsz);
                    if (span > 0) {
                        builder.writableRange(pvaddr, pvaddr + span);
                    }
                } else if (!hasSectionHeaders && (pflags & 1L) == 0 && (pflags & 4L) != 0) {
                    addSliceIfPresent(builder, elfData, pvaddr, poffset, pfilesz);
                }
            }
        }

        if (hasSectionHeaders) {
            for (int idx = 0; idx < shnum; idx++) {
                int off = (int) (shoff + (long) idx * shentsize);
                long shType = Integer.toUnsignedLong(buf.getInt(off + 4));
                long shFlags = Integer.toUnsignedLong(buf.getInt(off + 8));
                long shAddr = Integer.toUnsignedLong(buf.getInt(off + 12));
                long shOffset = Integer.toUnsignedLong(buf.getInt(off + 16));
                long shSize = Integer.toUnsignedLong(buf.getInt(off + 20));
                if ((shFlags & 2L) == 0 || shSize == 0) { // SHF_ALLOC
                    continue;
                }
                if ((shFlags & 1L) != 0) { // SHF_WRITE
                    builder.writableRange(shAddr, shAddr + shSize);
                } else if ((shFlags & 4L) == 0 && shType != 8L) { // ~SHF_EXECINSTR & != SHT_NOBITS
                    addSliceIfPresent(builder, elfData, shAddr, shOffset, shSize);
                }
            }
        }
        return builder.build();
    }

    private static void addSliceIfPresent(
            Builder builder, byte[] elfData, long vaddr, long fileOffset, long size) {
        if (size <= 0 || fileOffset >= elfData.length) {
            return;
        }
        int copyLen = (int) Math.min(size, (long) elfData.length - fileOffset);
        if (copyLen > 0) {
            int start = (int) fileOffset;
            builder.rodataBlock(vaddr, Arrays.copyOfRange(elfData, start, start + copyLen));
        }
    }

    @Override
    public boolean isRodataAddr(long addr) {
        if (isWritable(addr, 1)) {
            return false;
        }
        if (findRodataOffset(addr, 1) != null) {
            return true;
        }
        return findWordEntry(addr, 1) != null;
    }

    @Override
    public long readEntry(long addr, int size) {
        if (size != 1 && size != 2 && size != 4) {
            throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
        }
        if (Long.remainderUnsigned(addr, size) != 0) {
            throw new RefuseException("RV32_ALIGNMENT");
        }
        if (isWritable(addr, size)) {
            throw new RefuseException("UNSAFE_MEMORY_LOAD");
        }
        BlockMatch match = findRodataOffset(addr, size);
        if (match != null) {
            return readLittleEndian(match.block.data, match.offset, size);
        }
        Long wordVal = findWordEntry(addr, size);
        if (wordVal != null) {
            return wordVal;
        }
        throw new RefuseException("UNSAFE_MEMORY_LOAD");
    }

    private record BlockMatch(RodataBlock block, int offset) {}

    private boolean isWritable(long addr, int size) {
        for (AddrRange rw : writableRanges) {
            if (rw.overlaps(addr, size)) {
                return true;
            }
        }
        return false;
    }

    private BlockMatch findRodataOffset(long addr, int size) {
        for (RodataBlock block : rodataBlocks) {
            if (block.data.length < size || Long.compareUnsigned(addr, block.start) < 0) {
                continue;
            }
            long offset = addr - block.start;
            if (Long.compareUnsigned(offset, (long) block.data.length - size) <= 0) {
                return new BlockMatch(block, (int) offset);
            }
        }
        return null;
    }

    private Long findWordEntry(long addr, int size) {
        long alignedBase = addr & ~3L;
        Long word = words.get(alignedBase);
        if (word != null) {
            int shiftBits = (int) ((addr - alignedBase) * 8L);
            long mask = (size == 4) ? 0xFFFFFFFFL : ((1L << (size * 8)) - 1L);
            return (word >>> shiftBits) & mask;
        }
        if (alignedBase != addr) {
            Long exact = words.get(addr);
            if (exact != null) {
                long mask = (size == 4) ? 0xFFFFFFFFL : ((1L << (size * 8)) - 1L);
                return exact & mask;
            }
        }
        return null;
    }

    private static long readLittleEndian(byte[] data, int off, int size) {
        return switch (size) {
            case 1 -> Byte.toUnsignedLong(data[off]);
            case 2 -> Short.toUnsignedLong(
                    ByteBuffer.wrap(data, off, 2).order(ByteOrder.LITTLE_ENDIAN).getShort());
            case 4 -> Integer.toUnsignedLong(
                    ByteBuffer.wrap(data, off, 4).order(ByteOrder.LITTLE_ENDIAN).getInt());
            default -> throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
        };
    }

    public static final class Builder {
        private final Map<Long, Long> words = new LinkedHashMap<>();
        private final List<RodataBlock> rodataBlocks = new ArrayList<>();
        private final List<AddrRange> writableRanges = new ArrayList<>();

        public Builder word(long addr, long value) {
            words.put(addr, value & 0xFFFFFFFFL);
            return this;
        }

        public Builder rodataBlock(long startAddr, byte[] data) {
            rodataBlocks.add(new RodataBlock(startAddr, Arrays.copyOf(data, data.length)));
            return this;
        }

        public Builder writableRange(long startAddr, long endAddr) {
            writableRanges.add(new AddrRange(startAddr, endAddr));
            return this;
        }

        public InMemoryRodata build() {
            return new InMemoryRodata(words, rodataBlocks, writableRanges);
        }
    }
}
