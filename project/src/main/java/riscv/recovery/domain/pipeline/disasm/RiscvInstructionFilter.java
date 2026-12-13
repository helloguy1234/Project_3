package riscv.recovery.domain.pipeline.disasm;

/**
 * Pure-Java pre-disassembly padding and encoding filter for RV32I / RV32C candidates.
 */
public final class RiscvInstructionFilter {

    private RiscvInstructionFilter() {}

    /**
     * Returns {@code true} iff the little-endian instruction prefix at the cursor is a plausible
     * RV32I (32-bit) or RV32C (16-bit) instruction under the given alignment and available byte count.
     */
    public static boolean isValidCandidate(int firstHalfword, int availableBytes, int alignment) {
        if (alignment != 2 && alignment != 4) {
            throw new IllegalArgumentException("alignment must be 2 or 4, got: " + alignment);
        }
        if (availableBytes < 2) {
            return false;
        }
        int half = firstHalfword & 0xFFFF;
        if (half == 0x0000 || half == 0xFFFF) {
            return false;
        }
        // Reject 48-bit, 64-bit, and >=80-bit RISC-V encodings (lowest 5 bits all 1s).
        if ((half & 0x1F) == 0x1F) {
            return false;
        }
        if ((half & 0x3) == 0x3) {
            return availableBytes >= 4;
        }
        return alignment <= 2;
    }

    /**
     * Convenience overload inspecting little-endian bytes starting at {@code offset}.
     */
    public static boolean isValidCandidate(byte[] bytes, int offset, int alignment) {
        if (bytes == null || offset < 0 || offset > bytes.length) {
            throw new IllegalArgumentException("Invalid byte buffer offset: " + offset);
        }
        int available = bytes.length - offset;
        if (available < 2) {
            return false;
        }
        int half = (bytes[offset] & 0xFF) | ((bytes[offset + 1] & 0xFF) << 8);
        return isValidCandidate(half, available, alignment);
    }
}
