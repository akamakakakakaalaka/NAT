# N64 USF sample-bank layouts

How the 250 N64 USF sets on JoshW store their instrument samples, and how `n64banks.py`
gets exact sample boundaries for each. Everything here was worked out from the USF data
(ROM sections and save-state RDRAM), not from any SDK or leaked source.

## 1. Loading a USF set

| Item | Detail |
|---|---|
| PSF version byte | `0x21` |
| Reserved area | `"SR64"` + `(u32 len, u32 start, data)*` + `u32 0` for **ROM**, then `"SR64"` + `(len, start, data)*` + `0` for the **save state**. A miniusf may start with `u32 0` (no ROM section) and only patch the state. Set = `_lib` first, then the miniusf on top. |
| Byte order | ROM and RDRAM are stored as little-endian 32-bit words → `swap32` before reading big-endian structures. |
| RDRAM | Save-state offset `0x75C`, size in the state header at offset 4 (4 or 8 MB). Check: `osRomBase` at `0x80000308` reads `0xB0000000`. |
| Address spaces | ROM offsets (`base` fields of unrelocated banks), KSEG0 pointers `0x80xxxxxx` (relocated banks in RDRAM), and bank-relative offsets. |

## 2. The codec: VADPCM

* 9-byte frames → 16 samples: header byte `scale<<4 | predictor`, then 8 bytes of signed 4-bit residuals.
  (Some sound-effect banks also use the 5-byte / 2-bit variant; codec field 3 in the EAD layout.)
* Codebook (`ALADPCMBook`): `s32 order (=2)`, `s32 npredictors`, then `order × npred × 8` s16.
* Every codebook is an unrolled order-2 AR filter, so a codebook can be found with no header at all:
  with `c1[0]=a1·2048`, `c1[1]=a1·c1[0]+a2·2048`, `c1[j]=a1·c1[j-1]+a2·c1[j-2]`, `c0[0]=a2·2048`,
  `c0[1]=a1·c0[0]`, … (tolerance 3 + 1 %). `n64pred.py` / `books_any()` scan both ROM and RDRAM for
  these 16-s16 predictor rows; a codebook is 1–8 consecutive rows 32 bytes apart (one missed row allowed).
* Loops (`ALADPCMLoop`): `start, end, count` + 16 s16 loop-state. Valid when `start < end ≤ frames·16+16`
  and `count ∈ {0, 0xFFFFFFFF}` or `< 1000`.

## 3. Descriptor families

A codebook pointer is found next to the other sample fields; which field sits where tells the family.
`descriptor()` / `_ram_desc()` test each layout at every place a codebook pointer is referenced.

| Family (`layout`) | Descriptor (byte offset: field) | Book field | Where it is found | Games (examples) |
|---|---|---|---|---|
| **libultra `ALWaveTable`** | `+0 base`, `+4 len`, `+8 u8 type (0 = ADPCM, 1 = raw16)`, `+9 u8 flags`, `+12 loop*`, `+16 book*`. `base` is a ROM offset, a `0xB0000000` cart address, or relative to the `.tbl`. Unlooped samples have `loop* = 0` in ROM (accepted only with flags ≤ 1, zero padding, even base) or point to an all-zero loop record in RDRAM | `+16` | `.ctl` bank in ROM (pointers bank-relative; the bank start can be *negative*, i.e. pointers larger than their own ROM offset, as in Turok 2), or in RDRAM after `alBnkfNew` (absolute KSEG0 pointers) | Banjo-Kazooie, GoldenEye, Perfect Dark, 64 Oozumou, A Bug's Life, Turok 2/3, Mortal Kombat Trilogy, Bio F.R.E.A.K.S., Fighters Destiny, Mace, Pokémon Snap … |
| **EAD Zelda-era (`ead64`)** | `+0 [codec:4 \| medium:2 \| … \| size:24]`, `+4 addr (in sample bank)`, `+8 loop*`, `+12 book*` | `+12` | `Audiobank` in ROM (offsets bank-relative), relocated in RDRAM | Ocarina of Time, Majora's Mask, 1080° Snowboarding, F-Zero X, Pokémon Stadium … |
| **EAD SM64-era (`sm64`)** | `+0 u8 unused`, `+1 u8 loaded`, `+4 addr`, `+8 loop*`, `+12 book*`, `+16 size` | `+12` | bank in ROM / RDRAM; Mario Kart 64 variant puts the loop after the book | Super Mario 64, Mario Kart 64, Wave Race 64, Star Fox 64 … |
| **Paper Mario BK (`pmario`)** | `+0 base`, `+4 len`, `+8 loopPredictor*`, `+0x0C loopStart`, `+0x10 loopEnd`, `+0x14 loopCount`, `+0x18 predictor*`, `+0x1C u16 bookSize`, `+0x1E u16 keyBase` | `+0x18` | `BK` instrument files in ROM | Paper Mario |
| **Inline codebook (`inline`)** | no descriptor: the codebook (`order, npred, rows`) is directly followed by its 9-byte VADPCM frames; the data runs to the next codebook | — | ROM | Indy Racing 2000, Daffy Duck Starring as Duck Dodgers, parts of Paper Mario / Banjo-Tooie |
| **Table codebooks** | codebooks stored together as `[0][2][rows…][npred]`; the codebook struct pointer is `rows − 8` | — | ROM | Banjo-Tooie (with approximate segmentation for the sample data) |
| **Raw PCM16 (`pcm16`)** | big-endian s16, no codebooks anywhere | — | ROM | Aidyn Chronicles |
| **N64 SDK music library (`libmus`, `wbk`)** | ROM `.wbk`/`.ptr` pair: header `"N64 PtrTablesV2"` or `"N64 PtrFile SARU"` (16 bytes), name (16), `+0x20 n`, `+0x2C` entry-offset table; entry = `data_off, size, 0, 0, book_off, 0` with the `ALADPCMBook` inline. In RDRAM after `MusPtrBankInitialize` the same table holds relocated KSEG0 pointers to `ALWaveTable`s | `book_off` / `+16` | ROM: the sample blob follows the header with an unstored gap, found as the first offset where every sample's first 24 frame headers decode validly. RDRAM: the pointer table is walked directly (books with near-zero predictors escape codebook detection) | Mortal Kombat 4, Bangai-O, Ridge Racer 64, Duke Nukem: Zero Hour, Cruis'n Exotica, Doshin the Giant, Tony Hawk's Pro Skater 1–3, WipeOut 64, Dr. Mario 64, Custom Robo, Doubutsu Banchou (SARU tag) |
| **MusyX (`musyx40`)** | 256-byte codebook (8 predictors × 2 × 8 s16) directly followed by **40-byte blocks**: 4 × s16, then two 16-byte frames. Each frame decodes to 32 samples: the 2 stored s16 are the frame's first two output samples, the header byte is `[predictor<<4 \| rshift]`, and the 30 residuals are `(nibble<<12 as s16) >> rshift`, predicted VADPCM-style in groups of 6, 8, 8, 8. Frames never depend on earlier frames (`musyx_dec.py`) | — | ROM. A sample runs from the end of its codebook while block headers stay valid, up to the next codebook; trailing all-zero blocks dropped. Partly detected codebooks (near-zero rows missed) are placed by trying each 8-row position and keeping the one whose decode is continuous across frame edges | Star Wars: Rogue Squadron, Battle for Naboo, Resident Evil 2, 007: The World Is Not Enough, Gauntlet Legends, San Francisco Rush 2049, Rugrats in Paris |
| **EA `BNKb` bank (`ea-bnk`)** | `"BNKb"`, u16 version, u16 count, u32 header size, then entry offsets; each entry is an EA `"PT"` patch header of `(tag, size, big-endian value)` records: `0x84` sample rate, `0x85` sample count, `0x86/0x87` loop, `0x88` data offset; the VADPCM codebook (`order, npred, rows`) follows the PT header | after PT | plain files in the set (`midi.bnk`, `se/players.bnk` in a nested `!extra.7z`), not USF data | FIFA Soccer 64 |
| **Ubisoft PC `.bnm` + SoundFont (`ubi-bnm`, `sf2`)** | `.bnm`: u32 at `0x14` = header size; each record ends with `u32 size, u32 rate, u16 bits, u16 channels, u32, name (*.wav)`, and an earlier `(size, offset)` pair gives the PCM offset after the header. The set also carries `DMRM2b_2X.sf2`, E-mu's 1997 "Ultra Bank" GM bank (`U64bnkEditor`) that the N64 MIDI music plays through | — | plain files in the `[alt]` set | Rayman 2 [alt] |

### How exact boundaries are recovered

1. **Relocated banks (RDRAM).** Find every codebook; collect every word in RDRAM that points at one
   (KSEG0 or physical); test each layout at that reference; keep the layout that explains the most books.
   `base/addr` then gives the absolute data offset and `len/size` the exact length.
2. **Unrelocated banks (ROM, also RDRAM copies).** Pointers are bank-relative, so the bank start is voted:
   `bank_start = book_offset − pointer_value` for every candidate descriptor, filtered by valid loops,
   then clustered (bank starts within `0x400` keep only the best).
3. **Sample-table base.** `addr` fields are relative to an unknown `.tbl`/sample-bank start. Candidates come
   from VADPCM run starts minus each sample's `addr`; each candidate is scored by decoding the first frames
   of every sample (+1 per valid non-zero frame header, −4 per invalid). Consensus bases are re-tested on every bank.
4. **Dominant layout.** Within one bank search only the family that explains the most codebooks is kept
   (removed 16 false Paper Mario hits in Turok 3).
5. **Per-song states.** Each miniusf patches RDRAM; up to 48 distinct states (md5) are loaded and the RAM-relocated
   instruments of every state are merged. Approximate samples are dropped if the extra states add ≥ 12 exact ones.
6. **Codec field.** libultra `type 1` and EAD codec `5` are raw s16 and are read without VADPCM.
7. **Fallbacks** (only when exact parsing gives < 12 samples or only inline data): codebook-run
   segmentation over all VADPCM runs using every codebook found (`approx`), or raw PCM16 runs when the
   game has no codebooks.

## 4. Not covered

| Game | What is there | Status |
|---|---|---|
| Automobili Lamborghini, Superman (both Titus, same engine) | Sample regions hold 9-byte frames with VADPCM-style headers (`scale<<4 \| predictor`, 4 predictors, strides that are multiples of 9 dominate), plus LZ-compressed data whose 16-bit flag words (`ff ff` = 16 literal bytes) wrap smooth little-endian 16-bit PCM. No codebook exists in the ripped ROM or the RDRAM snapshot in any byte order or fixed-point scale, and no standard LZSS token layout decompresses the references to smooth audio. | Custom codec and compressor, unresolved. |
| Top Gear Overdrive | Ripped sound data is uniformly high-entropy (7.84 bits/byte, flat nibble histogram): generally compressed, no frame structure visible. | Unresolved. |
| Shadow Man, Tony Hawk's Pro Skater 1–3, Magical Tetris | Bank tables parse, but many samples point at ROM ranges the USF rip did not keep (THPS: 105 of 143 entries). | Rip limitation: only the samples present are extracted. |
| Bass Masters 2000 | No codebooks, no PCM-like data. | Unresolved. |

## 5. Coverage across the 250 sets

250 sets, 33165 samples of 256+ frames scored. 243 sets use at least one exact family, 3 rely only on the approximate fallback, 4 give no samples (Automobili Lamborghini, Bass Masters 2000, Shadow Man, Superman - The New Superman Adventures). A set can use several families (e.g. a libmus music bank plus a libultra sound-effect bank), so the "Sets" column sums to more than the total.

| Family | Sets using it | Samples | Example sets |
|---|---|---|---|
| `libultra` | 166 | 14895 | 64 Oozumou 2, 64 Oozumou, 64 Trump Collection - Alice no Wakuwaku Trump World, 64 de Hakken! Tamagotchi Minna de Tamagotchi World, A Bug's Life |
| `ead64` | 16 | 1801 | 1080° Snowboarding, Doubutsu no Mori, F-Zero X, Legend of Zelda, The - Majora's Mask, Legend of Zelda, The - Ocarina of Time |
| `sm64` | 6 | 466 | Mario Kart 64, Super Mario 64, Wave Race 64 |
| `pmario` | 1 | 28 | Paper Mario |
| `libmus` | 60 | 5922 | Airboarder 64, All Star Tennis 99, Army Men - Air Combat, Army Men - Sarge's Heroes 2, Army Men - Sarge's Heroes |
| `wbk` | 12 | 1776 | Bakuretsu Muteki Bangai-O, Cruis'n Exotica, Doshin the Giant, Doubutsu Banchou, Duke Nukem - Zero Hour |
| `inline` | 63 | 629 | 64 de Hakken! Tamagotchi Minna de Tamagotchi World, AeroGauge, All Star Tennis 99, All-Star Baseball 2001, All-Star Baseball 99 |
| `musyx40` | 7 | 705 | 007 - The World is not Enough, Resident Evil 2, Star Wars - Episode 1 Battle for Naboo, Star Wars - Rogue Squadron, Gauntlet Legends |
| `pcm16` | 7 | 74 | Aidyn Chronicles - The First Mage, Excitebike 64, Namco Museum 64, New Tetris, The, South Park Rally |
| `ea-bnk` | 1 | 152 | FIFA Soccer 64 |
| `ubi-bnm` | 1 | 641 | Rayman 2 - The Great Escape |
| `sf2` | 1 | 176 | Rayman 2 - The Great Escape |
| `approx` | 12 | 5926 | All-Star Baseball 2001, Asteroids Hyper 64, Bass Hunter 64, Battlezone - Rise of the Black Dogs, Carmageddon 64 |

Top Gear Overdrive's single `pcm16` sample is an RDRAM mix buffer, not an instrument. The `approx` samples come from codebook-run segmentation and may split or merge real samples.

