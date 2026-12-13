package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.model.LocalGuard;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.model.UnifiedGraph;
import ghidra.program.model.address.Address;
import ghidra.program.model.block.BasicBlockModel;
import ghidra.program.model.block.CodeBlock;
import ghidra.program.model.block.CodeBlockReference;
import ghidra.program.model.block.CodeBlockReferenceIterator;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Program;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.Varnode;
import ghidra.program.model.symbol.FlowType;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.symbol.ReferenceManager;
import ghidra.util.exception.CancelledException;
import ghidra.util.task.TaskMonitor;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import riscv.recovery.domain.model.UnifiedGraph.Node;

/**
 * Backward Raw P-code slicer converting an instruction block (and bounded predecessor CFG blocks)
 * around a {@code BRANCHIND} site into a {@link UnifiedGraph}.
 */
public final class RawPcodeGraphBuilder {

    public static final int MAX_GRAPH_NODES = 500;
    public static final int MAX_BLOCK_INSNS = 256;
    public static final int MAX_CFG_BLOCKS_FUNC = 128;
    public static final int MAX_CFG_BLOCKS_ORPHAN = 16;
    private static final int MAX_CONST_SUBDAG_NODES = 64;

    private RawPcodeGraphBuilder() {}

    public enum VarnodeKind {
        CONSTANT,
        UNIQUE,
        REGISTER,
        OTHER
    }

    /**
     * Pure-Java representation of a Raw P-code varnode for unit testing and shared slicing.
     */
    public record RawVarnode(
            VarnodeKind kind,
            int size,
            long offset,
            String regKey,
            boolean isZero,
            String storage) {

        public static RawVarnode constant(int size, long offset) {
            return new RawVarnode(
                    VarnodeKind.CONSTANT, size, offset, null, false,
                    "(const, 0x" + Long.toHexString(offset) + ", " + size + ")");
        }

        public static RawVarnode zeroReg(int size) {
            return new RawVarnode(VarnodeKind.REGISTER, size, 0L, "zero", true, "(register, 0x0, " + size + ")");
        }

        public static RawVarnode unique(int size, long offset) {
            return new RawVarnode(
                    VarnodeKind.UNIQUE, size, offset, null, false,
                    "(unique, 0x" + Long.toHexString(offset) + ", " + size + ")");
        }

        public static RawVarnode register(int size, String regKey) {
            boolean zero = "zero".equalsIgnoreCase(regKey) || "x0".equalsIgnoreCase(regKey);
            return new RawVarnode(
                    VarnodeKind.REGISTER, size, 0L, regKey, zero,
                    "(register, " + regKey + ", " + size + ")");
        }

        public static RawVarnode other(int size, String storage) {
            return new RawVarnode(VarnodeKind.OTHER, size, 0L, null, false, storage);
        }
    }

    /**
     * Pure-Java representation of a single Raw P-code op.
     */
    public record RawOp(String mnemonic, RawVarnode output, List<RawVarnode> inputs) {
        public RawOp {
            inputs = inputs == null ? List.of() : List.copyOf(inputs);
        }
    }

    /**
     * Pure-Java representation of one disassembled instruction and its Raw P-code ops.
     */
    public record RawInsn(long addr, boolean isCall, List<RawOp> ops) {
        public RawInsn {
            ops = ops == null ? List.of() : List.copyOf(ops);
        }
    }

    /**
     * Predecessor CFG basic block node for bounded backward constant resolution.
     */
    public static final class PredBlock {
        private final long startAddr;
        private final List<RawInsn> insns;
        private final List<PredBlock> predecessors;

        public PredBlock(long startAddr, List<RawInsn> insns, List<PredBlock> predecessors) {
            this.startAddr = startAddr & 0xFFFFFFFFL;
            this.insns = insns == null ? List.of() : List.copyOf(insns);
            this.predecessors = predecessors == null ? List.of() : List.copyOf(predecessors);
        }

        public long startAddr() {
            return startAddr;
        }

        public List<RawInsn> insns() {
            return insns;
        }

        public List<PredBlock> predecessors() {
            return predecessors;
        }
    }

    private interface CfgSource {
        long startAddr();

        List<RawInsn> insns() throws CancelledException;

        List<CfgSource> predecessors() throws CancelledException;
    }

    private static final class MutableNode {
        final int id;
        final int size;
        final String storage;
        String opcode;
        Long constant;
        List<Integer> inputs = List.of();

        MutableNode(int id, int size, String storage, String opcode, Long constant) {
            this.id = id;
            this.size = Math.max(1, size);
            this.storage = storage;
            this.opcode = opcode;
            this.constant = constant;
        }

        Node toNode() {
            return new Node(id, size, opcode, constant, storage, inputs);
        }
    }

    private static final class SliceState {
        final List<MutableNode> nodes = new ArrayList<>();
        final Map<String, Integer> pendingRegDefNode = new LinkedHashMap<>();
        final Map<Long, Integer> activeUniqueByOffset = new HashMap<>();
        final int truncSentinelId = MAX_GRAPH_NODES - 1;
        boolean truncated = false;

        int allocConstant(int size, String storage, long value) {
            if (nodes.size() >= MAX_GRAPH_NODES - 1) {
                truncated = true;
                return truncSentinelId;
            }
            int id = nodes.size();
            nodes.add(new MutableNode(id, size, storage, null, value));
            return id;
        }

        int allocInputPlaceholder(int size, String storage) {
            if (nodes.size() >= MAX_GRAPH_NODES - 1) {
                truncated = true;
                return truncSentinelId;
            }
            int id = nodes.size();
            nodes.add(new MutableNode(id, size, storage, "INPUT", null));
            return id;
        }
    }

    private record ConstSubDag(long value, List<Node> nodes) {}

    /**
     * Builds a {@link UnifiedGraph} from a Ghidra {@code BRANCHIND} {@link Instruction},
     * returning {@link Optional#empty()} if no {@code BRANCHIND} Raw P-code op is present.
     */
    public static Optional<UnifiedGraph> build(
            Program program,
            Instruction siteIns,
            Function func,
            int alignment,
            LocalGuard localGuard,
            OracleContext oracleContext,
            TaskMonitor monitor) throws CancelledException {
        if (program == null || siteIns == null) {
            return Optional.empty();
        }
        PcodeOp[] siteOps = siteIns.getPcode();
        int branchIndIdx = -1;
        for (int k = 0; k < siteOps.length; k++) {
            if (siteOps[k].getOpcode() == PcodeOp.BRANCHIND) {
                branchIndIdx = k;
                break;
            }
        }
        if (branchIndIdx < 0 || siteOps[branchIndIdx].getInput(0) == null) {
            return Optional.empty();
        }

        ReferenceManager refMgr = program.getReferenceManager();
        List<Instruction> blockInsns = new ArrayList<>();
        blockInsns.add(siteIns);
        Instruction curWalk = siteIns;
        for (int step = 0; step < MAX_BLOCK_INSNS && !monitor.isCancelled(); step++) {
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

        List<RawInsn> rawBlockInsns = new ArrayList<>(blockInsns.size());
        for (Instruction ins : blockInsns) {
            rawBlockInsns.add(adaptInstruction(program, ins));
        }

        BasicBlockModel blockModel = new BasicBlockModel(program);
        CodeBlock curBlock = blockModel.getFirstCodeBlockContaining(blockInsns.get(0).getAddress(), monitor);
        CodeBlock siteBlock = blockModel.getFirstCodeBlockContaining(siteIns.getAddress(), monitor);

        long curBlockStart = curBlock != null
                ? (curBlock.getMinAddress().getOffset() & 0xFFFFFFFFL)
                : (blockInsns.get(0).getAddress().getOffset() & 0xFFFFFFFFL);
        long siteBlockStart = siteBlock != null
                ? (siteBlock.getMinAddress().getOffset() & 0xFFFFFFFFL)
                : (siteIns.getAddress().getOffset() & 0xFFFFFFFFL);

        List<CfgSource> initialPreds = (curBlock != null)
                ? ghidraPredecessors(program, curBlock, func, oracleContext, monitor)
                : List.of();

        UnifiedGraph graph = sliceAndResolve(
                rawBlockInsns,
                branchIndIdx,
                curBlockStart,
                siteBlockStart,
                initialPreds,
                func != null,
                alignment,
                localGuard,
                oracleContext);
        return Optional.of(graph);
    }

    /**
     * Pure-Java entry point slicing {@code blockInsnsAsc} backward from {@code branchIndOpIdx}
     * on its last instruction, resolving remaining register defs across {@code curBlockPredecessors}.
     */
    public static UnifiedGraph buildFromRaw(
            List<RawInsn> blockInsnsAsc,
            int branchIndOpIdx,
            List<PredBlock> curBlockPredecessors,
            boolean hasFunction,
            int alignment,
            LocalGuard localGuard,
            OracleContext oracleContext) {
        if (blockInsnsAsc == null || blockInsnsAsc.isEmpty()) {
            throw new IllegalArgumentException("blockInsnsAsc must not be empty");
        }
        long startAddr = blockInsnsAsc.get(0).addr() & 0xFFFFFFFFL;
        long siteAddr = blockInsnsAsc.get(blockInsnsAsc.size() - 1).addr() & 0xFFFFFFFFL;
        List<CfgSource> preds = new ArrayList<>();
        if (curBlockPredecessors != null) {
            for (PredBlock pb : curBlockPredecessors) {
                preds.add(wrapPredBlock(pb));
            }
        }
        try {
            return sliceAndResolve(
                    blockInsnsAsc, branchIndOpIdx, startAddr, siteAddr,
                    preds, hasFunction, alignment, localGuard, oracleContext);
        } catch (CancelledException e) {
            throw new IllegalStateException("Unexpected cancellation in pure-Java slice", e);
        }
    }

    private static UnifiedGraph sliceAndResolve(
            List<RawInsn> blockInsnsAsc,
            int branchIndOpIdx,
            long curBlockStart,
            long siteBlockStart,
            List<CfgSource> initialPreds,
            boolean hasFunction,
            int alignment,
            LocalGuard localGuard,
            OracleContext oracleContext) throws CancelledException {

        RawInsn siteIns = blockInsnsAsc.get(blockInsnsAsc.size() - 1);
        RawOp branchOp = siteIns.ops().get(branchIndOpIdx);
        RawVarnode rootVn = branchOp.inputs().get(0);

        SliceState state = new SliceState();
        resolveRawOperand(state, rootVn);

        for (int i = blockInsnsAsc.size() - 1; i >= 0; i--) {
            if (state.truncated) {
                break;
            }
            RawInsn ins = blockInsnsAsc.get(i);
            if (i < blockInsnsAsc.size() - 1 && ins.isCall()) {
                for (String regKey : new ArrayList<>(state.pendingRegDefNode.keySet())) {
                    if (!isCalleeSavedName(regKey)) {
                        state.pendingRegDefNode.remove(regKey);
                    }
                }
            }
            List<RawOp> ops = ins.ops();
            int startK = (i == blockInsnsAsc.size() - 1) ? (branchIndOpIdx - 1) : (ops.size() - 1);
            for (int k = startK; k >= 0; k--) {
                RawOp op = ops.get(k);
                RawVarnode outVn = op.output();
                if (outVn == null) {
                    continue;
                }
                Integer targetNodeId = null;
                if (outVn.kind() == VarnodeKind.UNIQUE) {
                    targetNodeId = state.activeUniqueByOffset.remove(outVn.offset());
                } else if (outVn.kind() == VarnodeKind.REGISTER && !outVn.isZero()) {
                    targetNodeId = state.pendingRegDefNode.remove(outVn.regKey());
                }
                if (targetNodeId == null) {
                    continue;
                }
                MutableNode node = state.nodes.get(targetNodeId);
                node.opcode = op.mnemonic();
                List<Integer> inputIds = new ArrayList<>(op.inputs().size());
                for (RawVarnode inVn : op.inputs()) {
                    inputIds.add(resolveRawOperand(state, inVn));
                }
                node.inputs = inputIds;
                if (state.truncated || (state.pendingRegDefNode.isEmpty() && state.activeUniqueByOffset.isEmpty())) {
                    break;
                }
            }
            state.activeUniqueByOffset.clear();
            if (state.truncated || state.pendingRegDefNode.isEmpty()) {
                break;
            }
        }

        if (!state.truncated && !initialPreds.isEmpty() && !state.pendingRegDefNode.isEmpty()) {
            resolvePendingFromPredecessors(
                    state, curBlockStart, siteBlockStart, initialPreds, hasFunction);
        }

        if (state.truncated) {
            state.nodes.add(new MutableNode(state.truncSentinelId, 4, "truncated", "TRUNCATED", null));
        }

        List<Node> finalNodes = new ArrayList<>(state.nodes.size());
        for (MutableNode mn : state.nodes) {
            finalNodes.add(mn.toNode());
        }
        return new UnifiedGraph(alignment, 0, finalNodes, localGuard, oracleContext);
    }

    private static void resolvePendingFromPredecessors(
            SliceState state,
            long curBlockStart,
            long siteBlockStart,
            List<CfgSource> initialPreds,
            boolean hasFunction) throws CancelledException {
        int maxCfgBlocks = hasFunction ? MAX_CFG_BLOCKS_FUNC : MAX_CFG_BLOCKS_ORPHAN;

        for (Map.Entry<String, Integer> pending : new ArrayList<>(state.pendingRegDefNode.entrySet())) {
            if (state.truncated) {
                break;
            }
            String regKey = pending.getKey();
            int inputNodeId = pending.getValue();
            boolean callerSaved = !isCalleeSavedName(regKey);

            Set<Long> visited = new HashSet<>();
            visited.add(curBlockStart);
            visited.add(siteBlockStart);
            ArrayDeque<CfgSource> queue = new ArrayDeque<>();
            for (CfgSource src : initialPreds) {
                if (visited.add(src.startAddr())) {
                    queue.add(src);
                }
            }

            boolean aborted = (visited.size() > maxCfgBlocks);
            List<ConstSubDag> foundDefs = new ArrayList<>();

            while (!queue.isEmpty() && !aborted) {
                CfgSource pred = queue.poll();
                List<RawInsn> predInsns = pred.insns();
                boolean wroteReg = false;

                for (int pi = predInsns.size() - 1; pi >= 0; pi--) {
                    RawInsn pins = predInsns.get(pi);
                    if (callerSaved && pins.isCall()) {
                        aborted = true;
                        break;
                    }
                    boolean insWritesReg = false;
                    for (RawOp pop : pins.ops()) {
                        RawVarnode pout = pop.output();
                        if (pout != null && pout.kind() == VarnodeKind.REGISTER
                                && !pout.isZero() && regKey.equals(pout.regKey())) {
                            insWritesReg = true;
                            break;
                        }
                    }
                    if (insWritesReg) {
                        wroteReg = true;
                        MutableNode targetStub = state.nodes.get(inputNodeId);
                        ConstSubDag subDag = buildPureConstSubDag(
                                predInsns, pi, regKey, targetStub.size, targetStub.storage);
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

                List<CfgSource> predSources = pred.predecessors();
                if (predSources.isEmpty()) {
                    aborted = true;
                    break;
                }
                for (CfgSource src : predSources) {
                    if (visited.add(src.startAddr())) {
                        if (visited.size() > maxCfgBlocks) {
                            aborted = true;
                            break;
                        }
                        queue.add(src);
                    }
                }
            }

            if (!aborted && !foundDefs.isEmpty()) {
                applyResolvedDefs(state, inputNodeId, foundDefs);
            }
        }
    }

    private static void applyResolvedDefs(
            SliceState state, int inputNodeId, List<ConstSubDag> foundDefs) {
        long firstVal = foundDefs.get(0).value();
        boolean allMatch = true;
        for (int i = 1; i < foundDefs.size(); i++) {
            if (foundDefs.get(i).value() != firstVal) {
                allMatch = false;
                break;
            }
        }

        if (allMatch) {
            ConstSubDag chosen = foundDefs.get(0);
            int extraNodes = chosen.nodes().size() - 1;
            if (state.nodes.size() + extraNodes > MAX_GRAPH_NODES - 1) {
                return;
            }
            int baseNewId = state.nodes.size();
            Node subRoot = chosen.nodes().get(0);
            MutableNode targetNode = state.nodes.get(inputNodeId);
            targetNode.opcode = subRoot.opcode;
            if (subRoot.constant != null) {
                targetNode.constant = subRoot.constant;
                targetNode.inputs = List.of();
            } else {
                targetNode.inputs = remapInputs(subRoot.inputs, inputNodeId, baseNewId);
            }
            for (int ci = 1; ci < chosen.nodes().size(); ci++) {
                Node orig = chosen.nodes().get(ci);
                int newId = baseNewId + ci - 1;
                MutableNode copy = new MutableNode(newId, orig.size, orig.storage, orig.opcode, orig.constant);
                if (orig.constant == null) {
                    copy.inputs = remapInputs(orig.inputs, inputNodeId, baseNewId);
                }
                state.nodes.add(copy);
            }
            return;
        }

        // Distinct constant definitions across CFG paths -> merge via MULTIEQUAL
        Map<Long, ConstSubDag> distinct = new LinkedHashMap<>();
        for (ConstSubDag def : foundDefs) {
            distinct.putIfAbsent(def.value(), def);
        }
        if (state.nodes.size() + distinct.size() > MAX_GRAPH_NODES - 1) {
            return;
        }
        MutableNode targetNode = state.nodes.get(inputNodeId);
        List<Integer> branchIds = new ArrayList<>(distinct.size());
        for (Long val : distinct.keySet()) {
            branchIds.add(state.allocConstant(targetNode.size, "(const, 0x" + Long.toHexString(val) + ", " + targetNode.size + ")", val));
        }
        targetNode.opcode = "MULTIEQUAL";
        targetNode.constant = null;
        targetNode.inputs = branchIds;
    }

    private static List<Integer> remapInputs(List<Integer> rawIn, int inputNodeId, int baseNewId) {
        List<Integer> remapped = new ArrayList<>(rawIn.size());
        for (int cid : rawIn) {
            remapped.add(cid == 0 ? inputNodeId : (baseNewId + cid - 1));
        }
        return remapped;
    }

    private static int resolveRawOperand(SliceState state, RawVarnode vn) {
        if (vn.kind() == VarnodeKind.CONSTANT) {
            return state.allocConstant(vn.size(), vn.storage(), vn.offset());
        }
        if (vn.kind() == VarnodeKind.REGISTER && vn.isZero()) {
            return state.allocConstant(vn.size(), vn.storage(), 0L);
        }
        if (vn.kind() == VarnodeKind.UNIQUE) {
            Integer existing = state.activeUniqueByOffset.get(vn.offset());
            if (existing != null) {
                return existing;
            }
            int id = state.allocInputPlaceholder(vn.size(), vn.storage());
            if (id != state.truncSentinelId) {
                state.activeUniqueByOffset.put(vn.offset(), id);
            }
            return id;
        }
        if (vn.kind() == VarnodeKind.REGISTER) {
            Integer existing = state.pendingRegDefNode.get(vn.regKey());
            if (existing != null) {
                return existing;
            }
            int id = state.allocInputPlaceholder(vn.size(), vn.storage());
            if (id != state.truncSentinelId) {
                state.pendingRegDefNode.put(vn.regKey(), id);
            }
            return id;
        }
        return state.allocInputPlaceholder(vn.size(), vn.storage());
    }

    private static ConstSubDag buildPureConstSubDag(
            List<RawInsn> blockInsns,
            int defInsIdx,
            String targetRegKey,
            int targetSize,
            String targetStorage) {
        List<MutableNode> subNodes = new ArrayList<>();
        Map<String, Integer> pendingReg = new HashMap<>();
        Map<Long, Integer> activeUnique = new HashMap<>();

        subNodes.add(new MutableNode(0, targetSize, targetStorage, "INPUT", null));
        pendingReg.put(targetRegKey, 0);

        for (int i = defInsIdx; i >= 0; i--) {
            RawInsn ins = blockInsns.get(i);
            if (i < defInsIdx && ins.isCall()) {
                for (String pendingKey : pendingReg.keySet()) {
                    if (!isCalleeSavedName(pendingKey)) {
                        return null;
                    }
                }
            }
            List<RawOp> ops = ins.ops();
            for (int k = ops.size() - 1; k >= 0; k--) {
                RawOp op = ops.get(k);
                RawVarnode outVn = op.output();
                if (outVn == null) {
                    continue;
                }
                Integer nodeId = null;
                if (outVn.kind() == VarnodeKind.UNIQUE) {
                    nodeId = activeUnique.remove(outVn.offset());
                } else if (outVn.kind() == VarnodeKind.REGISTER && !outVn.isZero()) {
                    nodeId = pendingReg.remove(outVn.regKey());
                }
                if (nodeId == null) {
                    continue;
                }
                if (!isPureConstMnemonic(op.mnemonic()) || subNodes.size() > MAX_CONST_SUBDAG_NODES) {
                    return null;
                }
                MutableNode node = subNodes.get(nodeId);
                node.opcode = op.mnemonic();
                List<Integer> inputIds = new ArrayList<>(op.inputs().size());
                for (RawVarnode inVn : op.inputs()) {
                    if (inVn.kind() == VarnodeKind.CONSTANT) {
                        int cid = subNodes.size();
                        subNodes.add(new MutableNode(cid, inVn.size(), inVn.storage(), null, inVn.offset()));
                        inputIds.add(cid);
                    } else if (inVn.kind() == VarnodeKind.REGISTER && inVn.isZero()) {
                        int cid = subNodes.size();
                        subNodes.add(new MutableNode(cid, inVn.size(), inVn.storage(), null, 0L));
                        inputIds.add(cid);
                    } else if (inVn.kind() == VarnodeKind.UNIQUE) {
                        Integer existing = activeUnique.get(inVn.offset());
                        if (existing != null) {
                            inputIds.add(existing);
                        } else {
                            int uid = subNodes.size();
                            subNodes.add(new MutableNode(uid, inVn.size(), inVn.storage(), "INPUT", null));
                            activeUnique.put(inVn.offset(), uid);
                            inputIds.add(uid);
                        }
                    } else if (inVn.kind() == VarnodeKind.REGISTER) {
                        Integer existing = pendingReg.get(inVn.regKey());
                        if (existing != null) {
                            inputIds.add(existing);
                        } else {
                            int rid = subNodes.size();
                            subNodes.add(new MutableNode(rid, inVn.size(), inVn.storage(), "INPUT", null));
                            pendingReg.put(inVn.regKey(), rid);
                            inputIds.add(rid);
                        }
                    } else {
                        return null;
                    }
                }
                node.inputs = inputIds;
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
        List<Node> built = new ArrayList<>(subNodes.size());
        for (MutableNode mn : subNodes) {
            built.add(mn.toNode());
        }
        Long val = evalConstSubDag(built, 0);
        if (val == null) {
            return null;
        }
        return new ConstSubDag(val, built);
    }

    /**
     * Evaluates a pure-constant {@link Node} sub-DAG modulo {@code 2^32}, returning {@code null}
     * if any node is non-constant, cyclic, or uses an unsupported opcode.
     */
    public static Long evalConstSubDag(List<Node> nodes, int rootId) {
        if (nodes == null || nodes.isEmpty()) {
            return null;
        }
        return evalConstNode(nodes, rootId, new HashSet<>());
    }

    private static Long evalConstNode(List<Node> nodes, int nid, Set<Integer> active) {
        if (nid < 0 || nid >= nodes.size() || !active.add(nid)) {
            return null;
        }
        try {
            Node node = nodes.get(nid);
            if (node.constant != null) {
                return node.constant & 0xFFFFFFFFL;
            }
            String op = node.opcode;
            List<Integer> inputs = node.inputs;
            if (op == null || inputs == null) {
                return null;
            }
            if (("COPY".equals(op) || "CAST".equals(op) || "INT_ZEXT".equals(op)) && !inputs.isEmpty()) {
                return evalConstNode(nodes, inputs.get(0), active);
            }
            if ("INT_SEXT".equals(op) && !inputs.isEmpty()) {
                Long v = evalConstNode(nodes, inputs.get(0), active);
                if (v == null) {
                    return null;
                }
                int inIdx = inputs.get(0);
                if (inIdx < 0 || inIdx >= nodes.size()) {
                    return null;
                }
                int inSize = nodes.get(inIdx).size;
                if (inSize > 0 && inSize < 4) {
                    int shift = 64 - (inSize * 8);
                    return ((v << shift) >> shift) & 0xFFFFFFFFL;
                }
                return v & 0xFFFFFFFFL;
            }
            if ("INT_NEGATE".equals(op) && !inputs.isEmpty()) {
                Long v = evalConstNode(nodes, inputs.get(0), active);
                return (v == null) ? null : ((~v) & 0xFFFFFFFFL);
            }
            if (inputs.size() < 2) {
                return null;
            }
            Long a = evalConstNode(nodes, inputs.get(0), active);
            Long b = evalConstNode(nodes, inputs.get(1), active);
            if (a == null || b == null) {
                return null;
            }
            return switch (op) {
                case "INT_ADD" -> (a + b) & 0xFFFFFFFFL;
                case "INT_SUB" -> (a - b) & 0xFFFFFFFFL;
                case "INT_LEFT" -> Long.compareUnsigned(b, 32L) < 0 ? ((a << (int) b.longValue()) & 0xFFFFFFFFL) : 0L;
                case "INT_AND" -> (a & b) & 0xFFFFFFFFL;
                case "INT_OR" -> (a | b) & 0xFFFFFFFFL;
                case "INT_XOR" -> (a ^ b) & 0xFFFFFFFFL;
                default -> null;
            };
        } finally {
            active.remove(nid);
        }
    }

    private static boolean isPureConstMnemonic(String mnemonic) {
        if (mnemonic == null) {
            return false;
        }
        return switch (mnemonic) {
            case "COPY", "CAST", "INT_ZEXT", "INT_SEXT",
                    "INT_ADD", "INT_SUB", "INT_LEFT",
                    "INT_AND", "INT_OR", "INT_XOR", "INT_NEGATE" -> true;
            default -> false;
        };
    }

    public static boolean isCalleeSavedName(String regName) {
        if (regName == null) {
            return false;
        }
        return switch (regName.toLowerCase(Locale.ROOT)) {
            case "sp", "x2", "gp", "x3", "tp", "x4",
                    "s0", "fp", "x8", "s1", "x9",
                    "s2", "x18", "s3", "x19", "s4", "x20", "s5", "x21",
                    "s6", "x22", "s7", "x23", "s8", "x24", "s9", "x25",
                    "s10", "x26", "s11", "x27" -> true;
            default -> false;
        };
    }

    private static RawInsn adaptInstruction(Program program, Instruction ins) {
        PcodeOp[] rawOps = ins.getPcode();
        List<RawOp> adaptedOps = new ArrayList<>(rawOps.length);
        for (PcodeOp op : rawOps) {
            RawVarnode outVn = op.getOutput() != null ? adaptVarnode(program, op.getOutput()) : null;
            Varnode[] rawIn = op.getInputs();
            List<RawVarnode> inVns = new ArrayList<>(rawIn.length);
            for (Varnode vn : rawIn) {
                inVns.add(adaptVarnode(program, vn));
            }
            adaptedOps.add(new RawOp(op.getMnemonic(), outVn, inVns));
        }
        return new RawInsn(
                ins.getAddress().getOffset() & 0xFFFFFFFFL,
                ins.getFlowType().isCall(),
                adaptedOps);
    }

    private static RawVarnode adaptVarnode(Program program, Varnode vn) {
        int size = Math.max(1, vn.getSize());
        if (vn.isConstant()) {
            return new RawVarnode(VarnodeKind.CONSTANT, size, vn.getOffset(), null, false, vn.toString());
        }
        if (vn.isUnique()) {
            return new RawVarnode(VarnodeKind.UNIQUE, size, vn.getOffset(), null, false, vn.toString());
        }
        if (vn.isRegister()) {
            Register reg = program.getRegister(vn);
            if (reg != null) {
                Register base = reg.getBaseRegister();
                if (base != null) {
                    reg = base;
                }
                String name = reg.getName();
                boolean isZero = "zero".equalsIgnoreCase(name) || "x0".equalsIgnoreCase(name);
                return new RawVarnode(VarnodeKind.REGISTER, size, 0L, name, isZero, vn.toString());
            }
        }
        Address addr = vn.getAddress();
        String storage = (addr != null && addr.isMemoryAddress())
                ? String.format("(ram, 0x%x, %d)", addr.getOffset(), size)
                : vn.toString();
        return new RawVarnode(VarnodeKind.OTHER, size, 0L, null, false, storage);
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

    private static List<CfgSource> ghidraPredecessors(
            Program program,
            CodeBlock block,
            Function func,
            OracleContext oracleContext,
            TaskMonitor monitor) throws CancelledException {
        List<CfgSource> out = new ArrayList<>();
        CodeBlockReferenceIterator it = block.getSources(monitor);
        while (it.hasNext()) {
            CodeBlockReference ref = it.next();
            if (ref.getFlowType().isCall()) {
                continue;
            }
            CodeBlock src = ref.getSourceBlock();
            if (src == null) {
                continue;
            }
            long srcAddr = src.getFirstStartAddress().getOffset() & 0xFFFFFFFFL;
            if (oracleContext != null) {
                if (Long.compareUnsigned(srcAddr, oracleContext.prevFuncEntry()) < 0
                        || Long.compareUnsigned(srcAddr, oracleContext.nextFuncEntry()) >= 0) {
                    continue;
                }
            } else if (func != null && !func.getBody().contains(src.getFirstStartAddress())) {
                continue;
            }
            out.add(wrapGhidraBlock(program, src, func, oracleContext, monitor));
        }
        return out;
    }

    private static CfgSource wrapGhidraBlock(
            Program program,
            CodeBlock block,
            Function func,
            OracleContext oracleContext,
            TaskMonitor monitor) {
        return new CfgSource() {
            @Override
            public long startAddr() {
                return block.getMinAddress().getOffset() & 0xFFFFFFFFL;
            }

            @Override
            public List<RawInsn> insns() {
                List<RawInsn> out = new ArrayList<>();
                InstructionIterator it = program.getListing().getInstructions(block, true);
                while (it.hasNext()) {
                    out.add(adaptInstruction(program, it.next()));
                }
                return out;
            }

            @Override
            public List<CfgSource> predecessors() throws CancelledException {
                return ghidraPredecessors(program, block, func, oracleContext, monitor);
            }
        };
    }

    private static CfgSource wrapPredBlock(PredBlock block) {
        return new CfgSource() {
            @Override
            public long startAddr() {
                return block.startAddr();
            }

            @Override
            public List<RawInsn> insns() {
                return block.insns();
            }

            @Override
            public List<CfgSource> predecessors() {
                List<CfgSource> out = new ArrayList<>(block.predecessors().size());
                for (PredBlock pb : block.predecessors()) {
                    out.add(wrapPredBlock(pb));
                }
                return out;
            }
        };
    }
}
