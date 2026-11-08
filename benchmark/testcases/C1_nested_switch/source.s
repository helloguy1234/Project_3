/* C1_nested_switch: Nested 2-level FSM switch dispatch reaching 3 code targets.
 * Outer switch evaluates state in register a0 (0, 1, 2).
 * Inner switch evaluates event in register a1 (0, 1).
 * Dispatch jumps indirectly to targets via t0 at jump_site.
 */
.option norvc
.option norelax
.section .text
.globl _start, jump_site, target_0, target_1, target_2
.type _start, @function
_start:
    beq a0, zero, .Lstate_0
    li t1, 1
    beq a0, t1, .Lstate_1

    /* state 2 (default) */
    lui t0, %hi(target_2)
    addi t0, t0, %lo(target_2)
    j jump_site

.Lstate_0:
    beq a1, zero, .Lst0_ev0
    lui t0, %hi(target_1)
    addi t0, t0, %lo(target_1)
    j jump_site
.Lst0_ev0:
    lui t0, %hi(target_0)
    addi t0, t0, %lo(target_0)
    j jump_site

.Lstate_1:
    beq a1, zero, .Lst1_ev0
    lui t0, %hi(target_2)
    addi t0, t0, %lo(target_2)
    j jump_site
.Lst1_ev0:
    lui t0, %hi(target_1)
    addi t0, t0, %lo(target_1)

jump_site:
    jalr zero, t0, 0

    .org 0x60
target_0:
    li a0, 1
    ret
    .org 0x80
target_1:
    li a0, 2
    ret
    .org 0xa0
target_2:
    li a0, 3
    ret
.size _start, . - _start
