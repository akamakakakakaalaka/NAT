# ipatix's HQ mixer dropped into Pokémon Emerald's music (GSF A/B)

This binary-patches CaitSith2's US *Pokémon Emerald* GSF lib (`AGB-BPEE-USA.gsflib`, from JoshW's set). It
replaces m4a's mixer (`SoundMainRAM`) with ipatix's HQ mixer rev 4.0 and, optionally, raises the engine rate.
The sequencer, the samples and the songs are unchanged, so any difference you hear comes from the mixer.

Nothing here contains game data, audio or the mixer itself. The mixer source is GPLv3: get it from
[Kurausukun/pokeemerald `newmix` src/m4a_1.s](https://raw.githubusercontent.com/Kurausukun/pokeemerald/newmix/src/m4a_1.s)
(the file linked from pret's [HQ mixer tutorial](https://github.com/pret/pokeemerald/wiki/Implementing-ipatix's-High-Quality-Audio-Mixer)).

## What the patch does (US Emerald addresses, from pret's `symbols` branch)

| where | original | patched |
| --- | --- | --- |
| `m4aSoundInit` literal 0x082E00F0 (CpuCopy32 source) | `SoundMainRAM` 0x082DF0E1 | mixer copy in free ROM at 0x08F00001 |
| 0x082E00F4 (CpuCopy32 dest) | `SoundMainRAM_Buffer` 0x03001AA8 (0x800 bytes) | 0x03005000 (`gRfu`, 0xCF4 bytes) |
| 0x082E00F8 (CpuCopy32 count) | 0x200 words | 691 words (2,764-byte mixer) |
| `SoundMain` literal 0x082DF0D0 (jump into RAM) | 0x03001AA9 | 0x03005001 |
| mixer's `hq_buffer_ptr` (0xE0 × 4 bytes at 13,379 Hz) | — | 0x03004190 (`gRfuAPIBuffer`, 0xE64 bytes) |
| optional: `m4aSoundMode` literal 0x082E0104 | 0x0094C500 (13,379 Hz) | FREQ field 8 = 26,758 Hz |
| optional: `gPcmSamplesPerVBlankTable` 0x08675B64 | the rip keeps only the 13,379 Hz entry (224) | all 12 SDK values restored |

The tutorial moves the two wireless-adapter structs to EWRAM to make room. The GSF rip never touches them;
`gsf2wav --probe` shows the whole 0x03004190–0x03005D00 range staying zero during playback, so the patch
just reuses that IWRAM. After the patch, the mixer is at 0x03005000 and the old buffer is never written.
Without the restored table, any other engine rate divides by zero and plays silence, even with the stock
mixer.

```sh
# assemble the mixer: lines 87–1212 of m4a_1.s (from the HQ-Mixer header up to SoundMainBTM), with
# the first 7 lines (includes) prepended and `.equ hq_buffer_ptr, 0x03004190` added; includes from pret/pokeemerald
arm-none-eabi-as -mcpu=arm7tdmi -I pokeemerald -o mixer.o mixer.s
arm-none-eabi-ld -Ttext=0x03005000 -o mixer.elf mixer.o && arm-none-eabi-objcopy -O binary -j .text mixer.elf mixer.bin
python3 patch_hq.py set/AGB-BPEE-USA.gsflib mixer.bin set_hq/AGB-BPEE-USA.gsflib        # HQ mixer
python3 patch_hq.py set/AGB-BPEE-USA.gsflib mixer.bin set_hq26/AGB-BPEE-USA.gsflib 8     # + 26758 Hz
python3 patch_hq.py set/AGB-BPEE-USA.gsflib -         set_orig26/AGB-BPEE-USA.gsflib 8   # control
# copy the minigsfs next to each lib, then: tools/gsf2wav "<song>.minigsf" out.wav 48000
```

## What it measured (mGBA core, 48 kHz, JoshW lengths + 10 s fade)

* The patch is sample-aligned with the original (lag 0–3 output samples) and matches its level (±0.1 dB).
* Original vs HQ at the same rate: correlation 0.92–0.95. The difference signal is 8–10 dB below the music
  and concentrated above 2 kHz. That is the per-channel 8-bit rounding the HQ mixer removes, plus its
  sample interpolation.
* Quietest 5 % of 50 ms frames: about the same on the busy battle themes; 4.4 dB lower on *Enter Rayquaza*.
* At 26,758 Hz, the share of energy above 6.7 kHz (aliasing and imaging of the 13 kHz output) drops 2.5–3 dB
  on three of the four songs (Frontier Brain, Battle Tower, Enter Rayquaza); *Battle! Mew* gets about
  0.5 dB more. The stock mixer at 26,758 Hz gets most of the same drop, so that part comes from the rate.
  The HQ mixer is what makes the higher rate affordable on hardware.
* The final output is still the GBA's 8-bit FIFO into its PWM DAC, so the change is real but subtle.
