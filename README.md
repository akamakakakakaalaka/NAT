# Natsume GBA sound-driver music rips

This repo renders the music of the Game Boy Advance games that use Natsume's in-house sound driver (programmed by Iku Mizutani). The game list comes from `GBA_Audio_Drivers_Expanded_Catalog.xlsx` (every row whose driver finding is "Natsume").

* `tools/gsf2wav.c`: a GSF renderer built on the mGBA emulator core (`libmgba`).
* `tools/render_all.py`: batch-renders every set to tagged FLAC.
* `tools/fetch_gsf.sh`: downloads the GSF sets listed in `sources.tsv` from gsf.joshw.info.
* `tracklists/*.json`: maps each minigsf to its track title, with the source of every title.

Rendered audio is **not** committed. The repo is public, and the music is copyrighted.

## Quick start

```sh
sudo apt-get install libmgba-dev zlib1g-dev p7zip-full flac
make -C tools                                  # builds tools/gsf2wav
tools/fetch_gsf.sh gsf                         # ~11 MB of GSF sets
tools/render_all.py gsf out                    # -> out/<Game>/NN - Title.flac
```

## Coverage

| Game (spreadsheet name) | Source | Tracks | Real titles |
|---|---|---|---|
| Buffy the Vampire Slayer: Wrath of the Darkhul King | GSF (AVYE) | 19 (+2 silent entries skipped) | none verifiable |
| Family Tennis Advance | GSF (AATJ) | 17 | none verifiable |
| Hachiemon | GSF (A8EJ) | 17 | none verifiable |
| Neoromance Game: Harukanaru Toki no Naka de | GSF (ARNJ) | 30 | none verifiable |
| Keitai Denjuu Telefang 2: Power / Speed | GSF (ATPJ, shared set) | 105 | 43 |
| Kidou Senshi Gundam SEED Destiny | GSF (B42J) | 31 | none verifiable |
| Medabots AX (Metabee / Rokusho) | GSF (AK9E) | 30 | 30 |
| Medarot G (Kabuto / Kuwagata) | GSF (AGIJ) | 30 | 30 |
| Medarot Navi (Kabuto / Kuwagata) | GSF (AVIJ) | 61 | 61 |
| Mobile Suit Gundam SEED: Battle Assault | GSF (BGNE) | 22 | none verifiable |
| Monsters, Inc. | GSF (AMXE) | 18 | none verifiable |
| Power Rangers: Dino Thunder | GSF (BPOE) | 20 | none verifiable |
| Power Rangers: Ninja Storm | GSF (BPWE) | 17 | none verifiable |
| Power Rangers S.P.D. | GSF (BRDE) | 23 | none verifiable |
| Power Rangers: Wild Force | GSF (APWE) | 19 | 19 |
| Samurai Deeper Kyo | GSF (AOSJ) | 22 | none verifiable |
| WWF Road to WrestleMania | GSF (AWFE) | 33 | 33 |
| Angelique (AAGJ) | **no GSF set exists** | – | – |
| Medabots: Metabee / Rokusho, Medarot Ni Core | **no GSF set exists** | – | – |
| WWE Road to WrestleMania X8 | **no GSF set exists** | – | – |
| WWE Survivor Series | **no GSF set exists** | – | – |

Notes on the list:

* "Angelique" (AAGJ) is a different game from *Fushigi no Kuni no Angelique* (AFAJ), which uses MP2000 and is excluded as requested. VGMPF says Ruby Party licensed the Natsume driver for *Angelique* and *Harukanaru Toki no Naka de*.
* The games marked "no GSF set exists" would have to be ripped from a ROM image. This repo does not download commercial ROMs.

## How titles were assigned

A title is applied only when a published track list can be tied to a specific GSF index:

* **KHInsider game rips** (Medabots AX / Medarot G, Medarot Navi, Wild Force, WWF): these albums were rendered from the same GSF sets. Every album duration matches the GSF `length`+`fade` tags, in the same order, so the mapping is exact. For AX / G, track 0028 is region-specific: "Medabots USA Theme" in AX (USA) and "Road to Medarot" in G (JPN).
* **Telefang 2**: the chapters of a full-OST YouTube video were made from the same GSF set (chapters 44+ are literally labelled `AGB-ATPJ-JPN-00xx`). Chapter *N* is file *N*+1, and the chapter gaps match the GSF lengths. Files 0045–0106 have no published names.

For all other tracks, the only published listings are generic ("Track 7", "BGM #03"), or they are YouTube gameplay captures that can't be tied to a GSF index. Those tracks are rendered as `[untitled] <file>` with `"status": "UNRESOLVED"`, and their tracklist JSON records the candidate sources. **No titles were invented.**

Assigning context titles to these (stage or scene names derived from where the game calls its play-BGM routine) needs the full game. A GSF lib is optimised (gsfopt) to keep only the bytes touched during music playback. The game's scene logic, text and graphics are stripped out of it, so a disassembler such as Ghidra has nothing to trace a call back to a scene.

## Hardware accuracy

`gsf2wav` loads the GSF's `_lib` and the minigsf overlay into a cartridge image and boots it on mGBA's cycle-counted ARM7TDMI and APU:

* DirectSound FIFOs are clocked by the emulated timers and DMA, exactly as the game programs them. There is no sample interpolation or "enhancement".
* The four PSG channels, the SOUNDCNT_H volume and panning bits, and the 10-bit SOUNDBIAS clamp are all emulated, so clipping happens where the real DAC clips.
* The stepped DAC output is captured through mGBA's band-limited synthesis (blip_buf) at 48 kHz, 16-bit. Like the GBA's AC-coupled audio path, that stage removes DC.
* Every track gets the same fixed output gain (mGBA volume 0x80, i.e. -6 dB), applied after the hardware clamp. At full gain, the DC removal pushed loud tracks' negative peaks past the 16-bit range, a clip that real hardware doesn't have. There is no per-track normalisation and no ReplayGain, so relative levels between tracks and games are preserved.
* The BIOS is mGBA's HLE (no Nintendo BIOS image is used). The calls seen while ripping (VBlankIntrWait, CpuSet) are ones mGBA implements in HLE.
* `length`/`fade` come from the GSF set's tags (timed by the rippers), with a linear fade.

Limits:

* The Debian `libmgba` is version 0.10.2. Later mGBA versions refine audio further, notably sampling tied to the SOUNDBIAS resolution.
* This is emulation. A capture from real hardware would be the only ground truth, and none was compared against.

## About the driver

VGMPF has no detailed reconstruction of this driver. Its "Game Boy Advance sound drivers" page only lists the games. The Natsume and Iku Mizutani pages say that Mizutani reprogrammed his Game Boy driver for the GBA, adding PCM instruments, and that it was licensed to Ruby Party.

The GSF readmes add some details: the Hachiemon set documents `sub_8069E94` as play-BGM (r0 = song index) and `sub_806A07C` as play-SFX, with per-track state at `0x03000174 + N*0x74`. They also note that Family Tennis Advance uses an earlier version of the Hachiemon driver.
