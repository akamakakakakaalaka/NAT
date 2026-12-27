/* chipstate - what the sound chip of an NES (NSF) or Game Boy (GBS register log) song does, frame by frame
 *   chipstate nsf  in.nsf  song frames out.bin     plays the NSF on a small 6502 + 2A03 model
 *   chipstate gb   regs.bin     frames out.bin     reads a log made by  gbs2wav --regs in.gbs regs.bin song frames
 * out.bin: one record per frame (struct rec). Frequencies are the chip's own period registers. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#pragma pack(push, 1)
struct rec {
	uint16_t per[3];    /* square 1, square 2, triangle / wave: period register (0 = silent) */
	uint8_t vol[4];     /* 0-15 as heard now (triangle 15 or 0, GB wave 0/4/8/15); [3] noise */
	uint8_t duty[2];    /* 0-3 */
	uint8_t noise;      /* NES: period | mode << 7;  GB: NR43 */
	uint8_t trig;       /* bit per channel: note (re)started this frame; bit 4: DPCM sample started */
	uint8_t dmc[3];     /* DPCM rate, address, length registers */
	uint8_t pan;        /* GB NR51 */
	uint8_t init[2];    /* GB: NRx2 of the squares; NES: 4000 / 4004 */
	uint8_t wave[16];   /* GB wave RAM */
};
#pragma pack(pop)
static struct rec R; static uint8_t trig;

/* ---------------------------------------------------------------- NES */
static uint8_t ram[0x800], wram[0x2000], *prg, bank[8], a, x, y, s, P; static uint32_t nprg; static uint16_t pc, load; static int banked; static long cyc;
enum { C = 1, Z = 2, I = 4, D = 8, B_ = 16, U = 32, V = 64, N = 128 };
static uint8_t ap[0x18]; static struct { int start, div, dec, len; } e[4]; static int sw_div[2], sw_rel[2], lin, linrel; static uint16_t t2[2]; static uint8_t on4015;
static const uint8_t LEN[32] = {10,254,20,2,40,4,80,6,160,8,60,10,14,12,26,14,12,16,24,18,48,20,96,22,192,24,72,26,16,28,32,30};

static void apuw(uint16_t r, uint8_t v) {
	int c = r >> 2; ap[r] = v;
	if (r < 0x10) {
		int k = r & 3;
		if (c < 2 && k == 1) sw_rel[c] = 1;
		if (c < 2 && k == 2) t2[c] = (t2[c] & 0x700) | v;
		if (c < 2 && k == 3) t2[c] = (t2[c] & 0xFF) | (v & 7) << 8;
		if (k == 3) { if (on4015 >> c & 1) e[c].len = LEN[v >> 3]; e[c].start = 1; if (c == 2) linrel = 1; trig |= 1 << c; }
	} else if (r == 0x15) {
		on4015 = v; for (int i = 0; i < 4; i++) if (!(v >> i & 1)) e[i].len = 0;
		if (v & 16) trig |= 16;
	}
}
static void quarter(void) {
	for (int c = 0; c < 4; c++) { if (c == 2) continue;
		uint8_t v = ap[c * 4]; if (e[c].start) { e[c].start = 0; e[c].dec = 15; e[c].div = v & 15; } else if (e[c].div-- == 0) { e[c].div = v & 15; if (e[c].dec) e[c].dec--; else if (v & 32) e[c].dec = 15; } }
	if (linrel) lin = ap[8] & 0x7F; else if (lin) lin--; if (!(ap[8] & 0x80)) linrel = 0;
}
static int target(int c) { int p = t2[c], d = p >> (ap[c * 4 + 1] & 7); return ap[c * 4 + 1] & 8 ? p - d - (c == 0) : p + d; }
static void half(void) {
	for (int c = 0; c < 4; c++) if (e[c].len && !(ap[c * 4] & (c == 2 ? 0x80 : 0x20))) e[c].len--;
	for (int c = 0; c < 2; c++) { uint8_t v = ap[c * 4 + 1]; int t = target(c);
		if (sw_div[c] == 0 && (v & 0x80) && (v & 7) && t2[c] >= 8 && t <= 0x7FF && t >= 0) t2[c] = t;
		if (sw_div[c] == 0 || sw_rel[c]) { sw_div[c] = v >> 4 & 7; sw_rel[c] = 0; } else sw_div[c]--; }
}
static uint8_t rd(uint16_t m) {
	if (m < 0x2000) return ram[m & 0x7FF];
	if (m == 0x4015) { uint8_t v = 0; for (int i = 0; i < 4; i++) v |= (e[i].len > 0) << i; return v; }
	if (m >= 0x6000 && m < 0x8000) return wram[m - 0x6000];
	if (m >= 0x8000) { uint32_t o; if (banked) o = bank[(m >> 12) - 8] * 0x1000u + (m & 0xFFF); else { if (m < load) return 0; o = m - load; } return o < nprg ? prg[o] : 0; }
	return 0;
}
static void wr(uint16_t m, uint8_t v) {
	if (m < 0x2000) ram[m & 0x7FF] = v; else if (m >= 0x4000 && m < 0x4018) { if (m != 0x4014) apuw(m - 0x4000, v); }
	else if (m >= 0x5FF8 && m < 0x6000) bank[m - 0x5FF8] = v; else if (m >= 0x6000 && m < 0x8000) wram[m - 0x6000] = v;
}
static void nz(uint8_t v) { P = (P & ~(N | Z)) | (v & N) | (v ? 0 : Z); }
static void push(uint8_t v) { ram[0x100 | s--] = v; } static uint8_t pop(void) { return ram[0x100 | ++s]; }
static void adc(uint8_t v) { int r = a + v + (P & C); P = (P & ~(C | V)) | (r > 255) | ((~(a ^ v) & (a ^ r) & 0x80) ? V : 0); a = r; nz(a); }
static void cmp(uint8_t r, uint8_t v) { P = (P & ~C) | (r >= v); nz(r - v); }
static uint16_t ea(int m) {      /* 0 imm 1 zp 2 zpx 3 zpy 4 abs 5 absx 6 absy 7 indx 8 indy */
	uint16_t t, q;
	switch (m) {
	case 0: return pc++; case 1: return rd(pc++); case 2: return (uint8_t)(rd(pc++) + x); case 3: return (uint8_t)(rd(pc++) + y);
	case 4: t = rd(pc) | rd(pc + 1) << 8; pc += 2; return t; case 5: t = rd(pc) | rd(pc + 1) << 8; pc += 2; return t + x; case 6: t = rd(pc) | rd(pc + 1) << 8; pc += 2; return t + y;
	case 7: t = (uint8_t)(rd(pc++) + x); return rd(t) | rd((uint8_t)(t + 1)) << 8; default: q = rd(pc++); return (uint16_t)((rd(q) | rd((uint8_t)(q + 1)) << 8) + y);
	}
}
static int step(void) {
	uint8_t o = rd(pc++), v; uint16_t m; cyc++;
	static const int8_t M1[8] = {7, 1, 0, 4, 8, 2, 6, 5};
	if ((o & 0x1F) == 0x10) { static const uint8_t F[4] = {N, V, C, Z}; int8_t d = rd(pc++); if (!!(P & F[o >> 6]) == (o >> 5 & 1)) pc += d; return 0; }
	if ((o & 3) == 1) { m = ea(M1[o >> 2 & 7]); if (o >> 5 == 4) { wr(m, a); return 0; } v = rd(m);
		switch (o >> 5) { case 0: nz(a |= v); break; case 1: nz(a &= v); break; case 2: nz(a ^= v); break; case 3: adc(v); break; case 5: nz(a = v); break; case 6: cmp(a, v); break; case 7: adc(~v); } return 0; }
	switch (o) {
	case 0x00: return -1; case 0x20: m = rd(pc) | rd(pc + 1) << 8; pc++; push(pc >> 8); push(pc); pc = m; return 0;
	case 0x60: pc = pop(); pc |= pop() << 8; pc++; return 0; case 0x40: P = pop() | U; pc = pop(); pc |= pop() << 8; return 0;
	case 0x4C: pc = rd(pc) | rd(pc + 1) << 8; return 0; case 0x6C: m = rd(pc) | rd(pc + 1) << 8; pc = rd(m) | rd((m & 0xFF00) | ((m + 1) & 0xFF)) << 8; return 0;
	case 0x08: push(P | B_ | U); return 0; case 0x28: P = pop() | U; return 0; case 0x48: push(a); return 0; case 0x68: nz(a = pop()); return 0;
	case 0x18: P &= ~C; return 0; case 0x38: P |= C; return 0; case 0x58: P &= ~I; return 0; case 0x78: P |= I; return 0; case 0xB8: P &= ~V; return 0; case 0xD8: P &= ~D; return 0; case 0xF8: P |= D; return 0;
	case 0xAA: nz(x = a); return 0; case 0x8A: nz(a = x); return 0; case 0xA8: nz(y = a); return 0; case 0x98: nz(a = y); return 0; case 0xBA: nz(x = s); return 0; case 0x9A: s = x; return 0;
	case 0xCA: nz(--x); return 0; case 0x88: nz(--y); return 0; case 0xE8: nz(++x); return 0; case 0xC8: nz(++y); return 0; case 0xEA: return 0;
	case 0x24: case 0x2C: v = rd(ea(o == 0x24 ? 1 : 4)); P = (P & ~(N | V | Z)) | (v & (N | V)) | (a & v ? 0 : Z); return 0;
	case 0xA0: case 0xA4: case 0xAC: case 0xB4: case 0xBC: m = ea(o == 0xA0 ? 0 : o == 0xA4 ? 1 : o == 0xAC ? 4 : o == 0xB4 ? 2 : 5); nz(y = rd(m)); return 0;
	case 0xA2: case 0xA6: case 0xAE: case 0xB6: case 0xBE: m = ea(o == 0xA2 ? 0 : o == 0xA6 ? 1 : o == 0xAE ? 4 : o == 0xB6 ? 3 : 6); nz(x = rd(m)); return 0;
	case 0x84: case 0x8C: case 0x94: wr(ea(o == 0x84 ? 1 : o == 0x8C ? 4 : 2), y); return 0; case 0x86: case 0x8E: case 0x96: wr(ea(o == 0x86 ? 1 : o == 0x8E ? 4 : 3), x); return 0;
	case 0xC0: case 0xC4: case 0xCC: cmp(y, rd(ea(o == 0xC0 ? 0 : o == 0xC4 ? 1 : 4))); return 0; case 0xE0: case 0xE4: case 0xEC: cmp(x, rd(ea(o == 0xE0 ? 0 : o == 0xE4 ? 1 : 4))); return 0;
	}
	if ((o & 3) == 2 && (o < 0x80 || o >= 0xC0) && (o & 0x1F) != 0x12 && (o & 0x1F) != 0x02 && (o & 0x1F) != 0x1A) {
		int acc = (o & 0x1F) == 0x0A, k = o >> 5; m = 0; if (acc) v = a; else { m = ea((o & 0x1F) == 6 ? 1 : (o & 0x1F) == 0x0E ? 4 : (o & 0x1F) == 0x16 ? 2 : 5); v = rd(m); }
		uint8_t c = P & C;
		switch (k) { case 0: P = (P & ~C) | v >> 7; v <<= 1; break; case 1: P = (P & ~C) | v >> 7; v = v << 1 | c; break; case 2: P = (P & ~C) | (v & 1); v >>= 1; break; case 3: P = (P & ~C) | (v & 1); v = v >> 1 | c << 7; break; case 6: v--; break; case 7: v++; }
		nz(v); if (acc) a = v; else wr(m, v); return 0;
	}
	fprintf(stderr, "opcode %02x at %04x\n", o, pc - 1); return -1;
}
static int call(uint16_t ad, uint8_t A, uint8_t X, long lim) { a = A; x = X; s = 0xFF; push(0x4F); push(0xFF); pc = ad; long c0 = cyc; while (pc != 0x5000) { if (step() < 0) return -1; if (cyc - c0 > lim) return -2; } return 0; }

static int nsf(char **v) {
	FILE *f = fopen(v[2], "rb"); if (!f) return perror(v[2]), 1; static uint8_t b[1 << 21]; long n = fread(b, 1, sizeof b, f); fclose(f);
	if (memcmp(b, "NESM\x1a", 5)) return fprintf(stderr, "not an NSF\n"), 1;
	int song = atoi(v[3]), fr = atoi(v[4]); load = b[8] | b[9] << 8; uint16_t init = b[10] | b[11] << 8, play = b[12] | b[13] << 8; for (int i = 0; i < 8; i++) banked |= b[0x70 + i];
	prg = b + 0x80; nprg = n - 0x80; if (banked) { int pad = load & 0xFFF; memmove(prg + pad, prg, nprg); memset(prg, 0, pad); nprg += pad; memcpy(bank, b + 0x70, 8); }
	for (int i = 0; i < 0x14; i++) apuw(i, i == 0x10 ? 0x10 : 0); apuw(0x15, 0x0F); P = I | U; if (call(init, song - 1, 0, 40000000)) return fprintf(stderr, "init failed\n"), 2;
	FILE *o = fopen(v[5], "wb");
	for (int i = 0; i < fr; i++) {
		trig = 0; int q = call(play, 0, 0, 2000000); if (q) { fprintf(stderr, "play failed at frame %d\n", i); break; }
		memset(&R, 0, sizeof R); quarter();
		for (int c = 0; c < 2; c++) { uint8_t r = ap[c * 4]; int t = target(c); int ok = (on4015 >> c & 1) && e[c].len && t2[c] >= 8 && (t <= 0x7FF); R.vol[c] = ok ? (r & 16 ? r & 15 : e[c].dec) : 0; R.per[c] = t2[c]; R.duty[c] = r >> 6; R.init[c] = r; }
		R.per[2] = ap[10] | (ap[11] & 7) << 8; R.vol[2] = (on4015 & 4) && e[2].len && lin && R.per[2] > 1 ? 15 : 0;
		R.vol[3] = (on4015 & 8) && e[3].len ? (ap[12] & 16 ? ap[12] & 15 : e[3].dec) : 0; R.noise = ap[14] & 0x8F; R.trig = trig; R.dmc[0] = ap[0x10]; R.dmc[1] = ap[0x12]; R.dmc[2] = ap[0x13]; R.pan = 0xFF;
		fwrite(&R, sizeof R, 1, o); half(); quarter(); quarter(); half(); quarter();
	}
	return fclose(o), 0;
}

/* ---------------------------------------------------------------- Game Boy */
static int gb(char **v) {
	FILE *f = fopen(v[2], "rb"); if (!f) return perror(v[2]), 1; int fr = atoi(v[3]); FILE *o = fopen(v[4], "wb");
	struct { uint32_t fr, cy; uint8_t r, v; } w; uint8_t raw[10], g[0x30] = {0}; int have = 0, vol[4] = {0}, tm[4] = {0}, on[4] = {0}, len[4] = {0}; uint16_t swp = 0; int swt = 0; g[0x14] = 0x77; g[0x15] = 0xFF; int step = 0;
	for (int i = 0; i < fr; i++) {
		trig = 0; uint8_t wavetr = 0;
		for (;;) {
			if (!have) { if (fread(raw, 1, 10, f) != 10) break; memcpy(&w.fr, raw, 4); w.r = raw[8]; w.v = raw[9]; have = 1; }
			if (w.fr > (uint32_t)i) break; have = 0;
			int r = w.r - 0x10; if (r < 0 || r >= 0x30) continue; g[r] = w.v;
			if (r < 0x14) { int c = r / 5, k = r % 5; if (k == 2 && c != 2) { if (!(w.v & 0xF8)) on[c] = 0; } if (c == 2 && k == 0 && !(w.v & 0x80)) on[2] = 0;
				if (k == 1) len[c] = c == 2 ? 256 - w.v : 64 - (w.v & 63);
				if (k == 4 && (w.v & 0x80)) { trig |= 1 << c; if (c == 2) { on[2] = g[10] >> 7; wavetr = 1; if (!len[2]) len[2] = 256; } else { on[c] = (g[c * 5 + 2] & 0xF8) != 0; vol[c] = g[c * 5 + 2] >> 4; tm[c] = g[c * 5 + 2] & 7; if (!len[c]) len[c] = 64; } if (c == 0) { swp = g[3] | (g[4] & 7) << 8; swt = g[0] >> 4 & 7; } } }
			if (r == 0x16 && !(w.v & 0x80)) memset(on, 0, sizeof on);
		}
		memset(&R, 0, sizeof R); (void)wavetr;
		for (int c = 0; c < 2; c++) { R.per[c] = g[c * 5 + 3] | (g[c * 5 + 4] & 7) << 8; R.vol[c] = on[c] ? vol[c] : 0; R.duty[c] = g[c * 5 + 1] >> 6; R.init[c] = g[c * 5 + 2]; }
		R.per[2] = g[13] | (g[14] & 7) << 8; static const uint8_t WV[4] = {0, 15, 8, 4}; R.vol[2] = on[2] ? WV[g[12] >> 5 & 3] : 0; R.vol[3] = on[3] ? vol[3] : 0; R.noise = g[0x12]; R.trig = trig; R.pan = g[0x15]; memcpy(R.wave, g + 0x20, 16);
		for (int c = 0; c < 4; c++) if (!((g[0x15] | g[0x15] >> 4) >> c & 1)) R.vol[c] = 0;
		fwrite(&R, sizeof R, 1, o);
		/* 64 Hz envelopes, 256 Hz length counters, 128 Hz sweep of the first square, once per frame (59.7 Hz) */
		step++;
		for (int c = 0; c < 4; c++) { if (c != 2) { int p = g[c * 5 + 2] & 7; if (p && on[c] && --tm[c] <= 0) { tm[c] = p; if (g[c * 5 + 2] & 8) { if (vol[c] < 15) vol[c]++; } else if (vol[c]) vol[c]--; } }
			if (g[c * 5 + 4] & 0x40 && on[c]) { len[c] -= 4 + (step % 4 == 0); if (len[c] <= 0) { on[c] = 0; len[c] = 0; } } }
		int sp = g[0] >> 4 & 7, sh = g[0] & 7; if (sp && sh && on[0]) for (int k = 0; k < 2; k++) if (--swt <= 0) { swt = sp; int n = g[0] & 8 ? swp - (swp >> sh) : swp + (swp >> sh); if (n > 2047) on[0] = 0; else { swp = n; g[3] = n; g[4] = (g[4] & 0xF8) | n >> 8; } }
	}
	return fclose(o), 0;
}
int main(int c, char **v) {
	if (c == 6 && !strcmp(v[1], "nsf")) return nsf(v); if (c == 5 && !strcmp(v[1], "gb")) return gb(v);
	return fprintf(stderr, "usage: chipstate nsf in.nsf song frames out.bin | chipstate gb regs.bin frames out.bin\n"), 1;
}
