# MIDI → GAX 3 arranger (Passport)

These tools arrange a General MIDI file for the GAX 3 sound engine (Shin'en) in three ways:

* **faithful**: plays the MIDI with the SoundFont's own samples (here the Roland WDS set). Each SF2 zone becomes a GAX instrument with the zone's tuning, envelope, loop and level. It is hosted on Herbie: Fully Loaded (GAX 3.05A), uses 31 voices plus a control channel, and is frame-accurate.
* **Martin Schiøler style**: uses the instruments of his closest song (Sigma Star Saga, *BGM #34*) and his habits.
* **Manfred Linzner style**: uses the instruments of his closest song (Iridion II, *Tearing*) and his habits.

The repository holds no MIDI, SF2, audio, GSF sets or ROM data. The scripts expect them in the working directory, along with `pal_all.pkl`, the instrument palette that `gax_restyle/mkpalette.py` builds from your own rips.

## Engine facts measured for this work (GAX 3.05A; see `mkins.py`)

* Samples are **unsigned 8-bit** (0x80 is silence). Reading them as signed int8 turns every sample into wrapped noise. `gax_restyle/palette.py` and `gmclass.py` were fixed for this.
* Sounding pitch = note + row rel + slot pitch/32 + 12·log2(rate) + 68, which equals effective rate 440·2^((note+rel+pitch/32−1)/12). Row rel 0 is silent.
* Loop end is exclusive. Slot byte 3 = 1 means a ping-pong loop.
* An envelope is a list of points with 8.8 slopes and linear levels. A note-off before the sustain point is held until the sustain point is reached.
* Effects:
  * 1xx/2xx slide xx/32 semitone every tick.
  * Axx/Bxx change the volume by xx every tick.
  * Cxx sets the volume.
  * Fxx sets the speed.
  * 7xy alternates two speeds.
* The engine ticks at 59.7275 Hz. That includes Iridion II, despite an earlier wrong reading of 68 Hz. Instrument row macros with F effects do **not** change the song tempo.
* **The Iridion II engine is silent at header volume 0x100**: write the host song's own volume (0x2e1).

## Closest songs (`songstats.py`, matching every MIDI stat)

The distance is a Hungarian match of MIDI voices to GAX voices. It compares:

* program and role, timbre vector, register, note density, durations, polyphony and velocity spread;
* tempo, length, voice count and key.

| composer | 1st | 2nd | 3rd |
|---|---|---|---|
| Schiøler (1,040 solo songs) | Sigma Star Saga *34 BGM #34* 2.529 | *20 BGM #20* 2.590 | Wilde Fussball-Kerle *SNG_Finale* 2.615 |
| Linzner (186 solo songs) | Iridion II *006 Tearing* 2.266 | *013 Megalunania* 2.325 | *007 Good To Feel* 2.537 |

## Composer habits used (measured across their GAX songs)

| | Schiøler (BGM #34) | Linzner (Tearing) |
|---|---|---|
| channels | 8 | 6, drums only on ch0 |
| volume | C on every note, crescendo ramps | C mainly on drums (hat C40, accents C70; kick and snare C0xC0); melodic parts rely on instrument macros |
| note ends | C00 gate one row after the note | note-offs 1–2 rows after the note (about 20% of notes) |
| extras | lead echoed two rows later at half volume | B (volume-down) slides on long notes |
| speed | F05 restated at row 0 of every pattern | speed restated at row 0 of every pattern on ch2 |

`tearing_solo.py` rebuilds a decoded song through the writer; the Tearing rebuild matches the original at sample correlation 0.996. It then renders each channel solo. Linzner's own balance is drums at −22 dB RMS against melodic channels at −28 to −33 dB, and the Linzner-style arrangement keeps that balance.

## Results (against a dry FluidSynth render of the MIDI with WDS)

| version | chroma (shuffled baseline) | notes |
|---|---|---|
| faithful | 0.984 (0.869) | mel correlation 0.944, loudness correlation 0.970, no tempo drift |
| Schiøler | 0.89 (0.83) | 2706 of 2813 notes placed, 1174 gates, 76 echoes |
| Linzner | melodic channels 0.838 (≈0.70) | full mix is lower because of his loud single drum channel; 1933 notes placed (most drops are drum hits merged onto ch0) |

## Scripts

| script | job |
|---|---|
| `wdszones.py` | resolves SF2 zones (instrument and preset generators) |
| `mkins.py` | builds GAX instruments from scratch |
| `faithful.py` | the faithful arranger (`faithful.py mid sf2 host out`, with `GMAX`, `TRIM`, `MIXRATE` env) |
| `songstats.py` | MIDI-vs-GAX song distance |
| `style.py` | composer-style arranger (`style.py schioeler\|linzner mid sf2 out`; `SOLO=c` writes one channel) |
| `drumcat.py` | drum categories from timbre and bar position |
| `probe2.py` | measures instrument tuning on the host engine itself |
| `evalfaith.py`, `chromalag.py`, `lsd.py` | evaluation |
| `stemcheck.py` | pitch-class check per channel |
| `tearing_solo.py` | rebuilds a song and renders its channels solo |
| `cal/` | the engine calibration tests behind the facts above |
