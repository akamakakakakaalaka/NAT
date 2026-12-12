/*
 * A MusicPlayer2000 (m4a) song player added to Hachiemon's Natsume sound driver.
 *
 * Written for this repo from the documented behaviour of MP2000 (song/track bytecode, voicegroups,
 * PCM mixer with reverb, PSG envelopes, LFO, tempo).  It plays an MP2000 game's own song data, unchanged,
 * from wherever that game's image is placed in the cartridge (DONOR_DELTA is added to its pointers).
 *
 * The cfg block is volatile so the compiler reads the values build.py patches in, not the defaults.
 * Hooks (see build.py):
 *   play-BGM (0x08069E94) -> hook_play(): song numbers >= MP2K_FIRST start an MP2000 song, others go to
 *                            the Natsume driver as before.
 *   VBlank sound calls (0x080007E8/EC) -> hook_vblank(): the Natsume driver's two per-frame routines, or,
 *                            while an MP2000 song plays, the MP2000 VSync (DMA restart) and main step.
 */
#include "tables.h"

typedef unsigned char u8;  typedef signed char s8;
typedef unsigned short u16; typedef signed short s16;
typedef unsigned int u32;  typedef signed int s32;
typedef unsigned long long u64;

#define REG8(a)  (*(volatile u8 *)(a))
#define REG16(a) (*(volatile u16 *)(a))
#define REG32(a) (*(volatile u32 *)(a))

/* ---- configuration, patched in by build.py (one read-only block, so the image can be re-targeted) ---- */
struct Cfg {
    u32 magic;          /* 'MPK2' */
    u32 songTable;      /* donor address of the song table (8-byte entries) */
    u32 nSongs;
    u32 delta;          /* added to every donor pointer */
    u8  freq;           /* engine rate code 1..12 (4 = 13379 Hz) */
    u8  maxChans;       /* DirectSound voices */
    u8  masterVol;      /* 0..15 */
    u8  reverb;         /* default reverb 0..127 (bit 7 set in a song header overrides) */
    u8  daBits;         /* SOUNDBIAS resolution bits (0..3) */
    u8  pad;
    u16 first;          /* first play-BGM number mapped to MP2000 song 0 */
};
__attribute__((section(".cfg"), used)) const volatile struct Cfg cfg = { 0x324B504D, 0, 0, 0, 4, 8, 15, 0, 1, 0, 0x100 };

/* ---- Natsume driver entry points (Hachiemon, A8EJ) ---- */
typedef void (*fn0)(void);
typedef void (*fn2)(u32, u32);
#define NAT_VSYNC   ((fn0)0x08069479)
#define NAT_MAIN    ((fn0)0x0806866D)
#define NAT_START   ((fn2)0x08069DD5)
#define NAT_WORK    (*(volatile u32 *)0x03006248)

/* ---- data structures ---- */
enum { SF_START = 0x80, SF_STOP = 0x40, SF_LOOP = 0x10, SF_IEC = 0x04, SF_ENV = 0x03, SF_ON = 0xC7,
       ENV_ATTACK = 3, ENV_DECAY = 2, ENV_SUSTAIN = 1, ENV_RELEASE = 0 };
enum { T_EXIST = 0x80, T_START = 0x40, T_VOLCHG = 0x03, T_PITCHG = 0x0C };
enum { MO_VOL = 2, MO_PIT = 4 };
#define MAXTRK 16
#define MAXDS 12

struct Tone { u8 type, key, length, panSweep; u32 wav; u8 attack, decay, sustain, release; u32 ks; };   /* ks: key-split table */

struct Track {
    u8 flags, wait, patLevel, repN, gate, key, vel, runStat, prio;
    u8 vol, bendRange, lfoSpeed, lfoSpeedC, lfoDelay, lfoDelayC, mod, modT, volMR, volML, pitM;
    s8 pan, bend, modM, tune, keyShift, keyM;
    u8 echoVol, echoLen;
    u32 pc, stack[3];
    struct Tone tone;
};

struct DsChan {
    u8 status, type, key, vel, prio, trk, gate, env, envR, envL, rVol, lVol;
    s8 rhythmPan;
    u8 attack, decay, sustain, release, echoVol, echoLen;
    u32 wav;            /* donor address of the WaveData header */
    u32 pos;            /* donor address of the current sample */
    u32 left;           /* samples left before the end/loop point */
    u32 frac, step;     /* 9.23 */
};

struct CgbChan {
    u8 status, type, key, vel, prio, trk, gate, rVol, lVol;
    s8 rhythmPan;
    u8 attack, decay, sustain, release, echoVol, echoLen;
    u8 envVol, envGoal, susGoal, envCtr, modify, pan, panMask, n4, sweep, length;
    u32 wav;            /* duty / wave address / noise width */
    u32 curWave;
    u16 freq;
};

struct State {
    u8 active, nTracks, prio, reverb, period, counter, c15, ended;
    u16 spv, tempoD, tempoI, tempoC;
    u32 voicegroup;
    struct Track trk[MAXTRK];
    struct DsChan ds[MAXDS];
    struct CgbChan cgb[4];
    s16 mixR[704], mixL[704];
};
static struct State S;
#define BUFSZ 1584
static s8 pcmBuf[2 * BUFSZ + 32] __attribute__((aligned(4)));

/* donor memory access */
static inline const u8 *P(u32 a) { return (const u8 *)(a + cfg.delta); }
static inline u8 R8(u32 a) { return *P(a); }
static inline u32 R32(u32 a) { const u8 *p = P(a); return p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24; }

/* ---------------------------------------------------------------- pitch */
static u32 umulh(u32 a, u32 b) { return (u32)(((u64)a * b) >> 32); }

static u32 key_to_freq(u32 wavFreq, s32 key, u32 fine)   /* wavFreq is Hz << 10; returns whole Hz, as MP2000 does */
{
    if (key < 0) key = 0;
    if (key > 178) { key = 178; fine = 255; }
    u32 v1 = kFreq[kScale[key] & 15] >> (kScale[key] >> 4);
    u32 v2 = kFreq[kScale[key + 1] & 15] >> (kScale[key + 1] >> 4);
    return umulh(wavFreq, v1 + umulh(v2 - v1, fine << 24));
}

static u32 key_to_cgb(int ch, s32 key, u32 fine)
{
    if (key < 0) key = 0;
    if (ch == 4) {
        if (key <= 20) key = 0; else { key -= 21; if (key > 59) key = 59; }
        return kNoise[key];
    }
    if (key <= 35) { fine = 0; key = 0; } else { key -= 36; if (key > 130) { key = 130; fine = 255; } }
    s32 v1 = kCgbFreq[kCgbScale[key] & 15] >> (kCgbScale[key] >> 4);
    s32 v2 = kCgbFreq[kCgbScale[key + 1] & 15] >> (kCgbScale[key + 1] >> 4);
    return v1 + (((s32)fine * (v2 - v1)) >> 8) + 2048;
}

static u32 rateHz(void) { return (597275 * (u32)S.spv + 5000) / 10000; }
static u32 divFreq;   /* 2^23 / engine rate, rounded as MP2000 does */

static void ds_set_step(struct DsChan *c, s32 key, u32 fine)
{
    if (c->type & 8) { c->step = 1u << 23; return; }      /* fixed: one sample per output sample */
    u32 f = key_to_freq(R32(c->wav + 4), key, fine);        /* Hz */
    c->step = f * divFreq;                                  /* (Hz/rate) << 23 */
}

/* ---------------------------------------------------------------- track volume / pitch */
static void trk_volpit(struct Track *t)
{
    if (t->flags & T_VOLCHG) {
        s32 x = (t->vol * 64) >> 5;
        if (t->modT == 1) x = (x * (t->modM + 128)) >> 7;
        s32 y = 2 * t->pan;
        if (t->modT == 2) y += t->modM;
        if (y < -128) y = -128; else if (y > 127) y = 127;
        t->volMR = ((y + 128) * x) >> 8;
        t->volML = ((127 - y) * x) >> 8;
    }
    if (t->flags & T_PITCHG) {
        s32 x = (t->tune + t->bend * t->bendRange) * 4 + (t->keyShift << 8);
        if (t->modT == 0) x += 16 * t->modM;
        t->keyM = x >> 8;
        t->pitM = (u8)x;
    }
}

static void vol_set(u8 *rv, u8 *lv, u8 vel, s8 rp, const struct Track *t)
{
    u32 r = ((u32)(u8)(rp + 128) * vel * t->volMR) >> 14;
    u32 l = ((u32)(u8)(127 - rp) * vel * t->volML) >> 14;
    *rv = r > 255 ? 255 : r;
    *lv = l > 255 ? 255 : l;
}

static void cgb_modvol(struct CgbChan *c)
{
    u32 r = c->rVol, l = c->lVol, g = (r + l) >> 4;
    c->pan = 0xFF;
    if (r >= l) { if (r / 2 >= l) c->pan = 0x0F; }
    else if (l / 2 >= r) c->pan = 0xF0;
    if (g > 15) g = 15;
    c->envGoal = g;
    c->susGoal = (g * c->sustain + 15) >> 4;
    c->pan &= c->panMask;
}

/* ---------------------------------------------------------------- notes */
static void note_on(struct Track *t, int ti, u8 gate)
{
    const struct Tone *tone = &t->tone;
    struct Tone sub;
    u32 key = t->key;
    s8 rpan = 0;
    if (tone->type & 0xC0) {                         /* key split (0x40) or drum kit (0x80) */
        u32 idx = (tone->type & 0x40) ? R8(tone->ks + key) : key;
        u32 a = tone->wav + idx * 12;
        sub.type = R8(a); sub.key = R8(a + 1); sub.length = R8(a + 2); sub.panSweep = R8(a + 3);
        sub.wav = R32(a + 4); sub.attack = R8(a + 8); sub.decay = R8(a + 9); sub.sustain = R8(a + 10); sub.release = R8(a + 11);
        if (sub.type & 0xC0) return;
        if (tone->type & 0x80) {
            if (sub.panSweep & 0x80) rpan = (s8)((sub.panSweep - 0xC0) * 2);
            key = sub.key;
        }
        tone = &sub;
    }
    u32 prio = S.prio + t->prio; if (prio > 255) prio = 255;
    int cgbType = tone->type & 7;
    if (cgbType) {
        struct CgbChan *c = &S.cgb[cgbType - 1];
        if ((c->status & SF_ON) && !(c->status & SF_STOP)) {
            if (c->prio > prio) return;
            if (c->prio == prio && c->trk < ti) return;
        }
        c->trk = ti; c->gate = gate; c->prio = prio; c->key = key; c->rhythmPan = rpan; c->vel = t->vel;
        c->type = tone->type; c->wav = tone->wav;
        c->attack = tone->attack; c->decay = tone->decay; c->sustain = tone->sustain; c->release = tone->release;
        c->echoVol = t->echoVol; c->echoLen = t->echoLen;
        t->lfoDelayC = t->lfoDelay;
    if (t->lfoDelay) { if (t->modM) t->flags |= t->modT ? T_VOLCHG : T_PITCHG; t->modM = 0; t->lfoSpeedC = 0; }
        trk_volpit(t); t->flags &= 0xF0;
        vol_set(&c->rVol, &c->lVol, c->vel, rpan, t);
        c->length = tone->length;
        u8 ps = tone->panSweep;
        c->sweep = ((ps & 0x80) || !(ps & 0x70)) ? 8 : ps;
        c->freq = key_to_cgb(cgbType, (s32)key + t->keyM, t->pitM);
        c->status = SF_START;
        return;
    }
    /* DirectSound: a free voice, else the first releasing one or a lower-priority (or later-track) one */
    struct DsChan *best = 0; int rel = 0; u32 bp = prio; int bt = ti;
    for (int i = 0; i < cfg.maxChans; i++) {
        struct DsChan *c = &S.ds[i];
        if (!(c->status & SF_ON)) { best = c; goto found; }
        if (c->status & SF_STOP) {
            if (!rel) { rel = 1; bp = c->prio; bt = c->trk; best = c; continue; }
        } else if (rel) continue;
        if (c->prio < bp) { bp = c->prio; bt = c->trk; best = c; }
        else if (c->prio == bp && c->trk >= bt) { bt = c->trk; best = c; }
    }
    if (!best) return;
found:;
    struct DsChan *c = best;
    c->trk = ti; c->gate = gate; c->prio = prio; c->key = key; c->rhythmPan = rpan; c->vel = t->vel;
    c->type = tone->type; c->wav = tone->wav;
    c->attack = tone->attack; c->decay = tone->decay; c->sustain = tone->sustain; c->release = tone->release;
    c->echoVol = t->echoVol; c->echoLen = t->echoLen;
    t->lfoDelayC = t->lfoDelay;
    if (t->lfoDelay) { if (t->modM) t->flags |= t->modT ? T_VOLCHG : T_PITCHG; t->modM = 0; t->lfoSpeedC = 0; }
    trk_volpit(t); t->flags &= 0xF0;
    vol_set(&c->rVol, &c->lVol, c->vel, rpan, t);
    ds_set_step(c, (s32)key + t->keyM, t->pitM);
    c->status = SF_START;
}

static void release_track(int ti, int key, int onlyKey)
{
    for (int i = 0; i < cfg.maxChans; i++) {
        struct DsChan *c = &S.ds[i];
        if ((c->status & SF_ON) && c->trk == ti && !(c->status & SF_STOP) && (!onlyKey || c->key == key)) {
            c->status |= SF_STOP; if (onlyKey) return;
        }
    }
    for (int i = 0; i < 4; i++) {
        struct CgbChan *c = &S.cgb[i];
        if ((c->status & SF_ON) && c->trk == ti && !(c->status & SF_STOP) && (!onlyKey || c->key == key)) {
            c->status |= SF_STOP; if (onlyKey) return;
        }
    }
}

/* ---------------------------------------------------------------- sequencer */
static void track_cmd(struct Track *t, int ti, u32 cmd)
{
    u32 pc = t->pc;
    switch (cmd) {
    case 0xB1: release_track(ti, 0, 0); t->flags = 0; return;                        /* FINE */
    case 0xB2: t->pc = R32(pc); return;                                               /* GOTO */
    case 0xB3: if (t->patLevel < 3) { t->stack[t->patLevel++] = pc + 4; t->pc = R32(pc); } else t->pc = pc + 4; return;
    case 0xB4: if (t->patLevel) t->pc = t->stack[--t->patLevel]; return;              /* PEND */
    case 0xB5: {                                                                       /* REPT n addr */
        u32 n = R8(pc);
        if (n == 0) { t->pc = R32(pc + 1); return; }
        if (++t->repN < n) t->pc = R32(pc + 1); else { t->repN = 0; t->pc = pc + 5; }
        return; }
    case 0xB9: t->pc = pc + 3; return;                                                /* MEMACC: ignored */
    case 0xBA: t->prio = R8(pc); t->pc = pc + 1; return;
    case 0xBB: S.tempoD = R8(pc) * 2; S.tempoI = S.tempoD; t->pc = pc + 1; return;
    case 0xBC: t->keyShift = (s8)R8(pc); t->flags |= T_PITCHG; t->pc = pc + 1; return;
    case 0xBD: {
        u32 a = S.voicegroup + R8(pc) * 12;
        t->tone.type = R8(a); t->tone.key = R8(a + 1); t->tone.length = R8(a + 2); t->tone.panSweep = R8(a + 3);
        t->tone.wav = R32(a + 4); t->tone.attack = R8(a + 8); t->tone.decay = R8(a + 9);
        t->tone.sustain = R8(a + 10); t->tone.release = R8(a + 11); t->tone.ks = R32(a + 8);
        t->pc = pc + 1; return; }
    case 0xBE: t->vol = R8(pc); t->flags |= T_VOLCHG; t->pc = pc + 1; return;
    case 0xBF: t->pan = (s8)(R8(pc) - 0x40); t->flags |= T_VOLCHG; t->pc = pc + 1; return;
    case 0xC0: t->bend = (s8)(R8(pc) - 0x40); t->flags |= T_PITCHG; t->pc = pc + 1; return;
    case 0xC1: t->bendRange = R8(pc); t->flags |= T_PITCHG; t->pc = pc + 1; return;
    case 0xC2: t->lfoSpeed = R8(pc); if (!t->lfoSpeed && t->modM) { t->modM = 0; t->flags |= t->modT ? T_VOLCHG : T_PITCHG; } t->pc = pc + 1; return;
    case 0xC3: t->lfoDelay = R8(pc); t->pc = pc + 1; return;
    case 0xC4: t->mod = R8(pc); if (!t->mod && t->modM) { t->modM = 0; t->flags |= t->modT ? T_VOLCHG : T_PITCHG; } t->pc = pc + 1; return;
    case 0xC5: if (t->modT != R8(pc)) { t->modT = R8(pc); t->flags |= T_VOLCHG | T_PITCHG; } t->pc = pc + 1; return;
    case 0xC8: t->tune = (s8)(R8(pc) - 0x40); t->flags |= T_PITCHG; t->pc = pc + 1; return;
    case 0xC9: t->pc = pc + 2; return;                                                /* PORT: not used */
    case 0xCD: {                                                                       /* XCMD */
        u32 sub = R8(pc), v = R8(pc + 1);
        static const u8 len[14] = { 0, 4, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 2, 4 };
        switch (sub) {
        case 4: t->tone.attack = v; break;  case 5: t->tone.decay = v; break;
        case 6: t->tone.sustain = v; break; case 7: t->tone.release = v; break;
        case 8: t->echoVol = v; break;      case 9: t->echoLen = v; break;
        case 2: t->tone.type = v; break;    case 10: t->tone.length = v; break;
        case 11: t->tone.panSweep = v; break;
        }
        t->pc = pc + 1 + (sub < 14 ? len[sub] : 1);
        return; }
    case 0xCE: {                                                                       /* EOT [key] */
        u32 k = t->key;
        if (R8(pc) < 0x80) { k = R8(pc); t->key = k; t->pc = pc + 1; }
        release_track(ti, k, 1);
        return; }
    default: return;
    }
}

static void track_tick(struct Track *t, int ti)
{
    for (int i = 0; i < cfg.maxChans; i++) {
        struct DsChan *c = &S.ds[i];
        if ((c->status & SF_ON) && c->trk == ti && c->gate && --c->gate == 0) c->status |= SF_STOP;
    }
    for (int i = 0; i < 4; i++) {
        struct CgbChan *c = &S.cgb[i];
        if ((c->status & SF_ON) && c->trk == ti && c->gate && --c->gate == 0) c->status |= SF_STOP;
    }
    if (t->flags & T_START) {
        u32 pc = t->pc;
        u8 *p = (u8 *)t; for (unsigned i = 0; i < sizeof *t; i++) p[i] = 0;
        t->pc = pc; t->flags = T_EXIST; t->bendRange = 2; t->lfoSpeed = 22; t->tone.type = 1;
    }
    while (t->wait == 0) {
        u32 b = R8(t->pc), cmd;
        if (b < 0x80) cmd = t->runStat;
        else { cmd = b; t->pc++; if (cmd >= 0xBD) t->runStat = cmd; }
        if (cmd >= 0xCF) {
            u8 gate = kClock[cmd - 0xCF];
            if (R8(t->pc) < 0x80) {
                t->key = R8(t->pc++);
                if (R8(t->pc) < 0x80) {
                    t->vel = R8(t->pc++);
                    if (R8(t->pc) < 0x80) gate += R8(t->pc++);
                }
            }
            note_on(t, ti, gate);
        } else if (cmd > 0xB0) {
            track_cmd(t, ti, cmd);
            if (!t->flags) return;
        } else {
            t->wait = kClock[cmd - 0x80];
        }
    }
    t->wait--;
    if (t->lfoSpeed && t->mod) {
        if (t->lfoDelayC) t->lfoDelayC--;
        else {
            u8 c = t->lfoSpeedC += t->lfoSpeed;
            s32 tri = ((u8)(c - 0x40) & 0x80) ? (s8)c : 128 - c;
            s8 m = (s8)((t->mod * tri) >> 6);
            if (m != t->modM) { t->modM = m; t->flags |= t->modT ? T_VOLCHG : T_PITCHG; }
        }
    }
}

static void seq_frame(void)
{
    S.tempoC += S.tempoI;
    while (S.tempoC >= 150) {
        int alive = 0;
        for (int i = 0; i < S.nTracks; i++)
            if (S.trk[i].flags & T_EXIST) { track_tick(&S.trk[i], i); alive |= S.trk[i].flags & T_EXIST; }
        if (!alive) { S.ended = 1; break; }
        S.tempoC -= 150;
    }
    for (int ti = 0; ti < S.nTracks; ti++) {
        struct Track *t = &S.trk[ti];
        if (!(t->flags & T_EXIST) || !(t->flags & (T_VOLCHG | T_PITCHG))) continue;
        trk_volpit(t);
        for (int i = 0; i < cfg.maxChans; i++) {
            struct DsChan *c = &S.ds[i];
            if (!(c->status & SF_ON) || c->trk != ti) continue;
            if (t->flags & T_VOLCHG) vol_set(&c->rVol, &c->lVol, c->vel, c->rhythmPan, t);
            if (t->flags & T_PITCHG) ds_set_step(c, (s32)c->key + t->keyM, t->pitM);
        }
        for (int i = 0; i < 4; i++) {
            struct CgbChan *c = &S.cgb[i];
            if (!(c->status & SF_ON) || c->trk != ti) continue;
            if (t->flags & T_VOLCHG) { vol_set(&c->rVol, &c->lVol, c->vel, c->rhythmPan, t); c->modify |= MO_VOL; }
            if (t->flags & T_PITCHG) { c->freq = key_to_cgb(i + 1, (s32)c->key + t->keyM, t->pitM); c->modify |= MO_PIT; }
        }
        t->flags &= 0xF0;
    }
}

/* ---------------------------------------------------------------- PSG channels (per frame) */
static void cgb_off(int ch)
{
    switch (ch) {
    case 1: REG8(0x04000063) = 8; REG8(0x04000065) = 0x80; break;
    case 2: REG8(0x04000069) = 8; REG8(0x0400006D) = 0x80; break;
    case 3: REG8(0x04000070) = 0; break;
    default: REG8(0x04000079) = 8; REG8(0x0400007D) = 0x80; break;
    }
}

static void cgb_frame(void)
{
    if (S.c15) S.c15--; else S.c15 = 14;
    for (int ch = 1; ch <= 4; ch++) {
        struct CgbChan *c = &S.cgb[ch - 1];
        if (!(c->status & SF_ON)) continue;
        volatile u8 *nr0, *nr1, *nr2, *nr3, *nr4;
        if (ch == 1) { nr0 = (u8 *)0x04000060; nr1 = (u8 *)0x04000062; nr2 = (u8 *)0x04000063; nr3 = (u8 *)0x04000064; nr4 = (u8 *)0x04000065; }
        else if (ch == 2) { nr0 = (u8 *)0x04000061; nr1 = (u8 *)0x04000068; nr2 = (u8 *)0x04000069; nr3 = (u8 *)0x0400006C; nr4 = (u8 *)0x0400006D; }
        else if (ch == 3) { nr0 = (u8 *)0x04000070; nr1 = (u8 *)0x04000072; nr2 = (u8 *)0x04000073; nr3 = (u8 *)0x04000074; nr4 = (u8 *)0x04000075; }
        else { nr0 = (u8 *)0x04000071; nr1 = (u8 *)0x04000078; nr2 = (u8 *)0x04000079; nr3 = (u8 *)0x0400007C; nr4 = (u8 *)0x0400007D; }
        int prevC15 = S.c15;
        u32 envDir = *nr2;
        if (c->status & SF_START) {
            if (c->status & SF_STOP) goto off;
            c->status = ENV_ATTACK;
            c->modify = MO_PIT | MO_VOL;
            cgb_modvol(c);
            if (ch == 3) {
                if (c->wav != c->curWave) {
                    *nr0 = 0x40;
                    for (int i = 0; i < 4; i++) REG32(0x04000090 + 4 * i) = R32(c->wav + 4 * i);
                    c->curWave = c->wav;
                }
                *nr0 = 0;
                *nr1 = c->length;
                c->n4 = c->length ? 0xC0 : 0x80;
            } else {
                if (ch == 1) *nr0 = c->sweep;
                if (ch <= 2) *nr1 = (u8)((c->wav << 6) + c->length);
                else { *nr1 = c->length; *nr3 = (u8)(c->wav << 3); }
                envDir = c->attack + 8;
                c->n4 = c->length ? 0x40 : 0x00;
            }
            c->envCtr = c->attack;
            if ((s8)c->attack) { c->envVol = 0; goto step_done; }
            goto decay_start;
        } else if (c->status & SF_IEC) {
            c->echoLen--;
            if ((s8)c->echoLen <= 0) goto off;
            goto env_done;
        } else if ((c->status & SF_STOP) && (c->status & SF_ENV)) {
            c->status &= ~SF_ENV;
            c->envCtr = c->release;
            if ((s8)c->release) { c->modify |= MO_VOL; if (ch != 3) envDir = c->release | 0; goto step_done; }
            goto echo_start;
        }
    step_repeat:
        if (c->envCtr == 0) {
            if (ch == 3) c->modify |= MO_VOL;
            cgb_modvol(c);
            switch (c->status & SF_ENV) {
            case ENV_RELEASE:
                c->envVol--;
                if ((s8)c->envVol <= 0) {
                echo_start:
                    c->envVol = (c->envGoal * c->echoVol + 0xFF) >> 8;
                    if (c->envVol) {
                        c->status |= SF_IEC; c->modify |= MO_VOL;
                        if (ch != 3) envDir = 8;
                        goto env_done;
                    }
                    goto off;
                }
                c->envCtr = c->release;
                break;
            case ENV_SUSTAIN:
            sustain:
                c->envVol = c->susGoal; c->envCtr = 7;
                break;
            case ENV_DECAY:
                c->envVol--;
                if ((s8)c->envVol <= (s8)c->susGoal) {
                sustain_start:
                    if (c->sustain == 0) { c->status &= ~SF_ENV; goto echo_start; }
                    c->status--; c->modify |= MO_VOL;
                    if (ch != 3) envDir = 8;
                    goto sustain;
                }
                c->envCtr = c->decay;
                break;
            default:                                   /* attack */
                c->envVol++;
                if (c->envVol >= c->envGoal) {
                decay_start:
                    c->status--;
                    c->envCtr = c->decay;
                    if (c->envCtr) {
                        c->modify |= MO_VOL; c->envVol = c->envGoal;
                        if (ch != 3) envDir = c->decay | 0;
                    } else goto sustain_start;
                } else c->envCtr = c->attack;
                break;
            }
        }
    step_done:
        c->envCtr--;
        if (prevC15 == 0) { prevC15--; goto step_repeat; }
    env_done:
        if (c->modify & MO_PIT) {
            if (ch != 4) *nr3 = (u8)c->freq; else *nr3 = (*nr3 & 8) | (u8)c->freq;
            c->n4 = (c->n4 & 0xC0) + (u8)(c->freq >> 8);
            *nr4 = c->n4;
        }
        if (c->modify & MO_VOL) {
            REG8(0x04000081) = (REG8(0x04000081) & ~c->panMask) | c->pan;
            if (ch == 3) {
                static const u8 v3[16] = { 0, 0, 0x60, 0x60, 0x60, 0x60, 0x40, 0x40, 0x40, 0x40, 0x80, 0x80, 0x80, 0x80, 0x20, 0x20 };
                *nr2 = v3[c->envVol & 15];
                if (c->n4 & 0x80) { *nr0 = 0x80; *nr4 = c->n4; c->n4 &= 0x7F; }
            } else {
                *nr2 = (envDir & 15) + (c->envVol << 4);
                *nr4 = c->n4 | 0x80;
                if (ch == 1 && !(*nr0 & 8)) *nr4 = c->n4 | 0x80;
            }
        }
        c->modify = 0;
        continue;
    off:
        cgb_off(ch);
        c->status = 0;
        c->modify = 0;
    }
}

/* ---------------------------------------------------------------- PCM mixer (per frame) */
/* the mixer runs as ARM code from IWRAM, as MP2000's does: from ROM in Thumb it overran the frame */
__attribute__((section(".iwram"), target("arm"), noinline, long_call)) static void mix_frame(void);
static void mix_frame(void)
{
    u32 n = S.spv;
    s8 *R = pcmBuf, *L = pcmBuf + BUFSZ;
    u32 off = 0;
    if (S.counter > 1) off = (S.period - (S.counter - 1)) * n;
    R += off; L += off;
    if (S.reverb) {
        s8 *R7 = (S.counter == 2) ? pcmBuf : R + n;
        s8 *L7 = R7 + BUFSZ;
        for (u32 i = 0; i < n; i++) {
            s32 a = (R[i] + L[i] + R7[i] + L7[i]) * S.reverb >> 9;
            if (a & 0x80) a++;
            S.mixR[i] = (s8)a; S.mixL[i] = (s8)a;
        }
    } else {
        for (u32 i = 0; i < n; i++) { S.mixR[i] = 0; S.mixL[i] = 0; }
    }
    for (int k = 0; k < cfg.maxChans; k++) {
        struct DsChan *c = &S.ds[k];
        if (!(c->status & SF_ON)) continue;
        u32 env = c->env;
        if (c->status & SF_START) {
            if (c->status & SF_STOP) { c->status = 0; continue; }
            c->status = ENV_ATTACK;
            c->pos = c->wav + 16;
            c->left = R32(c->wav + 12);
            c->frac = 0;
            env = 0;
            if (R8(c->wav + 3) & 0xC0) c->status |= SF_LOOP;
            goto attack;
        } else if (c->status & SF_IEC) {
            if (--c->echoLen == 0) { c->status = 0; continue; }
        } else if (c->status & SF_STOP) {
            env = env * c->release >> 8;
            if (env <= c->echoVol) {
                if (!c->echoVol) { c->status = 0; continue; }
                env = c->echoVol; c->status |= SF_IEC;
            }
        } else if ((c->status & SF_ENV) == ENV_DECAY) {
            env = env * c->decay >> 8;
            if (env <= c->sustain) {
                env = c->sustain;
                if (!env) {
                    if (!c->echoVol) { c->status = 0; continue; }
                    env = c->echoVol; c->status |= SF_IEC;
                } else c->status--;
            }
        } else if ((c->status & SF_ENV) == ENV_ATTACK) {
        attack:
            env += c->attack;
            if (env >= 0xFF) { env = 0xFF; c->status--; }
        }
        c->env = env;
        u32 e = (env * (cfg.masterVol + 1)) >> 4;
        s32 vr = (c->rVol * e) >> 8, vl = (c->lVol * e) >> 8;
        const s8 *base = (const s8 *)P(0);
        u32 pos = c->pos, left = c->left, frac = c->frac, step = c->step;
        u32 loopStart = R32(c->wav + 8), size = R32(c->wav + 12);
        for (u32 i = 0; i < n; i++) {
            s32 s = base[pos];
            if (frac) s += ((base[pos + 1] - s) * (s32)frac) >> 23;   /* linear interpolation */
            S.mixR[i] += (s * vr) >> 8;
            S.mixL[i] += (s * vl) >> 8;
            frac += step;
            u32 adv = frac >> 23; frac &= 0x7FFFFF;
            while (adv) {
                if (adv < left) { pos += adv; left -= adv; adv = 0; }
                else {
                    adv -= left;
                    if (c->status & SF_LOOP) { pos = c->wav + 16 + loopStart; left = size - loopStart; if (!left) { c->status = 0; goto chan_done; } }
                    else { c->status = 0; goto chan_done; }
                }
            }
        }
        c->pos = pos; c->left = left; c->frac = frac;
    chan_done:;
    }
    for (u32 i = 0; i < n; i++) {
        s32 r = S.mixR[i], l = S.mixL[i];
        R[i] = r > 127 ? 127 : r < -128 ? -128 : r;
        L[i] = l > 127 ? 127 : l < -128 ? -128 : l;
    }
}

/* ---------------------------------------------------------------- hardware */
static void dma_restart(void)
{
    REG16(0x040000C6) = 0x0400; REG16(0x040000D2) = 0x0400;
    REG32(0x040000BC) = (u32)pcmBuf;          REG32(0x040000C0) = 0x040000A0;
    REG32(0x040000C8) = (u32)(pcmBuf + BUFSZ); REG32(0x040000CC) = 0x040000A4;
    REG16(0x040000C6) = 0xB600; REG16(0x040000D2) = 0xB600;
}

static void mp2k_vsync(void)
{
    if (--S.counter == 0) { S.counter = S.period; dma_restart(); }
}

extern u32 __iwram_start[], __iwram_end[], __iwram_lma[];
static void mp2k_start(u32 n)
{
    for (u32 *d = __iwram_start, *s = __iwram_lma; d < __iwram_end; ) *d++ = *s++;
    u32 ime = REG16(0x04000208); REG16(0x04000208) = 0;
    S.active = 0;
    u8 *p = (u8 *)&S; for (unsigned i = 0; i < sizeof S; i++) p[i] = 0;
    for (unsigned i = 0; i < sizeof pcmBuf; i++) pcmBuf[i] = 0;
    REG16(0x040000C6) = 0; REG16(0x040000D2) = 0;                  /* DMA1/2 off */
    REG16(0x04000102) = 0; REG16(0x04000106) = 0;                  /* timers 0/1 off */
    REG16(0x04000084) = 0x80;                                      /* sound on */
    REG16(0x04000080) = 0x0077;                                    /* PSG L/R master 7, NR51 = 0 */
    REG16(0x04000082) = 0xA90E;                                    /* PSG 100%, A right, B left, full, reset */
    REG16(0x04000088) = (REG16(0x04000088) & 0x3FF) | (cfg.daBits << 14);
    REG8(0x04000063) = 8; REG8(0x04000069) = 8; REG8(0x04000079) = 8; REG8(0x04000070) = 0;
    S.cgb[0].panMask = 0x11; S.cgb[1].panMask = 0x22; S.cgb[2].panMask = 0x44; S.cgb[3].panMask = 0x88;
    S.spv = kSpv[cfg.freq - 1];
    S.period = BUFSZ / S.spv;
    S.counter = S.period;
    S.reverb = cfg.reverb;
    divFreq = ((1u << 24) / rateHz() + 1) >> 1;
    u32 h = R32(cfg.songTable + 8 * n);
    S.nTracks = R8(h); if (S.nTracks > MAXTRK) S.nTracks = MAXTRK;
    S.prio = R8(h + 2);
    if (R8(h + 3) & 0x80) S.reverb = R8(h + 3) & 0x7F;
    S.voicegroup = R32(h + 4);
    for (int i = 0; i < S.nTracks; i++) { S.trk[i].pc = R32(h + 8 + 4 * i); S.trk[i].flags = T_EXIST | T_START; }
    S.tempoD = 150; S.tempoI = 150;
    dma_restart();
    REG16(0x04000100) = (u16)(0x10000 - 280896 / S.spv);
    while (REG8(0x04000006) == 159) ;
    while (REG8(0x04000006) != 159) ;
    REG16(0x04000102) = 0x80;
    S.active = 1;
    REG16(0x04000208) = ime;
}

/* ---------------------------------------------------------------- hooks */
static void nat_play(u32 song)
{
    volatile u16 *c = (volatile u16 *)(NAT_WORK + 0x6BC);
    if (*c <= 0xFFFE) (*c)++;
    NAT_START(song, 0);
    c = (volatile u16 *)(NAT_WORK + 0x6BC);
    if (*c) (*c)--;
}

void hook_play_c(u32 song)
{
    if (song >= cfg.first && song - cfg.first < cfg.nSongs) {
        nat_play(0);                     /* the Natsume driver's own "stop": its song 0 */
        mp2k_start(song - cfg.first);
    } else {
        if (S.active) { S.active = 0; REG16(0x040000C6) = 0; REG16(0x040000D2) = 0; REG16(0x04000102) = 0; }
        nat_play(song);
    }
}

void hook_vblank_c(void)
{
    if (!S.active) { NAT_VSYNC(); NAT_MAIN(); return; }
    mp2k_vsync();
    if (!S.ended) seq_frame();
    cgb_frame();
    mix_frame();
}
