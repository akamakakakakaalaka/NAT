/* gsfcov: play a minigsf for N seconds and record which ROM bytes the CPU executes or reads
   (loads, LDM, DMA, instruction fetch). The bitmap is OR-ed into cov.bin, so run it once per song.
   Bytes never touched can then be zeroed to make a minimal gsflib (see tools/gsfblank.py).
   usage: gsfcov in.minigsf cov.bin seconds [exec]
   With "exec" only executed instructions are marked (no data loads, no DMA reads): the code a song runs. */
#define main gsf2wav_main
#include "gsf2wav.c"
#undef main
#include <mgba/internal/arm/arm.h>
static uint8_t *cov;
static int exec_only;
static uint32_t (*o32)(struct ARMCore*, uint32_t, int*), (*o16)(struct ARMCore*, uint32_t, int*), (*o8)(struct ARMCore*, uint32_t, int*);
static uint32_t (*olm)(struct ARMCore*, uint32_t, int, enum LSMDirection, int*);
static inline void mark(uint32_t a, int n) { for (int i = 0; i < n; i++) { uint32_t x = a + i; if (x >= 0x08000000 && x < 0x0E000000) cov[(x - 0x08000000) & (ROM_MAX - 1)] = 1; } }
static uint32_t w32(struct ARMCore *c, uint32_t a, int *cc) { if (!exec_only) mark(a & ~3u, 4); return o32(c, a, cc); }
static uint32_t w16(struct ARMCore *c, uint32_t a, int *cc) { if (!exec_only) mark(a & ~1u, 2); return o16(c, a, cc); }
static uint32_t w8(struct ARMCore *c, uint32_t a, int *cc) { if (!exec_only) mark(a, 1); return o8(c, a, cc); }
static uint32_t wlm(struct ARMCore *c, uint32_t b, int m, enum LSMDirection d, int *cc) {
	int n = __builtin_popcount(m) * 4; if (!exec_only) mark((b & ~3u) - n, 2 * n + 4); return olm(c, b, m, d, cc); }
int main(int argc, char **argv) {
	if (argc < 4) { fprintf(stderr, "usage: gsfcov in.minigsf cov.bin seconds [exec]\n"); return 1; }
	exec_only = argc > 4 && !strcmp(argv[4], "exec");
	double secs = atof(argv[3]);
	uint32_t romSize = loadGame(argv[1]);
	cov = calloc(1, ROM_MAX);
	FILE *f = fopen(argv[2], "rb"); if (f) { fread(cov, 1, ROM_MAX, f); fclose(f); }
	struct mCore *core = bootCore(romSize);
	core->reset(core);
	struct GBA *gba = core->board; struct ARMCore *cpu = gba->cpu;
	o32 = cpu->memory.load32; o16 = cpu->memory.load16; o8 = cpu->memory.load8; olm = cpu->memory.loadMultiple;
	cpu->memory.load32 = w32; cpu->memory.load16 = w16; cpu->memory.load8 = w8; cpu->memory.loadMultiple = wlm;
	uint32_t frames = (uint32_t)(secs * 59.7275), start = core->frameCounter(core);
	while (core->frameCounter(core) - start < frames) {
		uint32_t pc = cpu->gprs[ARM_PC];
		if (cpu->executionMode == MODE_THUMB) mark(pc - 4, 4); else mark(pc - 8, 4);
		core->step(core);
		/* the core may rewire memory handlers on mode changes; keep wrappers installed */
		if (cpu->memory.load32 != w32) { o32 = cpu->memory.load32; cpu->memory.load32 = w32; }
		if (cpu->memory.load16 != w16) { o16 = cpu->memory.load16; cpu->memory.load16 = w16; }
		if (cpu->memory.load8 != w8) { o8 = cpu->memory.load8; cpu->memory.load8 = w8; }
		if (cpu->memory.loadMultiple != wlm) { olm = cpu->memory.loadMultiple; cpu->memory.loadMultiple = wlm; }
	}
	f = fopen(argv[2], "wb"); fwrite(cov, 1, ROM_MAX, f); fclose(f);
	long n = 0; for (uint32_t i = 0; i < ROM_MAX; i++) n += cov[i];
	fprintf(stderr, "covered %ld bytes\n", n);
	core->deinit(core);
	return 0;
}
