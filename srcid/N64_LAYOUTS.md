# N64 USF sample-bank layouts

How the 252 N64 USF sets on JoshW store their instrument samples, and how `n64banks.py`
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
| **libultra `ALWaveTable`** | `+0 base (ROM offset of data)`, `+4 len`, `+8 u8 type (0 = ADPCM, 1 = raw16)`, `+9 u8 flags`, `+12 loop*`, `+16 book*` | `+16` | `.ctl` bank in ROM (unrelocated: pointers bank-relative, `base` relative to the `.tbl`), or in RDRAM after `alBnkfNew` (absolute KSEG0 pointers, `base` = absolute ROM offset) | Most third-party and Rare games: Banjo-Kazooie, GoldenEye, Perfect Dark, Dr. Mario 64, 64 Oozumou, AeroGauge, A Bug's Life … |
| **EAD Zelda-era (`ead64`)** | `+0 [codec:4 \| medium:2 \| … \| size:24]`, `+4 addr (in sample bank)`, `+8 loop*`, `+12 book*` | `+12` | `Audiobank` in ROM (offsets bank-relative), relocated in RDRAM | Ocarina of Time, Majora's Mask, 1080° Snowboarding, F-Zero X, Pokémon Stadium … |
| **EAD SM64-era (`sm64`)** | `+0 u8 unused`, `+1 u8 loaded`, `+4 addr`, `+8 loop*`, `+12 book*`, `+16 size` | `+12` | bank in ROM / RDRAM; Mario Kart 64 variant puts the loop after the book | Super Mario 64, Mario Kart 64, Wave Race 64, Star Fox 64 … |
| **Paper Mario BK (`pmario`)** | `+0 base`, `+4 len`, `+8 loopPredictor*`, `+0x0C loopStart`, `+0x10 loopEnd`, `+0x14 loopCount`, `+0x18 predictor*`, `+0x1C u16 bookSize`, `+0x1E u16 keyBase` | `+0x18` | `BK` instrument files in ROM | Paper Mario |
| **Inline codebook (`inline`)** | no descriptor: the codebook (`order, npred, rows`) is directly followed by its 9-byte VADPCM frames; the data runs to the next codebook | — | ROM | Indy Racing 2000, Daffy Duck Starring as Duck Dodgers, parts of Paper Mario / Banjo-Tooie |
| **Table codebooks** | codebooks stored together as `[0][2][rows…][npred]`; the codebook struct pointer is `rows − 8` | — | ROM | Banjo-Tooie (with approximate segmentation for the sample data) |
| **Raw PCM16 (`pcm16`)** | big-endian s16, no codebooks anywhere | — | ROM | Aidyn Chronicles |
| **MusyX (`musyx40`)** | codebook (8 predictors) followed by **40-byte blocks**: 4 × s16 (two 2-sample states), then two 16-byte frames of `[scale<<4 \| pred]` + 15 bytes (30 × 4-bit) | — | ROM | Star Wars: Rogue Squadron, Star Wars Episode I: Battle for Naboo, Resident Evil 2, 007: The World Is Not Enough |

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
4. **Codec field.** libultra `type 1` and EAD codec `5` are raw s16 and are read without VADPCM.
5. **Fallbacks** (only when exact parsing gives < 12 samples or only inline data): codebook-run
   segmentation over all VADPCM runs using every codebook found (`approx`), or raw PCM16 runs when the
   game has no codebooks.

## 4. Not covered

| Game | What is there | Status |
|---|---|---|
| MusyX games (Rogue Squadron, Battle for Naboo, Resident Evil 2, The World Is Not Enough) | Block layout above is certain (header bytes at block offsets 8 and 24 in > 95 % of blocks, s16 state values continuous from block to block). | Prediction rule not solved: neither VADPCM vector prediction nor DSP-style AR with any predictor/scale combination reproduces the next block's stored state. No samples are emitted for these games rather than garbage. |
| Shadow Man, Superman, Top Gear Overdrive, Automobili Lamborghini | No VADPCM codebooks, no PCM-like data in ROM; PCM-like windows only in RDRAM (mix/DMA buffers). | Proprietary compressed codecs, unresolved. |
| The New Tetris | Every song carries its own RDRAM image and there is no shared `_lib`. | Loader handles the per-song state; samples are streamed audio. |
| FIFA Soccer 64 | Set is not USF: a nested `!extra.7z` with EA `.eam` / `midi.bnk` files. | Out of scope for the USF parser. |
| Rayman 2 | Main set: miniusfs do not load in the parser; `[alt]` set is MIDI + `.bnm`. | Unresolved. |

## 5. Coverage across the 252 sets

COVERAGE_TABLE
