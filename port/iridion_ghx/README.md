# Iridion 3D (GAX, GBA) arranged for GHX (Shin'en's Game Boy Color engine)

Iridion started as a Game Boy Color game on Shin'en's GHX engine before it moved to the GBA and GAX.
These tools arrange all 22 songs of *Iridion 3D* (Manfred Linzner) for GHX. They play on the GHX driver
and instruments of *Spider-Man 2: The Sinister Six* (GBC, also scored by Manfred Linzner). Every note is
a GHX note, driven by the real driver: pulse macros, fixed-arpeggio chord instruments, the wavetable synth
bass and noise drums.

Nothing here contains game data or audio. You need:
- JoshW's Iridion 3D GSF set;
- JoshW's Spider-Man 2 GBS (the host);
- `tools/gbs2wav` and `tools/gsf2wav` (`make -C tools`).

```sh
python3 port/iridion_ghx/build.py "<Iridion 3D GSF set>" "<Spider-Man 2.gbs>" out    # arrange + multi-bank GBS
python3 port/iridion_ghx/render.py out                                              # FLACs + .m3u (titles, loops)
python3 port/iridion_ghx/verify.py "<Iridion 3D GSF set>" "<Spider-Man 2.gbs>" out  # checks on the driver
python3 port/iridion_ghx/audition.py "<Spider-Man 2.gbs>" aud                       # (re)measure the host instruments
```

| file | purpose |
| --- | --- |
| `ghx.py` | GHX song data reader / writer and the multi-bank GBS builder |
| `gax1.py` (+ `gax3.py`) | reader for early GAX songs (Iridion 3D's handler-based format) and its timeline |
| `model.py` | Iridion instruments: drum part (kick / snare / hat / crash), pitched part, tuning |
| `arrange.py` | the arranger |
| `build.py`, `render.py`, `verify.py` | the pipeline |
| `audition.py`, `audit.py` | host instrument audition on the real driver (`data/host_features.json`) |
| `solo.py`, `tune2.py` | channel-solo renders of Iridion on its own engine; tuning measurement (`data/iridion_tuning.json`) |
| `../../tools/sm83dis.c` | Game Boy CPU disassembler (mGBA's decoder), used to read the driver |

## Choosing the host

All 26 GHX games with GBS rips at gbs.joshw.info are scored by Manfred Linzner. Their driver versions:

| version | games |
| --- | --- |
| v0920 / v0926 / v1026 (1999, M. Wodok) | Pro Darts, Wacky Races, Polaris SnoCross |
| v00218, v2.0207 | Asterix: Search for Dogmatix, Tomb Raider, Test Drive Le Mans |
| Ver.00316 | Spider-Man, Hoyle Card Games, NBA Jam 2001 |
| Ver.00530 | Barbie, Blue's Clues, Dave Mirra, Fix & Foxi, Jimmy White's Cueball, Käpt'n Blaubär, NASCAR Heat, Rescue Heroes, Supercross Freestyle, Wild Thornberrys |
| Ver.01018 | Power Spike |
| **Ver.01206t** | **Spider-Man 2: The Sinister Six**, Planet of the Apes, Kelly Club, Tomb Raider: Curse of the Sword, SpongeBob: Legend of the Lost Spatula |
| Ver.10423t | Prince Naseem Boxing |

*Spider-Man 2* won on four counts:
- **Driver:** it runs Ver.01206t, the mature driver in use when Iridion 3D shipped (May 2001, the same month).
- **Instruments:** it has the richest action-game palette, measured from every song's register log: 30
  waveforms, 34 pulse instruments, wave-channel bass and noise drums.
- **Genre:** its long in-game themes do the same job as Iridion's stage themes.
- **Format:** the song format was verified by re-encoding the host's own 10 songs into a fresh layout; the
  driver's register output was identical for 40 s each.

## The GHX format (Ver.01206t)

The driver and all of its data share one 16 KB bank and use 16-bit pointers. A set table points to the GHX
header:
- `"GHX"`, song count, rows per pattern, 0;
- then pointers to the pattern table, the instrument table and the song table.

**Songs.** Each song has two order lists, one for the first pass and one for the loop. Each list is a
count plus a pointer. A sequence step is 7 bytes: pattern + transpose for channels 1–3, and a pattern for
channel 4.

**Pattern rows.** A row is `e [instrument if e&0x40] [effect if e&0x80]`:
- `e&0x3F` is the note; a note without an instrument byte changes pitch without retriggering.
- The instrument byte is the instrument number (instrument 0 changes volume only) plus a 2-bit attenuation
  (×1, ½, ¼, 1/16).
- Effect `yF` sets the speed to y frames per row (1–15), and a row lasts exactly the speed. Effect `y8` is
  a jump.

**Instruments** are channel-specific.
- *Pulse:* step count, step speed (bit 7: vibrato follows), NR12 envelope, optional vibrato (delay,
  speed/table), then 3-byte macro steps. A step holds a note offset (1-based; bit 6: absolute) and two
  commands: speed, volume (retriggers), loop back n steps, or duty.
- *Wave:* the wavetable synth. Ten synth parameters follow the vibrato. The first step is a fixed-pitch
  attack, then the note sounds at note + 23 (MIDI). PCM samples are a separate mode.
- *Noise:* steps of absolute noise settings.

**Pitch.** Pulse sounds at note + 35 + macro offset; wave at note + 23.

**Rests.** An instrument-0 volume change: 0xC0 on pulse and noise, 0x00 on wave.

A channel that has never played reads its "frequency" from just past the table (bytes 0x54ED–0x54EE in
this bank), so those two bytes are left as they are.

The host's chord instruments are fixed arpeggio shapes cycling every 2 frames:
- major: 39, 53, 62; with octaves, 58;
- minor: 5, 54; with octaves, 59;
- inversions: 18/26 (0-4-9), 19/52 (0-5-9), 32 (0-5-8), 55 (0-3-8);
- sus4 38 (0-5-7), sus2 41 (0-2-7), and 12 (0-7-9).

The kit as the host uses it: 6 is the downbeat kick, 7 the backbeat snare, 9 the hats, 17/37 the snare and
crash.

## Reading Iridion 3D

Iridion 3D uses an early handler-based GAX format:
- A song is a count plus pointers to handler records (init, play, children, data).
- Item 0 lists the channel handlers in order; item 1 holds the song info.
- Pattern rows are coded as in GAX 3. Speeds are 2–15 frames per row, and alternating speeds and pattern
  breaks are followed.

**Tuning** was measured on the game's own engine:
- Each channel was rendered solo (the other channels pointed at an empty pattern).
- Each note's window gave a pitch class from chroma and an octave from YIN.
- Nearly every pitched sample sounds at GAX note − 2 (± octaves). Sample 3 sounds at −22 and sample 24 at
  −1; an instrument adds its relative note.

**Drums** were classified from the sample PCM:
- kicks: samples 1, 8, 17 and 23 (energy below 200 Hz);
- snares/claps: 2, 4, 11, 20 and 25;
- hats: 7 and 10;
- crashes: 19 and 26.

Many instruments are hybrids: two frames of snare and kick, then a pitched bass note. They count as the
kick on the noise channel plus the note on the bass.

## The arrangement

There is one GHX row per GAX row at the same speed, cut into 16-row patterns that are deduplicated, with
separate start and loop lists. The songs fill 5 banks; a stub in bank 0 selects the bank and song.

- **Noise:** the drums of every channel, by priority (snare > hybrid kick > crash > hat), on the host's kit.
- **Wave:** the bass line (the lowest busy channel), on the host's wavetable bass (61).
- **Pulse 1:** the lead. In each 16-row window the most melodic channel wins: distinct pitches, note
  length, low repetition, vibrato, and not mostly coinciding with another channel. Leads get the host's
  lead voices (23: octave-blip attack + vibrato; 35, 13 for long notes).
- **Pulse 2:** everything else, the GHX way.
  - Notes sounding together become the host's chord instrument of matching shape: sustained or short by
    note length, rooted on the lowest note.
  - A single line plays as a pluck (4) or a mid lead (42).
  - A delayed double of the lead plays as GHX's quiet echo.
- **Volume:** GAX set-volume becomes the 2-bit attenuation.
- **Note-offs:** a GAX note-off becomes a rest only before a gap of 3+ rows, since GAX releases fade.

**Checks** (`verify.py`):
- All 18,959 intended notes trigger on their rows.
- 20 of 22 loops repeat event for event at the register level.
- The other two differ only in the free-running vibrato or wavetable phase of a bass note held across the
  loop.
