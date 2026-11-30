package riscv.recovery;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import riscv.recovery.RecoveryOptions.Mode;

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
                () -> RecoveryOptions.parse(new String[] {"--unknown-flag"}));
    }
}
