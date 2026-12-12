# GHX kept inside GAX, 2001–2006 (what-if)

In this alternate history, Iridion moves from the Game Boy Color to the GBA and keeps its GHX PSG
tracker. The PSG part then evolves alongside every GAX version up to 3.05B in 2006 ("GHX-A").

## 1. What the real GHX did, 1999–2001

Ten GHX builds were found in 26 GBC games, and the version string of each is its build date.
`survey/` holds the per-build features, the code diffs and the playback measurements
(`behav_summary.json`: notes/s, vibrato, arpeggio, duty and volume per note, noise steps per hit,
wave RAM rewrites, panning).

| Build | Date | Change |
|---|---|---|
| v0920 / v0926 | 1999-09 | Core already complete: pulse and noise macros, volume retrigger, 2-bit attenuation, vibrato table, wave synth sliding a 16-byte window through ROM |
| v1026 | 1999-10 | Cut-down build with no wave channel |
| v2.0207 | 2000-02 | RAM moved; a random-number/SFX routine was dropped |
| v00218 | 2000-02 | NR50 master fade, stop/mute-all, timer-mode interrupt save, extended duty command (3 = keep, plus a 4-bit parameter) |
| Ver.00316 | 2000-03 | Vicarious Visions branch: timer-interrupt PCM on the wave channel |
| Ver.00530 | 2000-05 | The two lines merge |
| Ver.01018 | 2000-10 | PCM mode gains NR51 panning; every song pans |
| Ver.01206t | 2000-12 | Interrupt-mask safeguards. This is the build current when Iridion 3D shipped |
| Ver.10423t | 2001-04 | Only the version string changes |

Trends through the builds:
- Panning goes from no songs to 32–100 % of songs.
- Noise steps per hit rise from about 4 to 10–31.
- The wave channel gets busier.
- No build ever writes NR10 (sweep).

## 2. GHX-A revisions (projection)

| Rev | GAX | Year | Added |
|---|---|---|---|
| 1.0 | 1.99 | 2001 | ARM port of Ver.01206t, data unchanged; wave RAM goes through the bank select |
| 1.1 | 2.01–2.02 | 2001 | Per-instrument pan, plus a pan step command (the duty command's spare nibble); the engine owns NR51 |
| 1.2 | 2.11 | 2002 | Per-instrument 7-bit noise |
| 1.3 | 2.2–2.3 | 2002 | Two wave banks (write the idle bank, then flip); 75 % wave attenuation; per-song NR50 and PSG/DMA ratio |
| 2.0 | 3.0–3.01 | 2003 | Square-1 hardware sweep; pitch slide |
| 2.1 | 3.03 | 2003 | 64-point waves across both banks |
| 2.2 | 3.05 | 2004 | Engine echo on the idle square |
| 2.3 | 3.05A | 2005 | Wave volume step at 75 % |
| 2.4 | 3.05B | 2006 | Echo from the opposite stereo side |

## 3. Files

| File | What it does |
|---|---|
| `ghxcore.py` | GHX Ver.01206t re-implemented from the disassembly of the driver (no source code used). It emits per-frame GB register writes |
| `verify_core.py` | Compares the core with the real driver running in `tools/gbs2wav --regs` |
| `gba.py` | Maps GB sound registers to GBA addresses and writes the `--inject` stream |
| `ghxa.py` | GHX-A revisions 1.0–2.4 on top of the core |
| `wclass.py` | Finds GAX samples that survive as a 32- or 64-point wave table |
| `analyze4.py` | Four-channel corpus analysis; results are in `summary4.json` |
| `showcase3.py` | Moves a song's PSG-like samples into GHX-A data and plays them on the GBA PSG next to the game's own GAX (`tools/gsf2wav --inject`) |
| `build_page.py`, `tpl3.html` | Report page |
| `report_data.json` | All numbers behind the page |

`gsf2wav --inject FILE` reads 6-byte records (u32 frame, u8 I/O offset, u8 value). Each record is
applied before its frame runs. 0x80 and 0x81 are re-asserted every frame. Offset 0x82 carries the
PSG ratio in bits 0–1, and bit 2 halves both DirectSound FIFOs.

## 4. Verification

- `ghxcore` produces register writes identical to the real driver for all 9 Spider-Man 2 songs and
  6 generated banks (3595 frames).
- GHX-A 1.0 is identical to the ported core for all 9 songs.
- An inject test (Spider-Man 2 song 1 played through the GBA PSG inside a GAX render, compared with
  gbs2wav) gave chroma 0.976 and a level within 0.6 dB.

## 5. Corpus (117 games)

| Configuration | Voice time on PSG | Songs that fit |
|---|---|---|
| Wave channel added | 11.1 % (2.6 points of it on wave) | 84 % |
| Pulse + noise only | 8.5 % | 93 % |

The wave channel puts parts on PSG in 47 games and frees 3.95 MB of sample ROM (3.31 MB without
it). 64-point tables add only 2 samples; 134 already fit in 32 points.

## 6. Showcases

There is one song per revision: see `report_data.json` → `showcase_raw` for every measurement.

Levels are balanced in three steps:
1. In the data.
2. In NR50 and the PSG ratio.
3. Where the PSG is still short, by halving the DirectSound FIFOs and lowering the GAX music
   volume.

Wave parts quieter than the 25 % hardware step use a table stored at a smaller swing.

No audio, GSF, GBS or ROM data is in this repository.
