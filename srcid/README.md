# Sample source identification tooling

Code used to find where the SpongeBob SquarePants Movie (GBA, GAX) samples came from:
sample extractors for VGM (NES DPCM, arcade/Neo Geo/MSX OPL4/Sega PCM, 32X PWM), tracker modules,
SPC, GSF, PSF/PSF2, USF (N64), GameCube, DS/3DS, 3DO and HES rips, plus the pitch-aligned,
length-cut normalized cross-correlation matcher (0.875 threshold with a generic-waveform guard).

No audio, ROM data, rips or extracted samples are stored here. Scripts read and write their
working files under `$SRCID_DIR` (default: current directory). Build the native decoders with
`gcc -O2 -shared -fPIC -o libadpcm.so adpcm.c -lm`.

N64 USF sample-bank layouts are documented in `N64_LAYOUTS.md`.
