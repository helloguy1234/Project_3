---
name: ghidra-reverse
description: >-
  Use this skill when conducting reverse engineering, headless binary analysis, decompiler analysis,
  or writing automated Java/Python analysis scripts with Ghidra.
---

# Ghidra Reverse Engineering & Scripted Analysis

## Overview

This skill provides methodologies for automated and interactive reverse engineering using Ghidra. It covers headless batch analysis (`analyzeHeadless`), Ghidra Java/Python scripting, High P-code decompilation inspection, cross-reference (XREF) tracking, and custom analyzer extensions.

## When to Use

- Writing or running Ghidra headless scripts (`analyzeHeadless`) to process ELF/PE binaries in batch.
- Analyzing control-flow graphs, basic blocks, and indirect branch instructions (`BRANCHIND`, `CALLIND`).
- Traversing Ghidra's High P-code representation (`HighFunction`, `PcodeOpAST`, `VarnodeAST`) and Def-Use chains.
- Automating function decompilation, symbol renaming, and data type propagation.

## Workflow

### 1. Headless Batch Execution (`analyzeHeadless`)
Execute automated analysis on binaries without launching the Ghidra GUI:

```bash
# General syntax:
# analyzeHeadless <project_location> <project_name> -import <binary> -postScript <Script.java>

# Example: Run custom analyzer on a testcase binary
analyzeHeadless /path/to/ghidra_projects TempProject \
    -import /path/to/binary.elf \
    -processor "RISCV:LE:32:default" \
    -postScript RecoverIndirectTargetsScript.java \
    -deleteProject
```

Key headless CLI flags:
- `-overwrite`: Re-import and overwrite existing binary in the project.
- `-noanalysis`: Suppress default analyzers to run custom lightweight passes only.
- `-scriptPath "<dir>"`: Add custom script directories to the search path.
- `-log <logfile>`: Redirect log output for benchmarking analysis.

### 2. High P-code & AST Traversal
For deep compiler and data-flow analysis, operate on High P-code produced by the Ghidra Decompiler:

```java
// Initialize DecompInterface
DecompInterface decomp = new DecompInterface();
decomp.openProgram(currentProgram);

// Decompile target function with timeout
DecompileResults results = decomp.decompileFunction(function, 60, monitor);
HighFunction highFunc = results.getHighFunction();

if (highFunc != null) {
    // Iterate over P-code operations
    Iterator<PcodeOpAST> opIter = highFunc.getPcodeOps();
    while (opIter.hasNext()) {
        PcodeOpAST op = opIter.next();
        int opcode = op.getOpcode();
        
        // Inspect indirect branches (BRANCHIND)
        if (opcode == PcodeOp.BRANCHIND) {
            Varnode targetVarnode = op.getInput(0);
            // Trace def-use chain backwards from targetVarnode
        }
    }
}
```

### 3. Def-Use Chain & Value Propagation
- To recover indirect jump targets, follow the definition chain backwards from `BRANCHIND`'s input Varnode:
  - Check `varnode.getDef()` to find the producing `PcodeOp`.
  - Handle `PcodeOp.LOAD`: Inspect pointer arithmetic leading to jump table lookup.
  - Handle `PcodeOp.MULTIEQUAL` (phi-nodes): Traverse all converging incoming execution paths.
  - Handle `PcodeOp.INT_ADD` / `PcodeOp.INT_LEFT`: Extract base table addresses and scaling factors.

## Best Practices
- **Timeout Protection:** Always set a timeout (e.g. 30–60 seconds) on decompiler calls to prevent hanging on pathological functions.
- **Resource Cleanup:** Dispose of `DecompInterface` instances and release program locks when finished to avoid memory leaks.
- **Reproducibility:** Log the exact Ghidra version, language ID (`RISCV:LE:32:default`), and active compiler spec in experiment logs.
