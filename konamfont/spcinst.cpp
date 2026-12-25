// spcinst SECONDS out.bin < list of .spc files: plays each file and writes the instruments it really uses. For every note:
// time, held time, voice, pitch register, sample, envelope registers, noise / echo, volume, and the level (envelope x volume)
// at fixed moments while the key is down; and every different BRR sample with its loop, exactly as it lies in the sound RAM.
// Built like spcrip's tools, with game-music-emu's Snes_Spc (see build.sh).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cassert>
#include <cmath>
#define private public		// the envelope generator's state is not in the public interface
#define protected public
#include "Snes_Spc.h"
#undef private
#undef protected
#include <vector>
#include <string>
#include <map>
#include <iostream>
#define NT 9
static const float AT[NT] = {.008f, .02f, .045f, .09f, .18f, .36f, .72f, 1.4f, 2.8f};
struct Note { float t, held; uint16_t voice, pitch, pitch2, sample; uint8_t adsr1, adsr2, gain, flags, noise, src; uint16_t vol; float lev[NT]; };	// 64 bytes with padding
struct Voice { int note = -1; bool latched = false, down = false; double since = 0; };
static std::vector<Note> notes; static Voice vc[8]; static double now; static Snes_Spc *s;
static std::map<std::string, int> ids; static std::vector<std::string> blobs;
static unsigned char *R () { return s->dsp.m.regs; }
static unsigned char *M () { return s->m.ram.ram; }
void spc_kon_hook (const unsigned char *r, int v)
{
	for (int i = 0; i < 8; i++) if (v >> i & 1) {
		if (vc[i].note >= 0 && vc[i].down) notes[vc[i].note].held = now - vc[i].since;
		Note n; memset(&n, 0, sizeof n); n.t = now; n.held = -1; n.voice = i; n.sample = 0xffff; for (float &x : n.lev) x = -1; const unsigned char *q = r + i * 16; n.pitch = q[2] | (q[3] & 63) << 8;
		vc[i].note = notes.size(); vc[i].latched = false; vc[i].down = true; vc[i].since = now; notes.push_back(n);
	}
}
static std::string brr (int a)		// from a to the block with the end flag; empty when there is none
{
	std::string d; while (d.size() < 9 * 6000) { int h = M()[a & 0xffff]; for (int i = 0; i < 9; i++) d += (char) M()[(a + i) & 0xffff]; a += 9; if (h & 1) return d; }
	return "";
}
static int sample_of (int src)
{
	int e = R()[0x5d] * 256 + src * 4, a = M()[e & 0xffff] | M()[(e + 1) & 0xffff] << 8, l = M()[(e + 2) & 0xffff] | M()[(e + 3) & 0xffff] << 8;
	std::string d = brr(a); if (d.empty()) return 0xffff;
	bool loops = d[d.size() - 9] & 2; int32_t at = -1; std::string tail;
	if (loops) { int o = l - a; if (o >= 0 && o < (int) d.size() && o % 9 == 0) at = o; else { tail = brr(l); if (tail.empty()) return 0xffff; at = d.size(); } }
	std::string k((char *) &at, 4); uint32_t n = d.size(); k.append((char *) &n, 4); k += d + tail;	// loop offset in bytes (-1 = plays once), length of the first pass, data
	auto it = ids.find(k); if (it != ids.end()) return it->second;
	int id = blobs.size(); ids[k] = id; blobs.push_back(k); return id;
}
static void w32 (FILE *f, unsigned v) { fwrite(&v, 4, 1, f); }
int main (int c, char **a)
{
	double sec = atof(a[1]); FILE *o = fopen(a[2], "wb"); std::string line; static short b[128]; std::vector<std::vector<Note>> all;
	while (std::getline(std::cin, line)) {
		static unsigned char d[70000]; FILE *f = fopen(line.c_str(), "rb"); long n = f ? fread(d, 1, 70000, f) : 0; if (f) fclose(f);
		notes.clear(); for (Voice &v : vc) v = Voice(); now = 0; s = new Snes_Spc; s->init();
		if (n >= 66048 && !s->load_spc(d, n)) {
			s->clear_echo();
			for (int i = 0; i < 8; i++) if (d[0x1014c] >> i & 1) spc_kon_hook(d + 0x10100, 1 << i);	// notes the file itself starts with
			for (long k = 0; k < (long) (sec * 500); k++) {
				now = k / 500.; s->play(128, b); double t1 = (k + 1) / 500.;
				for (int i = 0; i < 8; i++) {
					Voice &v = vc[i]; if (v.note < 0) continue; Note &q = notes[v.note]; double t = t1 - v.since; unsigned char *r = R() + i * 16; auto &x = s->dsp.m.voices[i];
					if (!v.latched && t >= .0035) { v.latched = true; q.pitch2 = r[2] | (r[3] & 63) << 8; q.src = r[4]; q.adsr1 = r[5]; q.adsr2 = r[6]; q.gain = r[7]; q.vol = abs((signed char) r[0]) + abs((signed char) r[1]);
						q.flags = (R()[0x3d] >> i & 1) | (R()[0x4d] >> i & 1) << 1 | (R()[0x2d] >> i & 1) << 2; q.noise = R()[0x6c] & 31; q.sample = sample_of(q.src); }
					if (v.down && v.latched && x.env_mode == Spc_Dsp::env_release) { v.down = false; q.held = t; }
					if (v.down) { double L = x.env / 2047. * (abs((signed char) r[0]) + abs((signed char) r[1])); for (int j = 0; j < NT; j++) if (q.lev[j] < 0 && t >= AT[j]) { q.lev[j] = L; break; } }
				}
			}
			for (Voice &v : vc) if (v.note >= 0 && v.down) notes[v.note].held = -(now - v.since) - 1e-3;	// still held at the end
		}
		all.push_back(notes); delete s;
	}
	w32(o, 0x31495053); w32(o, all.size()); w32(o, blobs.size()); w32(o, sizeof(Note));
	for (auto &v : all) { w32(o, v.size()); fwrite(v.data(), sizeof(Note), v.size(), o); }
	for (auto &k : blobs) { w32(o, k.size()); fwrite(k.data(), 1, k.size(), o); }
	fclose(o); return 0;
}
