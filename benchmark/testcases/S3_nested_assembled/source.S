/* Separate assembler smoke case. Preserve the pinned T3_nested ELF/manifest. */
.option norvc
.option norelax
.section .text
.globl _start, jump_site, target_0, target_1, target_2
.type _start, @function
_start:
    beq a0, zero, .Louter
    beq a1, zero, .Lfirst
    lui t0, %hi(target_1 - 4)
    addi t0, t0, %lo(target_1 - 4)
    jal zero, .Linner
.Lfirst:
    lui t0, %hi(target_0 - 4)
    addi t0, t0, %lo(target_0 - 4)
.Linner:
    addi t0, t0, 4
    jal zero, .Lmerge
.Louter:
    lui t0, %hi(target_2)
    addi t0, t0, %lo(target_2)
.Lmerge:
jump_site:
    jalr zero, t0, 0
    .org 0x60
target_0:
    addi a0, zero, 1
    jalr zero, ra, 0
    .org 0x80
target_1:
    addi a0, zero, 2
    jalr zero, ra, 0
    .org 0xa0
target_2:
    addi a0, zero, 3
    jalr zero, ra, 0
.size _start, . - _start
