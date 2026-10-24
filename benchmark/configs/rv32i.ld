/* Controlled freestanding benchmark layout, independent of board defaults. */
OUTPUT_ARCH(riscv)
ENTRY(_start)
PHDRS
{
    code PT_LOAD FLAGS(5);
    data PT_LOAD FLAGS(6);
}
SECTIONS
{
    . = 0x10000;
    .text : { *(.text .text.*) } :code
    . = ALIGN(0x1000);
    .rodata : { *(.rodata .rodata.*) } :data
    .data : { *(.sdata .sdata.*) *(.data .data.*) } :data
    .bss (NOLOAD) : { *(.sbss .sbss.*) *(.bss .bss.*) *(COMMON) } :data
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
