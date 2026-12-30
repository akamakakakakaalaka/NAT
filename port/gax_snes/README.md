# GAX games (GBA) arranged for the Super Nintendo

Two versions. **`ten/`** (below) is the current one: each game has ten SNES games of its own, MP3 only. The version in
which every track is modelled on one SNES game, with real SPC files, is described after it.

## Every game with its own ten SNES games (`ten/`)

2,079 tracks of 137 games. Each GBA game has ten SNES games of its own, picked by genre, setting and tone (`picks.json`). The ten stand together as one
sound set and one book of habits for that game. Tune, chords, bass line, beat and the attack, decay and release of every note come from the GBA game.
Sounds, stereo picture, echo, drum grooves, bass rhythms, backing figures and vibrato come from its ten.

| file | what it does |
|---|---|
| `gba.py`, `xm.py` | GAX songs note by note, every instrument played by itself and measured |
| `stream.py`, `bp.py` | songs that are recordings: split into stems, beat laid on the grid on which the game strings its loops together, notes and hits written out, a sound per stem with its level curve and release |
| `heard.py`, `feats.py` | what every GBA sound is; onsets and notes inside recordings |
| `root.py` | the root key of bells, bars and sounds without their own fundamental, corrected where that puts them in tune with their songs (run after `heard.py`, before `match.py`) |
| `match.py` | how well an SNES sample stands in for a GBA sound |
| `phrase.py`, `notes.py` | recorded riffs, chords, drum loops and arpeggio macros written out as notes and hits; release measured |
| `picks.json` | the ten SNES sets of every game (numbers of the set list, with names) |
| `pool.py` | `samples`: every unique sample of the chosen sets with true root, use, level curve, class and flaws (click, two sounds, off key); `habits`: drum, bass and backing bars and the set-up of every song |
| `choose.py` | checks that the ten have the sounds the game needs. A pick that hardly helps makes room for one that games of the same kind picked; at most three per game, never the first three |
| `pal.py` | the palette of each game: up to 64 melodic samples and 28 drums, eight candidates per GBA sound, each of the ten games heard; usual drums, pad sound and echo of the ten |
| `env.py` | the measured level curve of a GBA sound turned into ADSR and GAIN settings of the SNES chip |
| `make.py` | the arranger; eight voices with priorities; DSP with 32 kHz, BRR samples, gaussian filter and echo; mastering |
| `run.py`, `check.py`, `ears.py`, `look.py`, `pack.py` | all games; every version against the sound of its original; silence, clipping and holes; what became of each instrument; one zip per game |
| `ride.py` | the arrangement follows the volume of the GBA song: a section that comes out clearly louder or softer against the rest than in the game is faded up or down (used by `make.py`) |
| `redo.py` | single tracks again, from a list of (game, song number) |
| `names.py`, `names.json` | other track names for a finished game, run before `pack.py`: Madagascar, Over the Hedge and Shrek 2 - Beg for Mercy carry the names of the JoshW sets |

Order: `gba`, `heard`, `stream`, `root`, `match <work> table`, `../fetch`, `../read`, `pool samples`, `pool habits`, `choose <work> write`, `pal`, `run`, `check`,
`ears`, `pack`. Songs go back to the loop point the game has. Additions of the arranger start with the second time round.

## One SNES game per track

2,011 tracks of 127 games that use Shin'en's GAX engine (and of 4 prototypes), arranged for the SNES sound chip. Every track is a real SPC
file: 8 voices, 64 KB of memory, BRR samples, hardware echo, played by the sound program in `drv.asm`.

`games.json` holds the plan: for each game its genre, setting and tone, ten SNES sets that fit (index numbers of the set list), and an eleventh
set for the tracks that sound unlike the rest of their game. The arranger takes samples *and* habits from those sets: echo settings, which voices
go through the echo, panning, level of drums / bass / melody, doubling of the lead (delayed voice, detuned voice, octave), number of voices.

Each track is meant to sound as if it came out of *one* SNES game, its home. It uses only the samples of that game, plays the game's own drum
grooves, bass lines and backing figures, and takes the whole set-up of one real song of it: which sounds carry tune and bass, their register, level,
place, echo, envelope, vibrato and how long the notes are held. The GBA song keeps its tune, chords, key, tempo and form.

No game data is in this directory. You need the GSF sets of the GAX games, the SPC sets and the classifier of `gax/gm`. The scripts expect their
data in `work/snes` and `work/gm` and use `tools/gsf2wav`.

| file | what it does |
|---|---|
| `src.py`, `phr.py`, `style.py` | GAX songs as notes with their GM class, true key, volume and bend curves; recorded riffs and drum loops written out as notes; tempo, key, instruments and the outlier tracks per game |
| `outl.py`, `own.json` | every track unlike the rest of its game gets an SNES game of its own: all sets ranked by how well their sounds and songs match it, then one picked by hand from the best |
| `idx.py`, `idxjson.py`, `fetch.py` | list of the SNES sets; polite download of the chosen ones |
| `emu/spc.c` | SPC700 and S-DSP emulator: renders a file or logs every key-on with its registers |
| `emu/snsf.c`, `snsf/`, `rom/` | SNSF or cartridge to SPC, see below |
| `emu/brr.c`, `read.py`, `snd.py` | SPC sets as notes; all unique samples with true pitch, level curve and use |
| `clss.py`, `click.py`, `ssheet.py`, `usheet.py` | what each sample is (networks and nearest labelled sounds of `gax/gm`), defective recordings, review sheets |
| `tune.py`, `part.py`, `settle.py` | the pitch of every sample: loop length for short loops, its own strong partials otherwise, then the tuning of its game; a partial that stands alone (timpani) is the pitch one hears |
| `habit.py` | how each SNES song uses the chip |
| `aff.py`, `parts.py`, `arr.py` | how well one instrument stands in for another; parts, delayed copies and chords of a song; the arranger |
| `asm.py`, `drv.asm`, `spcfile.py` | assembler, sound program, SPC writer (repeated stretches become calls) |
| `pat.py`, `restyle.py` | every bar of drums, bass and backing the SNES games play, on a step grid; each bar of a GAX song played with the nearest bar of its home game, on the song's own chords |
| `use.py`, `mixq.py` | the set-up of every real song, sound by sound: level, place, echo, envelope, note length, vibrato |
| `like.py`, `ceil.py`, `gap.py`, `setup.py`, `rlook.py` | does a track sound like its own SNES game? Rank of that game among 431 by whitened audio features; the same for the real songs, and for real songs played through `drv.asm`; which features and which settings still differ; share of own samples and grooves |
| `mel.py` | is every note of the tune and the bass still there at its moment |
| `run.py`, `used.py`, `pack.py` | all games; what was used for what; one zip per game with SPC, MP3 and a sheet about the set |
| `chk.py`, `nchk.py`, `gme.py` | audio against the GBA original; notes the chip plays against the notes written; the same file in a second emulator |
| `pitchside.py`, `drift.py`, `hollow.py` | which side is off when harmony differs, the notes or the sample; does the tempo drift; samples whose own key hardly shows |

Order: `src`, `phr`, `style`, `idx`, `idxjson`, `fetch`, `read all 4`, `refresh.sh`, `click`, `run`, `tune`, `settle`, `outl`, `pat`, `use`, `mixq`, `like ref`, `run` again, the checks, `pack`.

## SNSF to SPC

Two of the chosen sets exist only as SNSF (the game's program instead of the sound chip's memory). In both, the main processor sends every
note while the song plays, so a snapshot of the sound chip goes silent. `emu/snsf.c` runs the program on a 65816 with the hardware that a music rip needs
and records each write to the sound chip together with the sample behind each key-on. `snsf/bake.py` sorts the writes into video frames, finds the
loop, compresses the list and writes an SPC with the game's own samples and `snsf/play.asm` as its player.
All 40 songs loop; the spectrum over 30 s correlates 0.89 to 0.97 with the console run.

## SPC sets straight from the cartridge

Four sets of the collection existed as recordings only: California Games II, James Bond Jr., The Incredible Crash Dummies and Where in Time Is Carmen Sandiego.
An SPC file is a copy of the sound chip's 64 KB; it plays on only if the chip reads the score by itself. In these games the score stays in the cartridge:

| Game | What the main processor does while the music plays | Effect on a normal snapshot |
|---|---|---|
| Crash Dummies, James Bond Jr. (one family of sound program) | reads a list of commands every video frame and sends each note | silence after less than two seconds |
| Carmen Sandiego | runs the whole sequencer and sends notes, bends and volumes in nine of ten frames | one chord hangs |
| California Games II | feeds a standard MIDI file to a MIDI player on the chip through a buffer of 128 bytes | the song breaks off when the buffer is empty |

`rom/songs.py` has a small start-up program for every song (for `emu/snsf.c`, `STUB=` and `HIJACK=`), so that the game's own code plays it. `rom/onchip.py` then moves the
score into the sound chip's memory: for the first two games a reader of 118 bytes hands the commands to the game's sound program, for California Games II the MIDI file
is read from memory instead of from the buffer. Sound program, samples and score stay the game's. Carmen Sandiego's songs are lists of the chip writes (`snsf/bake.py`);
notes of a chord keep their distance of 0.6 to 0.8 ms, because equal samples that start together get louder. `rom/make.py` writes all 59 files.

Check against the console run: all notes of the 36 songs and speed versions of the first two games have the same sample and pitch and none is missing; the same for nine of
the ten California Games II songs (Jet Surfing asks for more than eight voices now and then, and a few milliseconds decide which note is left out).
Carmen Sandiego's spectrum correlates .96 to .997. The files play in a second emulator (libgme) as well.

## Rules of the arranger

- The home set of a track is the chosen set whose samples, note density and best real song fit it best; sets already used by the game's other tracks count a little less.
- Audition: up to eight versions are made, after different real songs of the likely home games, and played on the emulated chip. The one that sounds
  most like its game's real songs wins, unless its sounds fit the parts clearly worse. The gain holds on songs that the audition did not know (every
  second song left out of its memory): the home game ranks 11th of 424 at the median, 50th without the audition, 8th for the game's real songs.
- A part gets the sample that is the same or the nearest instrument, was used by the SNES game in that range, and holds or decays as the part needs.
- Delayed and detuned copies that the GBA songs make with extra channels are taken out. The echo of the chip does that job, as in the model song.
- Eight voices: drums keep one or two, then lead, bass, the rest by importance. If all are busy, the most faded or least important note gives way.
- One instrument that strikes a key twice at once becomes one louder note. Other doublings are the first to give way.
- Struck and plucked parts start at once, also when the SNES game used the sample with a slow swell.
- Quiet recordings are raised by whole doublings through the BRR scale, which leaves the waveform as it is.
