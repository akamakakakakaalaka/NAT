# The SpongeBob SquarePants Movie (GBA) on the Natsume driver

All 32 songs of *The SpongeBob SquarePants Movie* (WayForward/THQ 2004, GAX driver, music by Martin Schiøler),
arranged for the sound driver of Natsume's GBA games. The songs run in Hachiemon's own copy of the driver.
Instruments and drums come from Hachiemon, Telefang 2, Medabots AX and Medarot Navi.

It is an arrangement, not a note-for-note port. The driver has six voices (two squares, wave, noise, one melodic
sample voice, one drum-kit voice), so each song was written again for those six, in the way the four reference games use them.

| file | what it does |
|---|---|
| `natsong.py` | host image: adds samples, instruments, drum-kit keys, noise scripts and songs; notes -> driver bytecode |
| `bank.py` | the sound bank: sampled instruments by hash, drum kits per game, noise scripts, square and wave patches |
| `arr.py` | arranging tools: chords, bass lines, arpeggios, stabs, harmony, delayed copies, steel-drum rolls, clash avoidance |
| `songs.py` | the 32 arrangements |
| `build.py` | builds the GSF set: `build.py config.json <out dir>` |
| `verify.py` | plays each song in the emulator past its loop and compares the sound hardware with the plan |
| `compare.py` | compares renders with the originals |

No game data is in this directory. `config.json` points to your own rips and to the notes read from them.

## What was taken from the reference games

Measured on 149 songs (Hachiemon 13, Telefang 2 66, Medabots AX 18, Medarot Navi 52):

- square 2 plays the bass at 50 % duty (75 % in Medarot Navi's style), level 10-12
- square 1 plays arpeggios and harmony at 25 %, level 6-9, with the driver's echo
- the wave plays stabs, harmony or a second arpeggio at level 15, 11 or 7
- the sample voice has the tune: steel drums with 2-frame grace notes and rolls (Hachiemon), celesta, xylophone, flute and
  sax (Telefang 2), synth brass, saws and sitar (Medabots AX), trumpets and strings (Medarot Navi)
- delayed copies of a line on the other square at low level; unison riffs; squares that trade pairs of notes
- one kit per song, taken from one game, with noise-channel hats beside it

Medarot Ni Core could not be measured: no rip of it with this driver was available.

## Checks

- **Hardware against plan.** Square and wave pitch, sample address and play rate of every note, past the loop: at least 99.3 % of sounding frames
  on pitch in every voice, every sample and rate right, 32 of 32 songs.
- **Loops.** Second and third pass are identical in level, pitch and sample registers in all 24 looping songs.
- **Style.** 34 numbers per song (notes per second, note length, share of time sounding, range, level, step size, longest rest for each voice):
  94 % lie between the 5th and 95th percentile of the reference songs, for the 24 looping songs.
- **Against the original.** Pitch-class profile over time: 0.47 on average, against 0.11 when the original is shifted by a third of its length.
  Coral Reef, Bikini Bottom and Minigames start with two new intro bars.
- **Clashes.** Semitone clashes longer than 6 frames take less time than in the original in 31 songs (Opening Music: 0.5 % against 0.4 %).
- **Levels.** Peaks -4.9 to -9.9 dB, no clipping; balance between tune, chip voices and drums as in the reference games.

The driver's lowest chip note is C2 and its highest B6; lower and higher notes are folded by an octave.

## Songs

| # | song | modelled on | sampled sounds |
|---|---|---|---|
| 1 | Coral Reef | Hachiemon 2 / 12 (steel drums over a shuffle) | steel drums, Hachiemon kit |
| 2 | Racing Level | Medabots AX 25 / 17 (drive with synth brass) | synth brass, saw lead, AX kit |
| 3 | Bikini Bottom | Telefang 2 32 / 41 (celesta, walking wave arpeggio, side stick) | sax, chiffer lead, xylophone, organ, Telefang 2 kit |
| 4 | The Trench | Medabots AX 10 / Telefang 2 25 (sneaking unison riff, squares trade pairs) | vibraphone, trumpet, clean guitar, brass, AX kit |
| 5 | The Desert | Medabots AX 9 / Hachiemon 6 (sitar and shamisen over tom patterns) | sitar, shamisen, bagpipe, flute, AX kit |
| 6 | Stage Boss | Medarot Navi 14 / Medabots AX 9 (unison stabs, march snares) | brass, synth brass, orchestra hit, Hachiemon kit |
| 7 | Minigames | Medabots AX 17 / 25 (disco: canon arpeggios over an octave bass) | marimba, saw leads, synth brass, AX kit |
| 8 | Shell City | Hachiemon 2 (fast swing, steel drums against a sax tune) | alto sax, steel drums, xylophone, Hachiemon kit |
| 9 | Credits | Hachiemon 6 / 12 and Telefang 2 41 (plucked lead, oom-pah squares) | shamisen, vibraphone, dulcimer, xylophone, Hachiemon kit |
| 10 | Battle Against Final Boss | Medabots AX 9 / Hachiemon 5 (canon scale runs, rock beat, string lead) | orchestra hit, saw leads, strings, synth brass, AX kit |
| 11 | Opening Music Original Version | Telefang 2 42 / 41 (reed and xylophone jig over side stick) | bagpipe, flute, xylophone, violin, Telefang 2 kit |
| 12 | Mindy's Shack | Telefang 2 23 / 31 (flute with a delayed square copy, side stick bossa) | flute, vibraphone, electric piano, Telefang 2 kit |
| 13 | After The Final Battle Or End Cinema | Telefang 2 32 / 41 (celesta and flute over two-beat jazz) | flute, celesta, xylophone, Telefang 2 kit |
| 14 | Game Mode Select | Telefang 2 31 / Hachiemon 13 (sax, then steel drums; habanera bass) | alto sax, flute, steel drums, Hachiemon kit |
| 15 | Caught Up With Troublemakers | Medabots AX 10 (staccato unison riff with brass answers) | saw lead, synth brass, overdriven guitar, AX kit |
| 16 | Receive Password | Hachiemon 6 (shamisen breaks over a swinging two-beat) | shamisen, dulcimer, xylophone, bassoon, Hachiemon kit |
| 17 | End Cinema Or After Final Battle | Medarot Navi 14 / 30 (galloping chords under trumpets) | trumpet, strings, Navi kit |
| 18 | Insert Password | Hachiemon 2 / 12 (shuffle with horn dyads) | brass, vibraphone, steel drums, Hachiemon kit |
| 19 | Caught Up With Final Boss | Hachiemon 17 / Medabots AX 9 (slow menace, string tune) | strings, synth brass, AX kit |
| 20 | SpongeBob No Job | Medabots AX 10 / 52 (riff in unison, sitar and guitar) | sitar, overdriven guitar, marimba, AX kit |
| 21 | Beat Final Boss (jingle) | Medarot Navi 14 (fanfare in unison stabs) | trumpet, synth brass, Navi kit |
| 22 | Stage Completed (jingle) | Medarot Navi / Telefang 2 jingles (rising arpeggio over a snare roll) | trumpet, celesta, Navi kit |
| 23 | Stage Objectives Met (jingle) | Hachiemon 13 (steel drum phrase, little answer) | steel drums, xylophone, Hachiemon kit |
| 24 | Game Over (jingle) | Hachiemon 5 / Medarot Navi game over (falling line with a delayed copy) | bassoon, vibraphone, Hachiemon kit |
| 25 | Prepare For Next Challenge 1 (jingle) | Telefang 2 32 (celesta bells) | celesta, tubular bells |
| 26 | Beat Stage Boss (jingle) | Medarot Navi victory jingles (thirds in brass over a walking bass) | synth brass, saw lead, Navi kit |
| 27 | Prepare For Next Challenge 3 (jingle) | Telefang 2 xylophone jingles | marimba, xylophone, woodblock |
| 28 | Prepare For Next Challenge 2 (jingle) | Hachiemon 2 (swing pickup) | alto sax, vibraphone, Hachiemon kit |
| 29 | Spongy Star | Telefang 2 41 / 32 (marimba runs, then a whistly tune over them) | marimba, chiffer lead, xylophone, Telefang 2 kit |
| 30 | Treasure Chest Room | Hachiemon 13 (steel drums, habanera bass, bongos) | steel drums, celesta, Hachiemon kit |
| 31 | Hasselhoff Level | Medabots AX 25 / 17, Medarot Navi 30 (synth brass anthem, galloping chords) | synth brass, saw leads, strings, AX kit |
| 32 | World Map | Telefang 2 31 / 29 (flute, then xylophone, over a hopping bass) | flute, xylophone, celesta, Telefang 2 kit |
