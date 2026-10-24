---
name: binary-analysis-patterns
description: >-
  Use this skill when analyzing compiled machine code patterns, assembly calling conventions,
  jump tables, struct offsets, and low-level control flow on x86, ARM, and RISC-V (RV32I).
---

# Binary Analysis Patterns & Assembly Reconstruction

## Overview

This skill provides patterns and heuristics for analyzing compiled binary code, identifying calling conventions, reconstructing structured control flow (loops, switch tables), and understanding low-level assembly across major ISAs, with dedicated emphasis on **RISC-V 32-bit (RV32I)**.

## When to Use

- Disassembling and inspecting compiled binaries (ELF/PE).
- Reconstructing jump tables and indirect branches (`switch` statements, function pointer dispatch).
- Identifying stack frame layout, local variable offsets, and calling conventions.
- Analyzing cross-compiled RISC-V (RV32I) firmware or testcase binaries.

## RISC-V (RV32I) Patterns

### 1. Register Roles & Standard Calling Convention
- **`zero` (x0):** Hardwired constant zero.
- **`ra` (x1):** Return address (caller-saved).
- **`sp` (x2):** Stack pointer (callee-saved).
- **`gp` (x3), `tp` (x4):** Global pointer, Thread pointer.
- **`t0-t2` (x5-x7), `t3-t6` (x28-x31):** Temporaries (caller-saved).
- **`s0/fp` (x8), `s1` (x9), `s2-s11` (x18-x27):** Saved registers / Frame pointer (callee-saved).
- **`a0-a7` (x10-x17):** Function arguments & return values (caller-saved).

### 2. Function Prologue & Epilogue (RV32I)
```asm
# Standard Prologue
addi sp, sp, -16      # Allocate stack frame (16-byte aligned)
sw   ra, 12(sp)       # Save return address
sw   s0, 8(sp)        # Save frame pointer
addi s0, sp, 16       # Set new frame pointer

# Standard Epilogue
lw   ra, 12(sp)       # Restore return address
lw   s0, 8(sp)        # Restore frame pointer
addi sp, sp, 16       # Deallocate stack
jr   ra               # Return (pseudo-op for jalr zero, 0(ra))
```

### 3. Jump Table & Indirect Branch Patterns (RV32I)
Compilers (GCC/Clang) generate distinct patterns for `switch` statements with jump tables on RV32I:

```asm
# Switch index in a0 (bounded by guard: bltu / bgeu)
bgeu a0, a1, default_case   # Range guard check

# Address calculation for jump table entry (4 bytes per target in RV32I)
slli t0, a0, 2              # t0 = index * 4
lui  t1, %hi(jump_table)    # Load upper 20 bits of table base
addi t1, t1, %lo(jump_table)# t1 = jump_table base address
add  t0, t1, t0             # t0 = &jump_table[index]
lw   t2, 0(t0)              # t2 = target destination address

# Indirect jump
jalr zero, 0(t2)            # Jump to target (BRANCHIND in Ghidra P-code)
```

Key features to look for during analysis:
1. **Index bounds check (Guard):** Unsigned branch (`bltu`/`bgeu`) testing the maximum case index.
2. **Scale factor:** Shift left logical by 2 (`slli reg, reg, 2`) for 32-bit absolute address tables.
3. **Base address formation:** `lui` + `addi` (or `auipc` for position-independent code).
4. **Target load & dispatch:** `lw` followed by `jalr x0, 0(reg)`.

## General Assembly Patterns

### Control Flow Recovery Heuristics
- **If-Then-Else:** Conditional branch jumping past the `then` block, with an unconditional jump at the end of `then` jumping past `else`.
- **Loops:**
  - *While loop:* Conditional branch at entry jumping to exit, with unconditional back-edge at the loop bottom.
  - *Do-While loop:* Unconditional execution of body with a conditional back-edge at the bottom.
- **Function Pointers:** A variable loaded from a struct offset or global memory and directly used as the operand of `call` (x86), `blr` (ARM), or `jalr` (RISC-V).
