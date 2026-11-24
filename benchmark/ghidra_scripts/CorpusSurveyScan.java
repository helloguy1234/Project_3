// Independent Ghidra headless corpus scanner for RV32I/RV32IC BRANCHIND sites.
// Does not modify program references/overrides or DumpRecovery.java.
//@category Research
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressRange;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.block.BasicBlockModel;
import ghidra.program.model.block.CodeBlock;
import ghidra.program.model.block.CodeBlockReference;
import ghidra.program.model.block.CodeBlockReferenceIterator;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.pcode.HighFunction;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.PcodeOpAST;
import ghidra.program.model.pcode.Varnode;
import ghidra.program.model.symbol.FlowType;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.symbol.ReferenceManager;

import com.google.gson.GsonBuilder;

import java.io.File;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class CorpusSurveyScan extends GhidraScript {
    private static final int MAX_GRAPH_NODES = 500;
    private static final int MAX_CFG_BLOCKS_FUNC = 128;
    private static final int MAX_CFG_BLOCKS_ORPHAN = 16;
    private static final int DECOMPILE_TIMEOUT_SEC = 60;
    private static final int AUIPC_BACKWARD_LIMIT = 4;
    private static final Pattern WARNING_ADDR_PATTERN = Pattern.compile("\\bat\\s+0x([0-9a-fA-F]+)\\b");

    private static final class SiteRecord {
        final Instruction ins;
        final Address address;
        final Function function;
        final boolean isDirectAuipcJr;
        final List<String> pdbComputedJumpTargets;
        final boolean ghidraDisasmMissed;

        SiteRecord(
                Instruction ins,
                Address address,
                Function function,
                boolean isDirectAuipcJr,
                List<String> pdbComputedJumpTargets,
                boolean ghidraDisasmMissed) {
            this.ins = ins;
            this.address = address;
            this.function = function;
            this.isDirectAuipcJr = isDirectAuipcJr;
            this.pdbComputedJumpTargets = pdbComputedJumpTargets;
            this.ghidraDisasmMissed = ghidraDisasmMissed;
        }
    }

    private static final class GraphExtractResult {
        final boolean truncated;
        final Map<String, Object> graph;

        GraphExtractResult(boolean truncated, Map<String, Object> graph) {
            this.truncated = truncated;
            this.graph = graph;
        }
    }

    private static String hexAddr(Address addr) {
        return "0x" + Long.toHexString(addr.getOffset());
    }

    private static boolean hasRawBranchInd(Instruction ins) {
        for (PcodeOp raw : ins.getPcode()) {
            if (raw.getOpcode() == PcodeOp.BRANCHIND) {
                return true;
            }
        }
        return false;
    }

    private static boolean isZeroRegister(Register reg) {
        if (reg == null) {
            return true;
        }
        String name = reg.getName();
        return "zero".equalsIgnoreCase(name) || "x0".equalsIgnoreCase(name);
    }

    private static boolean sameRegister(Register a, Object b) {
        if (a == null || !(b instanceof Register)) {
            return false;
        }
        Register rb = (Register) b;
        return a.equals(rb) || a.getName().equalsIgnoreCase(rb.getName());
    }

    private static Register extractBaseInputRegister(Instruction ins) {
        Register found = null;
        for (Object obj : ins.getInputObjects()) {
            if (obj instanceof Register) {
                Register reg = (Register) obj;
                if (!isZeroRegister(reg) && !"pc".equalsIgnoreCase(reg.getName())) {
                    if (found == null) {
                        found = reg;
                    } else if (!sameRegister(found, reg)) {
                        return null;
                    }
                }
            }
        }
        if (found != null) {
            return found;
        }
        for (int i = 0; i < ins.getNumOperands(); i++) {
            for (Object obj : ins.getOpObjects(i)) {
                if (obj instanceof Register) {
                    Register reg = (Register) obj;
                    if (!isZeroRegister(reg) && !"pc".equalsIgnoreCase(reg.getName())) {
                        return reg;
                    }
                }
            }
        }
        return null;
    }

    private static boolean writesRegister(Instruction ins, Register target) {
        for (Object obj : ins.getResultObjects()) {
            if (sameRegister(target, obj)) {
                return true;
            }
        }
        return false;
    }

    private static boolean detectDirectAuipcJr(Instruction ins) {
        Register baseReg = extractBaseInputRegister(ins);
        if (baseReg == null || isZeroRegister(baseReg)) {
            return false;
        }
        Address expectedNext = ins.getAddress();
        Instruction prev = ins.getPrevious();
        for (int step = 0; step < AUIPC_BACKWARD_LIMIT && prev != null; step++) {
            Address ft = prev.getFallThrough();
            if (ft == null || !ft.equals(expectedNext)) {
                break;
            }
            if (prev.getFlowType().isJump() || prev.getFlowType().isCall() || prev.getFlowType().isTerminal()) {
                break;
            }
            if (writesRegister(prev, baseReg)) {
                return "auipc".equalsIgnoreCase(prev.getMnemonicString());
            }
            expectedNext = prev.getAddress();
            prev = prev.getPrevious();
        }
        return false;
    }

    private static List<String> collectComputedJumpRefs(Instruction ins) {
        Set<Long> seenOffsets = new LinkedHashSet<>();
        List<Long> sortedOffsets = new ArrayList<>();
        for (Reference ref : ins.getReferencesFrom()) {
            if (ref.getReferenceType() == RefType.COMPUTED_JUMP) {
                Address toAddr = ref.getToAddress();
                if (toAddr != null && seenOffsets.add(toAddr.getOffset())) {
                    sortedOffsets.add(toAddr.getOffset());
                }
            }
        }
        sortedOffsets.sort(Comparator.naturalOrder());
        List<String> out = new ArrayList<>(sortedOffsets.size());
        for (Long off : sortedOffsets) {
            out.add("0x" + Long.toHexString(off));
        }
        return out;
    }

    private static int opPriority(int opcode) {
        if (opcode == PcodeOp.BRANCHIND) {
            return 4;
        }
        if (opcode == PcodeOp.CALLIND) {
            return 3;
        }
        if (opcode == PcodeOp.BRANCH) {
            return 2;
        }
        if (opcode == PcodeOp.CALL) {
            return 1;
        }
        return 0;
    }

    private static boolean isJumpTableWarningText(String warning) {
        return warning.contains("Could not recover jumptable")
                || warning.contains("Too many branches")
                || warning.contains("Treating indirect jump as call")
                || warning.contains("UNRECOVERED_JUMPTABLE");
    }

    private static List<String> extractWarningsFromC(String cCode) {
        List<String> warnings = new ArrayList<>();
        if (cCode == null || cCode.isEmpty()) {
            return warnings;
        }
        for (String rawLine : cCode.split("\\r?\\n")) {
            String trimmed = rawLine.trim();
            int idx = trimmed.indexOf("/* WARNING:");
            if (idx < 0) {
                continue;
            }
            String sub = trimmed.substring(idx + 2);
            int endIdx = sub.indexOf("*/");
            if (endIdx >= 0) {
                sub = sub.substring(0, endIdx);
            }
            String cleaned = sub.trim();
            if (cleaned.startsWith("WARNING:")) {
                cleaned = cleaned.substring("WARNING:".length()).trim();
            }
            if (!cleaned.isEmpty()) {
                warnings.add(cleaned);
            }
        }
        return warnings;
    }

    private static Map<Long, List<String>> assignWarningsToSites(
            List<String> allWarnings,
            List<SiteRecord> funcSites,
            Map<Long, PcodeOpAST> matchedOps) {
        Map<Long, List<String>> bySite = new HashMap<>();
        Set<Long> siteOffsets = new LinkedHashSet<>();
        for (SiteRecord site : funcSites) {
            long off = site.address.getOffset();
            siteOffsets.add(off);
            bySite.put(off, new ArrayList<>());
        }

        Long lastAddressedSite = null;
        for (String w : allWarnings) {
            Matcher m = WARNING_ADDR_PATTERN.matcher(w);
            if (m.find()) {
                try {
                    long parsed = Long.parseUnsignedLong(m.group(1), 16);
                    if (siteOffsets.contains(parsed)) {
                        bySite.get(parsed).add(w);
                        lastAddressedSite = parsed;
                    } else {
                        lastAddressedSite = null;
                    }
                } catch (NumberFormatException ignored) {
                    lastAddressedSite = null;
                }
            } else if ("Treating indirect jump as call".equals(w) || w.contains("Treating indirect jump as call") || w.contains("UNRECOVERED_JUMPTABLE")) {
                if (lastAddressedSite != null && siteOffsets.contains(lastAddressedSite)) {
                    bySite.get(lastAddressedSite).add(w);
                } else {
                    for (SiteRecord site : funcSites) {
                        long off = site.address.getOffset();
                        PcodeOpAST op = matchedOps.get(off);
                        if (funcSites.size() == 1 || (op != null && op.getOpcode() == PcodeOp.CALLIND)) {
                            bySite.get(off).add(w);
                        }
                    }
                }
            } else if (funcSites.size() == 1 && isJumpTableWarningText(w)) {
                bySite.get(funcSites.get(0).address.getOffset()).add(w);
            }
        }
        return bySite;
    }

    private GraphExtractResult extractBfsGraph(PcodeOpAST op, Address siteAddr, int alignment) {
        Varnode rootVn = op.getInput(0);
        if (rootVn == null) {
            return new GraphExtractResult(false, null);
        }

        IdentityHashMap<Varnode, Integer> ids = new IdentityHashMap<>();
        ArrayDeque<Varnode> queue = new ArrayDeque<>();
        ArrayList<Map<String, Object>> nodes = new ArrayList<>();
        boolean truncated = false;
        final int truncSentinelId = MAX_GRAPH_NODES - 1;

        ids.put(rootVn, 0);
        queue.add(rootVn);

        while (!queue.isEmpty()) {
            Varnode vn = queue.poll();
            int id = ids.get(vn);

            Map<String, Object> node = new LinkedHashMap<>();
            node.put("id", id);
            node.put("size", vn.getSize());
            node.put("storage", vn.toString());

            if (vn.isConstant()) {
                node.put("constant", Long.toUnsignedString(vn.getOffset()));
            } else if (vn.getDef() == null) {
                node.put("opcode", "INPUT");
            } else {
                PcodeOp def = vn.getDef();
                node.put("opcode", def.getMnemonic());
                node.put("at", def.getSeqnum().toString());
                ArrayList<Integer> inputIds = new ArrayList<>();
                for (Varnode inVn : def.getInputs()) {
                    Integer existingId = ids.get(inVn);
                    if (existingId != null) {
                        inputIds.add(existingId);
                    } else if (ids.size() < MAX_GRAPH_NODES - 1) {
                        int newId = ids.size();
                        ids.put(inVn, newId);
                        queue.add(inVn);
                        inputIds.add(newId);
                    } else {
                        truncated = true;
                        inputIds.add(truncSentinelId);
                    }
                }
                node.put("inputs", inputIds);
            }
            nodes.add(node);
        }

        if (truncated) {
            Map<String, Object> truncNode = new LinkedHashMap<>();
            truncNode.put("id", truncSentinelId);
            truncNode.put("size", 4);
            truncNode.put("storage", "truncated");
            truncNode.put("opcode", "TRUNCATED");
            nodes.add(truncNode);
        }

        Map<String, Object> graph = new LinkedHashMap<>();
        graph.put("program", currentProgram.getName());
        graph.put("site", hexAddr(siteAddr));
        graph.put("alignment", alignment);
        graph.put("root", 0);
        graph.put("nodes", nodes);
        return new GraphExtractResult(truncated, graph);
    }

    private static boolean isCalleeSavedName(String regName) {
        if (regName == null) {
            return false;
        }
        switch (regName.toLowerCase(Locale.ROOT)) {
            case "sp":
            case "x2":
            case "gp":
            case "x3":
            case "tp":
            case "x4":
            case "s0":
            case "fp":
            case "x8":
            case "s1":
            case "x9":
            case "s2":
            case "x18":
            case "s3":
            case "x19":
            case "s4":
            case "x20":
            case "s5":
            case "x21":
            case "s6":
            case "x22":
            case "s7":
            case "x23":
            case "s8":
            case "x24":
            case "s9":
            case "x25":
            case "s10":
            case "x26":
            case "s11":
            case "x27":
                return true;
            default:
                return false;
        }
    }

    private boolean isZeroVarnode(Varnode vn) {
        if (vn == null || !vn.isRegister()) {
            return false;
        }
        Register reg = currentProgram.getRegister(vn);
        return reg != null && isZeroRegister(reg);
    }

    private String canonicalRegKey(Varnode vn) {
        Register reg = currentProgram.getRegister(vn);
        if (reg != null) {
            Register base = reg.getBaseRegister();
            if (base != null) {
                reg = base;
            }
            return reg.getName();
        }
        return vn.toString();
    }

    private static boolean isPureConstMnemonic(String mnemonic) {
        if (mnemonic == null) {
            return false;
        }
        switch (mnemonic) {
            case "COPY":
            case "CAST":
            case "INT_ZEXT":
            case "INT_SEXT":
            case "INT_ADD":
            case "INT_SUB":
            case "INT_LEFT":
            case "INT_AND":
            case "INT_OR":
            case "INT_XOR":
            case "INT_NEGATE":
                return true;
            default:
                return false;
        }
    }

    private static final class ConstSubDag {
        final long value;
        final List<Map<String, Object>> nodes;

        ConstSubDag(long value, List<Map<String, Object>> nodes) {
            this.value = value;
            this.nodes = nodes;
        }
    }

    private static Long evalConstSubDag(List<Map<String, Object>> nodes, int nid, Set<Integer> active) {
        if (nid < 0 || nid >= nodes.size() || !active.add(nid)) {
            return null;
        }
        try {
            Map<String, Object> node = nodes.get(nid);
            Object constObj = node.get("constant");
            if (constObj != null) {
                return Long.parseUnsignedLong(String.valueOf(constObj)) & 0xFFFFFFFFL;
            }
            String op = (String) node.get("opcode");
            @SuppressWarnings("unchecked")
            List<Integer> inputs = (List<Integer>) node.get("inputs");
            if (op == null || inputs == null) {
                return null;
            }
            if (("COPY".equals(op) || "CAST".equals(op) || "INT_ZEXT".equals(op)) && inputs.size() >= 1) {
                return evalConstSubDag(nodes, inputs.get(0), active);
            }
            if ("INT_SEXT".equals(op) && inputs.size() >= 1) {
                Long v = evalConstSubDag(nodes, inputs.get(0), active);
                if (v == null) {
                    return null;
                }
                int inSize = ((Number) nodes.get(inputs.get(0)).get("size")).intValue();
                if (inSize > 0 && inSize < 4) {
                    int shift = 64 - (inSize * 8);
                    return ((v << shift) >> shift) & 0xFFFFFFFFL;
                }
                return v & 0xFFFFFFFFL;
            }
            if ("INT_NEGATE".equals(op) && inputs.size() >= 1) {
                Long v = evalConstSubDag(nodes, inputs.get(0), active);
                return (v == null) ? null : ((~v) & 0xFFFFFFFFL);
            }
            if (inputs.size() < 2) {
                return null;
            }
            Long a = evalConstSubDag(nodes, inputs.get(0), active);
            Long b = evalConstSubDag(nodes, inputs.get(1), active);
            if (a == null || b == null) {
                return null;
            }
            switch (op) {
                case "INT_ADD":
                    return (a + b) & 0xFFFFFFFFL;
                case "INT_SUB":
                    return (a - b) & 0xFFFFFFFFL;
                case "INT_LEFT":
                    return (b < 32L) ? ((a << b) & 0xFFFFFFFFL) : 0L;
                case "INT_AND":
                    return (a & b) & 0xFFFFFFFFL;
                case "INT_OR":
                    return (a | b) & 0xFFFFFFFFL;
                case "INT_XOR":
                    return (a ^ b) & 0xFFFFFFFFL;
                default:
                    return null;
            }
        } catch (NumberFormatException ignored) {
            return null;
        } finally {
            active.remove(nid);
        }
    }

    private ConstSubDag buildPureConstSubDag(
            List<Instruction> blockInsns,
            int defInsIdx,
            String targetRegKey,
            int targetSize,
            String targetStorage) {
        List<Map<String, Object>> subNodes = new ArrayList<>();
        Map<String, Integer> pendingReg = new HashMap<>();
        Map<Long, Integer> activeUnique = new HashMap<>();

        Map<String, Object> rootNode = new LinkedHashMap<>();
        rootNode.put("id", 0);
        rootNode.put("size", targetSize);
        rootNode.put("storage", targetStorage);
        rootNode.put("opcode", "INPUT");
        subNodes.add(rootNode);
        pendingReg.put(targetRegKey, 0);

        for (int i = defInsIdx; i >= 0; i--) {
            Instruction ins = blockInsns.get(i);
            if (i < defInsIdx && ins.getFlowType().isCall()) {
                for (String pendingKey : new ArrayList<>(pendingReg.keySet())) {
                    if (!isCalleeSavedName(pendingKey)) {
                        return null;
                    }
                }
            }
            PcodeOp[] ops = ins.getPcode();
            for (int k = ops.length - 1; k >= 0; k--) {
                PcodeOp op = ops[k];
                Varnode outVn = op.getOutput();
                if (outVn == null) {
                    continue;
                }
                Integer nodeId = null;
                if (outVn.isUnique()) {
                    nodeId = activeUnique.remove(outVn.getOffset());
                } else if (outVn.isRegister() && !isZeroVarnode(outVn)) {
                    nodeId = pendingReg.remove(canonicalRegKey(outVn));
                }
                if (nodeId == null) {
                    continue;
                }
                String mnemonic = op.getMnemonic();
                if (!isPureConstMnemonic(mnemonic)) {
                    return null;
                }
                if (subNodes.size() > 64) {
                    return null;
                }
                Map<String, Object> node = subNodes.get(nodeId);
                node.put("opcode", mnemonic);
                node.put("at", hexAddr(ins.getAddress()) + ":" + k);
                List<Integer> inputIds = new ArrayList<>();
                for (Varnode inVn : op.getInputs()) {
                    if (inVn.isConstant()) {
                        int cid = subNodes.size();
                        Map<String, Object> cn = new LinkedHashMap<>();
                        cn.put("id", cid);
                        cn.put("size", inVn.getSize());
                        cn.put("storage", inVn.toString());
                        cn.put("constant", Long.toUnsignedString(inVn.getOffset()));
                        subNodes.add(cn);
                        inputIds.add(cid);
                    } else if (inVn.isRegister() && isZeroVarnode(inVn)) {
                        int cid = subNodes.size();
                        Map<String, Object> cn = new LinkedHashMap<>();
                        cn.put("id", cid);
                        cn.put("size", inVn.getSize());
                        cn.put("storage", inVn.toString());
                        cn.put("constant", "0");
                        subNodes.add(cn);
                        inputIds.add(cid);
                    } else if (inVn.isUnique()) {
                        Integer existing = activeUnique.get(inVn.getOffset());
                        if (existing != null) {
                            inputIds.add(existing);
                        } else {
                            int uid = subNodes.size();
                            Map<String, Object> un = new LinkedHashMap<>();
                            un.put("id", uid);
                            un.put("size", inVn.getSize());
                            un.put("storage", inVn.toString());
                            un.put("opcode", "INPUT");
                            subNodes.add(un);
                            activeUnique.put(inVn.getOffset(), uid);
                            inputIds.add(uid);
                        }
                    } else if (inVn.isRegister()) {
                        String inRegKey = canonicalRegKey(inVn);
                        Integer existing = pendingReg.get(inRegKey);
                        if (existing != null) {
                            inputIds.add(existing);
                        } else {
                            int rid = subNodes.size();
                            Map<String, Object> rn = new LinkedHashMap<>();
                            rn.put("id", rid);
                            rn.put("size", inVn.getSize());
                            rn.put("storage", inVn.toString());
                            rn.put("opcode", "INPUT");
                            subNodes.add(rn);
                            pendingReg.put(inRegKey, rid);
                            inputIds.add(rid);
                        }
                    } else {
                        return null;
                    }
                }
                node.put("inputs", inputIds);
                if (pendingReg.isEmpty() && activeUnique.isEmpty()) {
                    break;
                }
            }
            if (!activeUnique.isEmpty()) {
                return null;
            }
            if (pendingReg.isEmpty()) {
                break;
            }
        }
        if (!pendingReg.isEmpty() || !activeUnique.isEmpty()) {
            return null;
        }
        Long val = evalConstSubDag(subNodes, 0, new HashSet<>());
        if (val == null) {
            return null;
        }
        return new ConstSubDag(val, subNodes);
    }

    private static final class RawGraphState {
        final List<Map<String, Object>> nodes = new ArrayList<>();
        final Map<String, Integer> pendingRegDefNode = new LinkedHashMap<>();
        final Map<Long, Integer> activeUniqueByOffset = new HashMap<>();
        final int truncSentinelId = MAX_GRAPH_NODES - 1;
        boolean truncated = false;

        int allocConstant(int size, String storage, String constStr) {
            if (nodes.size() >= MAX_GRAPH_NODES - 1) {
                truncated = true;
                return truncSentinelId;
            }
            int id = nodes.size();
            Map<String, Object> cn = new LinkedHashMap<>();
            cn.put("id", id);
            cn.put("size", size);
            cn.put("storage", storage);
            cn.put("constant", constStr);
            nodes.add(cn);
            return id;
        }

        int allocInputPlaceholder(int size, String storage) {
            if (nodes.size() >= MAX_GRAPH_NODES - 1) {
                truncated = true;
                return truncSentinelId;
            }
            int id = nodes.size();
            Map<String, Object> node = new LinkedHashMap<>();
            node.put("id", id);
            node.put("size", size);
            node.put("storage", storage);
            node.put("opcode", "INPUT");
            nodes.add(node);
            return id;
        }
    }

    private int resolveRawOperand(RawGraphState state, Varnode vn) {
        if (vn.isConstant()) {
            return state.allocConstant(vn.getSize(), vn.toString(), Long.toUnsignedString(vn.getOffset()));
        }
        if (vn.isRegister() && isZeroVarnode(vn)) {
            return state.allocConstant(vn.getSize(), vn.toString(), "0");
        }
        if (vn.isUnique()) {
            Integer existing = state.activeUniqueByOffset.get(vn.getOffset());
            if (existing != null) {
                return existing;
            }
            int id = state.allocInputPlaceholder(vn.getSize(), vn.toString());
            if (id != state.truncSentinelId) {
                state.activeUniqueByOffset.put(vn.getOffset(), id);
            }
            return id;
        }
        if (vn.isRegister()) {
            String regKey = canonicalRegKey(vn);
            Integer existing = state.pendingRegDefNode.get(regKey);
            if (existing != null) {
                return existing;
            }
            int id = state.allocInputPlaceholder(vn.getSize(), vn.toString());
            if (id != state.truncSentinelId) {
                state.pendingRegDefNode.put(regKey, id);
            }
            return id;
        }
        return state.allocInputPlaceholder(vn.getSize(), vn.toString());
    }

    private static boolean hasIncomingFlowRef(ReferenceManager refMgr, Address addr) {
        ReferenceIterator refs = refMgr.getReferencesTo(addr);
        while (refs.hasNext()) {
            if (refs.next().getReferenceType().isFlow()) {
                return true;
            }
        }
        return false;
    }

    private static boolean hasBlockEndingFlow(Instruction ins) {
        FlowType ft = ins.getFlowType();
        if (ft.isJump() || ft.isTerminal()) {
            return true;
        }
        for (Reference ref : ins.getReferencesFrom()) {
            RefType rt = ref.getReferenceType();
            if (rt.isJump() || rt.isTerminal()) {
                return true;
            }
        }
        return false;
    }

    private GraphExtractResult extractRawBackwardGraph(Instruction siteIns, Function func, int alignment) throws Exception {
        PcodeOp[] siteOps = siteIns.getPcode();
        int branchIndIdx = -1;
        for (int k = 0; k < siteOps.length; k++) {
            if (siteOps[k].getOpcode() == PcodeOp.BRANCHIND) {
                branchIndIdx = k;
                break;
            }
        }
        if (branchIndIdx < 0) {
            return new GraphExtractResult(false, null);
        }
        Varnode rootVn = siteOps[branchIndIdx].getInput(0);
        if (rootVn == null) {
            return new GraphExtractResult(false, null);
        }

        BasicBlockModel blockModel = new BasicBlockModel(currentProgram);
        ReferenceManager refMgr = currentProgram.getReferenceManager();
        List<Instruction> blockInsns = new ArrayList<>();
        blockInsns.add(siteIns);
        Instruction curWalk = siteIns;
        for (int step = 0; step < 256 && !monitor.isCancelled(); step++) {
            if (hasIncomingFlowRef(refMgr, curWalk.getAddress())) {
                break;
            }
            Instruction prev = curWalk.getPrevious();
            if (prev == null) {
                break;
            }
            Address ft = prev.getFallThrough();
            if (ft == null || !ft.equals(curWalk.getAddress())) {
                break;
            }
            if (hasBlockEndingFlow(prev)) {
                break;
            }
            blockInsns.add(prev);
            curWalk = prev;
        }
        Collections.reverse(blockInsns);
        CodeBlock curBlock = blockModel.getFirstCodeBlockContaining(blockInsns.get(0).getAddress(), monitor);
        CodeBlock siteBlock = blockModel.getFirstCodeBlockContaining(siteIns.getAddress(), monitor);

        RawGraphState state = new RawGraphState();
        resolveRawOperand(state, rootVn);

        for (int i = blockInsns.size() - 1; i >= 0; i--) {
            if (state.truncated) {
                break;
            }
            Instruction ins = blockInsns.get(i);
            if (ins != siteIns && ins.getFlowType().isCall()) {
                for (String regKey : new ArrayList<>(state.pendingRegDefNode.keySet())) {
                    if (!isCalleeSavedName(regKey)) {
                        state.pendingRegDefNode.remove(regKey);
                    }
                }
            }
            PcodeOp[] ops = ins.getPcode();
            int startK = (ins == siteIns) ? (branchIndIdx - 1) : (ops.length - 1);
            for (int k = startK; k >= 0; k--) {
                PcodeOp op = ops[k];
                Varnode outVn = op.getOutput();
                if (outVn == null) {
                    continue;
                }
                Integer targetNodeId = null;
                if (outVn.isUnique()) {
                    targetNodeId = state.activeUniqueByOffset.remove(outVn.getOffset());
                } else if (outVn.isRegister() && !isZeroVarnode(outVn)) {
                    targetNodeId = state.pendingRegDefNode.remove(canonicalRegKey(outVn));
                }
                if (targetNodeId == null) {
                    continue;
                }
                Map<String, Object> node = state.nodes.get(targetNodeId);
                node.put("opcode", op.getMnemonic());
                node.put("at", hexAddr(ins.getAddress()) + ":" + k);
                List<Integer> inputIds = new ArrayList<>();
                for (Varnode inVn : op.getInputs()) {
                    inputIds.add(resolveRawOperand(state, inVn));
                }
                node.put("inputs", inputIds);
                if (state.truncated || (state.pendingRegDefNode.isEmpty() && state.activeUniqueByOffset.isEmpty())) {
                    break;
                }
            }
            state.activeUniqueByOffset.clear();
            if (state.truncated || state.pendingRegDefNode.isEmpty()) {
                break;
            }
        }

        if (!state.truncated && curBlock != null && !state.pendingRegDefNode.isEmpty()) {
            int maxCfgBlocks = (func != null) ? MAX_CFG_BLOCKS_FUNC : MAX_CFG_BLOCKS_ORPHAN;
            for (Map.Entry<String, Integer> pendingEntry : new ArrayList<>(state.pendingRegDefNode.entrySet())) {
                if (state.truncated || monitor.isCancelled()) {
                    break;
                }
                String regKey = pendingEntry.getKey();
                int inputNodeId = pendingEntry.getValue();
                boolean callerSaved = !isCalleeSavedName(regKey);

                Set<Address> visitedBlocks = new HashSet<>();
                visitedBlocks.add(curBlock.getMinAddress());
                if (siteBlock != null) {
                    visitedBlocks.add(siteBlock.getMinAddress());
                }
                ArrayDeque<CodeBlock> queue = new ArrayDeque<>();
                int initialSrcCount = 0;
                CodeBlockReferenceIterator curSources = curBlock.getSources(monitor);
                while (curSources.hasNext()) {
                    CodeBlockReference ref = curSources.next();
                    if (ref.getFlowType().isCall()) {
                        continue;
                    }
                    CodeBlock src = ref.getSourceBlock();
                    if (src == null) {
                        continue;
                    }
                    if (func != null && !func.getBody().contains(src.getFirstStartAddress())) {
                        continue;
                    }
                    initialSrcCount++;
                    if (visitedBlocks.add(src.getMinAddress())) {
                        queue.add(src);
                    }
                }
                if (initialSrcCount == 0) {
                    continue;
                }

                boolean aborted = (visitedBlocks.size() > maxCfgBlocks);
                List<ConstSubDag> foundDefs = new ArrayList<>();

                while (!queue.isEmpty() && !aborted && !monitor.isCancelled()) {
                    CodeBlock pred = queue.poll();
                    List<Instruction> predInsns = new ArrayList<>();
                    InstructionIterator pit = currentProgram.getListing().getInstructions(pred, true);
                    while (pit.hasNext()) {
                        predInsns.add(pit.next());
                    }

                    boolean wroteReg = false;
                    for (int pi = predInsns.size() - 1; pi >= 0; pi--) {
                        Instruction pins = predInsns.get(pi);
                        if (callerSaved && pins.getFlowType().isCall()) {
                            aborted = true;
                            break;
                        }
                        PcodeOp[] pops = pins.getPcode();
                        boolean insWritesReg = false;
                        for (PcodeOp pop : pops) {
                            Varnode pout = pop.getOutput();
                            if (pout != null && pout.isRegister() && !isZeroVarnode(pout)
                                    && regKey.equals(canonicalRegKey(pout))) {
                                insWritesReg = true;
                                break;
                            }
                        }
                        if (insWritesReg) {
                            wroteReg = true;
                            Map<String, Object> targetStub = state.nodes.get(inputNodeId);
                            int tSize = ((Number) targetStub.get("size")).intValue();
                            String tStorage = String.valueOf(targetStub.get("storage"));
                            ConstSubDag subDag = buildPureConstSubDag(predInsns, pi, regKey, tSize, tStorage);
                            if (subDag == null) {
                                aborted = true;
                            } else {
                                foundDefs.add(subDag);
                            }
                            break;
                        }
                    }
                    if (aborted || wroteReg) {
                        continue;
                    }

                    int predSrcCount = 0;
                    CodeBlockReferenceIterator pSources = pred.getSources(monitor);
                    while (pSources.hasNext()) {
                        CodeBlockReference ref = pSources.next();
                        if (ref.getFlowType().isCall()) {
                            continue;
                        }
                        CodeBlock src = ref.getSourceBlock();
                        if (src == null) {
                            continue;
                        }
                        if (func != null && !func.getBody().contains(src.getFirstStartAddress())) {
                            continue;
                        }
                        predSrcCount++;
                        if (visitedBlocks.add(src.getMinAddress())) {
                            if (visitedBlocks.size() > maxCfgBlocks) {
                                aborted = true;
                                break;
                            }
                            queue.add(src);
                        }
                    }
                    if (predSrcCount == 0) {
                        aborted = true;
                    }
                }

                if (!aborted && !foundDefs.isEmpty()) {
                    long expectedVal = foundDefs.get(0).value;
                    boolean allMatch = true;
                    for (int idx = 1; idx < foundDefs.size(); idx++) {
                        if (foundDefs.get(idx).value != expectedVal) {
                            allMatch = false;
                            break;
                        }
                    }
                    if (allMatch) {
                        ConstSubDag chosen = foundDefs.get(0);
                        int extraNodes = chosen.nodes.size() - 1;
                        if (state.nodes.size() + extraNodes <= MAX_GRAPH_NODES - 1) {
                            int baseNewId = state.nodes.size();
                            Map<String, Object> subRoot = chosen.nodes.get(0);
                            Map<String, Object> targetNode = state.nodes.get(inputNodeId);
                            if (subRoot.containsKey("opcode")) {
                                targetNode.put("opcode", subRoot.get("opcode"));
                            }
                            if (subRoot.containsKey("at")) {
                                targetNode.put("at", subRoot.get("at"));
                            }
                            if (subRoot.containsKey("inputs")) {
                                @SuppressWarnings("unchecked")
                                List<Integer> rawIn = (List<Integer>) subRoot.get("inputs");
                                List<Integer> remapped = new ArrayList<>(rawIn.size());
                                for (Integer cid : rawIn) {
                                    remapped.add(cid == 0 ? inputNodeId : (baseNewId + cid - 1));
                                }
                                targetNode.put("inputs", remapped);
                            }
                            for (int ci = 1; ci < chosen.nodes.size(); ci++) {
                                Map<String, Object> orig = chosen.nodes.get(ci);
                                Map<String, Object> copy = new LinkedHashMap<>();
                                copy.put("id", baseNewId + ci - 1);
                                copy.put("size", orig.get("size"));
                                copy.put("storage", orig.get("storage"));
                                if (orig.containsKey("constant")) {
                                    copy.put("constant", orig.get("constant"));
                                } else {
                                    copy.put("opcode", orig.get("opcode"));
                                    if (orig.containsKey("at")) {
                                        copy.put("at", orig.get("at"));
                                    }
                                    @SuppressWarnings("unchecked")
                                    List<Integer> origIn = (List<Integer>) orig.get("inputs");
                                    List<Integer> remapped = new ArrayList<>(origIn.size());
                                    for (Integer cid : origIn) {
                                        remapped.add(cid == 0 ? inputNodeId : (baseNewId + cid - 1));
                                    }
                                    copy.put("inputs", remapped);
                                }
                                state.nodes.add(copy);
                            }
                        }
                    }
                }
            }
        }

        if (state.truncated) {
            Map<String, Object> truncNode = new LinkedHashMap<>();
            truncNode.put("id", state.truncSentinelId);
            truncNode.put("size", 4);
            truncNode.put("storage", "truncated");
            truncNode.put("opcode", "TRUNCATED");
            state.nodes.add(truncNode);
        }

        Map<String, Object> graph = new LinkedHashMap<>();
        graph.put("program", currentProgram.getName());
        graph.put("site", hexAddr(siteIns.getAddress()));
        graph.put("alignment", alignment);
        graph.put("root", 0);
        graph.put("nodes", state.nodes);
        return new GraphExtractResult(state.truncated, graph);
    }

    private static Map<String, Object> buildSiteMap(
            SiteRecord site,
            String highOpcode,
            List<String> warnings,
            List<String> hfJumpTargets,
            boolean graphTruncated,
            Map<String, Object> graph,
            boolean rawGraphTruncated,
            Map<String, Object> rawGraph) {
        boolean hasWarning = false;
        for (String w : warnings) {
            if (isJumpTableWarningText(w)) {
                hasWarning = true;
                break;
            }
        }

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("site", hexAddr(site.address));
        out.put("mnemonic", site.ins.getMnemonicString());
        out.put("instr_len", site.ins.getLength());
        out.put("is_direct_auipc_jr", site.isDirectAuipcJr);
        out.put("ghidra_disasm_missed", site.ghidraDisasmMissed);
        out.put("function_entry", site.function != null ? hexAddr(site.function.getEntryPoint()) : null);
        out.put("function_name", site.function != null ? site.function.getName() : null);
        out.put("high_opcode", highOpcode);
        out.put("decompiler_warnings", warnings);
        out.put("has_jumptable_warning", hasWarning);
        out.put("downgraded_to_callind", "CALLIND".equals(highOpcode));
        out.put("pdb_computed_jump_targets", site.pdbComputedJumpTargets);
        out.put("hf_jumptable_targets", hfJumpTargets);
        out.put("graph_truncated", graphTruncated);
        out.put("graph", graph);
        out.put("raw_graph_truncated", rawGraphTruncated);
        out.put("raw_graph", rawGraph);
        return out;
    }

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            throw new IllegalArgumentException("Expected output directory as first script argument");
        }
        File outJsonFile = (args.length >= 2 && args[1] != null && !args[1].isEmpty())
                ? new File(args[1])
                : new File(args[0], currentProgram.getName() + ".survey.json");
        File parentDir = outJsonFile.getParentFile();
        if (parentDir != null && !parentDir.exists()) {
            parentDir.mkdirs();
        }

        int rawAlign = currentProgram.getLanguage().getInstructionAlignment();
        int alignment = (rawAlign <= 2) ? 2 : 4;
        Listing listing = currentProgram.getListing();
        Memory memory = currentProgram.getMemory();
        FunctionManager fm = currentProgram.getFunctionManager();

        // Pass 1A (Pure Baseline): snapshot baseline instructions BEFORE any extra disassembly.
        Set<Long> baselineInstructionAddrs = new HashSet<>();
        Map<Function, List<SiteRecord>> sitesByFunc = new LinkedHashMap<>();
        List<SiteRecord> orphanSites = new ArrayList<>();

        for (Instruction ins : listing.getInstructions(true)) {
            if (monitor.isCancelled()) {
                break;
            }
            Address addr = ins.getAddress();
            baselineInstructionAddrs.add(addr.getOffset());
            if (!hasRawBranchInd(ins)) {
                continue;
            }
            Function func = fm.getFunctionContaining(addr);
            boolean isDirectAuipcJr = detectDirectAuipcJr(ins);
            List<String> pdbTargets = collectComputedJumpRefs(ins);
            SiteRecord rec = new SiteRecord(ins, addr, func, isDirectAuipcJr, pdbTargets, false);
            if (func == null) {
                orphanSites.add(rec);
            } else {
                sitesByFunc.computeIfAbsent(func, k -> new ArrayList<>()).add(rec);
            }
        }

        int decompileFailures = 0;
        List<Map<String, Object>> emittedSites = new ArrayList<>();

        for (SiteRecord orphan : orphanSites) {
            GraphExtractResult rawRes = extractRawBackwardGraph(orphan.ins, null, alignment);
            emittedSites.add(buildSiteMap(
                    orphan,
                    "MISSING_HIGH",
                    new ArrayList<>(),
                    new ArrayList<>(),
                    false,
                    null,
                    rawRes.truncated,
                    rawRes.graph));
        }

        // Phase 1: Decompile baseline functions BEFORE Pass 1B linear sweep so JumpTable/HighFunction
        // results remain 100% uncontaminated by extra disassembly.
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        try {
            for (Map.Entry<Function, List<SiteRecord>> entry : sitesByFunc.entrySet()) {
                if (monitor.isCancelled()) {
                    break;
                }
                Function func = entry.getKey();
                List<SiteRecord> funcSites = entry.getValue();
                DecompileResults res = decomp.decompileFunction(func, DECOMPILE_TIMEOUT_SEC, monitor);
                HighFunction hf = (res != null && res.decompileCompleted()) ? res.getHighFunction() : null;
                if (hf == null) {
                    decompileFailures++;
                    for (SiteRecord site : funcSites) {
                        GraphExtractResult rawRes = extractRawBackwardGraph(site.ins, func, alignment);
                        emittedSites.add(buildSiteMap(
                                site,
                                "MISSING_HIGH",
                                new ArrayList<>(),
                                new ArrayList<>(),
                                false,
                                null,
                                rawRes.truncated,
                                rawRes.graph));
                    }
                    continue;
                }

                String cCode = (res.getDecompiledFunction() != null) ? res.getDecompiledFunction().getC() : "";
                List<String> allWarnings = extractWarningsFromC(cCode);

                Map<Long, List<String>> jtMap = new HashMap<>();
                for (JumpTable jt : hf.getJumpTables()) {
                    Address swAddr = jt.getSwitchAddress();
                    if (swAddr == null) {
                        continue;
                    }
                    Set<Long> seen = new LinkedHashSet<>();
                    List<Long> sorted = new ArrayList<>();
                    Address[] cases = jt.getCases();
                    if (cases != null) {
                        for (Address target : cases) {
                            if (target != null && seen.add(target.getOffset())) {
                                sorted.add(target.getOffset());
                            }
                        }
                    }
                    sorted.sort(Comparator.naturalOrder());
                    List<String> formatted = new ArrayList<>(sorted.size());
                    for (Long off : sorted) {
                        formatted.add("0x" + Long.toHexString(off));
                    }
                    jtMap.put(swAddr.getOffset(), formatted);
                }

                Set<Long> wantedOffsets = new LinkedHashSet<>();
                for (SiteRecord site : funcSites) {
                    wantedOffsets.add(site.address.getOffset());
                }

                Map<Long, PcodeOpAST> matchedOps = new HashMap<>();
                Iterator<PcodeOpAST> ops = hf.getPcodeOps();
                while (ops.hasNext()) {
                    PcodeOpAST op = ops.next();
                    int prio = opPriority(op.getOpcode());
                    if (prio == 0) {
                        continue;
                    }
                    Address targetAddr = op.getSeqnum().getTarget();
                    if (targetAddr == null) {
                        continue;
                    }
                    long off = targetAddr.getOffset();
                    if (!wantedOffsets.contains(off)) {
                        continue;
                    }
                    PcodeOpAST prevOp = matchedOps.get(off);
                    if (prevOp == null || prio > opPriority(prevOp.getOpcode())) {
                        matchedOps.put(off, op);
                    }
                }

                Map<Long, List<String>> siteWarnings = assignWarningsToSites(allWarnings, funcSites, matchedOps);

                for (SiteRecord site : funcSites) {
                    long off = site.address.getOffset();
                    PcodeOpAST op = matchedOps.get(off);
                    String highOpcode = (op != null) ? op.getMnemonic() : "MISSING_HIGH";
                    List<String> warnings = siteWarnings.getOrDefault(off, new ArrayList<>());
                    List<String> hfTargets = jtMap.getOrDefault(off, new ArrayList<>());

                    boolean graphTruncated = false;
                    Map<String, Object> graph = null;
                    if (op != null && (op.getOpcode() == PcodeOp.BRANCHIND || op.getOpcode() == PcodeOp.CALLIND)) {
                        GraphExtractResult extracted = extractBfsGraph(op, site.address, alignment);
                        graphTruncated = extracted.truncated;
                        graph = extracted.graph;
                    }

                    GraphExtractResult rawRes = extractRawBackwardGraph(site.ins, func, alignment);
                    emittedSites.add(buildSiteMap(
                            site,
                            highOpcode,
                            warnings,
                            hfTargets,
                            graphTruncated,
                            graph,
                            rawRes.truncated,
                            rawRes.graph));
                }
            }
        } finally {
            decomp.dispose();
        }

        // Pass 1B (Linear Sweep of Undefined Executable Blocks): recover missed instructions without createFunction.
        for (MemoryBlock block : memory.getBlocks()) {
            if (monitor.isCancelled()) {
                break;
            }
            if (!block.isExecute() || !block.isInitialized()) {
                continue;
            }
            AddressSet blockSet = new AddressSet(block.getStart(), block.getEnd());
            for (AddressRange range : listing.getUndefinedRanges(blockSet, true, monitor)) {
                if (monitor.isCancelled()) {
                    break;
                }
                Address cursor = range.getMinAddress();
                Address rangeEnd = range.getMaxAddress();
                if ((cursor.getOffset() & 1L) != 0L) {
                    if (cursor.compareTo(rangeEnd) >= 0) {
                        continue;
                    }
                    cursor = cursor.add(1);
                }
                while (cursor != null && cursor.compareTo(rangeEnd) <= 0 && !monitor.isCancelled()) {
                    Instruction existing = listing.getInstructionContaining(cursor);
                    if (existing != null) {
                        Address next = existing.getMaxAddress().next();
                        if (next == null || next.compareTo(cursor) <= 0) {
                            break;
                        }
                        cursor = next;
                        continue;
                    }
                    if (rangeEnd.subtract(cursor) >= 1
                            && memory.getByte(cursor) == 0
                            && memory.getByte(cursor.add(1)) == 0) {
                        if (rangeEnd.subtract(cursor) < 2) {
                            break;
                        }
                        cursor = cursor.add(2);
                        continue;
                    }
                    DisassembleCommand cmd = new DisassembleCommand(cursor, blockSet, true);
                    cmd.enableCodeAnalysis(false);
                    cmd.applyTo(currentProgram, monitor);

                    Instruction created = listing.getInstructionContaining(cursor);
                    if (created != null) {
                        Address next = created.getMaxAddress().next();
                        if (next == null || next.compareTo(cursor) <= 0) {
                            break;
                        }
                        cursor = next;
                    } else {
                        if (rangeEnd.subtract(cursor) < 2) {
                            break;
                        }
                        cursor = cursor.add(2);
                    }
                }
            }
        }

        int ghidraDisasmMissedCount = 0;
        for (Instruction ins : listing.getInstructions(true)) {
            if (monitor.isCancelled()) {
                break;
            }
            Address addr = ins.getAddress();
            if (baselineInstructionAddrs.contains(addr.getOffset())) {
                continue;
            }
            if (!hasRawBranchInd(ins)) {
                continue;
            }
            ghidraDisasmMissedCount++;
            Function func = fm.getFunctionContaining(addr);
            boolean isDirectAuipcJr = detectDirectAuipcJr(ins);
            List<String> pdbTargets = collectComputedJumpRefs(ins);
            SiteRecord rec = new SiteRecord(ins, addr, func, isDirectAuipcJr, pdbTargets, true);
            GraphExtractResult rawRes = extractRawBackwardGraph(ins, func, alignment);
            emittedSites.add(buildSiteMap(
                    rec,
                    "UNDISASSEMBLED",
                    new ArrayList<>(),
                    new ArrayList<>(),
                    false,
                    null,
                    rawRes.truncated,
                    rawRes.graph));
        }

        emittedSites.sort(Comparator.comparingLong(m -> Long.decode((String) m.get("site"))));

        Map<String, Object> rootObj = new LinkedHashMap<>();
        rootObj.put("schema_version", 1);
        rootObj.put("program", currentProgram.getName());
        rootObj.put("language", currentProgram.getLanguageID().getIdAsString());
        rootObj.put("alignment", alignment);
        rootObj.put("functions_total", fm.getFunctionCount());
        rootObj.put("decompile_failures", decompileFailures);
        rootObj.put("ghidra_disasm_missed_count", ghidraDisasmMissedCount);
        rootObj.put("sites", emittedSites);

        try (PrintWriter out = new PrintWriter(outJsonFile, StandardCharsets.UTF_8)) {
            out.println(new GsonBuilder().setPrettyPrinting().create().toJson(rootObj));
        }
    }
}
