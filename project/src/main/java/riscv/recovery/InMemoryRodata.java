package riscv.recovery;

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
        boolean contains(long addr) {
            return Long.compareUnsigned(addr, start) >= 0 && Long.compareUnsigned(addr, end) < 0;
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

    @Override
    public long readWord(long addr, int alignment) {
        if (Long.remainderUnsigned(addr, alignment) != 0) {
            throw new RefuseException("RV32_ALIGNMENT");
        }
        for (AddrRange rw : writableRanges) {
            if (rw.contains(addr)) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
        }
        Long word = words.get(addr);
        if (word != null) {
            return word & 0xFFFFFFFFL;
        }
        for (RodataBlock block : rodataBlocks) {
            if (block.data.length < 4) {
                continue;
            }
            long offset = addr - block.start;
            if (Long.compareUnsigned(addr, block.start) >= 0
                    && offset <= (long) block.data.length - 4L) {
                int raw = ByteBuffer.wrap(block.data, (int) offset, 4)
                        .order(ByteOrder.LITTLE_ENDIAN)
                        .getInt();
                return Integer.toUnsignedLong(raw);
            }
        }
        throw new RefuseException("UNSAFE_MEMORY_LOAD");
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
