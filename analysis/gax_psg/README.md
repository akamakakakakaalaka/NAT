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
| Render a showcase song (game engine for PCM, Python GB APU for PSG) | `showcase.py` | FLACs + JSON |
| Chroma / envelope comparison of two renders | `chk.py` | (stdout) |

`report_data.json` is the per-game table behind the report page
(`report_tpl.html`).

Notes:
- GAX 1.99/2.x samples are signed 8-bit; GAX 3 samples are unsigned.
- A sample is "pulse" when it is periodic (autocorrelation > 0.85) and one cycle
  correlates ≥ 0.93 with a GB pulse wave at duty 12.5/25/50/75 %.
- `showcase.py` needs `tools/gsf2wav` built and `port/hachi_mp2k/build.py`.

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
