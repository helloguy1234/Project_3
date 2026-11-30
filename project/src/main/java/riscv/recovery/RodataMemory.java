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
}
