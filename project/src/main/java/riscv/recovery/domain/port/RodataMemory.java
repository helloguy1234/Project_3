package riscv.recovery.domain.port;

import riscv.recovery.domain.model.RefuseException;
/**
 * Read-only memory abstraction enforced by the Block Memory Model for .rodata reads.
 */
public interface RodataMemory {

    /**
     * Reads an unsigned little-endian entry of {@code size} bytes (1, 2, or 4) from read-only memory.
     *
     * @param addr target address to read
     * @param size entry width in bytes (must be 1, 2, or 4)
     * @return unsigned entry value
     * @throws RefuseException with {@code UNSUPPORTED_LOAD_SIZE}, {@code RV32_ALIGNMENT}, or {@code UNSAFE_MEMORY_LOAD}
     */
    long readEntry(long addr, int size);

    /**
     * Returns {@code true} if {@code addr} lies in readable non-writable {@code .rodata} memory.
     */
    default boolean isRodataAddr(long addr) {
        try {
            readEntry(addr, 1);
            return true;
        } catch (RefuseException e) {
            return false;
        }
    }

    /**
     * Reads a 32-bit unsigned little-endian word from read-only memory.
     *
     * @param addr target address to read
     * @param alignment required address alignment in bytes (2 or 4)
     * @return unsigned 32-bit word value
     * @throws RefuseException with {@code RV32_ALIGNMENT} or {@code UNSAFE_MEMORY_LOAD} on violation
     */
    default long readWord(long addr, int alignment) {
        if (Long.remainderUnsigned(addr, alignment) != 0) {
            throw new RefuseException("RV32_ALIGNMENT");
        }
        return readEntry(addr, 4);
    }

    /**
     * Returns an empty read-only memory view that refuses every read while preserving size and
     * alignment validation semantics.
     */
    static RodataMemory empty() {
        return new RodataMemory() {
            @Override
            public long readEntry(long addr, int size) {
                if (size != 1 && size != 2 && size != 4) {
                    throw new RefuseException("UNSUPPORTED_LOAD_SIZE");
                }
                if (Long.remainderUnsigned(addr, size) != 0) {
                    throw new RefuseException("RV32_ALIGNMENT");
                }
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }

            @Override
            public boolean isRodataAddr(long addr) {
                return false;
            }
        };
    }
}
