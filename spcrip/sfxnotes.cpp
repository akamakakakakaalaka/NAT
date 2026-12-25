// sfxnotes SECONDS out.bin FIRST LAST STOP [-w wavdir] < list of .spc files: a driver at rest is sent every sound id from FIRST
// to LAST over port 0, the way the games do it (write the id, wait for the echo, write 0); STOP is sent first to end the music.
// Logs the key-ons and the loudness per 0.1 s until 1.5 s of silence; -w also writes every sound as a WAV. Built like spcnotes (see build.sh).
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
static short b[128]; static std::vector<short> all;
static bool send (Snes_Spc *s, int id)	// true when the driver answered
{
	bool ok = false;
	for (int k = 0; k < 100 && !ok; k++) { s->write_port(0, 0, id); s->play(128, b); all.insert(all.end(), b, b + 128); ok = s->read_port(0, 0) == id; }
	for (int k = 0; k < 8; k++) { s->write_port(0, 0, 0); s->play(128, b); all.insert(all.end(), b, b + 128); }
	return ok;
}
static void wav (const std::string &p)
{
	FILE *w = fopen(p.c_str(), "wb"); if (!w) return; unsigned z = all.size() * 2; short h[2] = {1, 2}, g[2] = {4, 16}; fwrite("RIFF", 1, 4, w); w32(w, 36 + z); fwrite("WAVEfmt ", 1, 8, w); w32(w, 16);
	fwrite(h, 2, 2, w); w32(w, 32000); w32(w, 128000); fwrite(g, 2, 2, w); fwrite("data", 1, 4, w); w32(w, z); fwrite(all.data(), 1, z, w); fclose(w);
}
int main (int c, char **a)
{
	double sec = atof(a[1]); FILE *o = fopen(a[2], "wb"); int lo = strtol(a[3], 0, 0), hi = strtol(a[4], 0, 0), stop = strtol(a[5], 0, 0); const char *wd = c > 7 && !strcmp(a[6], "-w") ? a[7] : 0; std::string line;
	while (std::getline(std::cin, line)) {
		static unsigned char d[70000]; FILE *f = fopen(line.c_str(), "rb"); long n = f ? fread(d, 1, 70000, f) : 0; if (f) fclose(f); if (n < 66048) continue;
		Snes_Spc *s = new Snes_Spc; s->init();
		std::vector<Note> last; int same = 0;	// past the end of the list every id plays the loaded song again: skip the rest then
		for (int id = lo; id <= hi; id++) {
			if (same >= 4 && id < 0xe8) { w32(o, id | 1 << 8); w32(o, 0); w32(o, 0); continue; }
			s->load_spc(d, n); s->clear_echo(); now = 0; for (int k = 0; k < 4; k++) s->play(128, b);
			if (stop) { send(s, stop); for (int k = 0; k < 60; k++) s->play(128, b); }
			notes.clear(); all.clear(); std::vector<float> rms; double e = 0; bool ok = send(s, id); int k = 0, quiet = 0, tot = sec * 500;
			for (int i = 0; i < tot && quiet < 15; i++) { now = i / 500.f; s->play(128, b); if (wd) all.insert(all.end(), b, b + 128); for (short x : b) e += (double) x * x; if (++k == 50) { float r = sqrt(e / 6400); rms.push_back(r); quiet = r < 12 ? quiet + 1 : 0; e = 0; k = 0; } }
			bool eq = notes.size() > 4 && notes.size() == last.size(); for (size_t k = 0; eq && k < notes.size(); k++) eq = notes[k].pitch == last[k].pitch && notes[k].src == last[k].src;
			same = eq ? same + 1 : 0; last = notes;
			if (wd && notes.size()) { char q[16]; snprintf(q, sizeof q, "_%02x.wav", id); std::string m = line.substr(line.rfind('/') + 1); wav(std::string(wd) + "/" + m.substr(0, m.size() - 4) + q); }
			w32(o, id | ok << 8); w32(o, notes.size()); w32(o, rms.size()); fwrite(notes.data(), sizeof(Note), notes.size(), o); fwrite(rms.data(), 4, rms.size(), o);
		}
		delete s;
	}
	fclose(o); return 0;
}
