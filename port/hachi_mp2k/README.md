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

`tools/gsf2wav.c` gained `--hw FILE`, which writes 24 u16 per frame:
- the audible level and L/R routing of each PSG channel
- duty, sweep, noise width and clock
- a wave-RAM content hash
- SOUNDCNT_L/H and SOUNDBIAS
- timer 0/1 reloads and control
- the mean level of each FIFO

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

## Usage

```
python3 build.py <Hachiemon GSF set> <MP2000 GSF set> <out dir>
python3 compare.py <MP2000 GSF set> <out dir> <render dir> 32768 -j 3
python3 hwprofile.py <jobs.jsonl> <out.jsonl> --group mp2000 --per-game 4 -j 3
python3 rank.py hw_nat.jsonl Hachiemon hw_mp2k.jsonl 15
```

`build.py` needs `arm-none-eabi-gcc`/`binutils` and `tools/gsf2wav` (`make gsf2wav`). The MP2000 image must fit in 16 MB.
