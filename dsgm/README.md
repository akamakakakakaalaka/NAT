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
| non-SDAT games | `xmmod.py`, `dstrace.py`, `alt.py` | XM modules read directly; other sound drivers traced in DeSmuME at the sound-channel registers (sample, rate, loop, envelope) and turned into instruments |
| build | `build.py` | bank 0 by assignment, GS variations, GS drum kits, loudness levelling, provenance |
| tuning check | `verify.py` | every built zone played at up to three keys and its root key corrected (octaves, or up to 1.5 semitones when the test notes agree; organs, mallets, guitar harmonics, timpani and orchestra hit keep their octave, as in good GM fonts); a zone the test notes cannot settle tries the pitch of its own waveform and keeps it only when every test note then sounds at its key; `verify.py <sf2> <provenance> <out.json>` re-checks a finished font |
| sound check | `audit.py` | every preset and drum key heard the way the classifier hears the reference fonts: a GM program that is out of tune, sounds like another program, or lets a held note die where GM fonts sustain gets the next candidate (a failing GS variation is dropped); a drum key that sounds like another drum, is far too quiet or far too short gets the next sample, and the kept keys are levelled and their lengths trimmed to the GM reference (`build/ref_audit.json` from FluidR3, TimGM6mb: `audit.py <sf2> <classifier> <out.json>`, then `audit.py reference <out.json> <audit.json>...`) |
| play profile | `playprofile.py` | the font heard the way a listener hears it in a song: every program at five keys and three velocities (level, peak, attack, how much is left at 0.7 s and 1.4 s, release after note-off, stereo position, brightness, tuning) and every drum key of every kit hit with a short GM-style note (level, length, pan); the same profile of good GM fonts and DS-sourced GM fonts gives a per-program reference range (`build/ref_profile.json`: `playprofile.py <sf2> <out.json> [--all]`, `playprofile.py reference <out.json> <gm.json>... --ds <ds.json>...`, `playprofile.py scan <profile.json> <ref_profile.json>` lists what falls outside it) |
| play fixes | `playfix.py` | applied by `build.py` from that reference: drum hits ring out after their short MIDI note (GS kits ignore note-off) and fade at the GM length, each drum key at its GS stereo position; melodic presets centred; releases that stop dead or smear set to the program's reference; slow sample fade-ins trimmed to where the sound starts; one-shot samples that die where GM fonts still sound looped (whole periods, cross-faded seam, kept only if the notes stay in tune) and faded like the references; loudness per program against the references (half level, half peak) |
| sources | `sources.py` | the source game (and SDAT bank / program or traced sample) of every preset and drum key, Markdown + CSV |
| report | `report.py`, `demo.py` | the final shortlist with tracks, criteria and preset counts; demo and preset-tour MIDI files |

`libdsadpcm.so` (IMA-ADPCM decoder used by `sdatplay.py`): `cc -O2 -shared -fPIC -o dsgm/libdsadpcm.so dsgm/dsadpcm.c`.
Python: `ndspy`, `numpy`, `scipy`, `scikit-learn`, `librosa`, `mido`; FluidSynth and 7-Zip on the path.
