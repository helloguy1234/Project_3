package riscv.recovery;

import static org.junit.jupiter.api.Assertions.assertEquals;

import ghidra.program.model.pcode.PcodeOp;
import org.junit.jupiter.api.Test;

class BuildHarnessSmokeTest {

    @Test
    void ghidraApiAndJunit5AreWired() {
        assertEquals(6, PcodeOp.BRANCHIND);
    }
}
