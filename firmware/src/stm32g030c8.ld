/* SPDX-FileCopyrightText: 2026 ALENOC */
/* SPDX-License-Identifier: MIT */
ENTRY(Reset_Handler)
MEMORY
{
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
    RAM (rwx)  : ORIGIN = 0x20000000, LENGTH = 8K
}
stack_top = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS
{
    .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
    data_load = LOADADDR(.data);
    .status (NOLOAD) : { bss_start = .; KEEP(*(.status)) } > RAM
    .bss (NOLOAD) : { *(.bss*) *(COMMON) . = ALIGN(4); bss_end = .; } > RAM
    .data : { data_start = .; *(.data*) . = ALIGN(4); data_end = .; } > RAM AT > FLASH
    .guard (NOLOAD) : { stack_limit = .; . += 4; } > RAM
    ASSERT(stack_top - stack_limit >= 2048, "less than 2 KB for the stack")
    ASSERT(torus_status == ORIGIN(RAM), "the debug tool reads the status at 0x20000000")
    /DISCARD/ : { *(.ARM.exidx*) *(.comment*) *(.note*) }
}
