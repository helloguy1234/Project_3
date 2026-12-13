package riscv.recovery.domain.pipeline.solver;

import riscv.recovery.domain.model.RefuseException;
import riscv.recovery.domain.port.RodataMemory;
import riscv.recovery.domain.model.UnifiedGraph;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.OptionalLong;
import java.util.Set;
import java.util.function.IntFunction;
import riscv.recovery.domain.model.UnifiedGraph.Node;

/**
 * Extracts {@code .rodata} pointer base, displacement offset, and index stride from a
 * {@code LOAD} node's pointer def-use subgraph under the Block Memory Model.
 */
public final class TablePointerExtractor {

    public record TablePointerInfo(long pabBase, long effectiveBase, int dispOffset, int stride) {}

    private record ConstTerm(long value32, boolean isRodata) {}

    private record DynTerm(Integer detectedStride) {}

    private record BranchTerms(List<ConstTerm> consts, List<DynTerm> dyns) {
        boolean hasRodataConst() {
            for (ConstTerm c : consts) {
                if (c.isRodata()) {
                    return true;
                }
            }
            return false;
        }
    }

    private TablePointerExtractor() {}

    /**
     * Extracts one {@link TablePointerInfo} per {@code MULTIEQUAL} pointer branch (up to {@code kPhi}).
     *
     * @throws RefuseException {@code UNSAFE_MEMORY_LOAD} if any branch lacks a valid {@code .rodata} base
     */
    public static List<TablePointerInfo> extract(
            UnifiedGraph graph,
            int ptrNodeId,
            int loadSize,
            RodataMemory memory,
            int kPhi,
            IntFunction<OptionalLong> singleConstEval) {
        Context ctx = new Context(graph, memory, kPhi, singleConstEval);
        List<BranchTerms> branches = ctx.flatten(ptrNodeId, 1);
        List<TablePointerInfo> out = new ArrayList<>(branches.size());
        Set<TablePointerInfo> seen = new LinkedHashSet<>();
        for (BranchTerms branch : branches) {
            TablePointerInfo info = resolveBranch(branch, loadSize, memory);
            if (seen.add(info)) {
                out.add(info);
            }
        }
        return out;
    }

    private static final class Context {
        private final UnifiedGraph graph;
        private final RodataMemory memory;
        private final int kPhi;
        private final IntFunction<OptionalLong> singleConstEval;
        private final Set<Integer> active = new HashSet<>();

        Context(
                UnifiedGraph graph,
                RodataMemory memory,
                int kPhi,
                IntFunction<OptionalLong> singleConstEval) {
            this.graph = graph;
            this.memory = memory;
            this.kPhi = kPhi;
            this.singleConstEval = singleConstEval;
        }

        List<BranchTerms> flatten(int nodeId, int sign) {
            if (!active.add(nodeId)) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
            try {
                Node node = graph.node(nodeId);
                if (node.constant != null) {
                    long mask = (node.size >= 8) ? -1L : ((1L << (node.size * 8)) - 1L);
                    long val32 = (node.constant & mask) & 0xFFFFFFFFL;
                    return singleConstBranch(val32, sign);
                }

                String op = node.opcode != null ? node.opcode : "INPUT";
                return switch (op) {
                    case "COPY", "CAST", "INT_ZEXT" -> {
                        if (node.inputs.isEmpty()) {
                            throw new RefuseException("UNSAFE_MEMORY_LOAD");
                        }
                        yield flatten(node.inputs.get(0), sign);
                    }
                    case "INT_SEXT" -> {
                        if (node.inputs.isEmpty()) {
                            throw new RefuseException("UNSAFE_MEMORY_LOAD");
                        }
                        OptionalLong c = singleConstEval.apply(nodeId);
                        if (c.isPresent()) {
                            yield singleConstBranch(c.getAsLong() & 0xFFFFFFFFL, sign);
                        }
                        yield flatten(node.inputs.get(0), sign);
                    }
                    case "INT_ADD", "PTRSUB", "INT_SUB" -> {
                        if (node.inputs.size() < 2) {
                            throw new RefuseException("UNSAFE_MEMORY_LOAD");
                        }
                        int rightSign = "INT_SUB".equals(op) ? -sign : sign;
                        List<BranchTerms> left = flatten(node.inputs.get(0), sign);
                        List<BranchTerms> right = flatten(node.inputs.get(1), rightSign);
                        List<BranchTerms> combined = combineBranches(left, right);
                        yield collapseRodataSubtreeIfNeeded(nodeId, sign, combined);
                    }
                    case "PTRADD" -> {
                        if (node.inputs.size() < 2) {
                            throw new RefuseException("UNSAFE_MEMORY_LOAD");
                        }
                        List<BranchTerms> baseBranches = flatten(node.inputs.get(0), sign);
                        List<BranchTerms> idxBranches = flattenPtrAddOffset(node, sign);
                        yield combineBranches(baseBranches, idxBranches);
                    }
                    case "MULTIEQUAL" -> {
                        if (node.inputs.isEmpty()) {
                            throw new RefuseException("EMPTY_NO_REACHABILITY_PROOF");
                        }
                        if (isCyclic(nodeId)) {
                            yield List.of(new BranchTerms(List.of(), List.of()));
                        }
                        if (node.inputs.size() > kPhi) {
                            throw new RefuseException("SET_LIMIT");
                        }
                        List<BranchTerms> merged = new ArrayList<>();
                        for (int inId : node.inputs) {
                            List<BranchTerms> sub = flatten(inId, sign);
                            if (merged.size() + sub.size() > kPhi) {
                                throw new RefuseException("SET_LIMIT");
                            }
                            merged.addAll(sub);
                        }
                        yield merged;
                    }
                    default -> {
                        OptionalLong c = singleConstEval.apply(nodeId);
                        if (c.isPresent()) {
                            yield singleConstBranch(c.getAsLong() & 0xFFFFFFFFL, sign);
                        }
                        if (sign < 0) {
                            throw new RefuseException("UNSAFE_MEMORY_LOAD");
                        }
                        Integer stride = detectStride(node);
                        yield List.of(new BranchTerms(List.of(), List.of(new DynTerm(stride))));
                    }
                };
            } finally {
                active.remove(nodeId);
            }
        }

        private boolean isCyclic(int startId) {
            Set<Integer> visited = new HashSet<>();
            ArrayDeque<Integer> stack = new ArrayDeque<>(graph.node(startId).inputs);
            while (!stack.isEmpty()) {
                int cur = stack.pop();
                if (cur == startId) {
                    return true;
                }
                if (visited.add(cur)) {
                    stack.addAll(graph.node(cur).inputs);
                }
            }
            return false;
        }

        private List<BranchTerms> flattenPtrAddOffset(Node ptrAddNode, int sign) {
            int idxId = ptrAddNode.inputs.get(1);
            OptionalLong elemConst = ptrAddNode.inputs.size() >= 3
                    ? singleConstEval.apply(ptrAddNode.inputs.get(2))
                    : OptionalLong.of(1L);
            OptionalLong idxConst = singleConstEval.apply(idxId);
            if (idxConst.isPresent() && elemConst.isPresent()) {
                long offset = (idxConst.getAsLong() * elemConst.getAsLong()) & 0xFFFFFFFFL;
                long signedOffset = (sign > 0) ? offset : ((-offset) & 0xFFFFFFFFL);
                return List.of(new BranchTerms(List.of(new ConstTerm(signedOffset, false)), List.of()));
            }
            if (sign < 0) {
                throw new RefuseException("UNSAFE_MEMORY_LOAD");
            }
            Integer stride = null;
            if (elemConst.isPresent()) {
                long elem = elemConst.getAsLong();
                if (elem == 1L) {
                    Integer inner = detectStride(graph.node(idxId));
                    stride = (inner != null) ? inner : 1;
                } else if (isAllowedStride(elem)) {
                    stride = (int) elem;
                }
            }
            if (stride == null) {
                stride = detectStride(graph.node(idxId));
            }
            return List.of(new BranchTerms(List.of(), List.of(new DynTerm(stride))));
        }

        private Integer detectStride(Node node) {
            String op = node.opcode;
            if (op == null) {
                return null;
            }
            if ("INT_LEFT".equals(op) && node.inputs.size() >= 2) {
                OptionalLong shift = singleConstEval.apply(node.inputs.get(1));
                if (shift.isPresent()) {
                    long s = shift.getAsLong();
                    if (s >= 0L && s <= 2L) {
                        return 1 << (int) s;
                    }
                }
            } else if ("INT_MULT".equals(op) && node.inputs.size() >= 2) {
                OptionalLong rhs = singleConstEval.apply(node.inputs.get(1));
                if (rhs.isPresent() && isAllowedStride(rhs.getAsLong())) {
                    return (int) rhs.getAsLong();
                }
                OptionalLong lhs = singleConstEval.apply(node.inputs.get(0));
                if (lhs.isPresent() && isAllowedStride(lhs.getAsLong())) {
                    return (int) lhs.getAsLong();
                }
            } else if ("PTRADD".equals(op) && node.inputs.size() >= 3) {
                OptionalLong elem = singleConstEval.apply(node.inputs.get(2));
                if (elem.isPresent() && isAllowedStride(elem.getAsLong())) {
                    return (int) elem.getAsLong();
                }
            } else if (("COPY".equals(op) || "CAST".equals(op) || "INT_ZEXT".equals(op) || "INT_SEXT".equals(op))
                    && !node.inputs.isEmpty()) {
                return detectStride(graph.node(node.inputs.get(0)));
            }
            return null;
        }

        private List<BranchTerms> singleConstBranch(long val32, int sign) {
            long signedVal = (sign > 0) ? val32 : ((-val32) & 0xFFFFFFFFL);
            boolean isRodata = (sign > 0) && memory.isRodataAddr(val32);
            return List.of(new BranchTerms(List.of(new ConstTerm(signedVal, isRodata)), List.of()));
        }

        private List<BranchTerms> combineBranches(List<BranchTerms> left, List<BranchTerms> right) {
            if ((long) left.size() * right.size() > kPhi) {
                throw new RefuseException("SET_LIMIT");
            }
            List<BranchTerms> out = new ArrayList<>(left.size() * right.size());
            for (BranchTerms l : left) {
                for (BranchTerms r : right) {
                    List<ConstTerm> consts = new ArrayList<>(l.consts().size() + r.consts().size());
                    consts.addAll(l.consts());
                    consts.addAll(r.consts());
                    List<DynTerm> dyns = new ArrayList<>(l.dyns().size() + r.dyns().size());
                    dyns.addAll(l.dyns());
                    dyns.addAll(r.dyns());
                    out.add(new BranchTerms(consts, dyns));
                }
            }
            return out;
        }

        private List<BranchTerms> collapseRodataSubtreeIfNeeded(
                int nodeId, int sign, List<BranchTerms> branches) {
            if (sign > 0 && branches.size() == 1) {
                BranchTerms b = branches.get(0);
                if (b.dyns().isEmpty() && !b.hasRodataConst()) {
                    OptionalLong val = singleConstEval.apply(nodeId);
                    if (val.isPresent()) {
                        long c = val.getAsLong() & 0xFFFFFFFFL;
                        if (memory.isRodataAddr(c)) {
                            return List.of(new BranchTerms(List.of(new ConstTerm(c, true)), List.of()));
                        }
                    }
                }
            }
            return branches;
        }
    }

    private static boolean isAllowedStride(long value) {
        return value == 1L || value == 2L || value == 4L;
    }

    private static TablePointerInfo resolveBranch(
            BranchTerms branch, int loadSize, RodataMemory memory) {
        long pabBase = -1L;
        long dispAcc = 0L;
        long totalConstAcc = 0L;
        boolean hasAnyConst = !branch.consts().isEmpty();

        for (ConstTerm term : branch.consts()) {
            totalConstAcc = (totalConstAcc + term.value32()) & 0xFFFFFFFFL;
            if (pabBase < 0 && term.isRodata()) {
                pabBase = term.value32();
            } else {
                dispAcc = (dispAcc + term.value32()) & 0xFFFFFFFFL;
            }
        }

        int dispOffset;
        if (pabBase >= 0) {
            dispOffset = (int) dispAcc;
        } else if (hasAnyConst && memory.isRodataAddr(totalConstAcc)) {
            pabBase = totalConstAcc;
            dispOffset = 0;
        } else {
            throw new RefuseException("UNSAFE_MEMORY_LOAD");
        }

        long effectiveBase = (pabBase + dispOffset) & 0xFFFFFFFFL;
        int stride = loadSize;
        for (DynTerm dyn : branch.dyns()) {
            if (dyn.detectedStride() != null) {
                stride = dyn.detectedStride();
                break;
            }
        }
        return new TablePointerInfo(pabBase, effectiveBase, dispOffset, stride);
    }
}
