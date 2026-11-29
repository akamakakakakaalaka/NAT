# Music of the games on KCE Osaka's MP2000 variant, as is

Some Konami GBA games use MP2000's *mixer* but not its sequencer. The game's own sequencer plays the songs
and writes the mixer's channels and the Game Boy PSG registers itself. These games have no MP2000 song
table and no `Smsh` music players with song headers.

All of them share one code signature: the PSG register table `00110000 62000004 64000004` (the first two
channels' SOUNDCNT mask and registers, as words). That table was found by scanning every MP2000 game in
JoshW's collection (775 libs):

| game | listed songs | song ids |
| --- | --- | --- |
| J-League Pocket (KCE Osaka, 2001) | 29 | 16–44 |
| J-League Pocket 2 (KCE Osaka, 2002) | 27 | 64–90 |
| International Superstar Soccer / Jikkyou World Soccer Pocket (KCE Osaka, 2001) | 9 | 64–72 |
| International Superstar Soccer Advance / Jikkyou World Soccer Pocket 2 (KCE Osaka, 2002) | 12 | 64–75 |
| Power Pro-kun Pocket 3 (2001) | 46 | 21–67 |
| Power Pro-kun Pocket 4 (2002) | 71 | 64–227 |
| Power Pro-kun Pocket 5 (2003) | 81 | 64–144 |
| Power Pro-kun Pocket 6 (2003) | 77 | 64–143 |
| Power Pro-kun Pocket 7 (2004) | 88 | 65–247 |
| Power Pro-kun Pocket 1&2 (2004) | 89 | 65–238 |
| Pawa Poke Dash (2006) | 61 | 65–128 |

The other KCE Osaka games, *K-1 Pocket Grand Prix* 1 and 2, *WTA Tour Tennis* and *ESPN Winter X-Games
Snowboarding 2002*, use MP2000 itself and are not part of this.

Nothing here contains game data or audio. You need JoshW's GSF sets and `tools/gsf2wav` (`make -C tools`).

```sh
python3 port/kceo_rip/probe.py  "<set dir>" probe.json       # which other song ids sound?
python3 port/kceo_rip/extras.py "<set dir>" probe.json extras.json
python3 port/kceo_rip/render.py out --extra extras.json "<set dir>" ...
```

| file | purpose |
| --- | --- |
| `render.py` | renders sets as is (JoshW's lengths and fades) to FLAC zips under 90 MB, and the unlisted songs |
| `probe.py` | rebuilds each set's minigsf for every other song id and measures what the game plays |
| `extras.py` | classifies the audible unlisted ids as music or not, and times the music from its own audio |

## The sets as is

A minigsf of these sets writes one song id (a u16) into the game, at one fixed place per game
(`0x08000294` in J-League Pocket, `0x0800024C` in J-League Pocket 2, ...). The lengths and fades are
JoshW's. The songs are rendered in his playlist order, with no loop edits.

## Songs the sets leave out

`probe.py` plays every other id from 0 to the last listed id + 64 for 14 s. In each game:
- **Ids below the BGM range are sound effects** (voices, crowd, menu sounds). In J-League Pocket 2, the ISS
  games and Pawa Poke Dash that is everything under 64. They are not rendered.
- **Ids past the last listed song** are the game reading beyond its song table. At some point that turns to
  noise (Power Pro-kun Pocket 6 at id 200 is 5 s of noise). Before that point, in the Power Pro games, there
  is a run of 36–63 further ids.

`extras.py` keeps an unlisted id as music when:
- over 32 s it keeps sounding for at least 20 s;
- it is tonal (mean spectral flatness below 0.5);
- it is not a copy of another id;
- it is within 3 ids of the game's BGM range or above it.

Timing then comes from a 6-minute render and the audio's own repeat (`tools/audioloop.py`): intro + 2
loops + 10 s fade; one-shots end where the audio stops.

These ids are not from the sets, so they go into separate `... - unlisted songs` zips. They are mostly
short (about 28 s each, loops of a few seconds), which fits the cheering songs and fanfares of a baseball
game. Nobody has checked them against the games' own sound tests.
