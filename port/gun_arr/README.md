# Battle B-Daman and J-League Pocket arranged for Konami's GUN driver

These tools arrange the music of two MP2000-engine games for the GUN driver. GUN is the sound driver
of Konami's KCE Japan GBA games.

| source (MP2000 mixer) | host (GUN driver, 2002 version) | why this host |
| --- | --- | --- |
| *B-Densetsu! Battle B-Daman - Moero! B-Damashii!!* (Atlus 2004) | *Groove Adventure Rave - Hikari to Yami no Daikessen* (KCEJ 2002) | the GUN game whose tracks sit closest to Battle B-Daman's in the GUN-vs-MP2000 feature comparison (`gun/README.md`) |
| *J-League Pocket* (KCE Osaka 2001) | *Captain Tsubasa - Eikou no Kiseki* (KCEJ 2002) | Konami soccer to Konami soccer, from the same year and the same driver version as Rave; J-League Pocket also won the most nearest-neighbour votes from GUN tracks |

Every note is a GUN note, played by the host's own driver with the host's own samples and PSG. Nothing is
pre-rendered. Battle B-Daman's arrangement uses only Rave's instruments; J-League Pocket's uses only
Captain Tsubasa's.

Nothing here contains game data or audio. You need:
- JoshW's GSF sets of the two source games and the two hosts;
- `tools/gsf2wav` (`make -C tools`).

```sh
python3 port/gun_arr/audition.py ARVJ "<Rave GSF set>/" work     # measure the host's instruments -> data/ARVJ_inst.json
python3 port/gun_arr/build.py "<Battle B-Daman set>" ARVJ "<Rave set>/" out_bd "Battle B-Daman"
python3 port/gun_arr/tune.py "<Battle B-Daman set>" out_bd/work                 # optional: sample tuning from the audio,
python3 port/gun_arr/build.py ...                                                 #   then rebuild
python3 port/gun_arr/render.py out_bd "<Battle B-Daman set>"     # FLACs (intro + 2 loops + fade) and chroma scores
```

(For J-League Pocket, use `AKYJ` and the Captain Tsubasa set.)

| file | purpose |
| --- | --- |
| `gun.py` | GUN (2002) song reader / writer, table locator, GSF set builder |
| `capture.py` | note transcription of any MP2000-mixer game from the mixer's channel structs, plus exact loop finding |
| `audition.py` | host instrument measurement on the real driver: pitch, pitch class, chord samples, timbre, drum spectra |
| `tune.py` | per-sample pitch-class correction against the original audio |
| `arrange.py` | the arranger: sample matching, voice allocation, levels |
| `build.py`, `render.py` | the pipeline |
| `data/` | the measured host instrument tables |

## The GUN driver, 2002 version

Rave and Captain Tsubasa share the same driver build. It is older and simpler than Animal Yokochou's
(2006, see `gun/README.md`).

**Songs.** The song table holds 24 bytes per song: a u32 base pointer, then 10 u16 track offsets
relative to it.
- Tracks 0–3 are the PSG: pulse 1, pulse 2, wave, noise.
- Tracks 4–9 are DirectSound.
- The tables are found by code signature (`gun.locate`): Rave's songs are at `0x080ECB30` and its
  instruments at `0x08113D30`; Tsubasa's are at `0x0806F210` and `0x0809AA70`.

**Track stream.** A track is `wait (event wait)*`. A wait below `0xF0` is one byte of frames;
`0xFn xx` is a 12-bit count of frames. There is no tempo: a wait is a number of frames.

| event | meaning |
| --- | --- |
| `Av ii` | note on: volume v (0–15, linear), instrument ii at its own pitch |
| `Bv ii tt` | note on, transposed tt semitones (signed) |
| `Cv` | volume change |
| `Dv nn` | PSG note / legato pitch change: note nn sounds at MIDI 36 + nn |
| `Ex` | key off |
| `F1 x` / `F2 x` | vibrato depth / pitch bend (x − 0x40, 1/32 semitone) |
| `F3` | loop point: the track's offset is rebased here |
| `FD` | the track waits (silent) for the song to restart |
| `FE` | end of pass: every track restarts from its loop point |
| `FF` | end of song |

Bytes below `0x80` are ignored by this version: Rave's PSG tracks write `00 01` after their first note.

**Instruments.** An instrument is one sample (`u32 2048, length, loop start`, then signed 8-bit PCM) played
at its recorded pitch; `B` notes transpose it. So the host's palette is a list of pitched samples, chord
samples and drum hits. JoshW's rips zero all unused bytes, so an arrangement may use only what the host's
own songs use, which is also what makes it sound like that driver.

**Volume.** Measured on the driver, the volume nibble is linear for both DirectSound and PSG. A PSG note
at 15 is about 8 dB louder than a DirectSound sample at 15.

The writer round-trips every track of the hosts' songs byte for byte (`gun.reencode`).

**Sets.** Each set is a chain of four files:
- the host's lib;
- `gun_arr_ptr.gsflib`, which repoints the song-table literal in the driver;
- `gun_arr.gsflib`, which holds the new song table and the song data at `0x08800000`;
- one minigsf per song, which writes the song number where JoshW's own minigsfs do.

## Reading the sources

The two sources use MP2000 differently:
- Battle B-Daman sequences with MP2000 itself.
- J-League Pocket only uses MP2000's mixer. KCE Osaka's own sequencer writes the mixer channels directly,
  so all four MP2000 music players sit idle with no song header.

So both are transcribed the same way, from the mixer's state:
- `capture.py` follows the SoundInfo pointer at `0x03007FF0` (in EWRAM for Battle B-Daman).
- It reads all PCM and CGB channel structs every frame (`gsf2wav --probe`).
- It turns them into notes: start and stop flags, wave, playback rate, channel level and the envelope
  frame by frame.

**Pitch.** A PCM note's pitch comes from its playback rate against the sample header's rate, plus the
sample's own tuning measured by YIN on its PCM. All of J-League Pocket's samples carry the same header rate
(15768 Hz) and sound at whatever pitch they were recorded at; its most-used sample plays an A where the
rate says C. Without that correction the arrangement's chroma score halves. CGB notes use the channel's
MIDI key.

**J-League Pocket's PSG.** Its sequencer also writes the wave and noise channels itself. Its PSG voice
structs (0x6C bytes in IWRAM) begin with the channel's SOUNDCNT mask and the two register addresses they
write, so they are found by that pattern:
- `+0x33` is the note: pulse sounds at note + 36, wave at note + 24, through its table at `0x080626BC`.
- `+0x2A` is the volume.

Logging them per frame gives the wave-channel bass and the noise drums, which the mixer never sees.

**Sample tuning from the audio (`tune.py`).** Some samples defeat any pitch estimate from their PCM: pads
and chords are aperiodic, and some samples have a dominant harmonic. For each pitched sample, `tune.py`
scores its notes' pitch classes against the original render's chroma under each of the 12 shifts, summed
over every song that uses it. A clear winner is kept, except ±5: a part's notes also correlate with the
key a fourth or fifth away, so that shift is ambiguous. In J-League Pocket this fixes a pad (0x838ED70)
that sounded a tritone away from its transcription.

**Loops.** A loop is the shortest exact repeat of the onset sequence (sample and pitch, ±2 frames of
sequencer jitter). It is found on transcripts as long as JoshW's two-loop lengths, or 2.5× that for long
loops.

## The arrangement

- **PSG stays PSG.** Pulse 1 and 2 and the wave go to GUN tracks 0–2. Volume follows the source's CGB
  envelope step by step, since both drivers write the Game Boy envelope volume.
- **Drums and noise** go to the host's drum samples, chosen by spectrum (low/mid/high energy, centroid,
  decay). They are placed on tracks 4–5 first.
- **Pitched PCM parts** go to the host's melodic samples, chosen by:
  - timbre: harmonic profile, brightness, decay, harmonicity;
  - the register the host itself plays each sample in;
  - and played with `B` transposes.
- **Host samples.** Their pitches were measured on the driver, and their pitch class checked by chroma at
  four transposes. Rave's chord samples (strong third, aperiodic) and its unreliable low samples are not
  used for single lines.
- **Voices.** Every GUN track is monophonic, so notes are allocated one by one. A line keeps its track;
  overflow borrows another DirectSound track, or a free pulse track for a sustained line.
- **Levels** are absolute: source channel level × envelope × sample RMS, over the host sample's RMS (both
  8-bit PCM). Volume changes (`C`) follow the envelope. One per-song gain keeps the loudest notes within 15
  and scales everything together, so the source's PCM/PSG balance is kept.
- **Timing** is frame-exact: both engines tick once per frame. The loop restarts on the source's loop
  frame (`F3` on every track, `FE` on the lowest track). Jingles end with `FF`.

## Results

Chroma similarity is measured over the first 60 s against the original render, using mean-centred
pitch-class profiles. The shuffled baseline only measures key agreement.

The two J-League tracks that score near zero are another kind of material:
- Track 16 is a single long sample, apparently a voice or effect clip, and has no musical parts.
- Track 44 likewise plays samples outside the music bank (`0x0855xxxx`).

No host instrument can stand in for these.

### Battle B-Daman on Groove Adventure Rave

| song | loop (s) | similarity | baseline | level vs original (dB) |
| --- | --- | --- | --- | --- |
| BGM #01 | 10.012 | 0.66 | 0.25 | -0.4 |
| BGM #02 | 57.628 | 0.57 | 0.20 | -3.9 |
| BGM #03 | 42.61 | 0.63 | 0.16 | -1.6 |
| BGM #04 | 49.96 | 0.48 | 0.18 | +0.2 |
| BGM #05 | – | 0.65 | 0.21 | +0.1 |
| BGM #06 | 42.627 | 0.78 | 0.12 | +0.2 |
| BGM #07 | 62.082 | 0.78 | 0.10 | +0.4 |
| BGM #08 | 55.753 | 0.69 | 0.09 | -1.8 |
| BGM #09 | 58.415 | 0.72 | 0.22 | -2.3 |
| BGM #10 | 52.572 | 0.67 | 0.09 | -2.6 |
| BGM #11 | 46.21 | 0.69 | 0.10 | +3.0 |
| BGM #12 | 56.473 | 0.76 | 0.09 | -2.5 |
| BGM #13 | 60.24 | 0.57 | 0.02 | -2.6 |
| BGM #14 | 77.469 | 0.71 | 0.21 | -1.3 |
| BGM #15 | 34.423 | 0.83 | 0.25 | +0.8 |
| Jingle #01 | – | 0.43 | 0.06 | -1.0 |
| Jingle #02 | – | 0.61 | 0.20 | +4.5 |
| Jingle #03 | – | 0.60 | 0.35 | +0.2 |
| Jingle #04 | – | 0.39 | 0.15 | -0.5 |
| Jingle #05 | – | 0.45 | 0.23 | -0.1 |
| Jingle #06 | – | 0.12 | 0.00 | +0.0 |
| Jingle #07 | – | 0.68 | 0.55 | -1.7 |
| Jingle #08 | – | 0.48 | 0.32 | +0.1 |
| Jingle #09 | – | 0.65 | 0.22 | +0.2 |
| Jingle #10 | – | 0.75 | 0.17 | +1.7 |
| **mean** | | **0.613** | 0.181 | |

### J-League Pocket on Captain Tsubasa

| song | loop (s) | similarity | baseline | level vs original (dB) |
| --- | --- | --- | --- | --- |
| Track 16 | 43.598 | 0.01 | 0.01 | -22.4 |
| Track 17 | 70.838 | 0.58 | 0.23 | -0.9 |
| Track 18 | 50.345 | 0.39 | 0.05 | -2.5 |
| Track 19 | 104.893 | 0.42 | 0.11 | -2.3 |
| Track 20 | 73.417 | 0.56 | 0.09 | -4.6 |
| Track 21 | 57.411 | 0.55 | 0.28 | +0.8 |
| Track 22 | 64.61 | 0.32 | 0.18 | -2.9 |
| Track 23 | 30.405 | 0.35 | 0.22 | +0.3 |
| Track 24 | 17.379 | 0.42 | 0.14 | +0.1 |
| Track 25 | 33.318 | 0.49 | 0.18 | -1.1 |
| Track 26 | 33.318 | 0.49 | 0.20 | -1.0 |
| Track 27 | 6.379 | 0.21 | 0.14 | -5.5 |
| Track 28 | 51.4 | 0.58 | 0.22 | -1.9 |
| Track 29 | – | 0.43 | 0.13 | -2.6 |
| Track 30 | 46.595 | 0.52 | 0.12 | -0.5 |
| Track 31 | 22.117 | 0.56 | 0.11 | -5.1 |
| Track 32 | 18.517 | 0.68 | -0.05 | -0.8 |
| Track 33 | 62.936 | 0.55 | 0.14 | -7.4 |
| Track 34 | 39.329 | 0.63 | 0.26 | -2.7 |
| Track 35 | 22.469 | 0.29 | 0.15 | -6.0 |
| Track 36 | 66.753 | 0.48 | 0.16 | -5.6 |
| Track 37 | 50.329 | 0.26 | 0.10 | -4.4 |
| Track 38 | 69.918 | 0.78 | 0.35 | -2.3 |
| Track 39 | 41.79 | 0.39 | 0.03 | -7.3 |
| Track 40 | 14.968 | 0.48 | 0.07 | -8.1 |
| Track 41 | – | 0.68 | 0.39 | +0.2 |
| Track 42 | 49.726 | 0.64 | 0.15 | -7.7 |
| Track 43 | 50.329 | 0.40 | 0.23 | -5.6 |
| Track 44 | – | 0.15 | 0.07 | -14.4 |
| **mean** | | **0.459** | 0.155 | |
