ENTRY(_start)

PHDRS
{
  text   PT_LOAD FLAGS(5);
  rodata PT_LOAD FLAGS(4);
  data   PT_LOAD FLAGS(6);
}

SECTIONS
{
  . = 0x80000000;

  .text : ALIGN(4)
  {
    KEEP(*(.init))
    KEEP(*(.text.entry))
    *(.text .text.*)
  } :text

  . = ALIGN(0x1000);
  .rodata : ALIGN(4)
  {
    *(.rodata .rodata.*)
  } :rodata

  . = ALIGN(0x1000);
  .data : ALIGN(4)
  {
    *(.sdata .sdata.*)
    *(.data .data.*)
  } :data

  .bss (NOLOAD) : ALIGN(4)
  {
    *(.sbss .sbss.*)
    *(.bss .bss.*)
    *(COMMON)
  } :data

  /DISCARD/ :
  {
    *(.comment)
    *(.note*)
    *(.eh_frame*)
  }
}
