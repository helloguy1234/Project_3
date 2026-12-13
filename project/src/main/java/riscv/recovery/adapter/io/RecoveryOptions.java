package riscv.recovery.adapter.io;

import java.nio.file.Path;
import java.util.Optional;

/**
 * Command-line options for {@code RV32IBPARecoveryPlugin}.
 */
public final class RecoveryOptions {

    public enum Mode {
        FULL("full"),
        INFRA_ONLY("infra-only");

        private final String cliValue;

        Mode(String cliValue) {
            this.cliValue = cliValue;
        }

        public String cliValue() {
            return cliValue;
        }

        public static Mode fromCliValue(String value) {
            for (Mode mode : values()) {
                if (mode.cliValue.equals(value)) {
                    return mode;
                }
            }
            throw new IllegalArgumentException("Invalid --mode value: " + value);
        }
    }

    private static final String MODE_PREFIX = "--mode=";
    private static final String JSON_OUT_PREFIX = "--json-out=";
    private static final String AUDIT_CLEAN_TABLES_FLAG = "--audit-clean-tables";

    private final Mode mode;
    private final Path jsonOut;
    private final boolean auditCleanTables;

    private RecoveryOptions(Mode mode, Path jsonOut, boolean auditCleanTables) {
        this.mode = mode;
        this.jsonOut = jsonOut;
        this.auditCleanTables = auditCleanTables;
    }

    public static RecoveryOptions parse(String[] args) {
        Mode mode = Mode.FULL;
        Path jsonOut = null;
        boolean auditCleanTables = false;
        if (args != null) {
            for (String arg : args) {
                if (arg == null) {
                    throw new IllegalArgumentException("Null argument is not allowed");
                }
                if (arg.startsWith(MODE_PREFIX)) {
                    String value = arg.substring(MODE_PREFIX.length());
                    if (value.isBlank()) {
                        throw new IllegalArgumentException("Missing value for --mode");
                    }
                    mode = Mode.fromCliValue(value);
                } else if ("--mode".equals(arg)) {
                    throw new IllegalArgumentException("Missing value for --mode (expected --mode=<full|infra-only>)");
                } else if (arg.startsWith(JSON_OUT_PREFIX)) {
                    String value = arg.substring(JSON_OUT_PREFIX.length());
                    if (value.isBlank()) {
                        throw new IllegalArgumentException("Missing value for --json-out");
                    }
                    jsonOut = Path.of(value);
                } else if ("--json-out".equals(arg)) {
                    throw new IllegalArgumentException("Missing value for --json-out (expected --json-out=<path>)");
                } else if (AUDIT_CLEAN_TABLES_FLAG.equals(arg)) {
                    auditCleanTables = true;
                } else {
                    throw new IllegalArgumentException("Unknown argument: " + arg);
                }
            }
        }
        return new RecoveryOptions(mode, jsonOut, auditCleanTables);
    }

    public Mode mode() {
        return mode;
    }

    public Optional<Path> jsonOut() {
        return Optional.ofNullable(jsonOut);
    }

    public boolean auditCleanTables() {
        return auditCleanTables;
    }
}
