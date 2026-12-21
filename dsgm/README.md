# dsgm: the Astro Bot DS GM/GS SoundFont pipeline

Builds a General MIDI / Roland GS SoundFont from Nintendo DS game instruments, chosen to match the
fictional *Astro Bot (DS, 2009, Dimps/Team ASOBI, Konami)* soundtrack brief (`vibes.py`, 80 tracks).
No rips, samples, audio or soundfonts are committed: everything below writes to a work directory.

| step | script | what it does |
|---|---|---|
| catalogue | `catalog.py` | every 2SF / NCSF set on 2sf.joshw.info, with Wikidata developer / publisher / genre |
| Backloggd | `backloggd.py` | underrated / underrated-soundtrack status from Backloggd user lists (Firecrawl exports); titles shared with other platforms' games only count in DS lists |
| shortlist (initial) | `shortlist.py`, `knowledge.py` | criteria (Dimps / Indies Zero / Natsume, Konami / Nintendo / Sega, 2D platformer, cute or robotic lead, underrated), one game per brief track by Hungarian assignment, 7 bench games, candidate pool |
| rip | `fetch_sets.py`, `rip.py` | downloads the pool, takes the SDAT out of each set (NCSF: the lib *is* the SDAT; 2SF: cut out of the ROM image, LZ-compressed files included) |
| listen | `sdatplay.py`, `listen.py` | a DS sound-driver sequencer + mixer renders a 25 s excerpt of every track; tempo, key, scale colour, rhythm, PSG share, audio features, instrument usage |
| references | `refprobe.py`, `sf2slim.py`, `refrun.py`, `timbre.py` | 500 GM soundfonts, KOR, St.Giga, DSoundfont, the uploaded DS soundfonts: every preset / drum key rendered with FluidSynth and described (72 timbre features) |
| classifier | `gm.py`, `classify.py` | GM program (128) and drum-role / kit networks; GS/XG aggregate averages per variation tone and drum key |
| instruments | `dsbank.py`, `dsinstr.py` | SBNK instruments -> SF2 instruments: true root keys (YIN + harmonic-series octave), DS envelope, pan; features for the classifier |
| shortlist (final) | `vibetag.py` | vibe-tag percentiles per track, one game (and its best track) per brief track |
| build | `build.py` | bank 0 by assignment, GS variations, GS drum kits, loudness levelling, provenance |

`libdsadpcm.so` (IMA-ADPCM decoder used by `sdatplay.py`): `cc -O2 -shared -fPIC -o dsgm/libdsadpcm.so dsgm/dsadpcm.c`.
Python: `ndspy`, `numpy`, `scipy`, `scikit-learn`, `librosa`, `mido`; FluidSynth and 7-Zip on the path.
