package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.EvaluationResult;
import riscv.recovery.domain.model.EvaluationStatus;
import riscv.recovery.adapter.memory.InMemoryRodata;
import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.model.UnifiedGraph.Node;

class T3NestedParityTest {

    // Standalone fixture snapshot of the Ghidra 12.1.4 High P-code SSA def-use graph
    // for T3_nested.elf at indirect jump site ram:0001002c (no dependency on benchmark/).
    private static final String T3_NESTED_TARGET_JSON = """
            {
              "program": "T3_nested.elf",
              "site": "ram:0001002c",
              "highOpcode": "CALLIND",
              "root": 0,
              "nodes": [
                {
                  "id": 0,
                  "size": 4,
                  "storage": "(register, 0x2014, 4)",
                  "opcode": "MULTIEQUAL",
                  "at": "(ram, 0x1002c, 32, 0)",
                  "inputs": [1, 9]
                },
                {
                  "id": 1,
                  "size": 4,
                  "storage": "(register, 0x2014, 4)",
                  "opcode": "CAST",
                  "at": "(ram, 0x1001c, 38, 2)",
                  "inputs": [2]
                },
                {
                  "id": 2,
                  "size": 4,
                  "storage": "(unique, 0x10000009, 4)",
                  "opcode": "INT_ADD",
                  "at": "(ram, 0x1001c, 10, 1)",
                  "inputs": [3, 8]
                },
                {
                  "id": 3,
                  "size": 4,
                  "storage": "(unique, 0x800, 4)",
                  "opcode": "MULTIEQUAL",
                  "at": "(ram, 0x1001c, 36, 0)",
                  "inputs": [4, 6]
                },
                {
                  "id": 4,
                  "size": 4,
                  "storage": "(unique, 0x800, 4)",
                  "opcode": "COPY",
                  "at": "(ram, 0x1000c, 6, 0)",
                  "inputs": [5]
                },
                {
                  "id": 5,
                  "size": 4,
                  "storage": "(const, 0x7c, 4)",
                  "constant": "124"
                },
                {
                  "id": 6,
                  "size": 4,
                  "storage": "(unique, 0x800, 4)",
                  "opcode": "COPY",
                  "at": "(ram, 0x10018, 17, 0)",
                  "inputs": [7]
                },
                {
                  "id": 7,
                  "size": 4,
                  "storage": "(const, 0x5c, 4)",
                  "constant": "92"
                },
                {
                  "id": 8,
                  "size": 4,
                  "storage": "(const, 0x10004, 4)",
                  "constant": "65540"
                },
                {
                  "id": 9,
                  "size": 4,
                  "storage": "(register, 0x2014, 4)",
                  "opcode": "CAST",
                  "at": "(ram, 0x10028, 37, 1)",
                  "inputs": [10]
                },
                {
                  "id": 10,
                  "size": 4,
                  "storage": "(unique, 0x10000005, 4)",
                  "opcode": "PTRSUB",
                  "at": "(ram, 0x10028, 22, 0)",
                  "inputs": [11, 12]
                },
                {
                  "id": 11,
                  "size": 4,
                  "storage": "(const, 0x0, 4)",
                  "constant": "0"
                },
                {
                  "id": 12,
                  "size": 4,
                  "storage": "(const, 0x100a0, 4)",
                  "constant": "65696"
                }
              ]
            }
            """;

    @Test
    void matchesT3NestedReferenceExportAndLimitBehaviors() {
        UnifiedGraph graph = parseGraph(T3_NESTED_TARGET_JSON);

        EvaluationResult ok = new FiniteSetEvaluator().evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, ok.status);
        assertEquals(
                List.of("0x10060", "0x10080", "0x100a0"),
                ok.targets.stream().map(t -> String.format("0x%x", t)).toList());
        assertEquals("[0x10060, 0x10080, 0x100a0]", ok.formatTargets());

        EvaluationResult setLimit = new FiniteSetEvaluator(2, 200, 100)
                .evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, setLimit.status);
        assertEquals("SET_LIMIT", setLimit.reason);

        EvaluationResult budgetLimit = new FiniteSetEvaluator(8, 1, 100)
                .evaluate(graph, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.REFUSED, budgetLimit.status);
        assertEquals("BUDGET", budgetLimit.reason);

        // Verify optional LocalGuard ("BLTU"|"BGEU") and OracleContext (TextRange) preserve semantics
        UnifiedGraph withContext = new UnifiedGraph(
                4,
                graph.root,
                graph.nodes,
                new LocalGuard(2, 0x10010L, "BLTU"),
                new OracleContext(
                        0x1002cL,
                        0x10000L,
                        0x10100L,
                        List.of(0x11000L),
                        List.of(new TextRange(0x10000L, 0x10100L))));
        EvaluationResult withCtxRes = new FiniteSetEvaluator().evaluate(withContext, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, withCtxRes.status);
        assertEquals(ok.targets, withCtxRes.targets);
        assertEquals("BLTU", withContext.localGuard().orElseThrow().op());
        assertEquals(new TextRange(0x10000L, 0x10100L), withContext.oracleContext().orElseThrow().validTextRanges().get(0));

        assertThrows(IllegalArgumentException.class, () -> new LocalGuard(2, 0x10010L, "INT_LESS"));

        UnifiedGraph parsedOptional = parseGraph("""
                {
                  "alignment": 4,
                  "root": 0,
                  "nodes": [{"id": 0, "size": 4, "constant": "0x10060"}],
                  "local_guard": {"upper_bound": 3, "cond_addr": "0x10014", "op": "BGEU"},
                  "oracle_ctx": {
                    "site_addr": "0x1002c",
                    "prev_func_entry": "0x10000",
                    "next_func_entry": "0x10100",
                    "rodata_stakes": ["0x11000"],
                    "valid_text_ranges": [["0x10000", "0x10100"]]
                  }
                }
                """);
        assertEquals("BGEU", parsedOptional.localGuard().orElseThrow().op());
        assertEquals(List.of(0x11000L), parsedOptional.oracleContext().orElseThrow().rodataStakes());
        assertEquals(List.of(0x10060L), new FiniteSetEvaluator().evaluate(parsedOptional, InMemoryRodata.empty()).targets);
    }

    @SuppressWarnings("unchecked")
    private static UnifiedGraph parseGraph(String json) {
        Map<String, Object> doc = (Map<String, Object>) new MiniJson(json).parseValue();
        int alignment = doc.containsKey("alignment") ? ((Number) doc.get("alignment")).intValue() : 4;
        int root = ((Number) doc.get("root")).intValue();
        List<Object> rawNodes = (List<Object>) doc.get("nodes");
        List<Node> nodes = new ArrayList<>();
        for (Object item : rawNodes) {
            Map<String, Object> m = (Map<String, Object>) item;
            int id = ((Number) m.get("id")).intValue();
            int size = ((Number) m.get("size")).intValue();
            String opcode = (String) m.get("opcode");
            String storage = (String) m.get("storage");
            Long constant = m.containsKey("constant") ? parseLongToken(String.valueOf(m.get("constant"))) : null;
            List<Integer> inputs = new ArrayList<>();
            if (m.containsKey("inputs")) {
                for (Object inp : (List<Object>) m.get("inputs")) {
                    inputs.add(((Number) inp).intValue());
                }
            }
            nodes.add(new Node(id, size, opcode, constant, storage, inputs));
        }

        LocalGuard localGuard = null;
        if (doc.get("local_guard") instanceof Map<?, ?> lg) {
            int upperBound = ((Number) lg.get("upper_bound")).intValue();
            long condAddr = parseLongToken(String.valueOf(lg.get("cond_addr")));
            String op = String.valueOf(lg.get("op"));
            localGuard = new LocalGuard(upperBound, condAddr, op);
        }

        OracleContext oracleContext = null;
        if (doc.get("oracle_ctx") instanceof Map<?, ?> oc) {
            long siteAddr = parseLongToken(String.valueOf(oc.get("site_addr")));
            long prevFuncEntry = parseLongToken(String.valueOf(oc.get("prev_func_entry")));
            long nextFuncEntry = parseLongToken(String.valueOf(oc.get("next_func_entry")));
            List<Long> stakes = new ArrayList<>();
            if (oc.get("rodata_stakes") instanceof List<?> rawStakes) {
                for (Object s : rawStakes) {
                    stakes.add(parseLongToken(String.valueOf(s)));
                }
            }
            List<TextRange> ranges = new ArrayList<>();
            if (oc.get("valid_text_ranges") instanceof List<?> rawRanges) {
                for (Object r : rawRanges) {
                    List<?> pair = (List<?>) r;
                    ranges.add(new TextRange(
                            parseLongToken(String.valueOf(pair.get(0))),
                            parseLongToken(String.valueOf(pair.get(1)))));
                }
            }
            oracleContext = new OracleContext(siteAddr, prevFuncEntry, nextFuncEntry, stakes, ranges);
        }

        return new UnifiedGraph(alignment, root, nodes, localGuard, oracleContext);
    }

    private static long parseLongToken(String token) {
        String s = token.trim();
        if (s.startsWith("0x") || s.startsWith("0X")) {
            return Long.parseUnsignedLong(s.substring(2), 16);
        }
        if (s.startsWith("-")) {
            return Long.parseLong(s);
        }
        return Long.parseUnsignedLong(s);
    }

    private static final class MiniJson {
        private final String src;
        private int pos = 0;

        MiniJson(String src) {
            this.src = src;
        }

        Object parseValue() {
            skipWs();
            char c = src.charAt(pos);
            return switch (c) {
                case '{' -> parseObject();
                case '[' -> parseArray();
                case '"' -> parseString();
                case 't', 'f' -> parseBoolean();
                case 'n' -> {
                    pos += 4;
                    yield null;
                }
                default -> parseNumber();
            };
        }

        private Map<String, Object> parseObject() {
            pos++; // '{'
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
                pos++; // ':'
                Object val = parseValue();
                map.put(key, val);
                skipWs();
                if (src.charAt(pos) == ',') {
                    pos++;
                } else {
                    pos++; // '}'
                    break;
                }
            }
            return map;
        }

        private List<Object> parseArray() {
            pos++; // '['
            List<Object> list = new ArrayList<>();
            skipWs();
            if (src.charAt(pos) == ']') {
                pos++;
                return list;
            }
            while (true) {
                list.add(parseValue());
                skipWs();
                if (src.charAt(pos) == ',') {
                    pos++;
                } else {
                    pos++; // ']'
                    break;
                }
            }
            return list;
        }

        private String parseString() {
            pos++; // '"'
            StringBuilder sb = new StringBuilder();
            while (src.charAt(pos) != '"') {
                char c = src.charAt(pos++);
                if (c == '\\') {
                    char esc = src.charAt(pos++);
                    sb.append(switch (esc) {
                        case 'n' -> '\n';
                        case 'r' -> '\r';
                        case 't' -> '\t';
                        default -> esc;
                    });
                } else {
                    sb.append(c);
                }
            }
            pos++; // '"'
            return sb.toString();
        }

        private Boolean parseBoolean() {
            if (src.startsWith("true", pos)) {
                pos += 4;
                return Boolean.TRUE;
            }
            pos += 5;
            return Boolean.FALSE;
        }

        private Number parseNumber() {
            int start = pos;
            if (src.charAt(pos) == '-') {
                pos++;
            }
            while (pos < src.length() && Character.isDigit(src.charAt(pos))) {
                pos++;
            }
            return Long.parseLong(src.substring(start, pos));
        }

        private void skipWs() {
            while (pos < src.length() && Character.isWhitespace(src.charAt(pos))) {
                pos++;
            }
        }
    }
}
