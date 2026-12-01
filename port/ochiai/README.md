# Sonic Pinball Party on the Ochiai driver (Magical Houshin style)

`mp2k2ochiai.py` arranges MP2000 songs for the GBA sound driver of Magical Houshin (Quintet/Koei, 2002). It is Quintet's driver, written by Masaya Hashimoto (credited with Magical Houshin's sound driver and the sound program of Super Robot Taisen A/R). "Ochiai" in the file names refers to composer Takako Ochiai, credited on every game that uses it. The same driver is used by Robot Poncots 2, Super Robot Taisen A/R/D/J, Blender Bros. and Doubutsu-jima no Chobigurumi (see "Quintet (\"Ochiai\") driver vs MP2000" in the main README). Sonic Pinball Party was chosen because it is the closest MP2000 game to this driver (`analysis/results_ochiai/`). All 49 songs are arranged. Nothing here contains game data. You need the Sonic Pinball Party GSF set and the Magical Houshin GSF library.

```
python3 port/ochiai/mp2k2ochiai.py <SPP set>/AGB-A3VE-USA.gsflib 0x080F9F74 <SPP set> <Magical Houshin set> <out_dir>
#   OCHIAI_STRATEGY_MAP=port/ochiai/spp_strategy.json   per-song PCM allocation strategy (see below)
python3 port/ochiai/compare_renders.py <SPP set> <out_dir> 45      # renders both, prints chroma / mel / level
```

| File | What it does |
|---|---|
| `ochiai_seq.py` | reader for the driver's sound archive, songs and track bytecode (full command reference in its docstring) |
| `ochiai_write.py` | track encoder: exact note/rest lengths (fewest pieces, dotted lengths and ties), song blobs |
| `ochiai_host.py` | builds a GSF set on the Magical Houshin rip: one archive per song in a gsflib, one boot stub per minigsf |
| `mp2k2ochiai.py` | the arranger |
| `spp_strategy.json` | the PCM allocation strategy chosen for each Sonic Pinball Party song |
| `compare_renders.py` | renders originals and arrangements and compares them (aligned chroma, log-mel, loudness) |

## The driver

* **Sound archive:** chunks of `[u32 size][data]`: BGM, SE, waves, macros 0, macros 1, samples 0, samples 1. The game registers it once (`0x08049104`). Samples are `[u32 size incl. header][u16 rate][int8 data]`. The driver registers at most 128 per bank, and BGM channels use bank 0.
* **Song:** `[u16 size][6 x u16 track offset]`. The six tracks are square 1, square 2, wave, noise, PCM A (FIFO A) and PCM B (FIFO B). Each FIFO plays one sample at its own timer rate; there is no software mixer.
* **Notes:** a byte's high nibble is the length (384 / {1,2,3,4,6,8,12,16,24,32,48,64,128} ticks). Its low nibble is the pitch class in the current octave, C (re-attack) or D (rest). `D1` adds a dot and `D4` ties. Frames = ticks × 37 / tempo.
* **Gotchas found the hard way:**
  * the volume envelope `D2` divides by its attack time, so 0 crashes the CPU;
  * a rest on a PCM track stops the sample;
  * PCM pitch-table entries 50–52 are broken (usable index 0–49, with 24 = the sample's own rate);
  * `E7 start end loop` (percent of the sample) is the only way to loop a sample.

## Host

Each minigsf replaces the Magical Houshin rip's boot code at `0x0800A660` (registers the game's resource 0 and plays song N). The new code registers that song's own archive and plays it. All archives sit back to back from `0x08800000` in `spp_ochiai.gsflib`, whose `_lib` is `AGB-AJOJ-JPN.gsflib`. A relocated copy of the game's own archive renders sample-identical to the original rip, which validates the method.

## What the arrangement keeps and what it changes

Kept from Sonic Pinball Party:
* notes, timing, tempo and loop points;
* the square duties and the 19 wave shapes;
* every DirectSound sample (at 10.5 kHz, loops unrolled and resampled so they land exactly on the driver's percent loop points, with the rate adjusted so pitch is unchanged);
* the levels: PCM through the driver's 50 % / 100 % step combined with gain baked into sample variants, so velocity × volume still comes through.

Changed to the Magical Houshin style:
* **Channel roles:**
  * squares stay squares, the wave stays the bass;
  * PCM B carries the drum kit;
  * the noise drums use Magical Houshin's own hat macros;
  * the strongest melodic PCM part gets PCM A.
* **One sample per FIFO:** PCM notes beyond that go to PCM B when no drum plays, then to free wave time (bass notes, on Magical Houshin's bass wave 3) or free square time, and are dropped otherwise. Of 27,057 melodic PCM notes:

  | Destination | Share |
  |---|---|
  | PCM A | 36 % |
  | PCM B | 10 % |
  | squares | 21 % |
  | wave | 3 % |
  | dropped | 31 % |

  Four allocation strategies (drums or lead first × energy or note-count scoring) were rendered for every song, and the closest to the original was kept.
* **The house echo:** a square note of an 8th or longer gives its last 16th to a copy two steps quieter, panned to alternating sides. PCM A does the same with a half-volume retrigger.
* **Hard L/R/C panning.** PCM B side hits (everything but kick and snare) follow Magical Houshin's centre, right, centre, left pattern.
* **Squares:** the duty "pluck" (`DE 02 02 01` style), a delayed vibrato (`DF 14 0E 03`), and envelopes that settle at 80 % or less.
* **Lo-fi PCM:** samples played high are stored decimated (2:1 up to 16:1, low-passed), keeping timer rates near 13 kHz or below as Quintet's own samples do.
* Every song is checked against the 128-sample limit. Only Neo Green Hill Zone (163 distinct samples) had to drop its 19 least-used ones.

## Results (first 45 s of every song against the original, aligned)

* **Closeness:** mean chroma similarity 0.867 (best Chu-Chu Rocket 0.948, lowest Burning Hearts 0.778), log-mel similarity 0.992, loudness +1.5 dB.
* **Style:** z-scored distance per feature group (same statistics as `analysis/`):

| Group | Arrangement to SPP | Arrangement to Ochiai games | SPP to Ochiai games |
|---|---|---|---|
| loudness & dynamics | 0.44 | **0.39** | 0.26 |
| spectrum & timbre | **0.27** | 0.57 | 0.41 |
| stereo image | 0.35 | **0.21** | 0.21 |
| rhythm & length | 0.66 | **0.60** | 0.35 |
| driver / hardware usage | 3.73 | **1.61** | 3.16 |

The timbre stays Sonic Pinball Party's. Loudness, stereo image, rhythm and hardware use move to the Ochiai driver: two FIFO timers, the wave always on, sparse noise, a 9.7 kHz median PCM rate (Ochiai games 8.1 kHz, SPP 10.5 kHz) and side/mid −12.9 dB (Ochiai games −15.7 dB, SPP −27.4 dB). No song crashes the driver; each was run for 45 s with the CPU checked every frame.

## Origins

* **Author:** the Super Robot Taisen A/R credits list *sound program* by Masaya Hashimoto (Quintet), with sound manager Ushio Ōtsuki and composers Akihiro Juichiya (ex-Konami) and Takako Ochiai. Quintet's staff list credits Hashimoto with Magical Houshin's sound driver. He co-founded Quintet as director and programmer of ActRaiser, Soul Blazer and ActRaiser 2.
* **Inherited data: one wave, from Konami's Game Boy driver.** A search of 1,627 GBS and 169 WonderSwan (WSR) sets found none of the driver's code tables: the note-length table (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 128), the noise drum macros and the square tuning table. Quintet made no Game Boy or WonderSwan games.
  * **The bass is Konami's.** Magical Houshin plays 1,129 of its 1,356 wave-channel notes on wave 3, at full volume: `88808fff 88808880 00080404 04040404`. That 16-byte wave is byte-identical to an entry of the wave table of Konami's 1990–92 Game Boy sound driver. It is found in *Double Dribble 5 on 5* (1991) and *Teenage Mutant Ninja Turtles II: Back from the Sewers* (1991); their songs play the neighbouring entries instead.
  * **Konami's own bass is a variant of it.** Konami's Game Boy games played a variant heavily: the same first 20 samples with a different tail, `88808fff 88808880 00080888 80008000`. It is in 15 Game Boy sets, including Motocross Maniacs (1989), Nemesis, Pop'n TwinBee, Operation C (32 % of its wave notes), Parodius, Castlevania II, Blades of Steel (42 %) and Castlevania Legends (1997). Similis's GBC Moorhuhn 2 and Katakis 3D carry it too.
  * **A Konami GBA game carries the whole set.** Waves 0–3 also appear, in the same order, in *SutaKomi: Star Communicator* (KCE Tokyo / Konami, July 2001), two months before the first Quintet-driver games. The bass is also in Robot Poncots 2, Super Robot Taisen A/R/D/J, Blender Bros., Chobigurumi and Duel Masters.
  * **A plausible carrier:** composer Akihiro Juichiya (ex-Konami) is credited on Super Robot Taisen A/R.
  * **The rest of the PSG instruments are Quintet's own.** The Game Boy check played up to four songs per set and logged every sound-register write.
    * *Waves:* of the 16 real wave shapes in the eight games, the generic ones are common on the Game Boy: squares, octave squares, the sawtooth and triangles. The distinctive ones occur in no GB or WonderSwan set, nor does any close match (nearest played waves 3–5 dB off in harmonic level): `11446699…` (in 10 of the games), `a6c841f1…`, `88880000888000888…`, `1122334455667789a9…` and the clipped triangles.
    * *Noise:* none of the multi-step noise macros (NR43 changing every frame, such as `4E 75`, `4E 35`, `01 03 05 07 14 16 24 26`, `3F 3F 34 34 27 27 17 17`) appears in any GB song; only single-setting hits match, and those are generic.
    * *Square pluck:* the duty switch (50 % for 2 frames, then 25 %) is used by 32 GB sets, most heavily Vicarious Visions' GBC games (Rescue Heroes, Polaris SnoCross, Spider-Man, Monsters, Inc.). Konami's Game Boy games barely use it (Parodius 18 notes, Operation C 4). It is a common technique rather than shared data.
  * **Limits:** the WonderSwan check is a byte search only (no WonderSwan set holds the bass in either nibble order); the sets were not played.
* **PSG behaviour:** per-frame sound-register snapshots of 4,153 songs, with 21 s of up to three songs per GBS set and 96 songs from the eight GBA games, compared on 24 features. The GBA driver stands out for:

  | Trait | This driver | Game Boy average |
  |---|---|---|
  | Square frames on a software envelope (fixed volume, hardware envelope off) | 91–93 % | 32 % |
  | Duty changes per second | 5 | 0.8 |
  | Noise-register steps per second (macro drums) | 23 | 5.5 |
  | Frames with a channel panned to one side | 45 % | 19 % |

  Only 35 of 1,288 Game Boy sets (2.7 %) combine software envelopes with duty switching. The densest group is Graphic Research's 1991–1994 games (5 of 13 sets: Xerd no Densetsu, Bakenou V3, Bakenou TV '94, Ippatsu Gyakuten DX Bakenou, GI King), followed by Koei's 1999 GBC Nobunaga no Yabou and Gakkyuu Ou Yamazaki. None of them shares any data with the GBA driver, so this is a likeness in technique, not a proven ancestor.
