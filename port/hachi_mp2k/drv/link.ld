/* code and constants in free ROM after Hachiemon's image; the mixer (ARM) and state in IWRAM the GSF never touches */
MEMORY { ROM (rx) : ORIGIN = 0x083B0000, LENGTH = 0x40000
         IWRAM (rw) : ORIGIN = 0x03001C00, LENGTH = 0x4400 }
SECTIONS {
  .text : { KEEP(*(.cfg)) *(.text.hooks) *(.text*) *(.rodata*) } > ROM
  .iwram : { __iwram_start = .; *(.iwram*) . = ALIGN(4); __iwram_end = .; } > IWRAM AT> ROM
  __iwram_lma = LOADADDR(.iwram);
  .bss (NOLOAD) : { *(.bss*) *(COMMON) } > IWRAM
  __stack_top = 0x03006200;
  /DISCARD/ : { *(.data*) *(.ARM.*) *(.comment) }
}
