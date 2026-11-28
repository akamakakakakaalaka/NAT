# Porting MP2000 music to the Natsume driver

The MP2000 comparison (`analysis/`) found *Kouchu Ouja Mushiking: Greatest Champion he no Michi* to be the MP2000
game whose music is statistically closest to the Natsume driver's. These tools convert its songs to run on the
Natsume driver itself: the songs are re-sequenced into the driver's own bytecode, its samples go into the driver's
instrument and drum tables, and everything plays from the *Medarot Ni Core: Kabuto* (Rev 1, Virtual Console) ROM's
sound engine. No streaming, no pre-mixing of parts: every note is a driver note.

Nothing here contains game data. You need your own Kabuto ROM (the host) and the Mushiking GSF set.

```sh
# one step: port every song of the set, rip a GSF set and render FLACs
python3 port/build_set.py "Medarot Ni Core - Kabuto (Japan) (Rev 1) (Virtual Console).gba" \
    "<Mushiking GSF set dir>" 0x849d2bc out/mushiking_port port/mushiking_opts.json
```

| file | purpose |
| --- | --- |
| `mp2k.py` | MP2000 reader: song table, track bytecode (notes, ties, loops, tempo, voice, volume, pan, tune, LFO), voicegroups, samples |
| `natsume_port.py` | the converter (writes an enlarged host ROM + a json report) |
| `build_set.py` | converter + `tools/rip_natsume.py` + tags from the original set + FLAC rendering |
| `mp2k_solo.py` | renders each MP2000 track on its own (a stub sets the song's tempo first) |
| `calibrate.py` | matches each channel group's loudness to the MP2000 solos (median over songs) and writes the gains |
| `evaluate.py` | chroma similarity and loudness difference between port and original renders |
| `mushiking_opts.json` | the calibrated gains used for the delivered set |

## What the driver offers, and how MP2000 maps onto it

Things learned from the driver code (Kabuto Rev 1 VC; command table at `0x08073AE0`, index = command − 0xDF) and
from test renders:

* **Channels.** Square 1, square 2, wave, noise, and two DirectSound FIFOs (slots 8 and 9). That is 6 voices.
  MP2000 mixes as many PCM voices as it likes in software, while the Natsume driver plays one sample per FIFO.
  The FIFOs switch between melodic instruments (`FE 00`, `E3` instrument) and the drum kit (`FE 02`) note by note.
* **Envelope `FB a d c r`.** `a`/`d`: high nibble = frames, low nibble = level change per frame. `c`: the sustain
  phase lasts until ≤ c frames remain, then the release starts. With c = 0 the release starts immediately, so
  ported notes use c = 1. `r`: −1 level every `r>>4` frames, `r&15` times, then the channel is cut. MP2000
  decays 1 level every *d* frames, which the decay phase can't express (1 level/frame minimum). A decay to
  silence is therefore played as a release that starts on the first frame (`FB 00 00 FF dL`).
* **Levels.** Square level is linear. The wave channel has 4 output steps: the driver uses level>>2, while
  MP2000 uses its `gCgb3Vol` table. Levels are mapped step for step. MP2000's envelope goal
  (`(right+left volume)>>4`) is computed exactly.
* **Wave pitch.** The wave channel sounds an octave below the squares for the same key, as in MP2000. Ported
  wave parts keep their keys. PCM parts moved onto the wave channel are raised an octave.
* **Vibrato `F9 delay, depth<<4|rate`.** Triangle LFO, period 2·(rate+1) frames. The measured peak deviation
  (≈ ±15–70 cents) is tabulated in `VIB_PEAK`. MP2000 MOD/LFOS/LFODL (±6.25 cents per MOD step, tick-based
  period and delay) are matched to the nearest setting. The driver's PCM vibrato is far deeper, so it's left off.
* **Fine tune `F8 n`** adds n to the 11-bit frequency register (raise only). It's used for MP2000 TUNE; a negative
  tune becomes one semitone down plus a raise.
* **Pan `EA n`** sets the PSG channel's NR51 bits (3 both, 2 left, 1 right). It follows m4a's CgbPan rule (a side
  is cut when the other is at least twice as loud).
* **Noise drums** are per-key scripts in the kit (`e2 NR43`, then `e1 n` + `dL` steps of n frames). Each MP2000
  noise hit gets a script built from its CGB envelope, its velocity × volume and its gate.
* **Samples:** 16-byte header (`size, rate@root, fine, root, loop flag, loop start`) + signed 8-bit data.
  There's no per-note PCM volume and no envelope. So each note's level is baked into a sample copy (1.5 dB
  steps), and MP2000 DirectSound attack/decay is baked into the sample, unrolling the loop while it decays.
  Rates above 65535 Hz move the root key down by octaves. A note length of 65536 frames wraps to 0, so long
  notes are capped at 0xF000.

## Conversion steps

1. **Timing.** MP2000 ticks become frames (ticks/frame = tempo/75). The loop body is unrolled once, so notes
   ringing over the GOTO are exact the first time round. A TIE held through the loop becomes one very long note
   (BGM #20 is a single looping sample held forever).
2. **PSG parts.** Each MP2000 CGB track goes to its channel, with overlaps resolved by track priority.
3. **PCM allocation.** All PCM and drum notes share the two FIFOs. A new note takes a free FIFO; otherwise it
   steals the one whose note is currently quietest (decay included). A sustained looping note that loses its FIFO
   to a short note comes back afterwards, from its loop.
4. **Re-voicing.** Mushiking often has three or four PCM parts at once. When moving a whole PCM part onto a PSG
   channel keeps more of the song (two FIFOs plus PSG gaps, weighted 0.7 for the change of timbre), the part
   moves there. The channel's own part keeps priority, and the moved part resumes in its gaps. Square stands in
   for leads, a triangle wave for pads and bass. Levels follow the sample's own loudness. A drum hit with no free
   FIFO can fall back to the noise channel, shaped from the sample's amplitude envelope.
5. **Levels.** `calibrate.py` renders every channel group solo and every MP2000 track solo, then sets the gains.
   With the exact envelope and level maths, the square gains come out at about 1.06 (≈ 0.5 dB).

## Results

Chroma similarity (cosine of 12-bin chroma frames over the first 60 s, 1 = same notes at the same time) and
loudness difference, port vs. the original GSF, both rendered by `tools/gsf2wav`. "First version" is the first
working converter: fixed routing of all melodic PCM to one FIFO, no envelope or level fixes.

| song | file | first version | final | level (dB) | moved to PSG |
| --- | --- | --- | --- | --- | --- |
| 0 | BGM #01 | 0.742 | 0.869 | +0.2 | track 2 → wave |
| 1 | BGM #02 | 0.877 | 0.933 | −0.1 | |
| 2 | BGM #03 | 0.917 | 0.953 | −0.1 | |
| 3 | BGM #04 | 0.868 | 0.924 | +1.1 | |
| 4 | BGM #05 | 0.878 | 0.955 | +0.6 | |
| 5 | BGM #06 | 0.911 | 0.919 | +0.0 | track 5 → square 1 |
| 6 | BGM #07 | 0.746 | 0.924 | +0.3 | |
| 7 | BGM #08 | 0.894 | 0.939 | −0.3 | track 0 → wave |
| 8 | BGM #09 | 0.808 | 0.936 | +1.4 | track 3 → wave |
| 9 | BGM #10 | 0.921 | 0.937 | +0.7 | track 4 → wave, 5 → square 1 |
| 10 | BGM #11 | 0.685 | 0.878 | −0.4 | track 0 → square 2 |
| 11 | BGM #12 | 0.883 | 0.935 | −0.1 | track 6 → wave |
| 12 | BGM #13 | 0.622 | 0.927 | +0.4 | |
| 13 | BGM #14 | 0.881 | 0.899 | −0.2 | track 6 → wave |
| 14 | BGM #15 | 0.837 | 0.963 | +0.9 | |
| 19 | BGM #16 | 0.914 | 0.910 | −0.3 | track 6 → wave |
| 22 | BGM #17 | 0.580 | 0.958 | +0.2 | track 2 → wave |
| 23 | BGM #18 | 0.810 | 0.927 | +1.0 | |
| 24 | BGM #19 | 0.497 | 0.752 | −1.1 | track 5 → wave |
| 503 | BGM #20 | 0.875 | 0.962 | +0.9 | |
| 500 | Jingle #01 | 0.978 | 0.978 | +1.6 | |
| 501 | Jingle #02 | 0.970 | 0.970 | +0.9 | |
| 504 | Jingle #03 | 0.971 | 0.971 | +1.9 | |
| | **mean** | 0.829 | **0.927** | | |

Single parts on their own reach 0.93–0.98 (PSG) and 0.88–0.99 (PCM). What remains is the two-FIFO limit. BGM #19
has drums, bass and a string pad on PCM together. The pad now plays on the wave channel, which keeps the
harmony but not the string timbre.

## Limits

* Two PCM voices instead of MP2000's software mixer. Parts are moved or, in busy spots, cut short (the json
  report lists dropped notes per song; BGM #07 loses the most).
* No reverb: MP2000's reverb (level 50 here) is a mixer effect the driver doesn't have, so PCM sounds drier.
* No PCM pan or PCM vibrato (FIFOs are centred, and the driver's PCM vibrato is far deeper than MP2000's).
* PCM dynamics come in 1.5 dB steps (baked sample copies), and quiet copies lose some 8-bit resolution.

# Monsters, Inc. on the 2001 Natsume GBC driver

Natsume rewrote its Game Boy Color driver in early 2001 (Action Man, Medarot 4, Power Rangers Time Force,
Medarot 5), and that rewrite became the first GBA driver a few months later. `gba2gbc.py` takes the
GBA music of *Monsters, Inc.* (2001 GBA driver) back down to that GBC driver. The songs play on
Medarot 5's own engine, with its wave instrument and noise drum kit.

```sh
make -C tools gbs2wav
python3 port/gba2gbc.py "Monsters, Inc. (USA, Europe).gba" 0x80691b0 2,3,...,19 \
    "<Medarot 5 GBS>" out.gbs --instruments 0x806a1e0 --json out.json
tools/gbs2wav out.gbs song.wav 1 60
```

| file | purpose |
| --- | --- |
| `natsume_seq.py` | reader for the shared bytecode (GBA: 32-bit addresses, MIDI keys; GBC: 16-bit, keys − 36) |
| `gbc_build.py` | adds song headers (bank 0, below the host code) and track banks to a host GBS, and repoints its song table |
| `gba2gbc.py` | the arranger |
| `../tools/gbs2wav.c` | GBS renderer: the GBS is wrapped in an MBC5 cartridge and run on mGBA's Game Boy core (CGB) |

## The two drivers side by side

* **Song header.** GBC: `u8 channel flags, u8 priority, u8 bank, u16 pointers`. GBA: `u16 flags,
  u8 priority, u8 0, u32 pointers`. Track data must sit in the bank named in the header.
* **Notes, rests, levels, duty, transpose, loops, jump/call, vibrato (`F9`), fine tune (`F8`), the
  `FB` envelope, `E9` and `FE`** read the same way. Keys index the same C2-based frequency table: the
  first 67 entries are identical, and GBC key = MIDI − 36.
* **Differences that matter:**
  * Envelope on/off are swapped: GBA `FC` on / `FD` off, GBC `FD` on / `FC` off.
  * The GBC wave level uses the low 2 bits (1 = 25 %, 2 = 50 %, 3 = 100 %, 0 = mute). The GBA
    driver uses `level >> 2`, so a GBA wave release (−1 per step from 15) is silent there. The
    arrangement keeps wave notes at full level until they end.
  * GBC noise drums are kit scripts with `E0` step length / `E1` NR43. The GBA kit uses `E1`/`E2`;
    the scripts are otherwise the same sounds.
  * The GBA's `EA` (PSG pan) doesn't exist on the GBC driver.
* **Shared instruments.** Monsters, Inc.'s only wave instrument is byte-identical to Medarot 5's. The GBA
  kit's noise layers for snare, second snare and hats use the same noise-register sequences as
  Medarot 5's kit entries #3, #5 and #9/#12.

## Arrangement

Each Monsters, Inc. song uses square 1, square 2, wave, a melodic PCM part (usually the lead) and a
drum-kit PCM part, six voices in all. The Game Boy has four, so the songs are reduced to the
lead/harmony/bass/drums layout Natsume's own GBC songs use:

* **Squares.** The PCM lead takes over the square whose part it overlaps least, and that square's part
  plays in the lead's gaps (it resumes after each lead note). Re-voiced leads take duty 25 % (bright
  instruments) or 50 %, with Medarot 5's lead envelope `FB 11 13 03 12`. Decaying (piano/bell) samples
  get a whole-note release instead.
* **Wave.** The GBA wave part, with the levels remapped.
* **Noise.** Every drum-kit part, on Medarot 5's kit. Kick → #0, snares → #3/#5, closed/pedal/open
  hat → #9/#7/#12, toms → #1. Kick and snare win over hats while they ring.

Against the GBA originals (`evaluate.py`, first 60 s): mean chroma similarity 0.88. Overall loudness is
within ±1.2 dB, except Track 08 (+2.4 dB), which has two PCM leads. Square and wave parts on their
own score 0.90–0.99. The lower scores are the merged lead channel, where a PCM instrument's harmonics
become a square wave. 84–91 % of drum hits land within 25 ms of the GBA ones. gbsplay renders the GBS
the same as `gbs2wav` (0.988).

# Action Man: Search for Base X on the 2001 Natsume GBA driver

The reverse trip: `gbc2gba.py` arranges the GBC music of *Action Man: Search for Base X* (Natsume, 2001,
composed by Iku Mizutani) for the 2001 GBA driver. Only *Medarot Navi*, *Monsters, Inc.* and *WWF
Road to WrestleMania* use that driver. The songs play on Monsters, Inc.'s engine (its GSF-set stub
plays song N from the byte at 0x080002C4).

```sh
python3 port/gbc2gba.py port/plans/action_man.json out/action_man_gba
```

The plan file (`plans/action_man.json`) names the host, the instruments borrowed from the other two
games, and, per song, the title, the arrangement style and the PCM instrument.

## How the three GBA games are arranged (from all 120 of their songs)

* The PSG parts are complete GBC-style arrangements: two squares and the wave. Monsters, Inc. puts
  the bass on the wave; Medarot Navi and WWF put it on square 2 and a melody on the wave.
* **Slot 8: one melodic PCM voice.** In Monsters, Inc. and Medarot Navi it's a lead, often an
  independent line that partly doubles a PSG part, mostly in octaves. In WWF it's distorted rock
  guitar doubling the bass line (60–96 % of its notes in unison or octaves). It's always set up as
  `E3 n  FB 00 00 00 01  D1`. Level 1–14 is half volume and 15 is full (0 mutes), and the games use 1 or 3.
  Vibrato is mostly off; when used, it's a long delay at depth 1–2 (`F9 30 25`).
* **Slot 9: the drum kit** (`FE 02`, level 7). All three games share one 16-key kit (keys 35–50,
  GM numbering): PCM kick, snares, hats and toms. Each key can also trigger a noise-channel script.
  The noise slot is usually empty; WWF also plays steady hats on it.
* **One shared sample library.** The main lead sample is the same file in all three games (Navi 4,
  Monsters 15, WWF 16), and so are several others and the drum kit.

## What carries over

* **Same bytecode.** The 2001 GBC driver reads it too, so each GBC channel is translated instruction
  for instruction. Addresses go from 16 to 32 bits, keys get +36, the wave's `E3 00` becomes the
  identical shared wave (`E3 01`), wave levels map 1/2/3 → 3/7/15, and `FC`/`FD` swap.
  Loops (`F0`–`F3`), jumps and calls stay. All 92 translated channels replay with identical notes,
  frames and loop points.
* **Same drum layout.** Natsume's GBC noise kit uses the same numbering: GBC drum *k* is GBA kit key
  35 + *k*, with the same noise scripts. The empty GBC entries are the GBA keys that have only a PCM
  sample. So the drum part moves to slot 9 unchanged, and every hit gains the kit's PCM sound under
  its noise sound.
* **The PCM part.** In Action Man, square 2 holds the melody and square 1 harmonises it in parallel
  fourths or thirds. Slot 8 doubles square 2 (lead style) or the wave bass an octave up (rock style).
  It picks the octave that lands on the instrument's usual range, preferring octaves to unison as the
  games do.

## Instrument choices (by game genre and track title)

| Tracks | Style | PCM instrument (source) |
| --- | --- | --- |
| Title, Main Menu, Stage Select, Staff Roll, Demo 1, Demo 2 | lead | shared bright lead (Monsters 15 = Navi 4) |
| Start Demo, Clear Demo, Mission Completed | lead | Monsters 19 (bright fanfare lead) |
| Jungle, Mine, Secret Base, Boss, Last Boss | rock | WWF 5, distorted guitar, doubling the bass |
| Snow Mountain | lead | Monsters 53 (bell) |
| Ruins | lead | Navi 104 (soft hollow lead) |
| Set Up, Moon Base 1, Moon Base 2 | lead | Navi 97 (slow-attack synth) |
| Password, Continue | lead | Navi 2 (decaying, electric-piano-like) |
| Game Over, Ending | lead | WWF 17 (strings) |

These instrument names come from the samples' spectra and from how the games use them (range, role,
envelope). None of them is labelled in the games.

## Titles

The titles come from the VGMRips pack (23 tracks). They were matched to GBS songs by intro and loop
lengths, and by the stage order Jungle → Moon Base 2 following GBS songs 12–18. Two songs both loop at
48.8 s. Song 11 is in D major, so it's "Staff Roll"; song 19 is in D minor and sits next to "Boss",
so it's "Last Boss".

## Results

Against the GBC originals, mean chroma similarity is 0.94, overall loudness is up 0–1 dB, and nothing
clips. Per-slot loudness (lead PCM about −31 dB, drums about −30 dB, squares −33/−29, wave −25) and
the overall spectral balance are within the range of the three games' own songs.
