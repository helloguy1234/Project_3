package riscv.recovery;

/**
 * Read-only memory abstraction enforced by the Block Memory Model for .rodata reads.
 */
public interface RodataMemory {

    /**
     * Reads a 32-bit unsigned little-endian word from read-only memory.
     *
     * @param addr target address to read
     * @param alignment required address alignment in bytes (2 or 4)
     * @return unsigned 32-bit word value
     * @throws RefuseException with {@code RV32_ALIGNMENT} or {@code UNSAFE_MEMORY_LOAD} on violation
     */
    long readWord(long addr, int alignment);

    /**
     * Reads an unsigned 1-, 2-, or 4-byte little-endian element from read-only memory.
     * Defaults to {@link #readWord(long, int)} for 4-byte reads; T02 implementations may override
     * for 1- and 2-byte jump-table elements.
     */
    default long readElement(long addr, int byteSize, int alignment) {
        if (byteSize == 4) {
            return readWord(addr, alignment);
        }
        throw new UnsupportedOperationException("Element size not supported by this RodataMemory: " + byteSize);
    }
}
