/*
 * gbarun - headless mGBA runner for ROM analysis.
 *
 * gbarun <rom.gba|file.minigsf> <frames> [options]
 *   --keys FILE        input script: lines "<frame> <keymask-hex>"; mask holds until next line
 *                      (bits: A=1 B=2 Select=4 Start=8 Right=10 Left=20 Up=40 Down=80 R=100 L=200)
 *   --mash             no script: tap Start/A alternately (Start at f%90<4, A at 45<=f%90<49)
 *   --watch FILE A N   after every frame append N u32 words read from absolute address A
 *   --shot F PREFIX    save frame F as PREFIX_F.ppm (repeatable)
 *   --dump F A LEN OUT write LEN bytes at address A after frame F to OUT (repeatable)
 *   --poke F A V       write u32 V to address A before frame F (repeatable)
 *   --hold F1 F2 A V   write byte V to address A before every frame in [F1,F2) (repeatable)
 *   --pc FILE          after every frame append the CPU's pc and lr (u32 each)
 */
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba-util/vfs.h>
#include <zlib.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <libgen.h>

#define ROM_MAX 0x02000000u
static uint8_t *rom; static uint32_t romEnd;
static uint32_t rd32(const uint8_t *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }
static void quietLog(struct mLogger *l, int c, enum mLogLevel lv, const char *fmt, va_list a) { (void)l; (void)c; (void)lv; (void)fmt; (void)a; }
static struct mLogger quietLogger = { .log = quietLog };

static int getTag(const char *tags, const char *key, char *out, size_t n) {
	size_t kl = strlen(key); const char *p = tags;
	while (p && *p) {
		const char *eol = strchr(p, '\n'); size_t ll = eol ? (size_t)(eol - p) : strlen(p);
		if (ll > kl && !strncmp(p, key, kl) && p[kl] == '=') {
			size_t vl = ll - kl - 1; if (vl >= n) vl = n - 1; memcpy(out, p + kl + 1, vl); out[vl] = 0;
			while (vl && (out[vl - 1] == '\r' || out[vl - 1] == ' ')) out[--vl] = 0;
			return 1;
		}
		p = eol ? eol + 1 : NULL;
	}
	return 0;
}

static void loadPSF(const char *path, int depth) {
	FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
	fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
	uint8_t *b = malloc(sz); if (fread(b, 1, sz, f) != (size_t)sz) exit(1); fclose(f);
	uint32_t rlen = rd32(b + 4), plen = rd32(b + 8);
	char *tags = calloc(1, sz + 1); long toff = 16 + rlen + plen;
	if (toff + 5 <= sz && !memcmp(b + toff, "[TAG]", 5)) memcpy(tags, b + toff + 5, sz - toff - 5);
	char lib[1024], full[2048];
	if (getTag(tags, "_lib", lib, sizeof lib)) { char *d = strdup(path); snprintf(full, sizeof full, "%s/%s", dirname(d), lib); free(d); loadPSF(full, depth + 1); }
	if (plen) {
		uLongf ulen = ROM_MAX + 12; uint8_t *u = malloc(ulen);
		if (uncompress(u, &ulen, b + 16 + rlen, plen) != Z_OK) { fprintf(stderr, "zlib\n"); exit(1); }
		uint32_t off = rd32(u + 4) & (ROM_MAX - 1), size = rd32(u + 8);
		memcpy(rom + off, u + 12, size); if (off + size > romEnd) romEnd = off + size; free(u);
	}
	free(b); free(tags);
}

struct ev { long f; uint32_t a, v, len; char *s; };
int main(int argc, char **argv) {
	if (argc < 3) { fprintf(stderr, "see source for usage\n"); return 1; }
	rom = calloc(1, ROM_MAX);
	const char *in = argv[1]; size_t il = strlen(in);
	if (il > 4 && !strcmp(in + il - 4, ".gba")) {
		FILE *f = fopen(in, "rb"); if (!f) { perror(in); return 1; }
		romEnd = fread(rom, 1, ROM_MAX, f); fclose(f);
	} else loadPSF(in, 0);
	uint32_t romSize = 0x100000; while (romSize < romEnd) romSize <<= 1;
	long frames = atol(argv[2]);
	long *kf = NULL; unsigned *km = NULL; int nk = 0, mash = 0;
	FILE *watch = NULL; uint32_t wa = 0; int wn = 0; FILE *pcf = NULL;
	struct ev shots[256], dumps[64], pokes[256], holds[64]; int ns = 0, nd = 0, np = 0, nh = 0;
	for (int i = 3; i < argc; i++) {
		if (!strcmp(argv[i], "--keys")) {
			FILE *f = fopen(argv[++i], "r"); long a; unsigned m;
			while (fscanf(f, "%ld %x", &a, &m) == 2) { kf = realloc(kf, (nk + 1) * sizeof *kf); km = realloc(km, (nk + 1) * sizeof *km); kf[nk] = a; km[nk++] = m; }
			fclose(f);
		} else if (!strcmp(argv[i], "--mash")) mash = 1;
		else if (!strcmp(argv[i], "--pc")) pcf = fopen(argv[++i], "wb");
		else if (!strcmp(argv[i], "--watch")) { watch = fopen(argv[++i], "wb"); wa = strtoul(argv[++i], 0, 0); wn = atoi(argv[++i]); }
		else if (!strcmp(argv[i], "--shot")) { shots[ns].f = atol(argv[++i]); shots[ns++].s = argv[++i]; }
		else if (!strcmp(argv[i], "--dump")) { dumps[nd].f = atol(argv[++i]); dumps[nd].a = strtoul(argv[++i], 0, 0); dumps[nd].len = strtoul(argv[++i], 0, 0); dumps[nd++].s = argv[++i]; }
		else if (!strcmp(argv[i], "--hold")) { holds[nh].f = atol(argv[++i]); holds[nh].len = strtoul(argv[++i], 0, 0); holds[nh].a = strtoul(argv[++i], 0, 0); holds[nh++].v = strtoul(argv[++i], 0, 0); }
		else if (!strcmp(argv[i], "--poke")) { pokes[np].f = atol(argv[++i]); pokes[np].a = strtoul(argv[++i], 0, 0); pokes[np++].v = strtoul(argv[++i], 0, 0); }
	}
	mLogSetDefaultLogger(&quietLogger);
	struct mCore *core = GBACoreCreate();
	core->init(core); mCoreInitConfig(core, NULL);
	mCoreConfigSetDefaultIntValue(&core->config, "skipBios", 1);
	mCoreLoadConfig(core);
	unsigned w, h; core->desiredVideoDimensions(core, &w, &h);
	color_t *vbuf = calloc(w * h, sizeof(color_t));
	core->setVideoBuffer(core, vbuf, w);
	core->setAudioBufferSize(core, 4096);
	if (!core->loadROM(core, VFileFromMemory(rom, romSize))) { fprintf(stderr, "loadROM failed\n"); return 1; }
	core->reset(core);
	uint32_t *row = calloc(wn ? wn : 1, 4);
	int ki = -1;
	for (long f = 0; f < frames; f++) {
		for (int i = 0; i < np; i++) if (pokes[i].f == f) core->busWrite32(core, pokes[i].a, pokes[i].v);
		for (int i = 0; i < nh; i++) if (f >= holds[i].f && f < (long)holds[i].len) core->busWrite8(core, holds[i].a, holds[i].v);
		unsigned keys = 0;
		if (mash) { long p = f % 90; if (p < 4) keys = 8; else if (p >= 45 && p < 49) keys = 1; }
		else { while (ki + 1 < nk && kf[ki + 1] <= f) ki++; if (ki >= 0) keys = km[ki]; }
		core->setKeys(core, keys);
		core->runFrame(core);
		if (pcf) { uint32_t r[2] = { 0, 0 }; core->readRegister(core, "pc", &r[0]); core->readRegister(core, "lr", &r[1]); fwrite(r, 4, 2, pcf); }
		if (watch) { for (int i = 0; i < wn; i++) row[i] = core->busRead32(core, wa + 4 * i); fwrite(row, 4, wn, watch); }
		for (int i = 0; i < nd; i++) if (dumps[i].f == f) {
			FILE *o = fopen(dumps[i].s, "wb");
			for (uint32_t k = 0; k < dumps[i].len; k += 4) { uint32_t v = core->busRead32(core, dumps[i].a + k); fwrite(&v, 4, 1, o); }
			fclose(o);
		}
		for (int i = 0; i < ns; i++) if (shots[i].f == f) {
			char fn[1024]; snprintf(fn, sizeof fn, "%s_%ld.ppm", shots[i].s, f);
			FILE *o = fopen(fn, "wb"); fprintf(o, "P6 %u %u 255\n", w, h);
			for (unsigned k = 0; k < w * h; k++) { color_t c = vbuf[k];
#ifdef COLOR_16_BIT
				uint8_t px[3] = { (c & 0x1F) << 3, ((c >> 5) & 0x1F) << 3, ((c >> 10) & 0x1F) << 3 };
#else
				uint8_t px[3] = { c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF };
#endif
				fwrite(px, 1, 3, o); }
			fclose(o);
		}
	}
	if (watch) fclose(watch);
	if (pcf) fclose(pcf);
	core->deinit(core);
	return 0;
}
