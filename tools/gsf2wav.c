/*
 * gsf2wav - render a (mini)GSF to a 16-bit stereo WAV using the mGBA core.
 *
 * The GSF's program sections (the _lib chain plus the minigsf overlay) are
 * assembled into a cartridge image, booted on mGBA's cycle-counted ARM7TDMI +
 * GBA APU, and the APU's stepped DAC output is captured through mGBA's
 * band-limited (blip_buf) resampler.  Nothing is "enhanced": no interpolation
 * of DirectSound samples, no reverb, no PSG remodelling.  What comes out is the
 * 10-bit, SOUNDBIAS-clamped mix the real hardware puts on its PWM output.
 *
 * usage: gsf2wav <file.minigsf> <out.wav> [rate=48000] [seconds] [fade]
 *        seconds/fade default to the file's length=/fade= tags.
 *        A "skip=" tag (seconds, this repo's extension) discards that much emulated
 *        lead-in first: used by sets that let the game boot to its own first BGM call
 *        (length= is still measured from power-on; the output is length-skip+fade long).
 *        add  --io FILE  anywhere to also log, after every frame, 10 u16 sound/timer/DMA
 *        registers: SOUNDCNT_L, SOUNDCNT_H, SOUNDCNT_X, SOUNDBIAS, TM0CNT_L/H, TM1CNT_L/H,
 *        DMA1CNT_H, DMA2CNT_H (used for driver statistics: mixing rate, PSG usage, ...)
 *        add  --deep FILE  for a 1252-byte per-frame record (hw + psg + DMA sources + FIFO RMS + MP2000 structs)
 *        add  --only pcm|psg|a|b  to render only the DirectSound FIFOs, only the four PSG channels, or one FIFO
 *        (mGBA's per-channel force-disable; the mix, clamp and output stage are unchanged)
 *        add  --timers FILE  to single-step 30000 instructions after frames 120, 600, 1200,
 *        1800 and 2400 and write, for each, u16 min/max of TM0CNT_L and TM1CNT_L seen while
 *        the timer was enabled (the min is the reload value) plus the sample counts
 *        add  --inject FILE  to write sound registers into the running game, for a PSG part played on the
 *        GBA's own PSG next to the game's DirectSound: records of u32 frame (counted from the first output
 *        frame), u8 register offset from 0x04000000 (0x60-0x9F), u8 value, applied before that frame runs.
 *        SOUNDCNT_L (NR50/NR51) and the PSG ratio bits of SOUNDCNT_H (0x82: bits 0-1 PSG ratio, bit 2 set =
 *        both DirectSound FIFOs at 50 %) from the stream are
 *        re-applied every frame, so a driver that rewrites them cannot take the PSG mix away.
 *        gsf2wav --probe <file.minigsf> <out.bin> <frames> <ptr> <off> <stride> <count>
 *        runs <frames> video frames and, after each, writes <count> u32 words read
 *        from (*(u32*)ptr) + off + i*stride: for the Natsume driver these are the
 *        per-track sequence pointers, used to find exact loop points.
 *        With ptr = 0, off is taken as an absolute address. More groups of <ptr> <off> <stride> <count>
 *        may follow; their words come after one another in each frame's row.
 */
#include <mgba/core/core.h>
#include <mgba/core/blip_buf.h>
#include <mgba/core/config.h>
#include <mgba/core/log.h>
#include <stdarg.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <zlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <libgen.h>
#include <math.h>

#define ROM_MAX 0x02000000u

static uint8_t *rom; static uint32_t romEnd; static uint32_t entryPoint;
static int isMB;   /* multiboot GSF: image runs from EWRAM (0x02000000), not cartridge ROM */

static uint32_t rd32(const uint8_t *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

static double parseTime(const char *s) {
	/* [[h:]m:]s[.fff] */
	double t = 0, part = 0; const char *p = s;
	while (*p) {
		if (*p == ':') { t = (t + part) * 60; part = 0; p++; continue; }
		char *e; part = strtod(p, &e); if (e == p) break; p = e;
	}
	return t + part;
}

static int getTag(const char *tags, const char *key, char *out, size_t n) {
	size_t kl = strlen(key); const char *p = tags;
	while (p && *p) {
		const char *eol = strchr(p, '\n'); size_t ll = eol ? (size_t)(eol - p) : strlen(p);
		while (ll && (p[0] == ' ' || p[0] == '\t')) { p++; ll--; }
		if (ll > kl && !strncmp(p, key, kl) && p[kl] == '=') {
			size_t vl = ll - kl - 1; if (vl >= n) vl = n - 1;
			memcpy(out, p + kl + 1, vl); out[vl] = 0;
			while (vl && (out[vl - 1] == '\r' || out[vl - 1] == ' ')) out[--vl] = 0;
			return 1;
		}
		p = eol ? eol + 1 : NULL;
	}
	return 0;
}

/* Loads one PSF (version 0x22) file; returns malloc'd tag text. */
static char *loadPSF(const char *path, int depth) {
	if (depth > 10) { fprintf(stderr, "lib nesting too deep\n"); exit(1); }
	FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
	fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
	uint8_t *b = malloc(sz); if (fread(b, 1, sz, f) != (size_t)sz) { perror("read"); exit(1); } fclose(f);
	if (sz < 16 || memcmp(b, "PSF", 3) || b[3] != 0x22) { fprintf(stderr, "%s: not a GSF\n", path); exit(1); }
	uint32_t rlen = rd32(b + 4), plen = rd32(b + 8), crc = rd32(b + 12);
	char *tags = calloc(1, 1);
	long toff = 16 + rlen + plen;
	if (toff + 5 <= sz && !memcmp(b + toff, "[TAG]", 5)) {
		tags = realloc(tags, sz - toff - 5 + 1); memcpy(tags, b + toff + 5, sz - toff - 5); tags[sz - toff - 5] = 0;
	}
	/* _lib is loaded first, then this file on top (PSF spec). */
	char lib[1024], full[2048];
	if (getTag(tags, "_lib", lib, sizeof lib)) {
		char *dup = strdup(path); snprintf(full, sizeof full, "%s/%s", dirname(dup), lib); free(dup);
		free(loadPSF(full, depth + 1));
	}
	if (plen) {
		if (crc32(0, b + 16 + rlen, plen) != crc) { fprintf(stderr, "%s: CRC mismatch\n", path); exit(1); }
		uLongf ulen = ROM_MAX + 12; uint8_t *u = malloc(ulen);
		if (uncompress(u, &ulen, b + 16 + rlen, plen) != Z_OK || ulen < 12) { fprintf(stderr, "%s: zlib error\n", path); exit(1); }
		uint32_t ep = rd32(u), off = rd32(u + 4) & (ROM_MAX - 1), size = rd32(u + 8);
		if (size > ulen - 12) size = ulen - 12;
		if (off + size > ROM_MAX) { fprintf(stderr, "bad offset\n"); exit(1); }
		if (depth > 0 || !entryPoint) entryPoint = ep;
		memcpy(rom + off, u + 12, size); if (off + size > romEnd) romEnd = off + size;
		free(u);
	}
	/* _lib2.._lib9 overlay the image after this file's data, in order; they do not set the entry point */
	for (int n = 2; n <= 9; n++) {
		char key[8]; snprintf(key, sizeof key, "_lib%d", n);
		if (!getTag(tags, key, lib, sizeof lib)) break;
		char *dup = strdup(path); snprintf(full, sizeof full, "%s/%s", dirname(dup), lib); free(dup);
		uint32_t keep = entryPoint; free(loadPSF(full, depth + 1)); entryPoint = keep;
	}
	free(b);
	return tags;
}

static void quietLog(struct mLogger *l, int c, enum mLogLevel lv, const char *fmt, va_list a) {
	(void)l; (void)c;
	if (lv & mLOG_FATAL) { vfprintf(stderr, fmt, a); fputc('\n', stderr); }
}
static struct mLogger quietLogger = { .log = quietLog };

static struct mCore *bootCore(uint32_t romSize) {
	mLogSetDefaultLogger(&quietLogger);
	struct mCore *core = GBACoreCreate();
	core->init(core);
	mCoreInitConfig(core, NULL);
	mCoreConfigSetDefaultIntValue(&core->config, "skipBios", 1);
	mCoreConfigSetDefaultIntValue(&core->config, "useBios", 0);
	mCoreConfigSetDefaultIntValue(&core->config, "audioBuffers", 4096);
	/* Output gain only (applied after the emulated 10-bit SOUNDBIAS clamp).
	 * The APU's clamped range is +/-0x200 units; mGBA's DC-blocking output
	 * stage (like the GBA's AC-coupled audio path) can shift a waveform with
	 * heavy DC by up to the full range, so half gain guarantees the 16-bit
	 * container never clips where the hardware itself does not. */
	mCoreConfigSetDefaultIntValue(&core->config, "volume", 0x80);
	mCoreConfigSetDefaultIntValue(&core->config, "mute", 0);
	mCoreLoadConfig(core);
	unsigned w, h; core->desiredVideoDimensions(core, &w, &h);
	core->setVideoBuffer(core, calloc(w * h, sizeof(color_t)), w);
	core->setAudioBufferSize(core, 4096);
	struct VFile *vf = VFileFromMemory(rom, romSize);
	if (isMB ? !GBALoadMB(core->board, vf) : !core->loadROM(core, vf)) { fprintf(stderr, "loadROM failed\n"); exit(1); }
	return core;
}

static uint32_t loadGame(const char *path) {
	rom = calloc(1, ROM_MAX);
	free(loadPSF(path, 0));
	isMB = (entryPoint & 0xFF000000) == 0x02000000;
	if (!isMB && (entryPoint & 0xFF000000) != 0x08000000) { fprintf(stderr, "entry %08x: not a ROM or multiboot GSF\n", entryPoint); exit(1); }
	if (isMB) {   /* multiboot image: at most 256 KiB, loaded into EWRAM */
		if (romEnd > 0x40000) { fprintf(stderr, "multiboot image too large\n"); exit(1); }
		return (romEnd + 3) & ~3u;
	}
	uint32_t romSize = 0x100000; while (romSize < romEnd) romSize <<= 1;
	return romSize;
}

/* After reset, start a multiboot GSF at its own entry point (the BIOS skip would
 * pick 0x02000000 or 0x020000C0 by a heuristic). Reload the ARM prefetch for the new PC. */
static void mbEntry(struct mCore *core) {
	if (!isMB) return;
	struct ARMCore *cpu = ((struct GBA *) core->board)->cpu;
	uint32_t pc = entryPoint & ~3u;
	cpu->memory.setActiveRegion(cpu, pc);
	const uint32_t *r = (const uint32_t *) cpu->memory.activeRegion;
	cpu->prefetch[0] = r[(pc & cpu->memory.activeMask) >> 2];
	cpu->prefetch[1] = r[((pc + 4) & cpu->memory.activeMask) >> 2];
	cpu->gprs[ARM_PC] = pc + 4;
}

/* --hw: one 24 x u16 record per video frame describing how the sound hardware is being driven:
 *  0-3  PSG 1-4 audible level: current envelope volume (wave: 0/4/8/16 from its volume code, 12 = 75%),
 *       0 when the channel is stopped or routed to neither side
 *  4-7  PSG 1-4 routing bits (1 = right, 2 = left)
 *  8,9  square 1/2 duty (0-3);  10 sweep active (sq1)  11 noise 7-bit mode  12 noise clock (ratio<<4|shift)
 *  13   wave RAM nibble-histogram hash (both banks)  14 SOUNDCNT_L  15 SOUNDCNT_H  16 SOUNDBIAS
 *  17,18 TM0 reload, TM0CNT_H  19,20 TM1 reload, TM1CNT_H  21,22 FIFO A/B mean |sample| of the queued bytes (x16)
 *  23   square 1/2 + wave 11-bit frequency registers are not kept (0) */
static void psgRecord(struct mCore *core, FILE *f) {
	/* per frame: the PSG state a sequence-level port needs (frequencies, envelopes, wave RAM) */
	struct GBA *gba = core->board; struct GBAudio *p = &gba->audio.psg;
	uint16_t r[32] = { 0 };
	#define ENV(e) ((e).initialVolume | (e).stepTime << 4 | (e).direction << 7)
	r[0] = p->ch1.control.frequency; r[1] = ENV(p->ch1.envelope); r[2] = p->ch1.envelope.currentVolume;
	r[3] = p->ch1.sweep.shift | p->ch1.sweep.time << 4 | p->ch1.sweep.direction << 7;
	r[4] = p->ch2.control.frequency; r[5] = ENV(p->ch2.envelope); r[6] = p->ch2.envelope.currentVolume;
	r[7] = p->ch3.rate; r[8] = p->ch3.volume; r[9] = p->ch3.enable | p->ch3.bank << 1 | p->ch3.size << 2;
	r[10] = p->ch4.ratio | (p->ch4.frequency & 15) << 4 | p->ch4.power << 8; r[11] = ENV(p->ch4.envelope); r[12] = p->ch4.envelope.currentVolume;
	r[13] = core->busRead16(core, 0x04000080);
	for (int i = 0; i < 16; i++) r[14 + i] = ((uint16_t *)p->ch3.wavedata32)[i];
	r[30] = p->playingCh1 | p->playingCh2 << 1 | p->playingCh3 << 2 | p->playingCh4 << 3;
	r[31] = p->ch1.envelope.duty | p->ch2.envelope.duty << 2;
	#undef ENV
	fwrite(r, 2, 32, f);
}

static void hwRecord(struct mCore *core, FILE *f) {
	struct GBA *gba = core->board; struct GBAudio *p = &gba->audio.psg;
	uint16_t r[24] = { 0 };
	int rt[4] = { p->ch1Right | p->ch1Left << 1, p->ch2Right | p->ch2Left << 1, p->ch3Right | p->ch3Left << 1, p->ch4Right | p->ch4Left << 1 };
	int on[4] = { p->playingCh1, p->playingCh2, p->playingCh3, p->playingCh4 };
	static const int wv[4] = { 0, 16, 8, 4 };
	int lv[4] = { p->ch1.envelope.currentVolume, p->ch2.envelope.currentVolume, p->ch3.enable ? wv[p->ch3.volume & 3] : 0, p->ch4.envelope.currentVolume };
	if (p->ch3.enable && p->ch3.volume > 3) lv[2] = 12;
	for (int c = 0; c < 4; c++) { r[c] = (on[c] && rt[c]) ? lv[c] : 0; r[4 + c] = rt[c]; }
	r[8] = p->ch1.envelope.duty; r[9] = p->ch2.envelope.duty; r[10] = p->ch1.sweep.enable && p->ch1.sweep.shift;
	r[11] = p->ch4.power; r[12] = p->ch4.ratio << 4 | (p->ch4.frequency & 15);
	{   /* wave RAM (both banks), as a nibble histogram so playback rotation doesn't count as a change */
		int hist[16] = { 0 }; for (int i = 0; i < 32; i++) { uint8_t b = ((uint8_t *)p->ch3.wavedata32)[i]; hist[b >> 4]++; hist[b & 15]++; }
		uint32_t ck = 0; for (int i = 0; i < 16; i++) ck = ck * 131 + hist[i]; r[13] = ck ^ (ck >> 16);
	}
	r[14] = core->busRead16(core, 0x04000080); r[15] = core->busRead16(core, 0x04000082); r[16] = core->busRead16(core, 0x04000088);
	r[17] = gba->timers[0].reload; r[18] = core->busRead16(core, 0x04000102);
	r[19] = gba->timers[1].reload; r[20] = core->busRead16(core, 0x04000106);
	for (int k = 0; k < 2; k++) {
		struct GBAAudioFIFO *q = k ? &gba->audio.chB : &gba->audio.chA; uint32_t s = 0;
		for (int i = 0; i < GBA_AUDIO_FIFO_SIZE; i++) for (int b = 0; b < 4; b++) { int8_t v = q->fifo[i] >> (8 * b); s += v < 0 ? -v : v; }
		r[21 + k] = s * 16 / (GBA_AUDIO_FIFO_SIZE * 4);
	}
	fwrite(r, 2, 24, f);
}


/* --deep: one 1252-byte record per video frame, for driver statistics (analysis/drvstats):
 *   0..47     the --hw record (24 u16)
 *   48..111   the --psg record (32 u16)
 *   112..135  DMA1, DMA2: u32 source register, u32 current source address, u16 control, u16 0
 *   136..143  FIFO A, B: u16 number of the DMA feeding it, u16 RMS of its 32 queued bytes (x256)
 *   144..1251 MP2000, when 0x03007FF0 points at a SoundInfo holding 'Smsh' (zeros otherwise): u32 SoundInfo
 *             address, SoundInfo bytes 0x000-0x34F (header and the 12 DirectSound channel structs at +0x50),
 *             then the 4 CGB channel structs (0x40 each) at *(SoundInfo+0x1C) */
#define DEEP_REC 1252
static void deepRecord(struct mCore *core, FILE *f) {
	static uint8_t rec[DEEP_REC]; memset(rec, 0, sizeof rec);
	struct GBA *gba = core->board;
	FILE *mem = fmemopen(rec, 112, "wb"); hwRecord(core, mem); psgRecord(core, mem); fclose(mem);
	for (int k = 0; k < 2; k++) {
		struct GBADMA *d = &gba->memory.dma[1 + k]; uint8_t *o = rec + 112 + 12 * k;
		memcpy(o, &d->source, 4); memcpy(o + 4, &d->nextSource, 4); uint16_t c = d->reg; memcpy(o + 8, &c, 2);
	}
	for (int k = 0; k < 2; k++) {
		struct GBAAudioFIFO *q = k ? &gba->audio.chB : &gba->audio.chA; double s = 0;
		for (int i = 0; i < GBA_AUDIO_FIFO_SIZE; i++) for (int b = 0; b < 4; b++) { int8_t v = q->fifo[i] >> (8 * b); s += v * v; }
		uint16_t o[2] = { (uint16_t)q->dmaSource, (uint16_t)(sqrt(s / (GBA_AUDIO_FIFO_SIZE * 4)) * 256) };
		memcpy(rec + 136 + 4 * k, o, 4);
	}
	uint32_t si = core->busRead32(core, 0x03007FF0);
	if ((si >> 24 == 3 && (si & 0xFFFFFF) < 0x8000) || (si >> 24 == 2 && (si & 0xFFFFFF) < 0x40000)) {
		uint32_t id = core->busRead32(core, si);
		if (id == 0x68736D53 || id == 0x68736D54) {
			uint8_t *o = rec + 144; memcpy(o, &si, 4);
			for (int i = 0; i < 0x350; i++) o[4 + i] = core->busRead8(core, si + i);
			uint32_t cg = core->busRead32(core, si + 0x1C);
			if ((cg >> 24 == 3 && (cg & 0xFFFFFF) < 0x8000) || (cg >> 24 == 2 && (cg & 0xFFFFFF) < 0x40000))
				for (int i = 0; i < 0x100; i++) o[4 + 0x350 + i] = core->busRead8(core, cg + i);
		}
	}
	fwrite(rec, 1, DEEP_REC, f);
}

static int probe(int argc, char **argv) {
	if (argc < 9 || (argc - 5) % 4) { fprintf(stderr, "usage: --probe in.minigsf out.bin frames ptr off stride count [ptr off stride count ...]\n"); return 1; }
	uint32_t romSize = loadGame(argv[2]);
	long frames = atol(argv[4]);
	int groups = (argc - 5) / 4, words = 0;
	uint32_t *g = calloc(groups, 16);
	for (int k = 0; k < groups * 4; k++) { g[k] = strtoul(argv[5 + k], 0, 0); if (k % 4 == 3) words += g[k]; }
	struct mCore *core = bootCore(romSize);
	core->reset(core); mbEntry(core);
	FILE *out = fopen(argv[3], "wb"); if (!out) { perror(argv[3]); return 1; }
	uint32_t *row = calloc(words, 4);
	for (long f = 0; f < frames; f++) {
		core->runFrame(core);
		int n = 0;
		for (int k = 0; k < groups; k++) {
			uint32_t *q = g + 4 * k, base = q[0] ? core->busRead32(core, q[0]) : 0;   /* ptr 0: off is an absolute address */
			for (uint32_t i = 0; i < q[3]; i++) row[n++] = core->busRead32(core, base + q[1] + i * q[2]);
		}
		fwrite(row, 4, words, out);
	}
	fclose(out);
	core->deinit(core);
	return 0;
}

static void wr32(FILE *f, uint32_t v) { uint8_t b[4] = { v, v >> 8, v >> 16, v >> 24 }; fwrite(b, 1, 4, f); }
static void wr16(FILE *f, uint16_t v) { uint8_t b[2] = { v, v >> 8 }; fwrite(b, 1, 2, f); }


static uint8_t *injRec; static long injN, injPos; static int injL = -1, injH = -1, injR = -1;
static void inject(struct mCore *core, uint32_t frame) {
	while (injPos < injN) {
		const uint8_t *r = injRec + injPos * 6;
		uint32_t f = rd32(r);
		if (f > frame) break;
		uint8_t a = r[4], v = r[5]; injPos++;
		if (a == 0x80) injL = v; else if (a == 0x81) injH = v;
		else if (a == 0x82) { injR = v & 7; continue; }
		core->busWrite8(core, 0x04000000u | a, v);
	}
	if (injL >= 0) core->busWrite8(core, 0x04000080u, injL);
	if (injH >= 0) core->busWrite8(core, 0x04000081u, injH);
	if (injR >= 0) {   /* bits 0-1: PSG ratio; bit 2: both DirectSound FIFOs at 50 % */
		uint16_t h = (core->busRead16(core, 0x04000082u) & ~3) | (injR & 3);
		if (injR & 4) h &= ~0x0C;
		core->busWrite16(core, 0x04000082u, h);
	}
}
static int probe(int argc, char **argv);

int main(int argc, char **argv) {
	if (argc > 1 && !strcmp(argv[1], "--probe")) return probe(argc, argv);
	FILE *iof = NULL, *tmf = NULL, *hwf = NULL, *psgf = NULL, *deepf = NULL;
	int only = 0;                                          /* 1 = PCM only, 2 = PSG only */
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--only")) {
		only = !strcmp(argv[i + 1], "pcm") ? 1 : !strcmp(argv[i + 1], "psg") ? 2 : !strcmp(argv[i + 1], "a") ? 3 : !strcmp(argv[i + 1], "b") ? 4 : 0;
		if (!only) { fprintf(stderr, "--only pcm|psg|a|b\n"); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--timers")) {
		tmf = fopen(argv[i + 1], "wb"); if (!tmf) { perror(argv[i + 1]); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--psg")) {
		psgf = fopen(argv[i + 1], "wb"); if (!psgf) { perror(argv[i + 1]); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--deep")) {
		deepf = fopen(argv[i + 1], "wb"); if (!deepf) { perror(argv[i + 1]); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--hw")) {
		hwf = fopen(argv[i + 1], "wb"); if (!hwf) { perror(argv[i + 1]); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--inject")) {
		FILE *f = fopen(argv[i + 1], "rb"); if (!f) { perror(argv[i + 1]); return 1; }
		fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
		injRec = malloc(n + 1); if (fread(injRec, 1, n, f) != (size_t)n) { perror("inject"); return 1; } fclose(f);
		injN = n / 6;
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	for (int i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], "--io")) {
		iof = fopen(argv[i + 1], "wb"); if (!iof) { perror(argv[i + 1]); return 1; }
		for (int j = i; j + 2 < argc + 1; j++) argv[j] = argv[j + 2];
		argc -= 2; break;
	}
	if (argc < 3) { fprintf(stderr, "usage: %s in.minigsf out.wav [rate] [seconds] [fade]\n", argv[0]); return 1; }
	int rate = argc > 3 ? atoi(argv[3]) : 48000;
	rom = calloc(1, ROM_MAX);
	char *tags = loadPSF(argv[1], 0);   /* reloaded below by loadGame for size calc */
	char v[256];
	double len = 150, fade = 10, skip = 0;
	if (getTag(tags, "length", v, sizeof v)) len = parseTime(v);
	if (getTag(tags, "fade", v, sizeof v)) fade = parseTime(v);
	if (getTag(tags, "skip", v, sizeof v)) skip = parseTime(v);
	if (argc > 4) len = atof(argv[4]);
	if (argc > 5) fade = atof(argv[5]);
	free(rom); entryPoint = 0; romEnd = 0;
	uint32_t romSize = loadGame(argv[1]);   /* ROM image rounded up to a power of two, like a mask ROM */
	struct mCore *core = bootCore(romSize);
	struct blip_t *L = core->getAudioChannel(core, 0), *R = core->getAudioChannel(core, 1);
	blip_set_rates(L, core->frequency(core), rate);
	blip_set_rates(R, core->frequency(core), rate);
	core->reset(core); mbEntry(core);
	if (only) {
		struct GBA *gba = core->board;
		for (int c = 0; c < 4; c++) gba->audio.psg.forceDisableCh[c] = only != 2;
		gba->audio.forceDisableChA = only == 2 || only == 4;
		gba->audio.forceDisableChB = only == 2 || only == 3;
	}

	if (skip > len) skip = len;
	uint64_t skipN = (uint64_t)(skip * rate + 0.5);
	uint64_t total = (uint64_t)((len - skip + fade) * rate + 0.5), fadeStart = (uint64_t)((len - skip) * rate + 0.5);
	{   /* discard the lead-in */
		int16_t junk[4096]; uint64_t dropped = 0;
		while (dropped < skipN) {
			core->runFrame(core);
			int n;
			while ((n = blip_samples_avail(L)) > 0) { if (n > 4096) n = 4096; blip_read_samples(L, junk, n, 0); blip_read_samples(R, junk, n, 0); dropped += n; }
		}
	}
	FILE *out = fopen(argv[2], "wb"); if (!out) { perror(argv[2]); return 1; }
	fwrite("RIFF", 1, 4, out); wr32(out, 36 + total * 4); fwrite("WAVEfmt ", 1, 8, out);
	wr32(out, 16); wr16(out, 1); wr16(out, 2); wr32(out, rate); wr32(out, rate * 4); wr16(out, 4); wr16(out, 16);
	fwrite("data", 1, 4, out); wr32(out, total * 4);
	int16_t buf[2 * 4096]; int16_t lb[4096], rb[4096];
	uint64_t done = 0;
	int frameNo = 0;
	static const uint32_t ioRegs[10] = { 0x04000080, 0x04000082, 0x04000084, 0x04000088, 0x04000100, 0x04000102, 0x04000104, 0x04000106, 0x040000C6, 0x040000D2 };
	while (done < total) {
		if (injRec) inject(core, frameNo);
		core->runFrame(core);
		++frameNo;
		if (tmf && (frameNo == 120 || frameNo == 600 || frameNo == 1200 || frameNo == 1800 || frameNo == 2400)) {
			uint16_t mn[2] = { 0xFFFF, 0xFFFF }, mx[2] = { 0, 0 }, cnt[2] = { 0, 0 };
			for (int k = 0; k < 30000; k++) {
				core->step(core);
				for (int t = 0; t < 2; t++) {
					if (!(core->busRead16(core, 0x04000102 + 4 * t) & 0x80)) continue;
					uint16_t v = core->busRead16(core, 0x04000100 + 4 * t);
					if (v < mn[t]) mn[t] = v;
					if (v > mx[t]) mx[t] = v;
					if (cnt[t] < 0xFFFF) cnt[t]++;
				}
			}
			uint16_t o[6] = { mn[0], mx[0], cnt[0], mn[1], mx[1], cnt[1] }; fwrite(o, 2, 6, tmf);
		}
		if (hwf) hwRecord(core, hwf);
		if (psgf) psgRecord(core, psgf);
		if (deepf) deepRecord(core, deepf);
		if (iof) { uint16_t r[10]; for (int i = 0; i < 10; i++) r[i] = core->busRead16(core, ioRegs[i]); fwrite(r, 2, 10, iof); }
		int n;
		while ((n = blip_samples_avail(L)) > 0 && done < total) {
			if (n > 4096) n = 4096;
			blip_read_samples(L, lb, n, 0); blip_read_samples(R, rb, n, 0);
			int k = 0;
			for (int i = 0; i < n && done < total; i++, done++) {
				double g = 1.0;
				if (done >= fadeStart && total > fadeStart) g = 1.0 - (double)(done - fadeStart) / (double)(total - fadeStart);
				buf[2 * k] = (int16_t)(lb[i] * g); buf[2 * k + 1] = (int16_t)(rb[i] * g); k++;
			}
			fwrite(buf, 4, k, out);
		}
	}
	fclose(out);
	core->deinit(core);
	return 0;
}
