# MusyX GM: a General MIDI soundfont of the MusyX GBA sound driver (work in progress)

The aim is the same as for the other driver fonts here: for each of the 128 programs and the drum keys 27-87 the best sound of all games that use the driver. The picks are not made yet. No game data is in this repository.

* `cap.c`: runs a (mini)GSF on mGBA and writes what every voice plays after every video frame. It is built next to `tools/gsf2wav.c`.
* `capture.py`: runs every song of a folder of GSF sets through `cap` and joins the frames into notes.
* `samples.py`: finds the MusyX projects of a ROM image and lists their samples.
* `gather.py`: joins the games to one body of songs, adds the samples that no song plays, and hands over to `port/gun_sf/gather.py`.
