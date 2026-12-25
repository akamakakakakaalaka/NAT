# konamfont

Tools that build a GM/GS SoundFont ("Konamfont") out of the instruments and sound effects of a set of SNES games, from
their SPC files and from `spcrip`'s sweeps of the sound effect lists. No game audio, sample or font is in this repository.

What it promises about every sample: the wave and its loop are the game's own (same start, same length, no re-looping, no
limiting), it plays on the pitch the wave really has, and it sits where it was recognised to belong, not where a list says.

| step | file | what it does |
|---|---|---|
| read | `spcinst.cpp`, `spcread.py`, `spcalt.py` | play the SPCs in an emulator, note every key-on with pitch, envelope and sample, decode the samples with their loops |
| pitch | `root.py` | period of the wave, octave with something on its odd partials, the semitone grid the game plays on; a sound whose "period" is only its whole loop, below hearing, gets the shorter repeat inside it or no pitch |
| same | `same.py` | the same recording in several games is one sample |
| names | `labels.py`, `teach.py` | names people gave the samples in their own fonts, as examples to learn from |
| listen | `hear.py`, `identify.py` | what program or drum every sample is: an audio-text model, a timbre network, the names, how the games use it |
| effects | `effects.py`, `sfx.py` | the sound effects, ranked for every key of the GS SFX kit |
| cast | `cast.py` | which sample is which program, variation, kit and key; another SNES game steps in where none fits |
| build | `build.py` | SoundFont with levels and releases after good GM fonts |
| check | `check.py`, `report.py` | loops, pitch and tuning against the games; CSV lists of every sample and every preset |

    cd <game-music-emu source> && g++ -O2 -Igme '-Ddebug_printf(...)=' -o <work>/spcinst <repo>/konamfont/spcinst.cpp gme/Snes_Spc.cpp gme/Spc_Cpu.cpp gme/Spc_Dsp.cpp
    SPCINST=<work>/spcinst python3 spcalt.py jobs.json alt inst 25 2 3      # sets -> samples, notes, envelopes
    python3 root.py alt; python3 same.py ...; python3 hear.py alt ear_k.npz; python3 identify.py ...
    python3 cast.py <work> cast.json && python3 build.py <work> cast.json Konamfont.sf2
    python3 check.py <work> cast.json Konamfont.sf2 struct,loops,pitch,tune
    python3 report.py <work> cast.json Konamfont.sf2 samples.csv presets.csv

It shares the SoundFont writer, the listening tools and the play-and-compare checks with `dsgm/`.
