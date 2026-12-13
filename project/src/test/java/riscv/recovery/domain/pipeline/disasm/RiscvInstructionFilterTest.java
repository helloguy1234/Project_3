package riscv.recovery.domain.pipeline.disasm;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class RiscvInstructionFilterTest {

    @Test
    void rejectsZeroPaddingAllOnesNonRv32iLongEncodingsAndInsufficientBytes() {
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0000, 4, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0000, 4, 4));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0xFFFF, 4, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0xFFFF, 4, 4));

        // 48-bit (0b...011111), 64-bit (0b...111111), 80+-bit (0b...1111111)
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x001F, 8, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x003F, 8, 4));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x007F, 8, 2));

        // Valid 32-bit RV32I prefix (jalr: 0x0067) needs 4 bytes available
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0067, 2, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0067, 3, 4));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0001, 1, 2));
    }

    @Test
    void acceptsValidRv32iAndRespectsAlignmentForRv32c() {
        // 32-bit RV32I encodings: nop (0x0013), jalr (0x0067)
        assertTrue(RiscvInstructionFilter.isValidCandidate(0x0013, 4, 4));
        assertTrue(RiscvInstructionFilter.isValidCandidate(0x0067, 4, 2));

        // 16-bit RV32C encodings: c.nop (0x0001), c.jr ra (0x8082)
        assertTrue(RiscvInstructionFilter.isValidCandidate(0x0001, 2, 2));
        assertTrue(RiscvInstructionFilter.isValidCandidate(0x8082, 2, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x0001, 4, 4));
        assertFalse(RiscvInstructionFilter.isValidCandidate(0x8082, 4, 4));

        // Little-endian byte slice helper: [0x82, 0x80] -> 0x8082
        byte[] rvcBytes = new byte[] {(byte) 0x82, (byte) 0x80};
        assertTrue(RiscvInstructionFilter.isValidCandidate(rvcBytes, 0, 2));
        assertFalse(RiscvInstructionFilter.isValidCandidate(rvcBytes, 0, 4));
    }
}
