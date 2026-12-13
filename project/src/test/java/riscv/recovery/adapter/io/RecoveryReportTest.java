package riscv.recovery.adapter.io;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import riscv.recovery.adapter.io.RecoveryReport.CleanTableAuditTelemetry;
import riscv.recovery.adapter.io.RecoveryReport.SiteTelemetry;

class RecoveryReportTest {

    @Test
    void serializesAllRequiredTelemetryFieldsAndEscapesStringsCleanly() {
        RecoveryReport report = new RecoveryReport(
                "prog\"with\\special\n\t\u0007.elf",
                "infra-only",
                2,
                3,
                42,
                5,
                2,
                1,
                4,
                0,
                List.of(
                        new SiteTelemetry(
                                "0x10020",
                                "baseline",
                                true,
                                true,
                                "SKIPPED_BASELINE_CLEAN",
                                List.of("0x10040", "0x10048"),
                                null),
                        new SiteTelemetry(
                                "0x10080",
                                "orphan_disassembled",
                                false,
                                false,
                                "INFRA_ONLY_DEFERRED",
                                List.of(),
                                "line1\"q\"\\b\f\r\n\t")));

        String json = report.toJson();

        // Ensure raw unescaped control chars/quotes do not leak into JSON string literals
        assertFalse(json.contains("\u0007"));

        @SuppressWarnings("unchecked")
        Map<String, Object> parsed = (Map<String, Object>) parseJson(json);

        assertEquals("prog\"with\\special\n\t\u0007.elf", parsed.get("program"));
        assertEquals("infra-only", parsed.get("mode"));
        assertEquals(2L, parsed.get("alignment"));
        assertEquals(3L, parsed.get("baseline_clean_sites_skipped"));
        assertEquals(42L, parsed.get("orphan_instructions_disassembled"));
        assertEquals(5L, parsed.get("orphan_sites_disassembled"));
        assertEquals(2L, parsed.get("orphan_functions_created"));
        assertEquals(1L, parsed.get("sites_cleaned_by_infra_only"));
        assertEquals(4L, parsed.get("residual_non_clean_sites"));
        assertEquals(0L, parsed.get("sites_recovered_by_solver"));

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> sites = (List<Map<String, Object>>) parsed.get("sites");
        assertEquals(2, sites.size());

        Map<String, Object> s0 = sites.get(0);
        assertEquals("0x10020", s0.get("address"));
        assertEquals("baseline", s0.get("source"));
        assertEquals(Boolean.TRUE, s0.get("ghidra_clean_before"));
        assertEquals(Boolean.TRUE, s0.get("ghidra_clean_after"));
        assertEquals("SKIPPED_BASELINE_CLEAN", s0.get("action"));
        assertEquals(List.of("0x10040", "0x10048"), s0.get("targets"));
        assertTrue(s0.containsKey("reason"));
        assertNull(s0.get("reason"));

        Map<String, Object> s1 = sites.get(1);
        assertEquals("0x10080", s1.get("address"));
        assertEquals("orphan_disassembled", s1.get("source"));
        assertEquals(Boolean.FALSE, s1.get("ghidra_clean_before"));
        assertEquals(Boolean.FALSE, s1.get("ghidra_clean_after"));
        assertEquals("INFRA_ONLY_DEFERRED", s1.get("action"));
        assertEquals(List.of(), s1.get("targets"));
        assertEquals("line1\"q\"\\b\f\r\n\t", s1.get("reason"));
        assertTrue(s0.containsKey("graph_source"));
        assertNull(s0.get("graph_source"));
        assertEquals(0L, s0.get("elapsed_ms"));
        assertEquals(0L, parsed.get("total_elapsed_ms"));
        assertEquals(Boolean.FALSE, parsed.get("audit_clean_tables"));
        assertEquals(0L, parsed.get("clean_tables_audited"));
        assertEquals(0L, parsed.get("clean_tables_with_cross_function_edges"));
        assertEquals(List.of(), parsed.get("clean_table_audits"));
    }

    @Test
    void serializesTimingGraphSourceAndCleanTableAuditTelemetry() {
        RecoveryReport report = new RecoveryReport(
                "lua_switch.stripped.elf",
                "full",
                4,
                2,
                10,
                1,
                1,
                0,
                2,
                1,
                List.of(
                        new SiteTelemetry(
                                "0x10100",
                                "baseline",
                                false,
                                true,
                                "RECOVERED_BY_SOLVER",
                                List.of("0x10120", "0x10140"),
                                null,
                                "high_pcode",
                                17L),
                        new SiteTelemetry(
                                "0x10200",
                                "orphan_disassembled",
                                false,
                                false,
                                "REFUSED_BY_SOLVER",
                                List.of(),
                                "UNKNOWN_INPUT",
                                "raw_pcode",
                                5L)),
                1234L,
                true,
                2,
                1,
                List.of(
                        new CleanTableAuditTelemetry(
                                "0x10040",
                                0x10000L,
                                0x10080L,
                                true,
                                List.of("0x10050", "0x10060"),
                                List.of()),
                        new CleanTableAuditTelemetry(
                                "0x10300",
                                "0x10280",
                                "0x10380",
                                false,
                                List.of("0x10320", "0x10400"),
                                List.of("0x10400"))));

        String json = report.toJson();

        @SuppressWarnings("unchecked")
        Map<String, Object> parsed = (Map<String, Object>) parseJson(json);

        assertEquals(1234L, parsed.get("total_elapsed_ms"));
        assertEquals(Boolean.TRUE, parsed.get("audit_clean_tables"));
        assertEquals(2L, parsed.get("clean_tables_audited"));
        assertEquals(1L, parsed.get("clean_tables_with_cross_function_edges"));

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> sites = (List<Map<String, Object>>) parsed.get("sites");
        assertEquals("high_pcode", sites.get(0).get("graph_source"));
        assertEquals(17L, sites.get(0).get("elapsed_ms"));
        assertEquals("raw_pcode", sites.get(1).get("graph_source"));
        assertEquals(5L, sites.get(1).get("elapsed_ms"));

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> audits = (List<Map<String, Object>>) parsed.get("clean_table_audits");
        assertEquals(2, audits.size());

        Map<String, Object> a0 = audits.get(0);
        assertEquals("0x10040", a0.get("address"));
        assertEquals("0x10000", a0.get("prev_func_entry"));
        assertEquals("0x10080", a0.get("next_func_entry"));
        assertEquals(Boolean.TRUE, a0.get("clean"));
        assertEquals(List.of("0x10050", "0x10060"), a0.get("targets"));
        assertEquals(List.of(), a0.get("cross_function_targets"));

        Map<String, Object> a1 = audits.get(1);
        assertEquals("0x10300", a1.get("address"));
        assertEquals("0x10280", a1.get("prev_func_entry"));
        assertEquals("0x10380", a1.get("next_func_entry"));
        assertEquals(Boolean.FALSE, a1.get("clean"));
        assertEquals(List.of("0x10320", "0x10400"), a1.get("targets"));
        assertEquals(List.of("0x10400"), a1.get("cross_function_targets"));
    }

    private static Object parseJson(String json) {
        return new StrictJsonParser(json).parse();
    }

    private static final class StrictJsonParser {
        private final String src;
        private int pos = 0;

        StrictJsonParser(String src) {
            this.src = src;
        }

        Object parse() {
            Object val = parseValue();
            skipWs();
            if (pos != src.length()) {
                throw new IllegalStateException("Trailing content at " + pos);
            }
            return val;
        }

        private Object parseValue() {
            skipWs();
            char c = src.charAt(pos);
            return switch (c) {
                case '{' -> parseObject();
                case '[' -> parseArray();
                case '"' -> parseString();
                case 't' -> {
                    expect("true");
                    yield Boolean.TRUE;
                }
                case 'f' -> {
                    expect("false");
                    yield Boolean.FALSE;
                }
                case 'n' -> {
                    expect("null");
                    yield null;
                }
                default -> parseNumber();
            };
        }

        private Map<String, Object> parseObject() {
            pos++;
            Map<String, Object> map = new LinkedHashMap<>();
            skipWs();
            if (src.charAt(pos) == '}') {
                pos++;
                return map;
            }
            while (true) {
                skipWs();
                String key = parseString();
                skipWs();
                if (src.charAt(pos++) != ':') {
                    throw new IllegalStateException("Expected ':'");
                }
                Object val = parseValue();
                map.put(key, val);
                skipWs();
                char sep = src.charAt(pos++);
                if (sep == '}') {
                    break;
                }
                if (sep != ',') {
                    throw new IllegalStateException("Expected ',' or '}'");
                }
            }
            return map;
        }

        private List<Object> parseArray() {
            pos++;
            List<Object> list = new ArrayList<>();
            skipWs();
            if (src.charAt(pos) == ']') {
                pos++;
                return list;
            }
            while (true) {
                list.add(parseValue());
                skipWs();
                char sep = src.charAt(pos++);
                if (sep == ']') {
                    break;
                }
                if (sep != ',') {
                    throw new IllegalStateException("Expected ',' or ']'");
                }
            }
            return list;
        }

        private String parseString() {
            if (src.charAt(pos++) != '"') {
                throw new IllegalStateException("Expected '\"'");
            }
            StringBuilder sb = new StringBuilder();
            while (true) {
                char c = src.charAt(pos++);
                if (c == '"') {
                    return sb.toString();
                }
                if (c < 0x20) {
                    throw new IllegalStateException("Unescaped control char: " + (int) c);
                }
                if (c == '\\') {
                    char esc = src.charAt(pos++);
                    switch (esc) {
                        case '"', '\\', '/' -> sb.append(esc);
                        case 'b' -> sb.append('\b');
                        case 'f' -> sb.append('\f');
                        case 'n' -> sb.append('\n');
                        case 'r' -> sb.append('\r');
                        case 't' -> sb.append('\t');
                        case 'u' -> {
                            int cp = Integer.parseInt(src.substring(pos, pos + 4), 16);
                            sb.append((char) cp);
                            pos += 4;
                        }
                        default -> throw new IllegalStateException("Invalid escape: \\" + esc);
                    }
                } else {
                    sb.append(c);
                }
            }
        }

        private Long parseNumber() {
            int start = pos;
            if (src.charAt(pos) == '-') {
                pos++;
            }
            while (pos < src.length() && Character.isDigit(src.charAt(pos))) {
                pos++;
            }
            return Long.parseLong(src.substring(start, pos));
        }

        private void expect(String literal) {
            if (!src.startsWith(literal, pos)) {
                throw new IllegalStateException("Expected " + literal);
            }
            pos += literal.length();
        }

        private void skipWs() {
            while (pos < src.length() && Character.isWhitespace(src.charAt(pos))) {
                pos++;
            }
        }
    }
}
