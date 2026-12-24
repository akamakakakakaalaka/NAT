# spcrip: SPC rips from Konami SNES ROMs

Rips every song of a Konami SNES game from a ROM you dumped yourself, and finds the ones an existing SPC set lacks.
No ROMs, SPCs or audio are committed.

* `build.sh`: fetches the snes9x and game-music-emu sources and builds the native tools into `build/`.
* `rip.cpp`, `patch_core.py`, `snes.py`: snes9x without a screen, driven from Python. It can call a routine of the game from the game's idle loop, log what goes to the sound chip, and keep an SPC from just before each key-on.
* `konami.py game.sfc outdir`: finds the game's own song loader and its table by their code, calls it for each song and saves the SPC. `--info` instead of `outdir` only shows what it found. `RIP_LOROM=1` is for a ROM whose header says HiROM by mistake.
* `others.py`: Mouryou Senki Madara 2, which has an earlier loader.
* `sets.py game.sfc outdir song ...`: many games load the instruments apart from the song. This tries each set and tells which ones supply every sample the song plays.
* `compare.py rip_dir set_dir`: plays both and compares them note by note, so names, tags and the moment of the rip do not matter.
* `spcnotes.cpp`: plays SPC files, writes their key-ons and loudness, and optionally WAV files.
* `sfxnotes.cpp`: sends a sound driver every id of its sound effect list and logs the notes and loudness of each.
* `sfxspc.cpp`: saves one sound effect as an SPC, just before its first key-on.
* `dis816.py`: a small 65816 disassembler.

## Sound effect lists

Short tunes that a game plays as sound effects are not in the song table, so `konami.py` does not find them. They come out like this:

    ls base.spc | build/sfxnotes 12 notes.bin 1 0xff 0xef     # all ids; 0xef ends the music in most of these drivers (0 = send nothing)
    build/sfxspc base.spc tune.spc 0 0xef 0x67                 # id $67 as an SPC

`base.spc` is any SPC of the game with the driver loaded and quiet. The instruments matter here too: an effect that uses samples of a set that is not loaded plays noise, so take a base with the right set. Where no command ends the music, use a song that ends and let `sfxspc` play it out first (third argument, in seconds). Ids past the end of the list usually all play the same jingle.
