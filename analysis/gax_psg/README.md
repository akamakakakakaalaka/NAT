# GAX with a PSG bank (hypothetical)

What if Shin'en's GAX engine had a Game Boy PSG bank (two squares and a noise
channel) whose instrument settings came from Shin'en's GHX tracker, and that
bank grew with each GAX version? These scripts measure every readable GAX game
to see which parts would move to the PSG and what that frees up.

No ROM data, samples or audio are stored here. The scripts read GSF sets from
a working folder (`GAX_SP`, default `./work`) with subfolders `gaxrom/sets`,
`gaxrom/fix`, `gax/sets2` and `gaxsim/jw`.

## Pipeline

| Step | Script | Output |
|---|---|---|
| Index libs, read engine version strings | `index.py` | `index.json` |
| Parse songs, instruments, samples, timelines (GAX 1.99 to 3.05) | `extract.py` | `games/*.pkl`, `extract.json` |
| Classify each sample: pulse (with duty), noise or PCM | `classify.py` | (library) |
| Per-song voice-time on 2 squares + 1 noise, with spill back to PCM | `analyze.py` | `analysis.json` |
| Dedupe ports, assign era | `era.py` (+ `meta.json`) | `analysis_dedup.json`, `era_summary.json` |
| (first version) PSG half on a Python GB APU model | `showcase.py` | FLACs + JSON |
| Render a showcase song: game engine for PCM, the real GHX driver for PSG | `showcase2.py` (+ `ghxbank.py`) | FLACs + JSON |
| Chroma / envelope comparison of two renders | `chk.py` | (stdout) |

`report_data.json` is the per-game table behind the report page
(`report_tpl.html`).

Notes:
- GAX 1.99/2.x samples are signed 8-bit; GAX 3 samples are unsigned.
- A sample is "pulse" when it is periodic (autocorrelation > 0.85) and one cycle
  correlates ≥ 0.93 with a GB pulse wave at duty 12.5/25/50/75 %.
- `showcase2.py` needs `tools/gsf2wav` and `tools/gbs2wav` built, and the Spider-Man 2: The Sinister Six GBS
  (`GHX_HOST`, default `./sm2.gbs`). The GBS it writes holds that game's driver, so it is not shared.

## Eras

| Era | GAX | Years | Bank features |
|---|---|---|---|
| A | 1.99–2.0x | 2001–02 | GHX squares/noise, linear NR12-style decay, octave blip, vibrato, echo |
| B | 2.1x–2.3 | 2002 | + GAX envelope points drive PSG volume |
| C | 3.0–3.03 | 2002–03 | + 12.5 % duty attack |
| D | 3.05–3.05B | 2004–07 | + echo panned right |

## Results (117 games, 1,776 songs)

| Era | Games | Chip-like instruments | Median moved voice-time | PCM voices before → after |
|---|---|---|---|---|
| A | 16 | 19.2 % | 11.2 % | 4.25 → 3.69 |
| B | 13 | 12.4 % | 9.1 % | 4.23 → 3.77 |
| C | 22 | 9.1 % | 5.9 % | 4.95 → 4.55 |
| D | 66 | 5.1 % | 5.3 % | 5.37 → 5.04 |

Overall the median game would play 6.6 % of its voice-time on the PSG bank, and
3.2 MB of 33 MB of samples would no longer be needed. Showcase PSG parts match
the original parts with chroma correlation 0.78–0.95.

## The PSG bank as real GHX data (`ghxbank.py`)

The first showcases used a Python model of the GB APU and sounded wrong: the parts' fine tuning was
lost (many GAX parts sit a quarter-tone off equal temperament), note envelopes were read from the
wrong frames, and the echo doubled short notes. The PSG half is now real GHX data played by the GHX
Ver.01206t driver from Spider-Man 2 (GBC):

- **Instrument header:** step count, step speed (bit 7 = vibrato follows), NR12/NR42 envelope, then
  vibrato delay and depth-row/speed (the driver's table at 0x539F, 16 entries per row, ±1..±9 units).
- **Macro steps (3 bytes):** note (0 = keep, 1-based offset, bit 6 = absolute) and two commands:
  `0x0n` step speed, `0x4v` volume v with retrigger, `0x8n` loop back n steps, `0xCd` duty d (duty 3 is
  not settable, so 75 % plays as 25 %). Noise steps take absolute indices into the NR43 table at 0x5381.
- **Rows:** note, instrument plus 2-bit attenuation (×1, ½, ¼, 1/16), effect `yF` = speed.

Per moved part, the converter measures from the game's own render of that part: the engine latency,
the pitch (CQT energy at the predicted fundamentals, 0.1-semitone grid; the driver's note table gets
the fine-tune offset) and the level curve. It then fits the instrument (hardware envelope; volume
macro from era B; duty attack and noise brightness steps from era C; NR51 stereo in era D). A pulse
part below the squares' 64 Hz floor becomes a GHX pitch-drop kick. Each PSG channel group is levelled
to the original parts it replaces.

| Era | Song | Pitch match (chroma) | Envelope match | Level orig / hybrid dB |
|---|---|---|---|---|
| A | M&M's Blast! "prehistoric" | 0.92 | 0.67 | −14.9 / −13.7 |
| B | Pinky and the Brain "Lab" | 0.96 | 0.65 | −19.2 / −19.2 |
| C | Crash Nitro Kart "17 Electron Avenue" | 0.90 | 0.53 | −25.2 / −25.1 |
| D | Crash Purple "14 Tech Deflect" | 0.95 | 0.73 | −23.3 / −23.3 |
