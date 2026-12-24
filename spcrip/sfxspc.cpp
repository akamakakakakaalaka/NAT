// sfxspc in.spc out.spc RUN STOP [ID]: plays in.spc for RUN seconds, sends STOP (0 = none) to end the music, then sends the
// sound id and saves the state right before its first key-on, as a normal .spc file. Without ID it saves the driver at rest.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cassert>
#define private public		// Ubuntu's copy of the library has no function that writes an .spc file
#define protected public
#include "Snes_Spc.h"
#undef private
#undef protected
static long kons; void spc_kon_hook (const unsigned char *, int) { kons++; }
static unsigned char d[70000]; static short b[2]; static Snes_Spc *s; static long len, pos; static bool acked;
static void run (long n) { while (n--) s->play(2, b); }
static void step (int id)	// one sample of: write the id, wait for the echo, write 0
{
	if (!acked) { s->write_port(0, 0, id); s->play(2, b); acked = s->read_port(0, 0) == id; if (acked) s->write_port(0, 0, 0); }
	else s->play(2, b);
	pos++;
}
static bool ring (int id, long until) { acked = false; pos = 0; kons = 0; while (pos < until && !kons) step(id); return kons > 0; }
static void start (double sec, int stop)
{
	s->load_spc(d, len); s->clear_echo(); run(sec * 32000 + 256);
	if (stop) { ring(stop, 6400); s->write_port(0, 0, 0); run(8000); }
}
static void save (const char *name)
{
	static unsigned char o[0x10200]; memcpy(o, d, 0x100); memset(o + 0x2e, 0, 0xd2); auto &m = s->m; auto &c = m.cpu_regs; unsigned char *r = o + 0x100;
	o[0x25] = c.pc; o[0x26] = c.pc >> 8; o[0x27] = c.a; o[0x28] = c.x; o[0x29] = c.y; o[0x2a] = c.psw; o[0x2b] = c.sp;
	memcpy(r, m.ram.ram, 0x10000); if (m.rom_enabled) memcpy(r + 0xffc0, m.hi_ram, 64);
	memcpy(r + 0xf0, m.smp_regs[0], 16); memcpy(r + 0xf4, m.smp_regs[1] + 4, 4); for (int i = 0; i < 3; i++) r[0xfd + i] = m.timers[i].counter & 15;
	for (int i = 0; i < 128; i++) o[0x10100 + i] = s->dsp.read(i); o[0x1014c] = 0;	// players would start the voices left in KON
	memcpy(o + 0x101c0, r + 0xffc0, 64); FILE *f = fopen(name, "wb"); fwrite(o, 1, sizeof o, f); fclose(f);
}
int main (int c, char **a)
{
	FILE *f = fopen(a[1], "rb"); len = f ? fread(d, 1, 70000, f) : 0; if (f) fclose(f); if (len < 66048) { fprintf(stderr, "no spc: %s\n", a[1]); return 1; }
	double sec = atof(a[3]); int stop = strtol(a[4], 0, 0), id = c > 5 ? strtol(a[5], 0, 0) : 0;
	s = new Snes_Spc; s->init(); start(sec, stop);
	if (id) {
		if (!ring(id, 64000)) { fprintf(stderr, "id %02x: no key-on\n", id); return 2; }
		long t = pos - 1; bool ok = acked; start(sec, stop); acked = false; pos = kons = 0; while (pos < t) step(id);
		printf("id %02x: key-on after %ld samples%s\n", id, t, ok ? "" : ", not echoed yet");
	}
	save(a[2]); return 0;
}
