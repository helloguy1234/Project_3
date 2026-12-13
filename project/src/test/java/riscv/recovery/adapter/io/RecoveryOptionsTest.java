package riscv.recovery.adapter.io;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import riscv.recovery.adapter.io.RecoveryOptions.Mode;

class RecoveryOptionsTest {

    @Test
    void defaultsToFullModeWithoutJsonOutAndParsesValidFlags() {
        RecoveryOptions defaults = RecoveryOptions.parse(new String[0]);
        assertEquals(Mode.FULL, defaults.mode());
        assertEquals("full", defaults.mode().cliValue());
        assertTrue(defaults.jsonOut().isEmpty());

        RecoveryOptions nullArgs = RecoveryOptions.parse(null);
        assertEquals(Mode.FULL, nullArgs.mode());
        assertTrue(nullArgs.jsonOut().isEmpty());

        RecoveryOptions infraOnly = RecoveryOptions.parse(
                new String[] {"--mode=infra-only", "--json-out=build/report.json"});
        assertEquals(Mode.INFRA_ONLY, infraOnly.mode());
        assertEquals("infra-only", infraOnly.mode().cliValue());
        assertEquals(Path.of("build/report.json"), infraOnly.jsonOut().orElseThrow());

        RecoveryOptions explicitFull = RecoveryOptions.parse(new String[] {"--mode=full"});
        assertEquals(Mode.FULL, explicitFull.mode());
        assertTrue(explicitFull.jsonOut().isEmpty());
        assertFalse(defaults.auditCleanTables());
        assertFalse(nullArgs.auditCleanTables());
        assertFalse(infraOnly.auditCleanTables());
        assertFalse(explicitFull.auditCleanTables());
    }

    @Test
    void parsesAuditCleanTablesFlagAloneAndCombinedWithOtherFlags() {
        RecoveryOptions auditOnly = RecoveryOptions.parse(new String[] {"--audit-clean-tables"});
        assertEquals(Mode.FULL, auditOnly.mode());
        assertTrue(auditOnly.jsonOut().isEmpty());
        assertTrue(auditOnly.auditCleanTables());

        RecoveryOptions combinedFull = RecoveryOptions.parse(new String[] {
                "--mode=full", "--json-out=out/full.json", "--audit-clean-tables"
        });
        assertEquals(Mode.FULL, combinedFull.mode());
        assertEquals(Path.of("out/full.json"), combinedFull.jsonOut().orElseThrow());
        assertTrue(combinedFull.auditCleanTables());

        RecoveryOptions combinedInfra = RecoveryOptions.parse(new String[] {
                "--audit-clean-tables", "--mode=infra-only", "--json-out=out/infra.json"
        });
        assertEquals(Mode.INFRA_ONLY, combinedInfra.mode());
        assertEquals(Path.of("out/infra.json"), combinedInfra.jsonOut().orElseThrow());
        assertTrue(combinedInfra.auditCleanTables());
    }

    @Test
    void rejectsInvalidModeMissingValuesAndUnknownArguments() {
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--mode=bogus"}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--mode="}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--mode"}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--json-out="}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--json-out"}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--audit-clean-tables=true"}));
        assertThrows(IllegalArgumentException.class,
                () -> RecoveryOptions.parse(new String[] {"--unknown-flag"}));
    }
}
