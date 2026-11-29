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

See the table below (chroma similarity over the first 60 s against the original render, mean-centred
pitch-class profiles, with a shuffled baseline that only measures key agreement).
