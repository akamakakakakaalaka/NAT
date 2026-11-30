# KCEO GM: a General MIDI soundfont from the KCE Osaka MP2000-variant games

This takes the music of the 11 games that run KCE Osaka's MP2000 variant (`port/kceo_rip`) and turns it into:
- a GM soundfont built from those games' own instruments: every PCM sample their music uses, plus the Game
  Boy PSG as the hardware makes it;
- MIDI files of all 896 of their songs, written for that soundfont;
- arrangements of the Roland and Yamaha GS/XG demo MIDIs in the way these games arrange their music, rendered
  with FluidSynth.

The two reference soundfonts, ColomboGMGS2 and Bill90's SoundFont, guide the GM/GS/XG mapping. Every slot they
define gets the KCE Osaka instrument whose rendered sound is nearest to theirs.

Nothing here contains game data, samples or audio. You need:
- JoshW's GSF sets of the 11 games;
- the two reference soundfonts;
- `tools/gsf2wav` and FluidSynth.

## Pipeline

```sh
python3 port/kceo_sf/transcribe_all.py trans kceo "<set dir>" ...   # every song: mixer channels + PSG registers per frame
python3 port/kceo_sf/repsg.py trans                                  # (PSG from the registers, for older transcripts)
python3 port/kceo_sf/catalogue.py trans cat                          # every instrument + how the games use it
python3 port/kceo_sf/tune_all.py trans cat/sample_shift.json         # pitch-class check against the original audio
python3 port/kceo_sf/analyze.py trans cat/catalogue.json analysis.json analysis.md   # channel-level arrangement patterns
python3 port/kceo_sf/reffeat.py ColomboGMGS2.sf2 ref_colombo.json   # reference timbres (FluidSynth renders)
python3 port/kceo_sf/reffeat.py "Bill90's SoundFont.sf2" ref_bill.json
python3 port/kceo_sf/build_sf2.py cat ref_colombo.json ref_bill.json sf      # -> sf/KCEO_GM.sf2 + KCEO_GM.json
python3 port/kceo_sf/midi_games.py trans sf/KCEO_GM.json midi        # the games' songs as MIDI
python3 port/kceo_sf/batch_arrange.py <collection> out analysis.json sf/KCEO_GM.sf2 sf/KCEO_GM.json ColomboGMGS2.sf2 <label>
python3 port/kceo_sf/export_samples.py cat samples                   # every sample as WAV + index.csv
```

| file | purpose |
| --- | --- |
| `transcribe_all.py` | transcription of every listed and unlisted song (`port/gun_arr/capture.py`) |
| `repsg.py` | PSG notes from the sound registers (`capture.psg_from_registers`) |
| `catalogue.py` | the instruments: PCM samples, pulse duty + hardware envelope, wave patterns, noise settings |
| `tune_all.py` | per-sample pitch-class correction against the original renders |
| `analyze.py` | channel-level arrangement patterns: roles per channel type, voices, palette, tempo, pan |
| `reffeat.py` | timbre features of every reference preset (FluidSynth renders) |
| `instruments.py` | SF2 instruments: samples, PSG synthesis, envelopes |
| `sf2.py` | SoundFont 2 reader and writer |
| `build_sf2.py` | mapping onto the GM/GS/XG slots, levels, per-game banks and kits |
| `midi_games.py` | the games' songs as MIDI files for the soundfont |
| `arrange_midi.py`, `batch_arrange.py` | KCE Osaka-style arrangement of GM/GS/XG files, rendering, scoring |
| `export_samples.py` | the samples as WAV |

## Reading the games

**PCM.** The games mix PCM with MP2000's mixer but sequence it with their own code. So notes come from the
mixer's channel structs, read every frame:
- start and stop;
- sample, playback rate, left/right level;
- the per-frame envelope;
- the full frequency trace.

**PSG.** The games write the PSG registers themselves. Their PSG voice structs exist in four layouts (0x6C,
0x74, 0x7C and 0x84 bytes), so the PSG is read from the registers instead, every frame (mGBA reads the
frequency registers back too):
- pulse frequency, volume, duty and hardware envelope;
- wave frequency and volume code;
- noise settings and envelope;
- the channel-on bits.

The wave pattern number comes from the voice struct: +0x1F in the 0x6C/0x7C layouts and +0x23 in the 0x84
layout, read from each game's wave-loader code. The 0x74 layout (J-League Pocket 2) uses +0x1F as an
assumption, with pattern 0 when the value is not a table entry. The 16-byte patterns are the engine's own
table, shared by every game; zeroed entries are filled from the other games.

**Mixers** (from each game's SoundInfo):

| game | mixer rate | PCM voices |
| --- | --- | --- |
| J-League Pocket | 15768 Hz | 6 |
| J-League Pocket 2, Pawa Poke Dash, Power Pro-kun Pocket 1&2, 6, 7 | 21024 Hz | 6–7 |
| ISS Advance | 18157 Hz | 8 |
| Power Pro-kun Pocket 3, 4, 5 | 26758 Hz | 6–7 |
| ISS (all pre-recorded streams) | 42048 Hz | 6 |

Each game's PCM instruments get a low-pass at 0.45 × its mixer rate. Nothing above that survives the mixer.

**Tuning.** All of J-League Pocket's samples carry one header rate and sound at their recorded pitch. So each
sample's tuning is measured from its PCM (YIN), then checked against the original audio (`tune_all.py`): the
sample's notes are scored against the original render's chroma under each of the 12 shifts. 47 of 360 pitched
samples were corrected.

## Arrangement patterns

Share of each role's note time, by channel type (`analysis.md`; ISS has no sequenced music, only streams):

| game | voices (median / max) | drums | bass | lead | harmony |
| --- | --- | --- | --- | --- | --- |
| J-League Pocket | 6 / 8 | PCM 57 %, noise 43 % | PCM 70 %, wave 30 % | PCM 69 %, wave 21 % | PCM 77 %, wave 19 % |
| J-League Pocket 2 | 7 / 8 | PCM 76 %, noise 24 % | PCM 70 %, wave 30 % | pulse 50 %, PCM 40 % | PCM 71 %, pulse 17 % |
| ISS Advance | 2 / 6 | PCM 100 % | PCM 74 %, pulse 19 % | pulse 84 % | pulse 39 %, PCM 31 %, wave 30 % |
| Pawa Poke Dash | 8 / 8 | noise 83 % | PCM 85 % | pulse 61 %, PCM 22 % | PCM 55 %, pulse 28 % |
| Power Pro-kun Pocket 1&2 | 8 / 8 | PCM 61 %, noise 39 % | PCM 83 %, wave 12 % | pulse 67 %, wave 21 % | PCM 54 %, pulse 30 % |
| Power Pro-kun Pocket 3 | 4 / 8 | noise 81 % | PCM 65 %, wave 19 % | pulse 46 %, PCM 38 % | PCM 51 %, pulse 30 % |
| Power Pro-kun Pocket 4 | 8 / 8 | noise 64 % | PCM 76 %, wave 20 % | pulse 46 %, PCM 45 % | PCM 55 %, pulse 31 % |
| Power Pro-kun Pocket 5 | 8 / 8 | PCM 50 %, noise 50 % | PCM 78 %, wave 22 % | pulse 73 % | PCM 58 %, pulse 26 % |
| Power Pro-kun Pocket 6 | 8 / 8 | noise 54 % | PCM 86 % | pulse 53 %, wave 29 % | PCM 55 %, pulse 30 % |
| Power Pro-kun Pocket 7 | 8 / 9 | noise 57 % | PCM 83 %, wave 13 % | pulse 76 % | PCM 57 %, pulse 24 % |

So the house style is:
- drums are PCM kick and snare with noise hats;
- bass is PCM, with the wave channel taking a fifth to a third of it;
- the lead is a pulse channel;
- harmony is PCM with a pulse counter-line;
- about a fifth to a third of the notes are panned.

## The soundfont

**Instruments.** 824 instruments:
- 599 PCM samples;
- 123 pulse variants (duty × hardware envelope);
- 92 noise settings;
- 10 wave patterns.

**Samples.** PCM plays at its own rate, tuning and loop. The PSG is synthesised as the hardware makes it:
- pulse: single cycles at 12.5 / 25 / 50 / 75 % duty;
- wave: the 4-bit wave patterns, held step by step;
- noise: the 15-bit or 7-bit LFSR at each NR43 setting.

The Game Boy hardware envelope (a volume step every n/64 s) becomes the SF2 decay.

**Envelopes.** Each PCM instrument's envelope is the median per-frame envelope the games give it.

**Mapping.** Every melodic slot of ColomboGMGS2 and Bill90's SoundFont gets an instrument, 908 in all: bank 0,
the GS variation banks and the XG banks. To choose it:
- both references' presets were rendered with FluidSynth at C2, C4 and C6;
- every KCE Osaka instrument was rendered the same way, and the nearest by timbre wins (harmonic profile,
  brightness, attack / decay / sustain, harmonicity, flatness);
- the register the games play an instrument in must suit the program (bass programs get the low ones);
- the PSG only goes to the synth families;
- streams never take a slot;
- reuse costs a little, so close alternatives spread out (70 different instruments fill bank 0).

**Drum kits.** Every kit of the references (54) gets each note mapped to the nearest KCE Osaka hit by spectrum.

**Levels.** Bank-0, GS and XG presets are matched in loudness to the reference preset they replace.

**Per-game banks.** Each game's own instruments sit at their best GM program in banks 101 and up, 439 slots,
at the games' own balance. Each game's drum kit is at bank 128, program 101–111. A GS synth without these banks
falls back to the GM program.

## Game MIDIs

One file per song, 896 in all:
- **Timing:** one tick = one GBA frame (the tempo meta comes from the beat found in the onsets).
- **Instruments:** every part plays its exact instrument from its game's bank; the drums use the game's kit on
  channel 10.
- **Expression:** velocity comes from the game's channel level × envelope, pan from left/right, and pitch bend
  (range ±12) from the frequency traces.
- **Loops:** `loopStart` / `loopEnd` markers and CC111.

Rendered with FluidSynth and scored against the original over 60 s (chroma similarity / shuffled baseline):

| song | similarity | baseline | why |
| --- | --- | --- | --- |
| J-League Pocket 2 track 7 | 0.94 | 0.29 | PCM-led: near-identical |
| ISS Advance track 3 | 0.67 | 0.08 | |
| J-League Pocket track 2 | 0.66 | 0.22 | |
| Power Pro-kun Pocket 4 track 10 | 0.60 | 0.10 | |
| Power Pro-kun Pocket 7 track 12 | 0.56 | 0.21 | |
| Power Pro-kun Pocket 3 track 8 | 0.44 | 0.18 | |
| Pawa Poke Dash track 5 | 0.37 | 0.13 | PSG-heavy |

The PCM parts reproduce closely. The PSG-heavy songs score lower: per-part checks against the original audio
show the notes are right, so what differs is how the PSG is shaped. The register volume and the modelled
hardware envelope stand in for the engine's per-frame volume rewrites and stereo switching.

## Arranging GM / GS / XG files the KCE Osaka way

`arrange_midi.py` applies the measured patterns:
- **Voices:** at most 6 PCM voices by role priority (drums > bass > lead > harmony).
- **PSG:** the lead goes to pulse 1 when the games mostly give leads to the pulse; harmony overflows to pulse 2,
  then the wave channel; bass overflows to the wave channel; what has no voice is dropped or steals from a
  lower-priority voice.
- **Time:** every event on the engines' 59.73 Hz frame grid.
- **Mix:** no reverb or chorus; pan width as in the games; velocities scaled to the games' range.
- **Sounds:** GS/XG bank selects resolve on the soundfont's slots; PSG parts use the games' most used PSG
  presets; drum parts use the kits.

`batch_arrange.py` does whole collections, renders them with FluidSynth, and scores every sixth file against
the original MIDI rendered through ColomboGMGS2.

### Results on the Roland and Yamaha collections

| collection | files | arranged and rendered | vs. original through ColomboGMGS2 (every 6th file) |
| --- | --- | --- | --- |
| Roland (SC-55 / 88 / 88Pro / 8820 / 8850, GS songs, phrases) | 250 | 249 (one file does not parse) | similarity 0.36, baseline 0.09 |
| Yamaha (PSR / XG demos, by composer and category) | 440 | 439 (one file is not a MIDI file) | similarity 0.38, baseline 0.11 |

That is 22.4 hours, FluidSynth at 32 kHz. None of the renders is silent or cut short; 6 reach 0 dBFS.

The similarity is moderate, as intended:
- the arrangements give up voices to the games' budget (on a dense SC-88Pro file, about 10 % of the notes,
  with another 14 % moved to the PSG);
- they play the games' sounds rather than Roland's or Yamaha's.
