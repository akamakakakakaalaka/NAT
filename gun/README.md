# Konami KCEJ "GUN" sound driver

33 GBA games in the catalog use the sound driver of Konami Computer Entertainment Japan's GUN team:
Yu-Gi-Oh!, Shaman King, Tennis no Ouji-sama, Hikaru no Go, Mermaid Melody, GetBackers and others.
JoshW's GSF archive (loveemu's rips) covers most of them. *Animal Yokochou: Doki Doki Kyuushutsu
Daisakusen! no Maki* (BAYJ) was missing; it is ripped here from the ROM. JoshW's *Animal Yokochou* set
is the other game, *Doki Doki Shinkyuu Shiken*, which uses MP2000.

## How the driver is driven

loveemu's rips all patch the game's own startup after its sound init:
- `movs r0, #song` (the byte each minigsf overwrites);
- `bl play_song`;
- a loop that waits for the frame and calls the driver update (in Gegege no Kitarou), or halts and leaves
  the update to the IRQ (in the Yu-Gi-Oh! GX / Ultimate Masters revisions).

In Animal Yokochou:

| | address |
| --- | --- |
| setup (same code as Gegege's 0x08035F70) | 0x0803C4CC |
| sound driver init (`ldr r0, =...; bl`) | 0x0803EEF0, called at 0x080004A4 |
| play song: `play(song)` = core(song, 0); posts a request at work+0x366 | 0x0803E108 (core 0x0803E0C4) |
| play sound effect (8 slots of 0x28 bytes) | 0x0803E304 |
| driver update, once per frame from the main loop | 0x0803DF54 |
| driver work area | 0x03000480 (mixer channels 0x18 bytes apart from 0x03000820) |

Play-song was found from call sites (`callstats.py`): it is the function the game calls with the most
`movs r0, #n; bl` pairs whose n stays in the song range (2–36). The sound-effect call has 70 distinct
numbers. The update was matched against the same routine in all four reference rips.

```sh
python3 tools/rip_natsume.py "Animal Yokochou - Doki Doki Kyuushutsu Daisakusen! no Maki (Japan).gba" out \
    0x4ba 0x0803e108 0 36 --frame-call 0x0803df54
```

The stub goes at 0x080004BA, after the game's hardware, sound and interrupt setup: `movs r0, #song;
bl 0x0803E108`, then `svc 5; bl 0x0803DF54` every frame. The output holds the whole ROM, so keep it
private.

Songs 0–36 are music; numbers past 36 read beyond the song table and give silence or noise.

## Timing

The sequencer does not keep absolute ROM pointers, so `tools/audioloop.py` finds loops from a long
render instead. Emulation is deterministic, so a loop repeats its audio:
- **loop:** the shortest lag at which the log-spectrogram repeats over the second half of the render;
- **intro:** the earliest point from which at least 95% of frames repeat, with the next 3 s mostly
  repeating;
- **one-shots:** songs that go silent end there.

29 songs loop (13.8–102 s; intros up to 5.3 s, except track 30's 23.5 s first pass). Tracks 0 and 2 are
long one-shots (22.6 s, 103 s), and 21–26 are jingles (3–7 s).

## Which driver build it is

The public GSF rips zero every byte the music never touches, so comparing them with a full ROM makes
the sound-effect and control code look unique to the full ROM. For a fair comparison the set was
blanked the same way: `tools/gsfcov` recorded every ROM byte executed or read while each of the 37
songs played for 240 s, and `tools/gsfblank.py` zeroed the rest. The blanked library keeps 1.47 MB of
the 16 MB ROM (1.1 MB compressed), and all 37 songs render byte-identical to the full-ROM set.

Against the other GUN GSF sets, instruction by instruction, over the code both sets keep:

| set | date | identical |
| --- | --- | --- |
| Shaman King: Master of Spirits (BSOE) | 2004-11-09 | 99.2% |
| Shaman King: Master of Spirits 2 (B2ME) | 2005-08-02 | 99.2% |
| Yu-Gi-Oh! GX Duel Academy (BYGJ) | 2005-11-13 | 98.2% |
| Tennis no Ouji-sama 2004 (B4GJ) | 2004-03-18 | 97.4% |
| Yu-Gi-Oh! Ultimate Masters 2006 (BY6J) | 2006-02-23 | 97.1% |

Every remaining "difference" is a literal-pool word (an address constant read as an instruction),
which changes only because the driver sits at a different address in each game. Of the 2,908
instructions the set keeps, all but 48 appear in at least one other GSF set, and those 48 are all such
address constants. Animal Yokochou uses the same 2004–2006 16-track build as the Shaman King and late
Yu-Gi-Oh! games. Its songs also play correctly when Yu-Gi-Oh! GX's song and instrument data is swapped
in, with the same pitch, timing and levels.
