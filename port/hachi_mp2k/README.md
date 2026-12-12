# Hachiemon with a native MP2000 player

This folder adds a clean-room MP2000 (m4a / "Sappy") sequencer and mixer to **Hachiemon**'s Natsume
sound driver. A Hachiemon GSF can then play any MP2000 game's songs directly from that game's own
song data, with no conversion step and no wrapper around a second copy of the original engine.
Natsume songs still play on the Natsume driver. Song numbers from `0x100` up select the MP2000 songs.

It also picks which MP2000 game uses the GBA sound hardware most like Hachiemon does. That game is
**Summon Night: Swordcraft Story** (Flight-Plan / Banpresto, 2003). Its soundtrack is the test set.

Nothing here contains ROM data, samples or audio. The scripts work on GSF sets you already have.

## Files

| file | what it does |
| --- | --- |
| `drv/mp2k.c` | The player: sequencer, PSG (CGB) envelopes, DirectSound voice allocator, software mixer, DMA/timer set-up, and the two hooks into the Natsume driver |
| `drv/hooks.s` | Assembly entry points for the play-BGM and VBlank hooks; the VBlank one moves the stack |
| `drv/link.ld` | Places the code in free ROM after Hachiemon's 4 MB image (`0x083B0000`), the mixer in IWRAM as ARM code, and the state in IWRAM that Hachiemon never uses (`0x03001C00`–`0x03006200`) |
| `drv/gen_tables.py` | Writes `tables.h` (pitch, scale, PSG-frequency, noise, note-length and sample-rate tables) from formulas |
| `build.py` | Builds the player and patches it into the Hachiemon lib. Appends the MP2000 game's image at `0x09000000`, finds its song table and SoundInfo settings, and writes one minigsf per track |
| `hwprofile.py` | Records how a GSF uses the sound hardware frame by frame (`gsf2wav --hw`) and reduces it to features |
| `rank.py` | Ranks MP2000 games by the distance of those features from a target game |
| `compare.py` | Renders an MP2000 set and its port side by side and measures how closely they agree |
| `nat2mp2k.py` | Converts Hachiemon's own Natsume songs into MP2000 song data (tracks, voicegroup, samples, waveforms) played by this player (see *Hachiemon's own songs in MP2000 form*) |
| `verify_nat.py` | Frame-by-frame check of `nat2mp2k.py`'s output against the Natsume originals |

`tools/gsf2wav.c` gained `--hw FILE`, which writes 24 u16 per frame:
- the audible level and L/R routing of each PSG channel
- duty, sweep, noise width and clock
- a wave-RAM content hash
- SOUNDCNT_L/H and SOUNDBIAS
- timer 0/1 reloads and control
- the mean level of each FIFO

It also gained:
- `--psg FILE`: 32 u16 per frame with the raw PSG state (frequency registers, envelope and current volume, wave volume and RAM, noise clock, playing bits, duty);
- `--only a|b`: renders one DirectSound FIFO alone.

## How it hooks in

* **Play-BGM** (`0x08069E94`) becomes a jump to `hook_play`:
  * Song `0x100 + n` stops the Natsume song and starts MP2000 song `n` of the donor game.
  * Any other number stops the MP2000 player, if it is running, and calls the Natsume routine as before.
* **VBlank**: the two `bl`s at `0x080007E8` (Natsume vsync + main) become one `bl hook_vblank`:
  * While an MP2000 song plays, it runs the MP2000 DMA restart, sequencer tick, PSG update and mixer.
  * Otherwise it runs the two Natsume calls.
* The donor game's image is unchanged at `0x09000000`. The player adds `0x01000000` to every donor pointer, so song data, voice groups, key-split tables and samples are read in place.
* `build.py` reads the donor's SoundInfo while it runs:
  * DirectSound voice count, master volume, reverb, sample rate and DAC bit depth.
  * The player then uses the same settings as the donor.

## What is reproduced

Behaviour was checked against the original games frame by frame, by probing RAM in both:
- MP2000's channel structs and tracks in the original;
- the player's own structs in the port.

**Sequencer:**
- Tempo accumulator: a tick per 150.
- Running status, notes with optional key/velocity/gate.
- Pattern calls, repeats.
- Volume, pan, bend, bend range, tune, key shift.
- LFO: speed, delay, depth, type.
- Priority, extended commands (ADSR, echo, pseudo-echo), end-of-tie.

**Voices:**
- MP2000's DirectSound allocation order: free, then releasing, then lowest priority / latest track.
- Key-split and drum-kit voices.
- The PSG priority rules.

**PSG:**
- The CGB envelope state machine, including the double step every 15 frames.
- NRx2 retriggering.
- Wave-RAM loading.
- Noise width.

**Mixer:**
- Linear interpolation with MP2000's 23-bit step.
- Its envelope arithmetic and master volume, reverb, loop handling and buffer/DMA layout.
- The timer 0 / VCOUNT 159 start.

The mixer clamps at ±127 where MP2000 wraps; they differ only if a mix overflows.

Three bugs that the frame-by-frame comparison found and fixed:
- A pitch-scaling error that made PCM 20 dB too quiet.
- The LFO phase is reset on a delayed note.
- A note started after an LFO reset must recompute its pitch.

## The closest game

`hwprofile.py` profiled:
- 4 songs from each of 771 MP2000 games;
- all 14 Hachiemon songs.

**Hachiemon's hardware use:**
- Both FIFOs, each routed to both speakers.
- PCM at about 22.9 kHz on timers 0 and 1, retuned a few times a second.
- All four PSG channels: square 1 mostly at 25–50% duty, square 2 at 50%.
- The wave channel is the loudest PSG voice.
- The noise channel uses about 3 clock settings.

`rank.py` scores each MP2000 game by the RMS of per-feature differences. Each difference is scaled to what counts as "clearly different": 0.15 for a usage fraction, a quarter octave for the sample rate. Some features no MP2000 game can share, such as FIFO B on timer 1 or the sample rate changing mid-song. Those are reported but not scored.

| rank | game | distance |
| --- | --- | --- |
| 1 | Summon Night: Swordcraft Story (2003) | 1.778 |
| 2 | Uchuu no Stellvia (2004) | 1.838 |
| 3 | Woody Woodpecker in Crazy Castle 5 (2002) | 1.879 |
| 4 | Shiren Monsters Netsal (2004) | 1.884 |
| 5 | Oriental Blue: Ao no Tengai (2003) | 1.885 |

Summon Night stays first with the FIFO-routing features left out (0.837, next 1.059). Like Hachiemon, it mixes only **2** DirectSound voices and leans on all three tone PSG channels. Its PCM runs at 15,768 Hz. Its main differences from Hachiemon:
- PCM routing: hard-panned FIFOs against Hachiemon's centred ones.
- Its PSG plays quieter and uses noise less.

## Results

### Mushiking (development donor), BGM #01, first 30 s

| part | level orig / port | waveform correlation |
| --- | --- | --- |
| PCM | −24.47 / −24.49 dB | 0.93–0.99 per 3 s window (9 of 9 ≥ 0.92) |
| PSG | −33.6 / −33.6 dB | matches in level; phase differs (below) |

The DirectSound voice state matched the original in 1,799 of 1,800 frames: key, frequency, envelope and volume.

### Summon Night: Swordcraft Story on Hachiemon

All 36 tracks (32,768 Hz renders, first 90 s, port shifted by its measured lag of -571 to -506 samples, i.e. one frame):

* level difference at most 0.14 dB
* PCM waveform correlation 0.995–1.000, median 0.999 (31 tracks use PCM)
* PSG spectral correlation 0.962–0.999, median 0.985
* full-mix spectral correlation 0.960–0.999, median 0.979

| track | level orig / port (dB) | PCM waveform | PCM spectral | PSG spectral | mix spectral |
| --- | --- | --- | --- | --- | --- |
| 01 Title Theme | -21.7 / -21.7 | 0.996 | 0.998 | 0.986 | 0.977 |
| 02 Feast of Gratitude | -24.6 / -24.6 | 0.999 | 0.999 | 0.974 | 0.966 |
| 03 Sword & Water Capital | -24.3 / -24.3 | 1.000 | 1.000 | 0.990 | 0.984 |
| 04 Not Gonna Make It In Time! | -23.8 / -23.8 | 0.999 | 1.000 | 0.979 | 0.976 |
| 05 Warm Look | -23.8 / -23.8 | 1.000 | 1.000 | 0.987 | 0.982 |
| 06 Glad! Happy! | -22.6 / -22.7 | 1.000 | 1.000 | 0.979 | 0.971 |
| 07 Central Craftsman Castle | -25.8 / -25.8 | – | – | 0.983 | 0.983 |
| 08 Let's Make It! | -23.4 / -23.4 | 0.999 | 0.999 | 0.982 | 0.976 |
| 09 Last Bastion | -22.7 / -22.7 | 0.996 | 0.998 | 0.979 | 0.970 |
| 10 Together With You ~A Certain Rookie Blacksmith~ | -26.7 / -26.7 | 0.995 | 0.999 | 0.996 | 0.996 |
| 11 Lonesome Feeling | -23.0 / -23.0 | 0.999 | 1.000 | 0.994 | 0.995 |
| 12 Welcome, We're Open! | -24.6 / -24.6 | 0.999 | 0.999 | 0.987 | 0.980 |
| 13 Excited Rage!! | -23.6 / -23.6 | 0.999 | 0.999 | 0.974 | 0.966 |
| 14 Sealed Labyrinth | -24.8 / -24.8 | 0.997 | 0.999 | 0.984 | 0.981 |
| 15 A Deadly Swordfight! | -22.9 / -22.9 | 0.999 | 1.000 | 0.983 | 0.977 |
| 16 Game Over... | -24.3 / -24.3 | 0.998 | 0.999 | 0.993 | 0.992 |
| 17 Proof of Victory | -24.1 / -24.1 | 0.997 | 0.998 | 0.987 | 0.977 |
| 18 Infiltration Operation | -23.5 / -23.5 | 0.999 | 0.999 | 0.982 | 0.978 |
| 19 Creeping Dread | -25.4 / -25.4 | 0.995 | 0.999 | 0.991 | 0.987 |
| 20 Sealed Labyrinth vision2 | -21.9 / -21.9 | 0.999 | 0.999 | 0.979 | 0.969 |
| 21 I Must Not Lose The Battle! | -23.5 / -23.5 | 0.999 | 1.000 | 0.975 | 0.966 |
| 22 Port Where Snow Flutters | -23.0 / -23.0 | 1.000 | 1.000 | 0.990 | 0.987 |
| 23 Volcanic Island Wharf | -23.3 / -23.3 | 0.997 | 0.998 | 0.989 | 0.983 |
| 24 A Formidable Enemy Appears! | -24.6 / -24.6 | 0.999 | 1.000 | 0.967 | 0.960 |
| 25 Curry Palace | -22.0 / -22.0 | 0.999 | 0.999 | 0.988 | 0.979 |
| 26 Sea Bottom Cave | -23.4 / -23.4 | 1.000 | 1.000 | 0.980 | 0.972 |
| 27 Volcanic Island Kaguro | -23.1 / -23.1 | 0.998 | 0.999 | 0.988 | 0.976 |
| 28 Prison of Ice | -25.0 / -24.9 | 1.000 | 1.000 | 0.986 | 0.981 |
| 29 Paristaparis | -23.0 / -23.0 | 0.999 | 0.999 | 0.974 | 0.963 |
| 30 Ending Theme | -22.2 / -22.2 | 0.999 | 1.000 | 0.991 | 0.989 |
| 31 Next | -21.5 / -21.5 | 0.999 | 1.000 | 0.983 | 0.971 |
| 32 A Deadly Swordfight! (Competition ver.) | -23.8 / -23.8 | – | – | 0.962 | 0.962 |
| 91 New Formula! | -25.9 / -25.9 | – | – | 0.998 | 0.999 |
| 92 Battle Won! | -25.3 / -25.5 | 0.999 | 0.999 | 0.982 | 0.981 |
| 93 Level Up! | -27.5 / -27.5 | – | – | 0.999 | 0.999 |
| 94 Weapon Forged! | -28.1 / -28.1 | – | – | 0.998 | 0.998 |

### What still differs

* The port starts one frame earlier than the original, because the hook runs in a different part of Hachiemon's VBlank handler.
* With that one-frame shift, the PSG register state over frames 200–1100 of the title theme matches the original 100% for levels, routing, duty, sweep and wave RAM, and 99.4% for the noise level.
* The PSG writes land at a different point within the frame (about 1 ms), so square and noise waveforms are out of phase with the original. Their waveform correlation is lower than the PCM's even though the notes, levels and envelopes are the same.
* Hardware profile of the port (`hwprofile.py`, same 4 songs) against the original game: distance **0.066**, no feature differing by more than 0.02. The port drives the GBA sound hardware the way Summon Night does, not the way Natsume's driver does.

## Hachiemon's own songs in MP2000 form

`nat2mp2k.py` converts all 17 Hachiemon songs into MP2000 song data. It places the data at `0x09000000`
(1.0 MB: tracks, one voicegroup, 39 DirectSound samples, 4 wave-channel waveforms) and patches in the player.
The minigsfs play songs `0x100`–`0x110`. The Natsume driver plays none of it: the music comes from the
MP2000 sequencer and mixer. Engine settings are 42,048 Hz, 4 DirectSound channels, master volume 15 and no reverb.

**How each part is converted**

* **Timing.** One MP2000 tick per frame (TEMPO 75). Loop points come from the Natsume tracks; all parts loop together with GOTO.
* **PSG.** The original runs in `gsf2wav --psg`, and its per-frame output is cut into notes at:
  - each Natsume note start;
  - each sounding/silent edge;
  - each change of duty, waveform or noise clock;
  - each pitch jump over 40 cents.

  This also catches the driver's echoes: E9 *n* replays a note *n* frames later at level 3.
* **PSG pitch.** Each note gets the key, TUNE and BEND that reproduce the frequency register.
* **PSG envelopes.** An envelope that MP2000's attack/decay/sustain/release can reproduce exactly becomes one note with that ADSR (XCMD 04–07), gate and velocity. Natsume envelopes often step up on the second frame (10, 11, 11, 8 …), which MP2000's decay can't do. Those notes become one note per run of equal level; the Natsume driver retriggers the channel every frame anyway.
* **Noise.** Noise settings missing from MP2000's table map to the entry with the same clock (`r·2^s`).
* **PCM, pitch.** Each note plays its sample from the instrument (E3) or drum-kit table at `rate·2^((key−root)/12)`. Kit drums use the note's key against the sample's root too: measured against the timer reloads, every PCM note in all 17 songs agrees.
* **PCM, length and volume.** The driver stops a sample at the note's end. A note's level sets the FIFO's volume bit: full from level 8 up, half below. Each note gets track volume 127 or 64 to match, and a TUNE that follows the driver's timer rounding.
* **PCM, stereo.** Each FIFO part is a pair of hard-panned tracks, so both speakers get the full level, as with Natsume's centred FIFOs.

**Results** (`verify_nat.py`: frames that agree with the original, over the whole song plus 60 frames; `compare.py` for the mix)

| track | PSG level frames (sq1/sq2/wave/noise) | PSG pitch frames | PCM level orig/port dB | PCM envelope corr | mix orig/port dB | mix spectral corr |
| --- | --- | --- | --- | --- | --- | --- |
| 01 BGM #01 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -20.6 / -20.8 | 0.993 | -19.6 / -19.8 | 0.954 |
| 02 BGM #02 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -28.4 / -28.2 | 0.982 | -22.3 / -22.2 | 0.937 |
| 03 BGM #03 | 0.997/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -26.8 / -26.8 | 0.984 | -21.8 / -21.8 | 0.942 |
| 04 BGM #04 | 1.000/1.000/1.000/1.000 | 1.000/0.999/1.000/1.000 | -22.9 / -23.1 | 0.990 | -20.8 / -21.0 | 0.946 |
| 05 BGM #05 | 0.987/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -19.6 / -19.9 | 0.984 | -18.1 / -18.3 | 0.954 |
| 06 BGM #06 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -25.5 / -25.7 | 0.982 | -20.5 / -20.5 | 0.933 |
| 07 BGM #07 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -24.2 / -24.4 | 0.993 | -20.5 / -20.5 | 0.955 |
| 08 BGM #08 | 0.998/1.000/0.998/1.000 | 1.000/1.000/1.000/1.000 | -27.9 / -28.0 | 0.990 | -21.2 / -21.1 | 0.959 |
| 09 BGM #09 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -24.6 / -24.7 | 0.983 | -21.3 / -21.3 | 0.943 |
| 10 BGM #10 | 0.999/1.000/1.000/1.000 | 0.995/0.999/1.000/1.000 | -24.7 / -24.9 | 0.981 | -21.1 / -21.6 | 0.914 |
| 11 BGM #11 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -23.5 / -23.6 | 0.964 | -19.7 / -19.8 | 0.957 |
| 12 BGM #12 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -29.7 / -29.7 | 0.985 | -24.0 / -23.9 | 0.945 |
| 13 BGM #13 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -25.1 / -25.1 | 0.982 | -20.2 / -20.1 | 0.940 |
| 14 BGM #14 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/1.000 | -23.0 / -23.3 | 0.992 | -21.0 / -21.1 | 0.959 |
| 15 Jingle #01 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/– | -23.5 / -23.8 | 0.989 | -23.2 / -23.0 | 0.797 |
| 16 Jingle #02 | 1.000/1.000/1.000/1.000 | –/–/–/– | -22.2 / -22.5 | 0.953 | -24.3 / -24.0 | 0.969 |
| 17 Jingle #03 | 1.000/1.000/1.000/1.000 | 1.000/1.000/1.000/– | -27.3 / -27.6 | 0.976 | -21.8 / -21.9 | 0.968 |

**What still differs**

* *Second pass of a loop.* The port repeats the first pass after each loop. Song 05's square 1 plays one level louder on the Natsume driver's second pass; those are the 42 frames that miss.
* *Square pitch.* Some square pitches are 1 register unit off (about 0.1 cent): MP2000 tunes in 1/64-semitone steps.
* *PCM waveforms.* The two engines start a sample at different points inside the frame (±15 samples from note to note). MP2000 also resamples to 42 kHz with interpolation, where the original plays each sample straight from its own timer. So the PCM waveform correlation is 0.1–0.9, while envelopes and levels agree.
* *PSG waveforms.* Square and noise retriggers fall at a different point in the frame, so PSG waveforms are out of phase even though every register matches.
* *Jingle #01 in `compare.py`.* Its aligner locks onto the wrong onset for this track (lag −1729 samples), so the mix spectral correlation (0.80) understates it. `verify_nat.py` shows all its frames agree.

```
python3 nat2mp2k.py <Hachiemon GSF set> <out dir> [-j N]
python3 verify_nat.py <Hachiemon GSF set> <out dir>
python3 compare.py <Hachiemon GSF set> <out dir> <render dir>
```

## Usage

```
python3 build.py <Hachiemon GSF set> <MP2000 GSF set> <out dir>
python3 compare.py <MP2000 GSF set> <out dir> <render dir> 32768 -j 3
python3 hwprofile.py <jobs.jsonl> <out.jsonl> --group mp2000 --per-game 4 -j 3
python3 rank.py hw_nat.jsonl Hachiemon hw_mp2k.jsonl 15
```

`build.py` needs `arm-none-eabi-gcc`/`binutils` and `tools/gsf2wav` (`make gsf2wav`). The MP2000 image must fit in 16 MB.
