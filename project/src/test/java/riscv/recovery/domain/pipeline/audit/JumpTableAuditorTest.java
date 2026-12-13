package riscv.recovery.domain.pipeline.audit;

import riscv.recovery.domain.model.JumpTableAuditResult;
import riscv.recovery.domain.model.OracleContext;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;

class JumpTableAuditorTest {

    @Test
    void passesWhenAllTargetsLieStrictlyInsideFunctionRange() {
        OracleContext oracle = new OracleContext(
                0x10050L,
                0x10040L,
                0x10100L,
                List.of(0x11000L),
                List.of(new TextRange(0x10000L, 0x10200L)));

        JumpTableAuditResult result = JumpTableAuditor.audit(
                List.of(0x100A0L, 0x10040L, 0x10060L, 0x100FCL, 0x10060L), oracle);

        assertTrue(result.clean());
        assertEquals(List.of(0x10040L, 0x10060L, 0x100A0L, 0x100FCL), result.inFunctionTargets());
        assertEquals(List.of(), result.crossFunctionTargets());
    }

    @Test
    void detectsTargetsBelowPrevFuncEntryAndAtOrAboveNextFuncEntryAsCrossFunction() {
        OracleContext oracle = new OracleContext(
                0x10050L,
                0x10040L,
                0x10100L,
                List.of(0x11000L),
                List.of(new TextRange(0x10000L, 0x10200L)));

        JumpTableAuditResult result = JumpTableAuditor.audit(
                List.of(0x10120L, 0x10060L, 0x1003CL, 0x10100L, 0x10080L, 0x1003CL, 0x10100L),
                oracle);

        assertFalse(result.clean());
        assertEquals(List.of(0x10060L, 0x10080L), result.inFunctionTargets());
        assertEquals(List.of(0x1003CL, 0x10100L, 0x10120L), result.crossFunctionTargets());
    }

    @Test
    void handlesUnsignedHigh32BitAddressesAndEmptyTargets() {
        OracleContext highOracle = new OracleContext(
                0x80000050L,
                0x80000040L,
                0x80000100L,
                List.of(),
                List.of(new TextRange(0x80000000L, 0x80001000L)));

        JumpTableAuditResult highRes = JumpTableAuditor.audit(
                List.of(0x80000080L, 0x7FFFFFFCL, 0x80000100L, 0x90000000L), highOracle);
        assertFalse(highRes.clean());
        assertEquals(List.of(0x80000080L), highRes.inFunctionTargets());
        assertEquals(List.of(0x7FFFFFFCL, 0x80000100L, 0x90000000L), highRes.crossFunctionTargets());

        JumpTableAuditResult emptyRes = JumpTableAuditor.audit(List.of(), highOracle);
        assertTrue(emptyRes.clean());
        assertEquals(List.of(), emptyRes.inFunctionTargets());
        assertEquals(List.of(), emptyRes.crossFunctionTargets());
    }
}
