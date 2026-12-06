# One MIDI on four GBA sound drivers (Passport, WDS samples)

These tools arrange a General MIDI file (Passport Designs' *Passport*) with a SoundFont's own samples (the
Roland WDS set) for four GBA sound drivers. Each version plays on the real driver, inside a real game's GSF rip:

| driver | host rip | how |
|---|---|---|
| Natsume GBA driver | *Medarot Ni Core: Kabuto* (Rev 1 VC ROM) | MIDI → MP2000 song (`mid2mp2k.py`) → `../natsume_port.py` |
| Quintet ("Ochiai") driver | *Magical Houshin* | MIDI → MP2000 song → `../ochiai/mp2k2ochiai.py` |
| Konami KCEJ GUN driver (2002) | *Groove Adventure Rave* | `gun_midi.py`, with the WDS samples added to the host's instrument table (`gunhost.py`) |
| KCE Osaka's MP2000 | *K-1 Pocket Grand Prix 2* | `kceo_midi.py`, modelled on the closest KCE Osaka song (`kceo_nearest.py`) |

The repository holds no MIDI, SoundFont, audio, ROM or GSF data.

```sh
# the hub: the MIDI as an MP2000 song with a WDS voicegroup, in an MP2000 game's lib (Sonic Pinball Party, song 1)
python3 port/midi_drv/mid2mp2k.py passport.mid WDS.sf2 "<SPP set>/AGB-A3VE-USA.gsflib" 0x080F9F74 1 out/mp2k passport_mp2k
# Natsume
python3 port/natsume_port.py "<Kabuto ROM>" out/mp2k/passport_mp2k.gsflib 0x080F9F74 1 out/nat/kabuto.gba out/nat/port.json \
    '{"drum_step": 3, ...mushiking_opts.json...}'
python3 -I tools/rip_natsume.py out/nat/kabuto.gba out/nat/gsf 0x2B0 0x080758D8 54 54 --literal --prefix port
# Quintet (a set dir holding out/mp2k/passport_mp2k.minigsf)
OCHIAI_STRATEGY=lead,energy python3 port/ochiai/mp2k2ochiai.py out/mp2k/passport_mp2k.gsflib 0x080F9F74 qset "<Magical Houshin set>" out/och
# GUN
python3 port/midi_drv/gun_midi.py passport.mid WDS.sf2 "<Groove Adventure Rave set>" out/gun ARVJ
# KCE Osaka
python3 port/midi_drv/kceo_nearest.py passport.mid WDS.sf2 <kceo_sf work dir> nearest.json
python3 port/midi_drv/kceo_midi.py passport.mid WDS.sf2 "<K-1 Pocket Grand Prix 2 set>/<lib>.gsflib" 0x080234dc <song id> out/kceo
```

## The MP2000 hub (`mid2mp2k.py`)

* Timing: 24 ticks per quarter (MIDI 480 → ÷20). Notes use the N commands with gate bytes, and TIE/EOT for
  anything else.
* Voices:
  * each melodic channel is a keysplit of the SF2 zones its notes use (root key, fine tune, attenuation baked
    into the 8-bit sample; the loop ends at the zone's loop end);
  * channel 10 is a drum kit, one DirectSound voice per key.
* The SF2 envelope becomes m4a ADSR at 59.73 frames/s (96 dB decay/release span, as FluidSynth uses).
* CC7 and velocity are squared, since m4a scales linearly while GM / FluidSynth use a square law.
* CC10 → PAN, and the pitch wheel → BEND with BENDR 2.
* Played by Sonic Pinball Party's own engine, it matches a FluidSynth render of the MIDI at chroma 0.949.

`natsume_port.py` gained one option for this: `drum_step`, the level step of baked drum-sample copies. Passport's
velocity range filled the 91-key kit at 1.5 dB steps; 3 dB fits.

## GUN (`gun_midi.py`, `gunhost.py`)

Measured on the driver:
* an instrument's rate field is linear, and 2048 plays the sample at about 10.02 kHz;
* `B` transposes are semitones.

The WDS samples are stored the way GUN stores its own: resampled to that rate, at their recorded pitch, with
rate field 2048. `gunhost.py` copies the host's instrument table (as many entries as its songs use), appends
the new samples and repoints the four driver literals (the song table and three loads of the instrument table).

Rave's habits, counted over its 29 songs, and how the arrangement uses them:

| habit | Rave | Passport |
|---|---|---|
| PSG use | pulse 1, pulse 2 and the wave carry about half of all notes | square lead → pulse 1; the pad's top voice → pulse 2; synth bass → wave |
| pulse lead | delayed vibrato `F1 10`, bends `F2` | the same |
| wave bass | C volume steps every 3–4 frames | the same |
| noise | hats and shakers as volume scripts: one `D`, then C steps 6‑4‑2‑1‑0 two frames apart; open hats ring down from 9 | hats, tambourine and shakers as those scripts |
| DirectSound | track 4 kick/snare at 15, track 5 other drums, 6–7 pitched parts, 8–9 rarely | the same, overflow to 8–9 |
| envelopes | software envelopes as C steps | from the SF2 envelope |

## KCE Osaka (`kceo_nearest.py`, `kceo_midi.py`)

**Closest song.** `kceo_nearest.py` compares the MIDI with 345 KCE Osaka songs (the `port/kceo_sf`
transcripts). Voices are compared on:
* family (from the GM program on the MIDI side and the sound labels on the song side);
* register, density, note length, polyphony, sustain and span.

Song-level terms are tempo, length, voice count and key; the matching is the Hungarian one of
`midi_gax/songstats.py`.

| rank | song | distance |
|---|---|---|
| 1 | J-League Pocket, track 19 (AGB-AJPJ-JPN-0019) | 2.160 |
| 2 | Power Pro-kun Pocket 4, BGM 0139 | 2.276 |
| 3 | Power Pro-kun Pocket 7, BGM 0069 | 2.322 |

**Track 19's layout**, measured from its transcript, and where Passport's parts go:

| channel | track 19 | Passport |
|---|---|---|
| PCM 0 | lead (organ, sine lead, the odd crash), legato | synth lead > bottle > orchestra hit |
| PCM 1 | middle line (strings, synth brass, trumpet, crowd) | brass > guitar > poly synth |
| PCM 2 | picked bass, gate ≈ 0.85 of the time to the next note | slap bass > synth bass |
| PCM 3 | kick and snare together | kick > snare > other drums |
| noise | hats: 2-frame hit (NR43 0x01) + 1-frame tail; open hats ~20 frames | hats, tambourine, shakers |
| wave | short mid-register chord notes at low level | the piano's chords as a 2-tick arpeggio (KCE Osaka's fast PSG arpeggio) |

Track 19 never has more than 4 PCM voices at once, and its notes stop a frame or two after key-off. Every
channel is monophonic: the higher-priority part takes it.

**Host.** The variant's own sequencer format is not documented, so the song is MP2000 bytecode played by a
KCE Osaka MP2000 game: *K-1 Pocket Grand Prix 2*, which shares the variant's mixer. JoshW's rips zero all code
a game never runs:
* *K-1 Pocket Grand Prix 1* has no wave-channel, keysplit, PAN or BENDR handlers left, and any of them crashes
  the song;
* *K-1 2* keeps the wave and noise voices.

So the writer uses only the commands the host's own songs use (notes, TIE/EOT, tempo, voice, volume, key
shift) and plain DirectSound voices, one per SF2 zone.

## Results (against a dry FluidSynth render of the MIDI with WDS; `midi_gax/evalfaith.py`)

| version | chroma (shuffled baseline) | loudness corr. | notes |
|---|---|---|---|
| MP2000 hub (SPP engine) | 0.949 (0.863) | 0.51 | |
| Natsume | 0.949 (0.871) | 0.61 | 2 FIFOs: 362 of 1471 PCM notes dropped; piano → wave, brass → square 2, guitar → square 1; 495 drum hits on noise |
| Quintet | 0.941 (0.875) | 0.58 | PCM A 196, PCM B 86, squares 588, wave 317 notes; 361 dropped (best of the four allocation strategies) |
| GUN | 0.951 (0.881) | 0.76 | 1622 DS notes, 387 PSG, 774 noise scripts |
| KCE Osaka | 0.946 (0.883) | 0.55 | lead 104, middle 502, bass 341, PCM drums 454, noise 774, wave arpeggio from 276 piano notes; 324 dropped |
