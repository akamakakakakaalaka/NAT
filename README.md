# Natsume GBA sound-driver music rips

This repo renders the music of the Game Boy Advance games that use Natsume's in-house sound driver (programmed by Iku Mizutani). The game list comes from `GBA_Audio_Drivers_Expanded_Catalog.xlsx` (every row whose driver finding is "Natsume").

* `tools/gsf2wav.c`: a GSF renderer built on the mGBA emulator core (`libmgba`). `--probe` mode records the driver's per-track state every frame.
* `tools/render_all.py`: batch-renders every set to tagged FLAC.
* `tools/fetch_gsf.sh`: downloads the GSF sets listed in `sources.tsv` from gsf.joshw.info.
* `tools/rip_natsume.py`: makes a GSF set from a ROM you dumped yourself (Natsume driver).
* `tools/time_natsume.py`: exact loop and end points, taken from the driver's own state. Lengths are intro + 2 loops, with a 10 s fade on looping songs.
* `tools/settags.py`: writes `length`/`fade`/`game`… tags into (mini)GSF files.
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
| Keitai Denjuu Telefang 2 (Power / Speed) | GSF (ATPJ) | 105 | 43 |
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
| Angelique (AAGJ) | no GSF, no dump supplied | – | – |
| WWE Road to WrestleMania X8 | no GSF, no dump supplied | – | – |
| WWE Survivor Series | no GSF, no dump supplied | – | – |

"Angelique" (AAGJ) is a different game from *Fushigi no Kuni no Angelique* (AFAJ), which uses MP2000 and is excluded as requested.

### Medarot Ni Core + Medabots rip

* The driver routines were found by matching the Medarot G set's driver code byte for byte: play-BGM `0x080758D8` (Kabuto), `0x080758F0` (Kuwagata), `0x080749F4` (Medabots); work pointer `0x03007014`.
* The patch replaces `main()` at `0x080002B0`, after the game's own init, with `ldr r0,=song; bl playBGM; 1: svc 5; b 1b`. The driver keeps running from the game's VBlank handler.
* The BGM table has 54 entries. Songs 0, 1 and 53 are silent; songs 2–52 are music.
* Every song was rendered in full from all three ROMs and compared. Only songs 2 and 3 (Japan vs USA), song 5 (the ending, which differs in all three) and song 37 (Kuwagata) differ. Everything else is bit-identical, so it appears once.
* Rebuild from your own dumps:

  ```sh
  D="gsf/Medarot Ni Core + Medabots"
  tools/rip_natsume.py "Medarot Ni Core - Kabuto (Japan) (Rev 1).gba" "$D" 0x2b0 0x080758d8 0 53
  tools/rip_natsume.py "Medarot Ni Core - Kuwagata (Japan).gba"       "$D" 0x2b0 0x080758f0 0 53
  tools/rip_natsume.py "Medabots - Metabee (USA).gba"                 "$D" 0x2b0 0x080749f4 0 53
  tools/time_natsume.py tools/gsf2wav 0x03007014 0x14 0x74 13 "$D"/*.minigsf > "$D/time.tsv"
  tools/settags.py --timing "$D/time.tsv"
  ```
* Timing: `time_natsume.py`. It was validated on the human-timed Medarot G set, where it matches the rippers' tags to within 0.1 s on 29 of 30 songs.

## How titles were assigned

Every title records its source in the tracklist JSON:

* **Published listings tied to exact indices.** KHInsider game rips (Medarot G/AX, Medarot Navi, Medabots Metabee, Wild Force, WWF): the album order and durations match the GSF/driver timings track for track. For Medabots Metabee, KHInsider's durations equal my intro + 2 loops for most tracks. Telefang 2: YouTube chapter list made from the same GSF set.
* **Emulator trace (ROM dumps).** `tools/trace/` runs the real game and fingerprints every song by the sequence addresses its tracks visit. It logs which song starts on which frame, and takes a screenshot of the scene. Titles such as "Title Screen", "M.O.S. Main Menu", "Red Ranger Stage Theme" or "Battle - Heliopolis" are named after what is on screen when that song plays. SPD's stage themes follow the playable Ranger: setting the character byte at `0x030000B0` switches both the sprite and the song.
* **Not yet reached:** songs that only play deeper in a game (later stages, bosses, endings). The input bot can't get past platforming sections, so these stay `[untitled]` with `"status": "UNRESOLVED"`. Reaching them needs per-game stage-select hacks or passwords. **No titles were invented.**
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

## About the driver

VGMPF has no detailed reconstruction of this driver. Its "Game Boy Advance sound drivers" page only lists the games. The Natsume and Iku Mizutani pages say that Mizutani reprogrammed his Game Boy driver for the GBA, adding PCM instruments, and that it was licensed to Ruby Party.

The GSF readmes add some details: the Hachiemon set documents `sub_8069E94` as play-BGM (r0 = song index) and `sub_806A07C` as play-SFX, with per-track state at `0x03000174 + N*0x74`. They also note that Family Tennis Advance uses an earlier version of the Hachiemon driver.
