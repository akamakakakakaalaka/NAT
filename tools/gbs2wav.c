/*
 * gbs2wav - render one song of a GBS file to a 16-bit stereo WAV with mGBA's Game Boy core.
 *
 * The GBS image is placed in a cartridge (MBC5) exactly where it loads, and a small boot stub
 * clears work RAM and HRAM, then calls the GBS init routine with the song number, then calls the play routine from the VBlank
 * interrupt (or from the timer interrupt when the GBS header asks for it), as a GBS player does.
 * The emulated APU output goes through mGBA's band-limited resampler; nothing is enhanced.
 *
 * --bank01 uses an MBC3 cartridge instead, where selecting ROM bank 0 gives bank 1 as on the older mappers;
 * a few rips need that (Sylvanian Melodies is silent without it).
 *
 * Rips that load below 0x400 (some keep tables where the cartridge header would be) boot from a spare bank.
 *
 * usage: gbs2wav in.gbs out.wav song(1-based) [seconds 150] [fade 10] [rate 48000] [--dmg] [--bank01]
 *        gbs2wav --probe in.gbs out.bin song frames addr count   (count bytes at addr, each frame)
 *        gbs2wav --regs in.gbs out.bin song frames
 *            logs every CPU write to the sound registers 0xFF10-0xFF3F (the frequency registers are
 *            write-only, so reading them back cannot recover pitch): records of
 *            u32 frame, u32 cycle within the run (low 32 bits), u8 register (low byte), u8 value
 */
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/core/log.h>
#include <mgba/core/blip_buf.h>
#include <mgba/gb/core.h>
#include <mgba/internal/gb/gb.h>
#include <mgba/internal/sm83/sm83.h>
#include <mgba/internal/gb/overrides.h>
#include <mgba-util/vfs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t *rom; static uint32_t romSize; static int lowLoad, bank01; static uint16_t bootPC = 0x100;

static void quietLog(struct mLogger *l, int c, enum mLogLevel lv, const char *fmt, va_list a) {
	(void)l; (void)c;
	if (lv & mLOG_FATAL) { vfprintf(stderr, fmt, a); fputc('\n', stderr); }
}
static struct mLogger quietLogger = { .log = quietLog };

static void build(const char *path, int song) {
	FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
	uint8_t *b = malloc(n); if (fread(b, 1, n, f) != (size_t)n) { perror("read"); exit(1); } fclose(f);
	if (n < 0x70 || memcmp(b, "GBS", 3)) { fprintf(stderr, "not a GBS file\n"); exit(1); }
	uint16_t load = b[6] | b[7] << 8, init = b[8] | b[9] << 8, play = b[10] | b[11] << 8, sp = b[12] | b[13] << 8;
	uint8_t tma = b[14], tac = b[15];
	/* Rips that load below 0x400 keep tables where a cartridge header would be. Then the boot code goes
	   into a spare bank reached by a trampoline in the unused vectors, the CPU starts there directly and
	   MBC5 is forced through an override instead of the header. */
	lowLoad = load < 0x400;
	if (load < 0x70) { fprintf(stderr, "load address %04x below 0x70 not supported\n", load); exit(1); }
	uint32_t end = load + (n - 0x70);
	uint32_t stubBank = lowLoad ? (end + 0x3FFF) / 0x4000 : 0;
	if (stubBank == 0 && lowLoad) stubBank = 1;
	romSize = 0x8000; while (romSize < end || (lowLoad && romSize < (stubBank + 1) * 0x4000u)) romSize <<= 1;
	rom = calloc(1, romSize);
	memcpy(rom + load, b + 0x70, n - 0x70);
	for (int r = 0; r < 0x40; r += 8) {                 /* RST n -> load + n */
		rom[r] = 0xC3; rom[r + 1] = (load + r) & 0xFF; rom[r + 2] = (load + r) >> 8;
	}
	const uint16_t H = lowLoad ? 0x58 : 0x200;            /* interrupt handler: call play */
	rom[0x40] = rom[0x50] = 0xC3; rom[0x41] = rom[0x51] = H & 0xFF; rom[0x42] = rom[0x52] = H >> 8;
	uint8_t h[] = { 0xF5, 0xC5, 0xD5, 0xE5, 0xCD, play & 0xFF, play >> 8, 0xE1, 0xD1, 0xC1, 0xF1, 0xD9 };
	memcpy(rom + H, h, sizeof h);
	if (lowLoad) {
		/* free bytes below 0x70: 03-07, 0B-0F (between RST jumps), 43-4F, 53-57, 64-6F */
		static const uint8_t idle[] = { 0xFB, 0x76, 0x00, 0x18, 0xFC };          /* 43: ei; 1: halt; nop; jr 1b */
		memcpy(rom + 0x43, idle, sizeof idle);
		rom[0x48] = 0xC3; rom[0x49] = 0x00; rom[0x4A] = 0x40;                  /* 48: jp 4000 */
		uint8_t tr[] = { 0x3E, stubBank & 0xFF, 0xEA, 0x00, 0x20,               /* 64: ld a,bank; ld (2000),a */
		                 0x3E, stubBank >> 8, 0xEA, 0x00, 0x30,                 /*     ld a,bank>>8; ld (3000),a */
		                 0x18, (uint8_t)(0x48 - 0x70) };                        /*     jr 48 */
		memcpy(rom + 0x64, tr, sizeof tr);
		uint8_t back[] = { 0xEA, 0x00, 0x20, 0x18, 0x03 };                      /* 03: ld (2000),a; jr 0B */
		memcpy(rom + 0x03, back, sizeof back);
		rom[0x0B] = 0x3E; rom[0x0C] = (uint8_t)(song - 1); rom[0x0D] = 0xC9;    /* 0B: ld a,song; ret (-> init) */
		bootPC = 0x64;
	} else {
	rom[0x100] = 0x00; rom[0x101] = 0xC3; rom[0x102] = 0x50; rom[0x103] = 0x01;
	memcpy(rom + 0x134, "GBS2WAV", 7);
	rom[0x143] = 0x80; rom[0x147] = bank01 ? 0x13 : 0x1B; rom[0x149] = 0x03; /* CGB-compatible, MBC5 + 32 KB RAM (GBS drivers may keep state at A000) */
	{ int c = 0; while ((0x8000u << c) < romSize) c++; rom[0x148] = c; }
	}
	uint8_t s[160]; int k = 0;
	s[k++] = 0xF3;                                        /* di */
	s[k++] = 0x3E; s[k++] = 0x0A; s[k++] = 0xEA; s[k++] = 0x00; s[k++] = 0x00;   /* enable cartridge RAM */
	/* clear WRAM C000-DFFF and HRAM FF80-FFFE as GBS players do: drivers read uninitialised
	   variables (GHX turns the APU off from a fade counter at 0xDEED holding garbage) */
	{ static const uint8_t clr[] = { 0x21, 0x00, 0xC0, 0x01, 0x00, 0x20,      /* ld hl,C000; ld bc,2000 */
	                                 0xAF, 0x22, 0x0B, 0x78, 0xB1, 0x20, 0xF9, /* 1: xor a; ld (hl+),a; dec bc; ld a,b; or c; jr nz 1b */
	                                 0x21, 0x80, 0xFF, 0x06, 0x7F, 0xAF,       /* ld hl,FF80; ld b,7F; xor a */
	                                 0x22, 0x05, 0x20, 0xFC };                 /* 2: ld (hl+),a; dec b; jr nz 2b */
	  memcpy(s + k, clr, sizeof clr); k += sizeof clr;
	  memcpy(s + k, clr, 13); s[k + 2] = 0xA0; k += 13; }   /* and cartridge RAM A000-BFFF */
	s[k++] = 0x31; s[k++] = sp & 0xFF; s[k++] = sp >> 8;  /* ld sp, sp */
	if (tac & 0x80) {                                     /* CGB double speed */
		s[k++] = 0x3E; s[k++] = 0x01; s[k++] = 0xE0; s[k++] = 0x4D; s[k++] = 0x10; s[k++] = 0x00;
	}
	uint8_t ie;
	if (tac & 0x04) {
		s[k++] = 0x3E; s[k++] = tma; s[k++] = 0xE0; s[k++] = 0x06;
		s[k++] = 0x3E; s[k++] = tac & 7; s[k++] = 0xE0; s[k++] = 0x07; ie = 0x04;
	} else {
		s[k++] = 0x3E; s[k++] = 0x80; s[k++] = 0xE0; s[k++] = 0x40; ie = 0x01;   /* LCD on for VBlank */
	}
	s[k++] = 0x3E; s[k++] = ie; s[k++] = 0xE0; s[k++] = 0xFF;
	s[k++] = 0xAF; s[k++] = 0xE0; s[k++] = 0x0F;          /* clear IF */
	if (lowLoad) {   /* return address 43 (idle), then init via 03 (bank 1 back at 4000, a = song) */
		uint8_t t[] = { 0x21, 0x43, 0x00, 0xE5, 0x21, init & 0xFF, init >> 8, 0xE5, 0xAF, 0xEA, 0x00, 0x30, 0x3E, 0x01, 0xC3, 0x03, 0x00 };
		memcpy(s + k, t, sizeof t); k += sizeof t;
		memcpy(rom + stubBank * 0x4000, s, k);
	} else {
	s[k++] = 0x3E; s[k++] = (uint8_t)(song - 1);          /* ld a, song */
	s[k++] = 0xCD; s[k++] = init & 0xFF; s[k++] = init >> 8;
	s[k++] = 0xFB;                                        /* ei */
	s[k++] = 0x76; s[k++] = 0x00; s[k++] = 0x18; s[k++] = 0xFC;   /* 1: halt; nop; jr 1b */
	memcpy(rom + 0x150, s, k);
	uint8_t c = 0; for (int i = 0x134; i <= 0x14C; i++) c = c - rom[i] - 1; rom[0x14D] = c;
	}
	free(b);
}

static struct mCore *boot(int dmg) {
	mLogSetDefaultLogger(&quietLogger);
	struct mCore *core = GBCoreCreate();
	core->init(core);
	mCoreInitConfig(core, NULL);
	mCoreConfigSetDefaultIntValue(&core->config, "skipBios", 1);
	mCoreConfigSetDefaultIntValue(&core->config, "useBios", 0);
	mCoreConfigSetDefaultValue(&core->config, "gb.model", dmg ? "DMG" : "CGB");
	mCoreConfigSetDefaultIntValue(&core->config, "audioBuffers", 4096);
	mCoreConfigSetDefaultIntValue(&core->config, "volume", 0x80);
	mCoreConfigSetDefaultIntValue(&core->config, "mute", 0);
	mCoreLoadConfig(core);
	unsigned w, hh; core->desiredVideoDimensions(core, &w, &hh);
	core->setVideoBuffer(core, calloc(w * hh, sizeof(color_t)), w);
	core->setAudioBufferSize(core, 4096);
	if (!core->loadROM(core, VFileFromMemory(rom, romSize))) { fprintf(stderr, "loadROM failed\n"); exit(1); }
	core->reset(core);
	if (lowLoad) {
		struct GB *gb = (struct GB*) core->board;
		struct GBCartridgeOverride ov = { 0 }; ov.model = gb->model; ov.mbc = GB_MBC5;
		GBOverrideApply(gb, &ov);
		GBResizeSram(gb, 0x8000);
		struct SM83Core *cpu = core->cpu;
		cpu->pc = bootPC; cpu->memory.setActiveRegion(cpu, cpu->pc);
	}
	return core;
}

static FILE *regLog; static uint32_t regFrame; static struct mCore *regCore;
static void (*origStore8)(struct SM83Core*, uint16_t, int8_t);
static void loggingStore8(struct SM83Core *cpu, uint16_t address, int8_t value) {
	if (address >= 0xFF10 && address <= 0xFF3F && regLog) {
		struct GB *gb = (struct GB*) regCore->board;
		uint32_t cyc = (uint32_t) (gb->timing.globalCycles + cpu->cycles);
		uint8_t rec[10] = { regFrame, regFrame >> 8, regFrame >> 16, regFrame >> 24,
		                    cyc, cyc >> 8, cyc >> 16, cyc >> 24, address & 0xFF, (uint8_t) value };
		fwrite(rec, 1, 10, regLog);
	}
	origStore8(cpu, address, value);
}

static void wr32(FILE *f, uint32_t v) { uint8_t b[4] = { v, v >> 8, v >> 16, v >> 24 }; fwrite(b, 1, 4, f); }
static void wr16(FILE *f, uint16_t v) { uint8_t b[2] = { v, v >> 8 }; fwrite(b, 1, 2, f); }

int main(int argc, char **argv) {
	int dmg = 0;
	for (int i = 1; i < argc; i++) if (!strcmp(argv[i], "--dmg")) { dmg = 1; for (int j = i; j < argc - 1; j++) argv[j] = argv[j + 1]; argc--; break; }
	for (int i = 1; i < argc; i++) if (!strcmp(argv[i], "--bank01")) { bank01 = 1; for (int j = i; j < argc - 1; j++) argv[j] = argv[j + 1]; argc--; break; }
	if (argc > 1 && !strcmp(argv[1], "--probe")) {
		if (argc < 8) { fprintf(stderr, "usage: --probe in.gbs out.bin song frames addr count\n"); return 1; }
		build(argv[2], atoi(argv[4]));
		struct mCore *core = boot(dmg);
		long frames = atol(argv[5]); uint32_t addr = strtoul(argv[6], 0, 0); int cnt = atoi(argv[7]);
		FILE *o = fopen(argv[3], "wb"); uint8_t *row = malloc(cnt);
		for (long fr = 0; fr < frames; fr++) {
			core->runFrame(core);
			for (int i = 0; i < cnt; i++) row[i] = core->busRead8(core, addr + i);
			fwrite(row, 1, cnt, o);
		}
		fclose(o); return 0;
	}
	if (argc > 1 && !strcmp(argv[1], "--regs")) {
		if (argc < 6) { fprintf(stderr, "usage: --regs in.gbs out.bin song frames\n"); return 1; }
		build(argv[2], atoi(argv[4]));
		struct mCore *core = boot(dmg);
		struct SM83Core *cpu = core->cpu;
		regCore = core; regLog = fopen(argv[3], "wb");
		origStore8 = cpu->memory.store8; cpu->memory.store8 = loggingStore8;
		long frames = atol(argv[5]);
		for (regFrame = 0; regFrame < (uint32_t) frames; regFrame++) core->runFrame(core);
		fclose(regLog); return 0;
	}
	if (argc < 4) { fprintf(stderr, "usage: %s in.gbs out.wav song [seconds] [fade] [rate] [--dmg]\n", argv[0]); return 1; }
	int song = atoi(argv[3]);
	double len = argc > 4 ? atof(argv[4]) : 150, fade = argc > 5 ? atof(argv[5]) : 10;
	int rate = argc > 6 ? atoi(argv[6]) : 48000;
	build(argv[1], song);
	struct mCore *core = boot(dmg);
	struct blip_t *L = core->getAudioChannel(core, 0), *R = core->getAudioChannel(core, 1);
	blip_set_rates(L, core->frequency(core), rate);
	blip_set_rates(R, core->frequency(core), rate);
	uint64_t total = (uint64_t)((len + fade) * rate + 0.5), fadeStart = (uint64_t)(len * rate + 0.5);
	FILE *out = fopen(argv[2], "wb"); if (!out) { perror(argv[2]); return 1; }
	fwrite("RIFF", 1, 4, out); wr32(out, 36 + total * 4); fwrite("WAVEfmt ", 1, 8, out);
	wr32(out, 16); wr16(out, 1); wr16(out, 2); wr32(out, rate); wr32(out, rate * 4); wr16(out, 4); wr16(out, 16);
	fwrite("data", 1, 4, out); wr32(out, total * 4);
	int16_t lb[4096], rb[4096], buf[8192]; uint64_t done = 0;
	while (done < total) {
		core->runFrame(core);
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
	fclose(out); core->deinit(core);
	return 0;
}
