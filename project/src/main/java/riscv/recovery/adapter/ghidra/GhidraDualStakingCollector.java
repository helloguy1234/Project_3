package riscv.recovery.adapter.ghidra;

import riscv.recovery.domain.pipeline.staking.CallStakeScanner;
import riscv.recovery.domain.pipeline.staking.DualStakingIndex;
import riscv.recovery.domain.model.OracleContext;
import riscv.recovery.domain.pipeline.staking.PabFoldScanner;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressIterator;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionManager;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryAccessException;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.symbol.ReferenceManager;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;
import ghidra.program.model.symbol.SymbolTable;
import ghidra.util.task.TaskMonitor;
import java.util.ArrayList;
import java.util.List;
import riscv.recovery.domain.model.OracleContext.TextRange;
import riscv.recovery.domain.pipeline.staking.PabFoldScanner.RawInstruction;

/**
 * Ghidra-side Dual-Staking collector executed ONCE per program after Pass C (orphan function
 * framing). Deliberately avoids {@code func.getBody()}, which is truncated at unresolved
 * {@code BRANCHIND} sites.
 */
public final class GhidraDualStakingCollector {

    private static final long MAX_U32_EXCLUSIVE = 1L << 32;

    private GhidraDualStakingCollector() {}

    public static DualStakingIndex collect(Program program, TaskMonitor monitor) {
        if (program == null) {
            throw new IllegalArgumentException("program must not be null");
        }
        Memory memory = program.getMemory();
        Listing listing = program.getListing();
        FunctionManager fm = program.getFunctionManager();
        ReferenceManager refMgr = program.getReferenceManager();
        SymbolTable symTab = program.getSymbolTable();

        List<TextRange> validTextRanges = new ArrayList<>();
        List<TextRange> rodataRanges = new ArrayList<>();
        AddressSet textSet = new AddressSet();
        AddressSet rodataSet = new AddressSet();

        List<Long> fStakes = new ArrayList<>();
        List<Long> callFStakes = new ArrayList<>();
        List<Long> rStakes = new ArrayList<>();

        for (MemoryBlock block : memory.getBlocks()) {
            if (monitor != null && monitor.isCancelled()) {
                break;
            }
            if (!block.isInitialized()) {
                continue;
            }
            long start = block.getStart().getOffset() & 0xFFFFFFFFL;
            long endExcl = exclusiveEnd(block.getEnd().getOffset());
            if (block.isExecute()) {
                validTextRanges.add(new TextRange(start, endExcl));
                textSet.add(block.getStart(), block.getEnd());
                fStakes.add(start);
                fStakes.add(endExcl);
                callFStakes.add(start);
                callFStakes.add(endExcl);
            } else if (block.isRead() && !block.isWrite()) {
                rodataRanges.add(new TextRange(start, endExcl));
                rodataSet.add(block.getStart(), block.getEnd());
                rStakes.add(start);
                rStakes.add(endExcl);
            }
        }

        // F_stakes: FunctionManager entry points
        for (Function func : fm.getFunctions(true)) {
            if (monitor != null && monitor.isCancelled()) {
                break;
            }
            Address entry = func.getEntryPoint();
            if (entry != null && entry.isMemoryAddress()) {
                fStakes.add(entry.getOffset() & 0xFFFFFFFFL);
            }
        }

        // F_stakes: direct CALL flow destinations across .text + collect raw insns for PAB scan
        List<RawInstruction> textInsns = new ArrayList<>();
        if (!textSet.isEmpty()) {
            InstructionIterator insIt = listing.getInstructions(textSet, true);
            while (insIt.hasNext()) {
                if (monitor != null && monitor.isCancelled()) {
                    break;
                }
                Instruction ins = insIt.next();
                long addr = ins.getAddress().getOffset() & 0xFFFFFFFFL;

                if (ins.getFlowType().isCall()) {
                    for (Address target : ins.getFlows()) {
                        if (target != null && target.isMemoryAddress()) {
                            long tOff = target.getOffset() & 0xFFFFFFFFL;
                            if (DualStakingIndex.isInRanges(tOff, validTextRanges)) {
                                fStakes.add(tOff);
                            }
                        }
                    }
                }
                for (Reference ref : ins.getReferencesFrom()) {
                    RefType rt = ref.getReferenceType();
                    if (rt.isCall() && !rt.isComputed()) {
                        Address to = ref.getToAddress();
                        if (to != null && to.isMemoryAddress()) {
                            long tOff = to.getOffset() & 0xFFFFFFFFL;
                            if (DualStakingIndex.isInRanges(tOff, validTextRanges)) {
                                fStakes.add(tOff);
                            }
                        }
                    }
                }

                try {
                    textInsns.add(new RawInstruction(addr, ins.getBytes()));
                } catch (MemoryAccessException ignored) {
                    // Skip unreadable instruction bytes
                }
            }
        }

        // callFStakes: ISA-proven direct-CALL destinations across .text
        if (!textInsns.isEmpty()) {
            callFStakes.addAll(CallStakeScanner.scanRawInstructions(textInsns, validTextRanges));
        }

        // R_stakes: PAB-folded .rodata addresses
        if (!rodataRanges.isEmpty() && !textInsns.isEmpty()) {
            rStakes.addAll(PabFoldScanner.scanRawInstructions(textInsns, rodataRanges));
        }

        // R_stakes: ReferenceManager data refs into .rodata
        if (!rodataSet.isEmpty()) {
            AddressIterator dstIt = refMgr.getReferenceDestinationIterator(rodataSet, true);
            while (dstIt.hasNext()) {
                if (monitor != null && monitor.isCancelled()) {
                    break;
                }
                Address dst = dstIt.next();
                ReferenceIterator refsTo = refMgr.getReferencesTo(dst);
                while (refsTo.hasNext()) {
                    RefType rt = refsTo.next().getReferenceType();
                    if (rt.isData() || !rt.isFlow()) {
                        rStakes.add(dst.getOffset() & 0xFFFFFFFFL);
                        break;
                    }
                }
            }
        }

        // R_stakes: SymbolTable symbols in .rodata
        if (!rodataRanges.isEmpty()) {
            SymbolIterator syms = symTab.getAllSymbols(true);
            while (syms.hasNext()) {
                if (monitor != null && monitor.isCancelled()) {
                    break;
                }
                Symbol sym = syms.next();
                Address addr = sym.getAddress();
                if (addr != null && addr.isMemoryAddress()) {
                    long off = addr.getOffset() & 0xFFFFFFFFL;
                    if (DualStakingIndex.isInRanges(off, rodataRanges)) {
                        rStakes.add(off);
                    }
                }
            }
        }

        return DualStakingIndex.of(fStakes, callFStakes, rStakes, validTextRanges);
    }

    private static long exclusiveEnd(long inclusiveEndOffset) {
        long uEnd = inclusiveEndOffset & 0xFFFFFFFFL;
        return (uEnd == 0xFFFFFFFFL) ? MAX_U32_EXCLUSIVE : (uEnd + 1L);
    }
}
