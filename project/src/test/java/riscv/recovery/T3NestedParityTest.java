package riscv.recovery;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import riscv.recovery.UnifiedGraph.Node;

class T3NestedParityTest {

    @Test
    void matchesT3NestedReferenceExportAndLimitBehaviors() throws IOException {
        Path localRef = Path.of("..", "benchmark", "reference", "ghidra-12.1.4", "T3_nested.elf.target.json");
        Path repoRef = Path.of("D:\\BT\\Project_3\\benchmark\\reference\\ghidra-12.1.4\\T3_nested.elf.target.json");
        Path jsonPath = Files.exists(localRef) ? localRef : repoRef;
        assertTrue(Files.exists(jsonPath), "Reference export missing at " + jsonPath);

        UnifiedGraph graph = parseGraph(Files.readString(jsonPath));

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

        // Verify optional LocalGuard and OracleContext preserve evaluation semantics
        UnifiedGraph withContext = new UnifiedGraph(
                4,
                graph.root,
                graph.nodes,
                new LocalGuard(2, 0x10010L, "INT_LESS"),
                new OracleContext(
                        0x1002cL,
                        0x10000L,
                        0x10100L,
                        List.of(0x11000L),
                        List.of(new long[] {0x10000L, 0x10100L})));
        EvaluationResult withCtxRes = new FiniteSetEvaluator().evaluate(withContext, InMemoryRodata.empty());
        assertEquals(EvaluationStatus.FINITE_UNDER_MODEL, withCtxRes.status);
        assertEquals(ok.targets, withCtxRes.targets);
        assertEquals(2, withContext.localGuard().orElseThrow().upperBound());
        assertEquals(0x1002cL, withContext.oracleContext().orElseThrow().siteAddr());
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
        return new UnifiedGraph(alignment, root, nodes);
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
