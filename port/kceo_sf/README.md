# KCEO GM: a General MIDI soundfont from the KCE Osaka MP2000-variant games

## KCEO GM Soundfont: the best sound of all games for every preset (current)

One General MIDI soundfont of all ten games, made with the method of the GAX GM Soundfont (`gax/README.md`, last part): for each of the 128 programs and the drum keys 27-87 the best sound of any game. The soundfont itself, and every sample, stays out of this repository.

* `gm/sounds.py`: the 435 different sounds of the games (373 recordings, 29 pulse and 32 noise settings, the triangle wave) with the envelopes, pitch bends and pitches the songs use. `gm/roots.json` holds root notes set by hand.
* `gm/soundbank.py`: one soundfont per game from them, the source of the picks. Pitch slides of drums are in the samples.
* `gm/onefont.json`: the picks. Build: `python3 gax/gm/onefont.py <folder of soundbank.py> <out> port/kceo_sf/gm/onefont.json`.

**Choice.** Every sound was played at several keys and compared with 243 freely distributed General MIDI soundfonts, and then looked at; octaves, and semitones for drums, were tried around the pitch the games use. An instrument's own sound goes before a stand-in unless the stand-in is clearly closer. 66 programs and 23 drum keys have no usable sound of their own in any game and use the nearest one (marked `*` in the sound list).

**No vibrato is built in.** No preset has vibrato, tremolo or a pitch envelope of its own. The modulation wheel (CC 1) adds vibrato at 5.5 Hz, some 40 cents deep at full wheel.

**Effects made of game sounds.** The reverse cymbal is a crash played backwards. Bird, telephone, helicopter, guiros and bell tree are one hit of a game repeated at different pitches (`repeat` in the picks: seconds between hits, then the semitones).

**Checks on the finished font**
* File: no faults; all 128 programs and 61 drum keys sound.
* Tuning: 989 notes with a clear pitch, median error 2 cents, 99.6 % within 15 cents.
* Loudness against the reference fonts: every program within 1.5 dB, 97 % of the drum keys (the castanets are 4 dB quieter).
* 24 songs play without clipping or silence.
* Known limits: the pitch of Synth Brass 2 drifts by up to 16 cents in the recording, and the cuicas, tuba, shamisen, shanai and bagpipe are only roughly like the real ones.

## Version 2

Version 1 mapped every GM / GS / XG slot to the KCE Osaka instrument whose *rendered sound* was nearest to the
reference soundfonts' preset. It sounded wrong, for two reasons this version fixes:
- **the samples' octaves were wrong.** The catalogue put every sample at C4 (plus its pitch class) at its header
  rate, the MP2000 convention. These games do not follow it: their sequencer writes frequencies directly, and each
  sample sounds at its recorded pitch. Most pitched samples were one to four octaves off, so the GM presets played
  in the wrong octave;
- **audio-nearest is not what-it-is.** A preset should be played by the sound its name describes.

ISS 1 (nine pre-recorded streams, one per song) is left out.

### What changed

**True pitch** (`octave.py`, `pitchfix.py`). Each sample's octave comes from its own spectrum: the lowest clear peak
of its pitch class, the octave above when the odd harmonics of that peak are weak (a loop spanning two cycles, a
16' foundation), and the untiled recording, not the loop. The playback ratio itself (channel frequency / header rate)
was checked against the original audio, per game and per sample: synthesising the part from the transcript at
-24, -12, 0, +12, +24 semitones, 0 matches the game best every time. Of the 383 pitched samples, 277 moved: 36 by
-2 octaves, 39 by -1, 158 by +1, 27 by +2 and 17 by +3 or +4. The transcripts' PCM notes move with them.
The game MIDIs rendered with the new soundfont match the original audio far better than version 1's: chroma
correlation 0.79 against 0.49, log-spectrogram correlation 0.57 against 0.47 (30 songs, 3 per game).

The composers wrote notes as if every sample were C4 at its header rate. So layers that are unison or octave
doublings in their note numbers are, as heard, often two or three octaves apart: a low C2-recorded string layer under
a C5-recorded one. The game MIDIs keep what is heard.

**What each sound is** (`descriptors.py`, `labels2.py`, `sheets.py`, `data/labels_review.json`). The 374 distinct
sounds were labelled from physical descriptors at the pitch they are heard at:
- attack, the sample's own decay, loop steadiness (tremolo / chorus depth and rate);
- harmonic amplitudes, spectral slope, odd/even balance, inharmonicity, noise share;
- broadband shape for hits.

How the games use each sound (role, register, chords, note length, vibrato) also counts. 82 of the most used
sounds were reviewed by hand on spectrogram / waveform sheets.

| family | sounds |
| --- | --- |
| drums | 133 |
| voices, crowd, effects | 87 |
| strings | 28 |
| bass | 26 |
| choir / voice | 21 |
| brass | 17 |
| mallets | 15 |
| organ | 13 |
| keys | 11 |
| synth leads / pads | 7 |
| pipes | 6 |
| plucked | 5 |
| reeds | 5 |

**Description-based mapping** (`presets.py`, `match.py`). Every preset and drum key is described in words: what the
instrument is and how it must sound whatever a sample's bit depth, length or effects. Each description comes with an
ordered list of the sound labels that fit it. A slot takes the best-fitting sound on these grounds:
- label;
- articulation (held / decaying / short; a held preset needs a looped sample);
- brightness;
- the register the games play the sound in;
- how far the sample must be transposed;
- its noisiness.

Where the games have the same kind of sound recorded at different pitches, the slot is split into low / mid / high
key ranges (388 of the 908 melodic slots). Variations add layers (detuned copy, octave, "A+B" second voice). Drum
keys take hits the same way. Pitched families on a kit (toms, congas, bongos, timbales, agogos, wood blocks,
cuicas, triangles, whistles, guiros) share one sound tuned per key. The PSG (pulse duties, wave patterns, noise) is
part of the pool for the synth and chip slots. `map_v2.md` lists every slot's description and choice.

**The games' envelopes** (`adsr_pass.py`, `usage.py`, `build_v2.py`). The ADSR bytes of the mixer channels are
almost always 255. The real envelope is the per-frame volume the sequencer writes, read for every PCM note (and the
PSG's hardware envelope, simulated). It is fitted per instrument as:
- instant attack, hold;
- a dB-linear decay to a sustain level;
- the release after key-off.

It maps exactly onto SoundFont's envelope, with FluidSynth's 96 dB decay / release span. KCE Osaka cuts most notes
within a couple of frames of key-off (median 2 frames), so releases are short. Notes that really ring on get their
measured release.

**Closer arrangement patterns** (`patterns.py`, `patterns.md`), pooled over the ten games:

| part | pattern |
| --- | --- |
| drums | 87 % of drum notes are on the noise channel; the PCM plays kick, taiko and a few snares |
| bass | 82 % PCM (mostly synth basses), 15 % the wave channel |
| lead | PCM 52 %, pulse 39 % (the 50 % duty most of all), wave 9 % |
| harmony | PCM 40 %, pulse 37 %, wave 23 % |
| layering | PCM layers sit 1–3 octaves apart at true pitch; the PSG doubles at the octave (50 % pulse over the wave, an octave up, is the most common pair) |
| echo | PCM brass / strings echoed on a pulse channel 7–16 frames later (median 10) |
| arpeggios | on the 50 % pulse (and the wave channel), 1–2 frame steps |
| gates | lead and harmony legato; bass at ~0.85 of the time to its next note |
| vibrato | the PSG's is light (~10 cents, ~3 Hz, after ~8 frames) |

**Arranger v2** (`arrange_v2.py`, `batch_v2.py`) puts these rules into practice:
- bass and lead first on the 6 PCM voices;
- the lead doubled by the 50 % pulse an octave up, with the PSG vibrato;
- the lead echoed on pulse 1 when it is free;
- harmony overflowing to pulse 1, the wave channel and pulse 2, then into the fast pulse arpeggio;
- the measured gates;
- dry, on the 59.73 Hz frame grid.

**Results.** 249 of the 250 Roland files and 439 of the 440 Yamaha files were arranged and rendered. One Roland file
fails in the arranger, as in version 1, and one Yamaha file is not a MIDI file. Every sixth file is also rendered
as the original through ColomboGMGS2 and compared with its arrangement (chroma similarity):

| collection | v2 | v1 | unrelated baseline |
| --- | --- | --- | --- |
| Roland | 0.54 | 0.36 | 0.13 |
| Yamaha | 0.53 | 0.38 | 0.15 |

### Pipeline (v2, after the v1 steps up to `tune_all.py` and `adsr_pass.py`)

```sh
python3 port/kceo_sf/octave.py cat cat/sample_octave.json "International Superstar Soccer"
python3 port/kceo_sf/pitchfix.py trans cat "International Superstar Soccer"     # true pitch in catalogue + transcripts
python3 port/kceo_sf/usage.py trans cat/catalogue.json usage.json "International Superstar Soccer"
python3 port/kceo_sf/labels.py cat usage.json . "International Superstar Soccer"  # usage table + first guess
python3 port/kceo_sf/descriptors.py cat labels_auto.json descriptors.json
python3 port/kceo_sf/sheets.py cat labels_auto.json sheets labels.json descriptors.json   # review sheets
python3 port/kceo_sf/labels2.py labels_auto.json descriptors.json labels_review.json .   # -> labels.json
python3 port/kceo_sf/match.py . map_v2.json map_v2.md                            # slot_names.json from the references' layout
python3 port/kceo_sf/build_v2.py . map_v2.json v2                                # -> v2/KCEO_GM_v2.sf2 + KCEO_GM_v2.json
python3 port/kceo_sf/midi_games.py trans v2/KCEO_GM_v2.json v2/midi
python3 port/kceo_sf/patterns.py . patterns.json patterns.md
python3 port/kceo_sf/batch_v2.py <collection> <out> patterns.json v2/KCEO_GM_v2.sf2 . ColomboGMGS2.sf2 <label>
python3 port/kceo_sf/export_samples.py cat v2/samples .
```

| file | purpose |
| --- | --- |
| `octave.py` | each sample's octave from its spectrum |
| `pitchfix.py` | true root per sample; PCM notes moved to the pitch heard |
| `adsr_pass.py` | per-note mixer envelope bytes and volume traces |
| `usage.py` | per instrument: roles, chords, doubling, vibrato, fitted envelope, key-off tail |
| `labels.py`, `descriptors.py`, `labels2.py`, `sheets.py`, `review.py` | what each sound is |
| `presets.py` | the description of every GM / GS / XG preset, variation and drum key |
| `match.py` | description-based mapping with key splits and layers; `map_v2.md` |
| `build_v2.py` | the v2 soundfont: GM / GS / XG slots, kits, per-game banks and kits |
| `patterns.py` | the closer arrangement analysis |
| `arrange_v2.py`, `batch_v2.py` | the v2 arranger, rendering and zips |

The soundfont keeps version 1's layout for the game MIDIs:
- banks 101 and up hold each game's exact instruments (with the games' own envelopes and balance) at their GM
  program;
- bank 128, programs 101 and up, holds each game's kit, its hits on the GM keys their labels suit.

## Version 1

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
