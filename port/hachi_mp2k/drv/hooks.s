@ Entry points patched into Hachiemon's driver (see build.py).
	.syntax unified
	.thumb
	.section .text.hooks, "ax"
	.global hook_play, hook_vblank
	.thumb_func
hook_play:                      @ reached by a jump from play-BGM's first instruction, r0 = song
	push {r4, lr}
	bl hook_play_c
	pop {r4}
	pop {r0}
	bx r0
	.thumb_func
hook_vblank:                    @ called from the VBlank handler, in IRQ context: run on a private stack
	push {r4, lr}
	mov r4, sp
	ldr r0, =__stack_top
	mov sp, r0
	bl hook_vblank_c
	mov sp, r4
	pop {r4}
	pop {r0}
	bx r0
	.pool
