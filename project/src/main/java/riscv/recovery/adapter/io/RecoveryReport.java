package riscv.recovery.adapter.io;

import java.util.List;

/**
 * Structured telemetry report for {@code RV32IBPARecoveryPlugin} with zero-dependency JSON
 * serialization.
 */
public record RecoveryReport(
        String program,
        String mode,
        int alignment,
        int baselineCleanSitesSkipped,
        int orphanInstructionsDisassembled,
        int orphanSitesDisassembled,
        int orphanFunctionsCreated,
        int sitesCleanedByInfraOnly,
        int residualNonCleanSites,
        int sitesRecoveredBySolver,
        List<SiteTelemetry> sites,
        long totalElapsedMs,
        boolean auditCleanTables,
        int cleanTablesAudited,
        int cleanTablesWithCrossFunctionEdges,
        List<CleanTableAuditTelemetry> cleanTableAudits) {

    public RecoveryReport {
        sites = sites == null ? List.of() : List.copyOf(sites);
        cleanTableAudits = cleanTableAudits == null ? List.of() : List.copyOf(cleanTableAudits);
    }

    public RecoveryReport(
            String program,
            String mode,
            int alignment,
            int baselineCleanSitesSkipped,
            int orphanInstructionsDisassembled,
            int orphanSitesDisassembled,
            int orphanFunctionsCreated,
            int sitesCleanedByInfraOnly,
            int residualNonCleanSites,
            int sitesRecoveredBySolver,
            List<SiteTelemetry> sites) {
        this(
                program,
                mode,
                alignment,
                baselineCleanSitesSkipped,
                orphanInstructionsDisassembled,
                orphanSitesDisassembled,
                orphanFunctionsCreated,
                sitesCleanedByInfraOnly,
                residualNonCleanSites,
                sitesRecoveredBySolver,
                sites,
                0L,
                false,
                0,
                0,
                List.of());
    }

    public record SiteTelemetry(
            String address,
            String source,
            boolean ghidraCleanBefore,
            boolean ghidraCleanAfter,
            String action,
            List<String> targets,
            String reason,
            String graphSource,
            long elapsedMs) {

        public SiteTelemetry {
            targets = targets == null ? List.of() : List.copyOf(targets);
        }

        public SiteTelemetry(
                String address,
                String source,
                boolean ghidraCleanBefore,
                boolean ghidraCleanAfter,
                String action,
                List<String> targets,
                String reason) {
            this(address, source, ghidraCleanBefore, ghidraCleanAfter, action, targets, reason, null, 0L);
        }
    }

    public record CleanTableAuditTelemetry(
            String address,
            String prevFuncEntry,
            String nextFuncEntry,
            boolean clean,
            List<String> targets,
            List<String> crossFunctionTargets) {

        public CleanTableAuditTelemetry {
            targets = targets == null ? List.of() : List.copyOf(targets);
            crossFunctionTargets =
                    crossFunctionTargets == null ? List.of() : List.copyOf(crossFunctionTargets);
        }

        public CleanTableAuditTelemetry(
                String address,
                long prevFuncEntry,
                long nextFuncEntry,
                boolean clean,
                List<String> targets,
                List<String> crossFunctionTargets) {
            this(
                    address,
                    "0x" + Long.toHexString(prevFuncEntry),
                    "0x" + Long.toHexString(nextFuncEntry),
                    clean,
                    targets,
                    crossFunctionTargets);
        }
    }

    public String toJson() {
        StringBuilder sb = new StringBuilder(512);
        sb.append("{\n");
        appendStringField(sb, 2, "program", program, true);
        appendStringField(sb, 2, "mode", mode, true);
        appendIntField(sb, 2, "alignment", alignment, true);
        appendIntField(sb, 2, "baseline_clean_sites_skipped", baselineCleanSitesSkipped, true);
        appendIntField(sb, 2, "orphan_instructions_disassembled", orphanInstructionsDisassembled, true);
        appendIntField(sb, 2, "orphan_sites_disassembled", orphanSitesDisassembled, true);
        appendIntField(sb, 2, "orphan_functions_created", orphanFunctionsCreated, true);
        appendIntField(sb, 2, "sites_cleaned_by_infra_only", sitesCleanedByInfraOnly, true);
        appendIntField(sb, 2, "residual_non_clean_sites", residualNonCleanSites, true);
        appendIntField(sb, 2, "sites_recovered_by_solver", sitesRecoveredBySolver, true);
        appendLongField(sb, 2, "total_elapsed_ms", totalElapsedMs, true);
        appendBoolField(sb, 2, "audit_clean_tables", auditCleanTables, true);
        appendIntField(sb, 2, "clean_tables_audited", cleanTablesAudited, true);
        appendIntField(sb, 2, "clean_tables_with_cross_function_edges", cleanTablesWithCrossFunctionEdges, true);

        indent(sb, 2).append("\"sites\": [");
        if (sites.isEmpty()) {
            sb.append("],\n");
        } else {
            sb.append('\n');
            for (int i = 0; i < sites.size(); i++) {
                appendSite(sb, sites.get(i), i + 1 < sites.size());
            }
            indent(sb, 2).append("],\n");
        }

        indent(sb, 2).append("\"clean_table_audits\": [");
        if (cleanTableAudits.isEmpty()) {
            sb.append("]\n");
        } else {
            sb.append('\n');
            for (int i = 0; i < cleanTableAudits.size(); i++) {
                appendCleanTableAudit(sb, cleanTableAudits.get(i), i + 1 < cleanTableAudits.size());
            }
            indent(sb, 2).append("]\n");
        }
        sb.append('}');
        return sb.toString();
    }

    private static void appendSite(StringBuilder sb, SiteTelemetry site, boolean comma) {
        indent(sb, 4).append("{\n");
        appendStringField(sb, 6, "address", site.address(), true);
        appendStringField(sb, 6, "source", site.source(), true);
        appendBoolField(sb, 6, "ghidra_clean_before", site.ghidraCleanBefore(), true);
        appendBoolField(sb, 6, "ghidra_clean_after", site.ghidraCleanAfter(), true);
        appendStringField(sb, 6, "action", site.action(), true);
        appendStringArrayField(sb, 6, "targets", site.targets(), true);
        appendStringField(sb, 6, "reason", site.reason(), true);
        appendStringField(sb, 6, "graph_source", site.graphSource(), true);
        appendLongField(sb, 6, "elapsed_ms", site.elapsedMs(), false);
        indent(sb, 4).append('}');
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendCleanTableAudit(
            StringBuilder sb, CleanTableAuditTelemetry audit, boolean comma) {
        indent(sb, 4).append("{\n");
        appendStringField(sb, 6, "address", audit.address(), true);
        appendStringField(sb, 6, "prev_func_entry", audit.prevFuncEntry(), true);
        appendStringField(sb, 6, "next_func_entry", audit.nextFuncEntry(), true);
        appendBoolField(sb, 6, "clean", audit.clean(), true);
        appendStringArrayField(sb, 6, "targets", audit.targets(), true);
        appendStringArrayField(sb, 6, "cross_function_targets", audit.crossFunctionTargets(), false);
        indent(sb, 4).append('}');
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendStringField(StringBuilder sb, int spaces, String key, String value, boolean comma) {
        indent(sb, spaces).append('"');
        escapeJsonInto(sb, key);
        sb.append("\": ");
        appendJsonStringOrNull(sb, value);
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendIntField(StringBuilder sb, int spaces, String key, int value, boolean comma) {
        indent(sb, spaces).append('"');
        escapeJsonInto(sb, key);
        sb.append("\": ").append(value);
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendLongField(StringBuilder sb, int spaces, String key, long value, boolean comma) {
        indent(sb, spaces).append('"');
        escapeJsonInto(sb, key);
        sb.append("\": ").append(value);
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendBoolField(StringBuilder sb, int spaces, String key, boolean value, boolean comma) {
        indent(sb, spaces).append('"');
        escapeJsonInto(sb, key);
        sb.append("\": ").append(value);
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendStringArrayField(
            StringBuilder sb, int spaces, String key, List<String> values, boolean comma) {
        indent(sb, spaces).append('"');
        escapeJsonInto(sb, key);
        sb.append("\": [");
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) {
                sb.append(", ");
            }
            appendJsonStringOrNull(sb, values.get(i));
        }
        sb.append(']');
        if (comma) {
            sb.append(',');
        }
        sb.append('\n');
    }

    private static void appendJsonStringOrNull(StringBuilder sb, String value) {
        if (value == null) {
            sb.append("null");
        } else {
            sb.append('"');
            escapeJsonInto(sb, value);
            sb.append('"');
        }
    }

    private static StringBuilder indent(StringBuilder sb, int spaces) {
        for (int i = 0; i < spaces; i++) {
            sb.append(' ');
        }
        return sb;
    }

    private static void escapeJsonInto(StringBuilder sb, String raw) {
        for (int i = 0; i < raw.length(); i++) {
            char c = raw.charAt(i);
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                case '\b' -> sb.append("\\b");
                case '\f' -> sb.append("\\f");
                case '\n' -> sb.append("\\n");
                case '\r' -> sb.append("\\r");
                case '\t' -> sb.append("\\t");
                default -> {
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
                }
            }
        }
    }
}
