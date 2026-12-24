// Ripping hooks for snes9x: runs a game without a screen, calls its own code (the "play sound N" routine) between two
// instructions of its idle loop, logs what it sends to the sound chip and keeps the sound chip's whole state (an SPC file)
// as it is right before every key-on. Driven from Python (snes.py) over ctypes.
#include "snes9x.h"
#include "memmap.h"
#include "cpuexec.h"
#include "apu/apu.h"
#include "apu/bapu/snes/snes.hpp"
#include "libretro/libretro.h"
#include <vector>
#include <cstring>
#include <cstdio>
#include <cstdlib>

int RipIntDepth = 0;
struct Port { uint32 frame, pc; uint16 port, val; };
struct Call { uint32 frame, from, to; uint16 a, x, y; uint8 mx, depth; };
struct Key { uint32 frame, ports, voices, file; };
static std::vector<Port> ports; static std::vector<Call> calls; static std::vector<Key> keys; static std::vector<uint8> files;
static uint32 frame, cur_pc, recent[32], rn; static int log_ports, log_calls, key_max, key_every, since_apu = 1 << 30;
static std::vector<uint8> video; static int vw, vh; static bool want_video; static uint16 pad_state;
static struct { int state; uint32 to; int wide; uint16 a, x, y, d, s; int mx, db; SRegisters save; uint32 magic, steps, polls; } inj;
static uint32 watch_lo = 1, watch_hi = 0; struct Hit { uint32 frame, pc, addr; }; static std::vector<Hit> hits;

static void restore (void) { Registers = inj.save; Registers.PBPC &= 0xffffff; S9xUnpackStatus(); S9xFixCycles(); ICPU.ShiftedPB = Registers.PB << 16; ICPU.ShiftedDB = Registers.DB << 16; S9xSetPCBase(Registers.PBPC); }

void RipStep (void)
{
	cur_pc = Registers.PBPC; int64_t k; (void) k; since_apu++;
	uint8 op = CPU.PCBase ? CPU.PCBase[Registers.PCw] : 0;
	if (op == 0x40 && RipIntDepth > 0) RipIntDepth--;
	if (inj.state == 2) {
		inj.steps++;
		if (Registers.PBPC == inj.magic) { inj.state = 3; restore(); return; }
	}
	if (inj.state == 1) {			// wait for the game to idle: WAI, or a tight loop that does not wait for the sound chip
		recent[rn++ & 31] = Registers.PBPC; bool idle = op == 0xcb;
		if (!idle && RipIntDepth == 0 && rn >= 32 && since_apu > 64) { uint32 lo = ~0u, hi = 0; for (uint32 r : recent) { if (r < lo) lo = r; if (r > hi) hi = r; } idle = hi - lo < 24; }
		if (idle && RipIntDepth == 0) {
			S9xPackStatus(); inj.save = Registers; inj.steps = 0;
			Registers.PL = (Registers.PL & ~0x38) | (inj.mx << 4); if (Registers.P.W & 0x100) Registers.PL |= 0x30;
			S9xUnpackStatus(); if (Registers.PL & 0x10) Registers.X.B.h = Registers.Y.B.h = 0;
			Registers.A.W = inj.a; Registers.X.W = inj.x; Registers.Y.W = inj.y; if (Registers.PL & 0x10) Registers.X.B.h = Registers.Y.B.h = 0;
			Registers.D.W = inj.d; if (inj.db >= 0) Registers.DB = inj.db; else Registers.DB = inj.to >> 16; ICPU.ShiftedDB = Registers.DB << 16;
			uint16 ret = 0xfff0; uint8 rb = inj.wide ? 0 : inj.to >> 16; inj.magic = (rb << 16) | ret; uint16 r = ret - 1;
			if (inj.wide) { S9xSetByte(rb, Registers.S.W); Registers.S.W--; }
			S9xSetByte(r >> 8, Registers.S.W); Registers.S.W--; S9xSetByte(r & 0xff, Registers.S.W); Registers.S.W--;
			S9xFixCycles(); ICPU.ShiftedPB = inj.to & 0xff0000; S9xSetPCBase(inj.to); inj.state = 2; CPU.WaitingForInterrupt = FALSE; return;
		}
	}
	if (log_calls && (op == 0x22 || (log_calls > 1 && op == 0x20)) && calls.size() < 4000000) {
		uint8 *p = CPU.PCBase + Registers.PCw; uint32 to = p[1] | p[2] << 8 | (op == 0x22 ? p[3] << 16 : Registers.PB << 16);
		S9xPackStatus(); calls.push_back({frame, Registers.PBPC, to, Registers.A.W, Registers.X.W, Registers.Y.W, (uint8) ((Registers.PL >> 4) & 3), (uint8) RipIntDepth});
	}
}

void RipPort (int port, int byte, int write)
{
	if (!write) since_apu = 0;
	if (write && log_ports) ports.push_back({frame, cur_pc, (uint16) port, (uint16) byte});
}

void SNES::SMP::rip_save (uint8 *b)
{
	memset(b, 0, 66048); memcpy(b, "SNES-SPC700 Sound File Data v0.30\x1a\x1a\x1b\x1e", 37);
	b[37] = rip_regs.pc & 0xff; b[38] = rip_regs.pc >> 8; b[39] = rip_regs.B.a; b[40] = rip_regs.x; b[41] = rip_regs.B.y; b[42] = (uint8) (unsigned) rip_regs.p; b[43] = rip_regs.sp;
	uint8 *r = b + 256; memcpy(r, apuram, 65536);
	r[0xf2] = status.dsp_addr; for (int i = 0xf4; i <= 0xf9; i++) r[i] = mmio_read(i);
	r[0xfd] = timer0.stage3_ticks & 15; r[0xfe] = timer1.stage3_ticks & 15; r[0xff] = timer2.stage3_ticks & 15;
	for (int i = 0; i < 128; i++) b[256 + 65536 + i] = dsp.read(i);
	b[256 + 65536 + 0x4c] = 0; memcpy(b + 256 + 65536 + 192, iplrom, 64);
}

void RipKeyOn (int voices)
{
	if ((int) keys.size() >= key_max) return;
	uint32 id = ~0u;
	if (keys.empty() || key_every) { id = files.size() / 66048; files.resize(files.size() + 66048); SNES::smp.rip_save(&files[id * 66048]); }
	keys.push_back({frame, (uint32) ports.size(), (uint32) voices, id});
}

static bool env (unsigned c, void *d)
{
	switch (c) {
		case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE: *(int *) d = want_video ? 1 : 0; return true;
		case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: return *(int *) d == RETRO_PIXEL_FORMAT_RGB565;
		case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool *) d = true; return true;
		case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char **) d = "/tmp"; return true;
	}
	return false;
}
static void vid (const void *d, unsigned w, unsigned h, size_t pitch) { if (!d || !want_video) return; vw = w; vh = h; video.resize(w * h * 2); for (unsigned y = 0; y < h; y++) memcpy(&video[y * w * 2], (const uint8 *) d + y * pitch, w * 2); }
static void aud1 (int16_t, int16_t) {}
static size_t aud (const int16_t *, size_t n) { return n; }
static void poll (void) {}
static int16_t inp (unsigned port, unsigned dev, unsigned, unsigned id) { static const int bit[12] = {15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4}; return port == 0 && dev == RETRO_DEVICE_JOYPAD && id < 12 && ((pad_state >> bit[id]) & 1); }

extern "C" {
int rip_load (const char *path)
{
	FILE *f = fopen(path, "rb"); if (!f) return 0; static std::vector<uint8> rom; fseek(f, 0, SEEK_END); rom.resize(ftell(f)); rewind(f); size_t n = fread(rom.data(), 1, rom.size(), f); fclose(f);
	if (rom.size() > 0xffff && getenv("RIP_LOROM")) rom[0x7fd5] = 0x20;	// a header that lies about the memory map (in memory only)
	retro_set_environment(env); retro_set_video_refresh(vid); retro_set_audio_sample(aud1); retro_set_audio_sample_batch(aud); retro_set_input_poll(poll); retro_set_input_state(inp); retro_init();
	struct retro_game_info g = {path, rom.data(), n, NULL}; if (!retro_load_game(&g)) return 0; retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD); return 1;
}
void rip_run (int n, int pad) { pad_state = pad; while (n--) { retro_run(); frame++; } }
void rip_video (int on) { want_video = on; }
const uint8 *rip_picture (int *w, int *h) { *w = vw; *h = vh; return video.data(); }
int rip_state_size (void) { return retro_serialize_size(); }
int rip_save (uint8 *b, int n) { return retro_serialize(b, n); }
int rip_restore (const uint8 *b, int n) { RipIntDepth = 0; inj.state = 0; rn = 0; return retro_unserialize(b, n); }
uint8 *rip_wram (void) { return Memory.RAM; }
uint8 *rip_aram (void) { return SNES::smp.apuram; }
int rip_read (uint32 a) { return Memory.Map[(a >> 12) & 0xfff] ? S9xGetByte(a) : 0; }
void rip_log (int p, int c, int kmax, int every) { log_ports = p; log_calls = c; key_max = kmax; key_every = every; ports.clear(); calls.clear(); keys.clear(); files.clear(); }
const Port *rip_ports (int *n) { *n = ports.size(); return ports.data(); }
const Call *rip_calls (int *n) { *n = calls.size(); return calls.data(); }
const Key *rip_keys (int *n) { *n = keys.size(); return keys.data(); }
const uint8 *rip_files (int *n) { *n = files.size(); return files.data(); }
void rip_call (uint32 to, int wide, int a, int x, int y, int mx, int db, int d) { rn = 0; inj.to = to; inj.wide = wide; inj.a = a; inj.x = x; inj.y = y; inj.mx = mx; inj.db = db; inj.d = d; inj.state = 1; }
int rip_call_state (void) { return inj.state; }
uint32 rip_pc (void) { return Registers.PBPC; }
void rip_spc (uint8 *b) { S9xAPUExecute(); SNES::smp.rip_regs = SNES::smp.regs; SNES::smp.rip_save(b); }
}
