# spcrip: SPC rips from Konami SNES ROMs

Rips every song of a Konami SNES game from a ROM you dumped yourself, and finds the ones an existing SPC set lacks.
No ROMs, SPCs or audio are committed.

* `build.sh`: fetches the snes9x and game-music-emu sources and builds the two native tools into `build/`.
* `rip.cpp`, `patch_core.py`, `snes.py`: snes9x without a screen, driven from Python. It can call a routine of the game from the game's idle loop, log what goes to the sound chip, and keep an SPC from just before each key-on.
* `konami.py game.sfc outdir`: finds the game's own song loader and its table by their code, calls it for each song and saves the SPC. `--info` instead of `outdir` only shows what it found. `RIP_LOROM=1` is for a ROM whose header says HiROM by mistake.
* `others.py`: Mouryou Senki Madara 2, which has an earlier loader.
* `sets.py game.sfc outdir song ...`: many games load the instruments apart from the song. This tries each set and tells which ones supply every sample the song plays.
* `compare.py rip_dir set_dir`: plays both and compares them note by note, so names, tags and the moment of the rip do not matter.
* `spcnotes.cpp`: plays SPC files, writes their key-ons and loudness, and optionally WAV files.
* `dis816.py`: a small 65816 disassembler.

Songs only: the short tunes some games play through their sound effect list are not in the song table, so they are not found.
