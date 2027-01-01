# Natsume GBA sound-driver music rips

This repo renders the music of the Game Boy Advance games that use Natsume's in-house sound driver (programmed by Iku Mizutani). The game list comes from `GBA_Audio_Drivers_Expanded_Catalog.xlsx` (every row whose driver finding is "Natsume").

* `tools/gsf2wav.c`: a GSF renderer built on the mGBA emulator core (`libmgba`). `tools/gbs2wav.c` does the same for GBS files on mGBA's Game Boy core. `--probe` mode records the driver's per-track state every frame.
* `tools/render_all.py`: batch-renders every set to tagged FLAC.
* `tools/fetch_gsf.sh`: downloads the GSF sets listed in `sources.tsv` from gsf.joshw.info.
* `tools/rip_natsume.py`: makes a GSF set from a ROM you dumped yourself (Natsume driver).
* `tools/time_natsume.py`: exact loop and end points, taken from the driver's own state. Lengths are intro + 2 loops, with a 10 s fade on looping songs.
* `tools/settags.py`: writes `length`/`fade`/`game`… tags into (mini)GSF files.
* `tools/ngp_z80scan.py`: finds the Z80 sound driver inside a Neo Geo Pocket (Color) ROM you dumped yourself. The 900H copies it into the 4 KB shared RAM, so it is stored verbatim in the ROM. The scanner reports its offset and size, and its similarity to reference drivers (`--refs`: C arrays or .bin files). Tested on the VGMlib homebrew ROM: offset 0x40, 640 bytes (true 638), similarity 0.97 to its own source and at most 0.08 to the others. Needs `pip install z80dis`.
* `tools/gbarun.c` + `tools/trace/`: a headless emulator runner and the trace scripts used to identify where each song plays (see `tools/trace/README.md`).
* `tracklists/*.json`: maps each minigsf to its track title, with the source of every title.

Rendered audio, GSF sets and ROMs are **not** committed. The repo is public, the music is copyrighted, and a GSF set made by `rip_natsume.py` contains the whole ROM.

## Quick start

```sh
sudo apt-get install libmgba-dev zlib1g-dev p7zip-full flac
make -C tools all                              # builds tools/gsf2wav and tools/gbarun
tools/fetch_gsf.sh gsf                         # ~11 MB of GSF sets
tools/render_all.py gsf out                    # -> out/<Game>/NN - Title.flac
```

## Coverage

Games released in pairs (Kabuto/Kuwagata, Metabee/Rokusho, Power/Speed) are one entry each. The Medarot sets also merge the Japanese and US releases, since their soundtracks are the same apart from a few listed variant tracks.

| Entry | Source | Tracks | Titled |
|---|---|---|---|
| Medarot Ni Core (Kabuto / Kuwagata) + Medabots: Metabee / Rokusho | **ripped here** from ROM dumps (A5KJ, A5QJ, A8BE) | 56 | 56 |
| Medarot G (Kabuto / Kuwagata) + Medabots AX (Metabee / Rokusho) | GSF (AGIJ + AK9E) | 31 | 31 |
| Medarot Navi (Kabuto / Kuwagata) | GSF (AVIJ) | 61 | 61 |
| Power Rangers: Wild Force | GSF (APWE) | 19 | 19 |
| WWF Road to WrestleMania | GSF (AWFE) | 33 | 33 |
| Keitai Denjuu Telefang 2 (Power / Speed) | **ripped here** from the Speed ROM (ATSJ); see note | 105 | 43 |
| Power Rangers S.P.D. | GSF (BRDE) | 23 | 13 |
| Power Rangers: Dino Thunder | GSF (BPOE) | 20 | 8 |
| Mobile Suit Gundam SEED: Battle Assault | GSF (BGNE) | 22 | 7 |
| Kidou Senshi Gundam SEED Destiny | GSF (B42J) | 31 | 6 |
| Power Rangers: Ninja Storm | GSF (BPWE) | 17 | 5 |
| Buffy the Vampire Slayer: Wrath of the Darkhul King | GSF (AVYE) | 19 (+2 silent skipped) | 4 |
| Family Tennis Advance | GSF (AATJ) | 17 | 4 |
| Hachiemon | GSF (A8EJ) | 17 | 4 |
| Monsters, Inc. | GSF (AMXE) | 18 | 4 |
| Samurai Deeper Kyo | GSF (AOSJ) | 22 | 4 |
| Neoromance Game: Harukanaru Toki no Naka de | GSF (ARNJ) | 30 | 3 |
| WWE Survivor Series | **ripped here** (BWWE) | 34 | 3 |
| WWE Road to WrestleMania X8 | **ripped here** (AW8E) | 28 | 5 |
| Angelique (AAGJ) | **ripped here** (AAGJ) | 32 | 3 |

"Angelique" (AAGJ) is a different game from *Fushigi no Kuni no Angelique* (AFAJ), which uses MP2000 and is excluded as requested.

### Medarot Ni Core + Medabots rip

* The driver routines were found by matching the Medarot G set's driver code byte for byte: play-BGM `0x080758D8` (Kabuto), `0x080758F0` (Kuwagata), `0x080749F4` (Medabots); work pointer `0x03007014`.
* The patch replaces `main()` at `0x080002B0`, after the game's own init, with `ldr r0,=song; bl playBGM; 1: svc 5; b 1b`. The driver keeps running from the game's VBlank handler.
* The BGM table has 54 entries. Songs 0, 1 and 53 are silent; songs 2–52 are music.
* Every song was rendered in full from all three ROMs and compared. Only songs 2 and 3 (Japan vs USA), song 5 (the ending, which differs in all three) and song 37 (Kuwagata) differ. Everything else is bit-identical, so it appears once.
* Rebuild from your own dumps:

  ```sh
  D="gsf/Medarot Ni Core + Medabots"
  tools/rip_natsume.py "Medarot Ni Core - Kabuto (Japan) (Rev 1).gba" "$D" 0x2b0 0x080758d8 0 53 --literal
  tools/rip_natsume.py "Medarot Ni Core - Kuwagata (Japan).gba"       "$D" 0x2b0 0x080758f0 0 53 --literal
  tools/rip_natsume.py "Medabots - Metabee (USA).gba"                 "$D" 0x2b0 0x080749f4 0 53 --literal
  tools/time_natsume.py tools/gsf2wav 0x03007014 0x14 0x74 13 "$D"/*.minigsf > "$D/time.tsv"
  tools/settags.py --timing "$D/time.tsv"
  ```
* Timing: `time_natsume.py`. It was validated on the human-timed Medarot G set, where it matches the rippers' tags to within 0.1 s on 29 of 30 songs.

### WWE Survivor Series, WWE Road to WrestleMania X8, Angelique, Telefang 2 (Speed)

| Game | play-BGM | BGM table | Patch | Notes |
|---|---|---|---|---|
| WWE Survivor Series | `0x0804C420` | `0x08273974` (36) | `main()` at `0x08000600` | Must come after `0x080005EC`, which copies the IRQ handler into IWRAM. |
| WWE Road to WrestleMania X8 | `0x0805BD10` | `0x082D2580` (31) | the game's BGM wrapper at `0x08000BAC` (`--frame-call 0x0805A4E8`) | Patching `main()` gives silence: the sequencer only runs once the game's later init has happened. Instead the game boots normally, and its first BGM request plays the selected song forever. The 13.7 s boot is cut with the `skip=` tag. Song 15 is silent. |
| Angelique | `0x0803A6E4` | `0x08053FC0` (34) | `main()` at `0x0800046A` | The Telefang 2 driver revision. Of three look-alike play routines, this one drives the multi-track BGM; `0x0803A818` drives a single track (SFX). |
| Telefang 2 Speed | `0x081DB2EC` | – | `0x08127410` (same place as the Power set's patch) | Songs 107–110 are past the table. |

```sh
tools/rip_natsume.py "WWE - Survivor Series (USA, Europe).gba" "gsf/WWE - Survivor Series" 0x600 0x0804c420 0 35
tools/rip_natsume.py "WWE - Road to WrestleMania X8 (USA, Europe).gba" "gsf/WWE - Road to WrestleMania X8" 0xbac 0x0805bd10 0 30 --frame-call 0x0805a4e8
tools/rip_natsume.py "Angelique (Japan).gba" gsf/Angelique 0x46a 0x0803a6e4 0 33
tools/rip_natsume.py "Keitai Denjuu Telefang 2 - Speed (Japan).gba" "gsf/Keitai Denjuu Telefang 2 - Speed" 0x127410 0x081db2ec 0 106
# timing with absolute track-table addresses (ptr 0):
#   SS 0x03006904, X8 0x030046B4 (then settags ... skip=13.6), Angelique 0x03001138, Telefang Speed 0x030043D8
tools/time_natsume.py tools/gsf2wav 0 0x03006904 0x74 13 "gsf/WWE - Survivor Series"/*.minigsf > ss.tsv
tools/settags.py --timing ss.tsv --cap 240
```

`--cap 240`: if intro + 2 loops runs past 4 minutes, the length becomes intro + 1 loop. A few songs have channels that loop at different lengths, so the whole song only repeats after 5–6 minutes.

### Telefang 2: why the Speed rip replaces the gsf.joshw.info Power set

* **Same music.** Every song's sequence data in Speed matches Power's at a constant 0x314-byte relocation. The only byte differences are embedded jump/loop addresses, which are exactly 0x314 apart. The song indices are the same too, so the existing titles still apply.
* **Different tempo.** I compared the driver's sequence positions in the real Speed game with both rips. My Speed rip stays frame-exact with the game (constant offset, zero spread). The Power GSF set drifts by about 3% (a 115-frame spread over one song).
* **The same check on every other community set,** using attract-mode demos with no input, matched the real game frame for frame: SPD, Dino Thunder, Ninja Storm, Monsters Inc., Hachiemon, Samurai Deeper Kyo, Buffy, Gundam SEED Battle Assault, Harukanaru and Family Tennis all had zero spread; SEED Destiny had a 3-frame spread. So Telefang 2's Power set was the only outlier.
* **My own rips:** WWE Survivor Series, Angelique and Medarot Ni Core were checked the same way and match the real games.

## How titles were assigned

Every title records its source in the tracklist JSON:

* **Published listings tied to exact indices.** KHInsider game rips (Medarot G/AX, Medarot Navi, Medabots Metabee, Wild Force, WWF): the album order and durations match the GSF/driver timings track for track. For Medabots Metabee, KHInsider's durations equal my intro + 2 loops for most tracks. Telefang 2: YouTube chapter list made from the same GSF set.
* **Emulator trace (ROM dumps).** `tools/trace/` runs the real game and fingerprints every song by the sequence addresses its tracks visit. It logs which song starts on which frame, and takes a screenshot of the scene. Titles such as "Title Screen", "M.O.S. Main Menu", "Red Ranger Stage Theme" or "Battle - Heliopolis" are named after what is on screen when that song plays. SPD's stage themes follow the playable Ranger: setting the character byte at `0x030000B0` switches both the sprite and the song.
* **Not yet reached:** songs that only play deeper in a game (later stages, bosses, endings). The input bot can't get past platforming sections, so these stay `[untitled]` with `"status": "UNRESOLVED"`. Reaching them needs per-game stage-select hacks or passwords. **No titles were invented.**
* WWE X8 / Survivor Series: KHInsider has gamerip albums for both. The pages block automated fetching from this environment, so their titles have not been applied yet. Only trace-confirmed scene titles are used for now.
* KHInsider lists two tracks as "Robattle Victory" (songs 14 and 28). Song 14 is played from the main Robattle module. Song 28 is played only from `0x08031008`, which also plays "Robattle Time's up", so it is labelled "(alternate fanfare)" until its scene is confirmed.

## Hardware accuracy

`gsf2wav` loads the GSF's `_lib` and the minigsf overlay into a cartridge image and boots it on mGBA's cycle-counted ARM7TDMI and APU:

* DirectSound FIFOs are clocked by the emulated timers and DMA, exactly as the game programs them. There is no sample interpolation or "enhancement".
* The four PSG channels, the SOUNDCNT_H volume and panning bits, and the 10-bit SOUNDBIAS clamp are all emulated, so clipping happens where the real DAC clips.
* The stepped DAC output is captured through mGBA's band-limited synthesis (blip_buf) at 48 kHz, 16-bit. Like the GBA's AC-coupled audio path, that stage removes DC.
* Every track gets the same fixed output gain (mGBA volume 0x80, i.e. -6 dB), applied after the hardware clamp. At full gain, the DC removal pushed loud tracks' negative peaks past the 16-bit range, a clip that real hardware doesn't have. There is no per-track normalisation and no ReplayGain, so relative levels between tracks and games are preserved.
* The BIOS is mGBA's HLE (no Nintendo BIOS image is used). The calls seen while ripping (VBlankIntrWait, CpuSet) are ones mGBA implements in HLE.
* `length`/`fade` come from the GSF set's tags (timed by the rippers, or by `time_natsume.py` for the new rips), with a linear fade.

Limits:

* The Debian `libmgba` is version 0.10.2. Later mGBA versions refine audio further, notably sampling tied to the SOUNDBIAS resolution.
* This is emulation. A capture from real hardware would be the only ground truth, and none was compared against.

## Mushiking on the Natsume driver

`analysis/` compares every MP2000 GSF set on gsf.joshw.info with the Natsume rips (`analysis/results/report.md`).
The closest MP2000 game is *Kouchu Ouja Mushiking: Greatest Champion he no Michi*. `port/` converts its music to
run on the Natsume driver (Kabuto's sound engine). The method, the driver details it relies on and per-song
results are in [`port/README.md`](port/README.md).

`port/` also contains `gba2gbc.py`, which arranges *Monsters, Inc.*'s GBA music for the 2001 Natsume GBC
driver and plays it on Medarot 5's sound engine. See the second half of [`port/README.md`](port/README.md).

## Quintet ("Ochiai") driver vs MP2000

The same comparison (`analysis/compare.py --target`) was run for the GBA driver used by Magical Houshin (Quintet), Robot Poncots 2 (Red), Super Robot Taisen A/R/D/J, Blender Bros. and Doubutsu-jima no Chobigurumi (A.I). It is Quintet's driver: the Super Robot Taisen A/R credits list the whole sound staff as Quintet employees, with *sound program* by Masaya Hashimoto (Quintet's co-founder, director and programmer of ActRaiser), and Quintet's staff list credits him with Magical Houshin's sound driver. Quintet supplied the sound for the A.I and Red games as a contractor. The code and file names here say "Ochiai" (after composer Takako Ochiai, credited on all eight games) because that name was chosen before the credits were found. The run used 96 tracks (12 per game) against the same 8,315 MP2000 tracks. Reports: `analysis/results_ochiai/` (all eight games) and `analysis/results_ochiai_1b/` (Magical Houshin + Chobigurumi only, the plainest build).

The closest MP2000 game is *Sonic Pinball Party* (overall distance 1.057). It ranks 1st overall and 1st game-weighted, and ties with *Get Ride! AmDriver* (1.063) on average rank over five views. Those views are: all eight games, game-weighted, all eight without the hardware group, build 1b, and build 1b without the hardware group. Sonic Pinball Party uses the PSG wave channel for 72 % of frames (MP2000 average 20 %) and runs DirectSound at about 10.5 kHz (MP2000 average 16 kHz), both close to the Ochiai driver. The hardware group barely separates MP2000 games here: every one is 3.9–4.2 away. The Ochiai driver clocks its two FIFOs from two timers, keeps DirectSound below full volume half the time and varies its sample rate, and no MP2000 game does any of that.

## Sonic Pinball Party on the Ochiai driver

`port/ochiai/` arranges all 49 Sonic Pinball Party songs for Quintet's GBA driver (called "Ochiai" in the code) in the Magical Houshin style. It includes a full decode of the driver's sound archive and bytecode, a host built on the Magical Houshin rip, and the arranger. Against the originals: mean chroma similarity 0.867, log-mel 0.992. The timbre stays close to Sonic Pinball Party while stereo, rhythm and hardware use move to the Ochiai driver (see `port/ochiai/README.md`).

## About the driver

VGMPF has no detailed reconstruction of this driver. Its "Game Boy Advance sound drivers" page only lists the games. The Natsume and Iku Mizutani pages say that Mizutani reprogrammed his Game Boy driver for the GBA, adding PCM instruments, and that it was licensed to Ruby Party.

The GSF readmes add some details: the Hachiemon set documents `sub_8069E94` as play-BGM (r0 = song index) and `sub_806A07C` as play-SFX, with per-track state at `0x03000174 + N*0x74`. They also note that Family Tennis Advance uses an earlier version of the Hachiemon driver.

## Neo Geo Pocket sound drivers

A survey made with `tools/ngp_z80scan.py --group` over 90 Neo Geo Pocket / Color ROM dumps and both BIOS images (no ROM data is in this repository). It was run to check whether the Magical Houshin / A.I GBA music format (used by Robot Poncots 2, Super Robot Taisen A/R/D/J, Blender Bros., Chobigurumi and Magical Houshin, 2001–2005) has a Neo Geo Pocket ancestor. It does not: no NGP ROM contains that format (at most 8 of its pan commands, against 1,736 in Magical Houshin). No NGP game was published by Quintet, A.I, Red, Tamsoft or Banpresto.

Almost every NGP game uses SNK's own Z80 driver, which also sits at the start of the BIOS. Games upload it with an SNK library routine (`LD XDE,0x7000 … LD XHL,<source>`, a fixed 4 KB block). Builds are told apart by their first 0x600 bytes. Families group builds whose operand-masked opcode sequences are at least 45 % similar.

| Build | Games | Examples |
|---|---|---|
| A1 (`1649cc91`) | 60 | Metal Slug 1st Mission, KOF R-1/R-2, Samurai Shodown! 1/2, Last Blade, Neo Turf Masters, Puyo Pop, Rockman Battle & Fighters, Pac-Man, the Aruze pachi-slot games |
| A2 (`56b01118`) | 16 | early titles: Pocket Tennis, Baseball Stars, Melon-chan, Neo Poke Pro Yakyuu, Tsunagete Pon!/Puzzle Link, Shougi no Tatsujin, and their Color versions |
| A3, A4 | BIOS | the copy at the start of the BIOS (beta and retail) |
| B1 (`83f5ffe3`) | 9 | Sonic Pocket Adventure, SNK vs. Capcom Match of the Millennium, Metal Slug 2nd Mission, SNK Gals' Fighters, KOF Battle de Paradise, Big Bang Pro Wrestling |
| B2 (`7612347e`) | 3 | Cool Cool Jam, Card Fighters 2 Expand Edition, Super Real Mahjong Premium Collection |
| B3 (`bf9cb4e7`) | 1 | Nige-ron-pa |

Family A (A1–A4) shares one vector layout: reset `DI; LD SP,00C0h; JP`, RST helpers at 08–30, a VBlank IRQ at 38 and the mailbox NMI at 66. Family B is a larger rewrite, with about 2.5 KB of fixed code. B2 and B3 use their own upload code instead of SNK's loader. No driver was found in the Pusher prize-machine program. The homebrew VGMlib test ROM uses its own VGM player, and also carries a copy of build A1, apparently linked in from the official SDK library.

## GAX Sound Engine (Shin'en)

130 of the 139 GAX games in the GBA driver catalog are rendered on the mGBA core: 82 ripped from ROMs with `gax/gaxrip.py`, 4 GAX 1.99 games with `gax/gaxrip_v1.py`, a Gaxtapper port that also handles the cases where Gaxtapper-style rips crash or play silent or quiet; 47 from JoshW's GSF sets; and Tony Hawk's Pro Skater 3, whose JoshW set was broken (GAX 2.11 parameter layout) and is re-ripped from its own library. Details, coverage lists and the render script: [`gax/`](gax/README.md).

## Lost Spatula (GHX) arranged for GAX

The 16 songs of *SpongeBob SquarePants: Legend of the Lost Spatula* (GBC, Shin'en's GHX driver) arranged in the
style of the SpongeBob GBA games and played by *Battle for Bikini Bottom*'s own GAX 3 engine and instruments:
- arpeggio chords become the games' chord samples;
- melodies are doubled the way each BfBB model song doubles them;
- each song is mixed to its model's balance;
- loops are exact.

Tools and findings (GHX transcription, the GAX 3 song writer, mix calibration):
[`port/ghx_gax/`](port/ghx_gax/README.md). `tools/gbs2wav` now clears work RAM before the GBS init, as GBS
players do: GHX otherwise switches the APU off from an uninitialised fade counter, and two songs lose their echo.

## Iridion 3D (GAX) arranged for GHX

All 22 songs of *Iridion 3D* (GBA, GAX) arranged for GHX, Shin'en's Game Boy Color engine, and played by
the GHX driver and instruments of *Spider-Man 2: The Sinister Six*. That game was chosen out of the 26 GHX
GBS sets for its driver version (Ver.01206t, the one current when Iridion 3D shipped) and its instrument
palette.
- Chords become the host's fixed-arpeggio chord instruments.
- The bass plays on the wavetable synth and the drums on the noise kit, used as the host uses them.
- One bank per few songs, with exact loops.

Tools, the GHX format and the findings: [`port/iridion_ghx/`](port/iridion_ghx/README.md).

## Power Pro Kun Pocket 3-7 and Pawa Poke Dash arranged for the Game Boy Color

424 GBA songs arranged for the four channels of the Game Boy Color and played by the driver of *Power Pro Kun Pocket 1* and *2*. The
rules come from tunes that exist in two versions: 42 songs of *Pocket 1&2* (GBA) against their GBC originals, and three full/PSG-only
pairs in *Pocket 3* and *6*. Tools, checks and findings: [`port/ppk_gbc/`](port/ppk_gbc/README.md).

## Three Nicktoons DS soundtracks on Natsume's GBA driver

All 73 tracks of *Nicktoons: Battle for Volcano Island*, *Nicktoons: Attack of the Toybots* and *SpongeBob SquarePants featuring Nicktoons: Globs of Doom* (DS, music by
Natsume) arranged for the sound driver of Natsume's GBA games. Each track is modelled on one to four songs of those games, as many as its sections need: their drum patterns, bass figures, stabs, echo
voices, instruments and mix carry the DS tune and chords. Tools, checks and the table of models: [`port/nick_natsume/`](port/nick_natsume/README.md).

## Konami KCEJ "GUN" driver

*Animal Yokochou: Doki Doki Kyuushutsu Daisakusen! no Maki* (the one GUN-driver game missing from JoshW's
archive), ripped from the ROM by patching the game's startup to call its play-song and driver-update
routines. The 37 songs have loop points found from the audio. Addresses and method: [`gun/`](gun/README.md).

## Natsume, Quintet, GUN and GAX drivers against every MP2000 game

`analysis/drvstats/` plays every song on the mGBA core and logs the sound hardware frame by frame (`tools/gsf2wav --deep`, plus
`--probe` for GUN's mixer and GAX's song-channel records). Each driver's games are averaged into one profile, with each game counting once. Every MP2000 game
(764 games, 8,111 songs) is then ranked against that profile in 11 categories: hardware handling, PSG channel use, PSG ADSR,
wave-channel shape, PSG loudness, shared PCM recordings, PCM loops, PCM ADSR, PCM channel use, PCM loudness and PCM sample rate.
A distance of 1 is one clear step away, and 5 is the cap.

| driver | games (songs) | closest MP2000 game | next | its own games sit at | report |
| --- | --- | --- | --- | --- | --- |
| Natsume | 20 (483) | Final Fight One 1.38 | MMBN 1.41, Rockman EXE 4.5 1.43 | 0.43–1.49 | `results/` |
| Quintet ("Ochiai") | 13 (381) | Mega Man Battle Network 1.08 | MMBN5 1.22, MMBN3 1.32 | 0.34–0.95 | `results_quintet/` |
| GUN 2001–2003 | 13 (445) | Mega Man Battle Network 0.74 | Tekken Advance 0.82, Sonic Advance 0.85 | 0.68–1.27 | `results_gun_2001_2003/` |
| GUN 2003–2006 | 15 (422) | J-League Pocket 0.95 | Tekken Advance 0.96, Momotarou Dentetsu G 0.99 | 0.57–2.46 | `results_gun_2003_2006/` |
| GUN, songs without PSG | 10 (158) | The Barbie Diaries: High School Mystery 0.81 | Yu-Gi-Oh! Destiny Board Traveler 0.84 | 0.43–0.99 | `results_gun_pcm_only/` |
| GUN 2001–2003, songs with PSG and PCM | 13 (435) | Mega Man Battle Network 0.74 | Tekken Advance 0.83, Sonic Advance 0.85 | 0.68–1.27 | `results_gun_2001_2003_psg_pcm/` |
| GUN 2003–2006, songs with PSG and PCM | 12 (266) | Power Pro Kun Pocket 3 0.98 | Tekken Advance 0.98, Momotarou Dentetsu G 1.00 | 0.63–1.24 | `results_gun_2003_2006_psg_pcm/` |
| GUN (both families), songs with PSG and PCM | 25 (701) | Tekken Advance 0.71 | Sonic Advance 3 0.84, Summon Night Craft Sword 0.85 | 0.64–1.34 | `results_gun_psg_pcm/` |
| GAX (Shin'en), all builds | 124 (1,242) | Shin Megami Tensei Devil Children: Puzzle de Call! 0.79 | Fruits Mura no Doubutsu-tachi 0.90, Mario Golf: Advance Tour 0.91 | 0.36–1.75 | `results_gax/` |
| GAX, against MP2000 games without PSG | 124 (1,242) | Strawberry Shortcake: Sweet Dreams 0.84 | Inspector Gadget Racing 0.86, SMT Devil Children: Koori no Sho 0.90 | 0.42–2.01 | `results_gax_pcm_only/` |
| GAX 1.99 | 5 (42) | Backyard Baseball 2007 1.01 | The Pinball of the Dead 1.01, Fruits Mura no Doubutsu-tachi 1.02 | 0.46–0.71 | `results_gax_1_99/` |
| GAX 2 | 31 (278) | SMT Devil Children: Puzzle de Call! 0.83 | Super Bust-A-Move 0.88, Koukou Juken Advance: Eigo Koubun-hen 0.93 | 0.39–1.71 | `results_gax_2/` |
| GAX 3 | 88 (922) | SMT Devil Children: Puzzle de Call! 0.88 | Fruits Mura no Doubutsu-tachi 0.94, Strawberry Shortcake: Sweet Dreams 0.96 | 0.36–1.68 | `results_gax_3/` |

Each report gives the closest game per category, the top 40, every measure against the MP2000 median, and the driver's own games
against their average. `ranking.csv` has all the games.

**Quintet.** The earlier comparison in `analysis/` (above) found Sonic Pinball Party. That comparison used other measures and 12 tracks per game.
This one ranks Sonic Pinball Party 24th (1.75), and the Battle Network games take four of the top five places.

**GUN, two families.** The GUN games are split by their driver code. `gunfamily.py family` plays two songs per game with
`tools/gsfcov ... exec`, keeps the Thumb code that ran, and masks operands that only encode addresses. It then counts the
6-instruction windows each game shares with anchor games. The old anchors are Captain Tsubasa and the two Rave games; the new
anchors are Animal Yokochou, Minna no Ouji-sama and the two Mermaid Melody games. Per-game shares are in `results_gun_families.csv`.
- **2001–2003 family:** 30–62 % of windows shared with the old anchors and 3–10 % with the new. Rave Master is a transitional build
  (19 %/20 %) and is grouped with the Rave games. The three 2001 games (Dungeon Dice Monsters, GetBackers, Duel Monsters 5) are on an
  earlier build again, with 12-byte mixer channels and 2–5 % shared with either family. Without them the 2001–2003 ranking starts
  Tekken Advance 0.91, Sonic Advance 0.97, Sonic Advance 3 0.98.
- **2003–2006 family:** 26–48 % shared with the new anchors and 10–19 % with the old. Tennis no Ouji-sama: Aim at the Victory
  (December 2002) is already on the new code.
- **Across the split:** the new family's games score a median 1.42 against the old profile, and the old family's games score 1.69
  against the new. Each family's own games have a median of 0.92 and 1.06 against their own profile.

**Mermaid Melody.** Both Mermaid Melody games play no PSG at all, so three PSG categories sit at the cap. That puts them 2.40 and 2.47
from the 2003–2006 average. Over the seven non-PSG categories they are at 1.07 and 1.16.

**Songs without PSG.** `rank.py --pcm-only` keeps only the GUN songs in which no PSG channel plays a note, from the 10 games with at
least three such songs. It ranks them against the 341 MP2000 games that play no PSG note in any measured song, and drops the PSG
categories and the two PSG hardware settings. The GUN side includes both Mermaid Melody games (every song), WCT 2004 (11 of 12),
7 Trials to Glory (22 of 27), Minna no Ouji-sama (22 of 32) and Kami no Kijutsu (7 of 37). Second place goes to KCE Japan's own MP2000
game *Yu-Gi-Oh! Destiny Board Traveler*, which shares 7 recordings with these GUN games.

**Songs with both PSG and PCM.** `rank.py --with-psg` keeps, on both sides, only the songs in which a PSG channel plays a note and
PCM plays too. It scores all 11 categories, and every game's profile is built from those songs alone. That gives 3,400 songs from the
347 MP2000 games with at least three such songs. The 2001–2003 result barely moves, since 435 of its 445 songs already use both.
The 2003–2006 family loses both Mermaid Melody games and WCT 2004, which have fewer than three such songs, and its own games then sit
at 0.63–1.24 instead of 0.57–2.46. Its top ten is mostly Konami's own MP2000 games: Power Pro Kun Pocket 3 (1st), J-League Pocket 1 and 2
(KCE Osaka, 4th and 5th), *Mermaid Melody: Pichi Pichi Party* (KCE Japan, December 2003, 6th) and Croket! 2 and 3 (KCE Studios). None of
them shares a recording with the GUN games. Across the split, the new family's games score a median 1.24 against the old profile and
the old family's games 1.70 against the new.

**GAX.** Shin'en's GAX Sound Engine mixes every song channel in software into one RAM buffer, so the PSG plays no notes. `gaxrec.py`
finds each set's song-channel records in work RAM from a `--probe` run. A record holds the pattern read pointer, the instrument, the
sample position, the pitch, the envelope level and the channel volume. Three engine families come out of the record layouts:
- **GAX 3** (0x48-byte records, builds 3.0–3.05B): 88 games. A tick counter marks each note-on.
- **GAX 2** (0x58- or 0x5C-byte records, builds 1.99f–2.3B): 31 games. F-14 Tomcat's build 1.99f already has this layout. Most
  builds mark a note with a byte that counts down from 0xFF. Bruce Lee, Treasure Planet, Santa Claus Junior and CT Special Forces use
  the tick counter.
- **GAX 1.99** (0x58-byte records with the pitch and countdown at other offsets): Fortress, European Super League, Tony Hawk's
  Pro Skater 2, Iridion 3D and Earthworm Jim.

The 124 games come from 45 of JoshW's GSF sets and 79 GSF rips of ROMs (`gax/gaxrip.py`, or `gaxrip_v1.py` for GAX 1.99). The rips are
not in the repo. Where a rip has no length tag, `songlen.py` finds each song's length. GAX 1.99 rips boot the game first, so a `skip=`
tag gives where the music starts. Records are found over the whole song, because some channels only start late.

Left out:
- Spy Kids Challenger: its GSF set runs MP2000.
- Seven games whose music streams as long recordings, with no notes to read: Tony Hawk's Underground 2, Baldur's Gate: Dark Alliance,
  Ghost Rider, Road Rash: Jailbreak, Harry Potter: Quidditch World Cup, Top Spin 2 and SSX 3.
- Digital Eclipse's 2003 *The Cat in the Hat* and *Kim Possible: Revenge of Monkey Fist*, which are MP2000. The *Cat in the Hat* that
  is measured is NewKidCo's 2005 game (BCTE, GAX 3.05).

Iridion II's set holds 256 mixes of its title tune. It is measured from its own songs plus one of the mixes.

No GAX game plays a PSG note, so PSG ADSR, wave-channel shape and PSG loudness have no GAX value to compare. `rank.py` drops a
category when the target has no value in it, and the overall distance is then the mean of the other 8 categories. PSG channel use and
the hardware settings still count against MP2000 games that play the PSG.

Hardware handling is never close: the nearest MP2000 game is at 1.65 and the median at 2.60. Every GAX game routes its FIFO to both
speakers, sets the PSG master volume (NR50) to 0 and sets the PSG/DirectSound mix to 25 %, and nearly all feed only one FIFO. GAX
also plays its samples faster than MP2000: 19.2 kHz on average against an MP2000 median of 14.0 kHz, with 64 % of its distinct
recordings at 16 kHz or more. GAX stores no sample rate, so the rate each sample is played at stands in for it.

The PCM-only run (`--pcm-only 1`) ranks against the 341 MP2000 games with no PSG note and drops the two PSG hardware settings.
Hardware handling then falls to 0.08 for the closest game.

Family split, each ranked with `--others` set to the other two families:
- **GAX 1.99:** its five games sit at 0.46–0.71 from their own average, but no MP2000 game comes closer than 1.01. The GAX 2 and
  3 games score a median 1.19 against the GAX 1.99 profile.
- **GAX 2 and GAX 3:** the games outside each family score a median 0.78 against the GAX 2 profile and 0.85 against the GAX 3
  profile. Both profiles put *Shin Megami Tensei Devil Children: Puzzle de Call!* first.

Rebuild GAX: `gaxrec.py <one song per set> --json gax_cfg.json`, `songlen.py <rip dirs> --json lengths.json`, then
`mkjobs.py gax jobs.jsonl <set dirs> --driver gax --gax-records gax_cfg.json --lengths lengths.json`, `extract.py`, `rank.py`
(`--pcm-only 1`, or `--others`) and `report.py`. `members.json` in each results folder holds the text of the report's members
paragraph.

Rebuild: `mkjobs.py` (with `--driver gun --gun-channels gun_channels.json` for GUN, or `--driver quintet`), then `extract.py`,
`rank.py` and `report.py`. `gun_channels.json` gives each GUN game's mixer channel records in IWRAM; `gunfamily.py channels`
finds them.
