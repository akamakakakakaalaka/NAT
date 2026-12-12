# Iridion 3D: the Opening, rendered the way each era could

Each render comes from the game ROM. No audio or ROM data is in this repo.

## Rip

- **Ripper:** this repo's `gax/gaxrip_v1.py`, which handles GAX Sound Engine v1.99d (Mar 13 2001). It found 24 songs.
- **The Opening is `gameintro`.** Its loudness envelope matches the community set's "01 Opening Sequence" with correlation 0.88.
- **Timing in a real boot:** the Shin'en logo jingle plays at about 13.9 s, and the Opening starts at 22.6 s.
- **Cut:** every render is trimmed to 70 s plus a 1 s fade, as in the community set's tags. Each is peak-normalised to -1 dBFS.

| # | Years | Best way available then | What actually ran here |
|---|---|---|---|
| 01 | 2001 (earliest) | Play the game in a VBA-family emulator and record its sound output at the default 22 kHz | VisualBoyAdvance 1.8.0 core (Debian), sound quality 22050 Hz, real ROM boot |
| 02 | 2002–2004 | VBA 1.x sound recording at 44.1 kHz | VBA 1.8.0 core at 44100 Hz, real ROM boot |
| 03 | 2005–2013 | GSF rip played by Highly Advanced or playgsf (VBA core) | VBA 1.8.0 core running the GSF image (`gsf2rom.py`) at 44100 Hz |
| 04 | 2014–2019 | GSF in VBA-M-derived players | Mednafen 1.29 GBA core (a VBA-M fork) running the GSF image at 48 kHz |
| 05 | 2020–2026 (current best) | GSF in mGBA-based players (foo_input_gsf on libmgba by 3.0.19, 2020-02-28) | libmgba 0.10.2 (`tools/gsf2wav`) at 48 kHz |
| x1 | extra | mGBA at the GBA's native 32768 Hz rate | libmgba 0.10.2 |
| x2 | extra | Mednafen, real ROM boot | Mednafen 1.29 |

## Checks

- **No dropouts:** every render has one silent gap longer than 10 ms, including mGBA's. That gap is a rest in the music.
- **GSF rip vs real boot:** on the same core they are the same audio. VBA gives 0.996 sample correlation and Mednafen gives 0.9996.
- **Bandwidth (99.9 % of energy):** 22 kHz VBA reaches 10.3 kHz and 44.1 kHz VBA reaches 20.1 kHz, with no interpolation and so more aliasing. Mednafen reaches 11.7 kHz and mGBA 14.3 kHz.

## Caveats

- **Period builds:** these are stand-ins, not the exact builds of each year. Building downloaded emulator source in this session was refused. The runnable cores are the distro packages: VBA 1.8.0, Mednafen 1.29 and libmgba 0.10.2.
- **2001:** no runnable 2001-era emulator is available here, and the earliest dated VBA I could confirm is 1.2 (Nov 2002). A real-hardware line-out recording was also possible in 2001 but cannot be reproduced here.
- **Year boundaries:** the boundaries for rows 03–05 are approximate. GSF was in use by 2005-02-03, but its first release date and the date foo_input_gsf switched to mGBA are both unconfirmed.

## Sources

- VBA releases: [SourceForge news](https://sourceforge.net/p/vba/news), [Wikipedia](https://en.wikipedia.org/wiki/VisualBoyAdvance)
- GSF in use in Feb 2005: [HydrogenAudio thread](https://hydrogenaudio.org/index.php/topic,31193.msg270468.html), [GNOME bug 166749](https://bugzilla.gnome.org/show_bug.cgi?id=166749)
- GSF format: [Wikipedia](https://en.wikipedia.org/wiki/Portable_Sound_Format)
- foo_input_gsf on libmgba: [foobar2000 releases](https://foobar2000.org/components/view/foo_input_gsf/releases)
- Mednafen GBA lineage (VBA-M fork): [libretro Beetle GBA docs](https://docs-test-retroa.readthedocs.io/en/latest/library/beetle_gba/)
- mGBA releases: [mgba.io timeline](https://mgba.io/timeline.html)

**Update:** superseded by [`gax/era_renders`](../era_renders/README.md). The period emulators are now built from source, with one method per year.
