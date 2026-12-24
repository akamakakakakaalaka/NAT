// spcnotes SECONDS out.bin [-w wavdir] < list of .spc files: plays each file, logs every key-on (time, voice, pitch,
// sample, volume) and the loudness per 0.1 s. Built with game-music-emu's Snes_Spc (see build.sh).
#include "Snes_Spc.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <iostream>
struct Note { float t; unsigned short voice, pitch, src, vol; };
static std::vector<Note> notes; static float now;
void spc_kon_hook (const unsigned char *r, int v) { for (int i = 0; i < 8; i++) if (v >> i & 1) { const unsigned char *q = r + i * 16; notes.push_back({now, (unsigned short) i, (unsigned short) (q[2] | (q[3] & 63) << 8), q[4], (unsigned short) (abs((signed char) q[0]) + abs((signed char) q[1]))}); } }
static void w32 (FILE *f, unsigned v) { fwrite(&v, 4, 1, f); }
int main (int c, char **a)
{
	double sec = atof(a[1]); FILE *o = fopen(a[2], "wb"); const char *wd = c > 4 && !strcmp(a[3], "-w") ? a[4] : 0; std::string line; int id = 0;
	while (std::getline(std::cin, line)) {
		notes.clear(); now = 0; static unsigned char d[70000]; FILE *f = fopen(line.c_str(), "rb"); long n = f ? fread(d, 1, 70000, f) : 0; if (f) fclose(f);
		Snes_Spc *s = new Snes_Spc; s->init(); std::vector<short> all; std::vector<float> rms; double e = 0; int k = 0; bool bad = n < 66048 || s->load_spc(d, n);
		if (!bad) { s->clear_echo(); short b[128]; long tot = (long) (sec * 32000 / 64); int sz = 50;
			for (long i = 0; i < tot; i++) { now = i * 64 / 32000.f; s->play(128, b); for (int j = 0; j < 128; j++) e += (double) b[j] * b[j]; if (++k == sz) { rms.push_back(sqrt(e / (sz * 128))); e = 0; k = 0; } if (wd) all.insert(all.end(), b, b + 128); } }
		w32(o, notes.size()); w32(o, rms.size()); fwrite(notes.data(), sizeof(Note), notes.size(), o); fwrite(rms.data(), 4, rms.size(), o);
		if (wd) { char p[4096]; std::string stem = line.substr(line.rfind('/') + 1); snprintf(p, sizeof p, "%s/%s.wav", wd, stem.substr(0, stem.size() - 4).c_str()); FILE *w = fopen(p, "wb"); unsigned z = all.size() * 2; fwrite("RIFF", 1, 4, w); w32(w, 36 + z); fwrite("WAVEfmt ", 1, 8, w); w32(w, 16); short h[2] = {1, 2}; fwrite(h, 2, 2, w); w32(w, 32000); w32(w, 128000); short g[2] = {4, 16}; fwrite(g, 2, 2, w); fwrite("data", 1, 4, w); w32(w, z); fwrite(all.data(), 1, z, w); fclose(w); }
		delete s; id++;
	}
	fclose(o); return 0;
}
