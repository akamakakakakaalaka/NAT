# Scripts for `../SOURCES.md`

They run next to the scripts in `srcid/` (`match.py`, `deep.py`, `sf2.py`, `scanlib.py`, `hatscan.py`, `modsmp`) with
`SRCID_DIR` set and the group targets in `sbm/`. Nothing here stores audio; the SoundFonts and modules they read are
downloaded to a scratch folder and only sample names and scores are kept.

| script | does |
|---|---|
| `select_lib.py`, `select_ia.py` | pick freely distributed `.sf2`/`.sf3` files (and archive members) and drop dumps of commercial instruments |
| `sf2_mass.py` | download each picked SoundFont, scan its samples against the 81 groups, keep hits |
| `deep_sf2.py` | deep same-recording check of SoundFont hits |
| `sf_evidence.py` | collect positive SoundFont matches with their preset and kit-note labels |
| `kit_check.py` (+ `kit_check_lib.py`) | every drum-kit sample of the GS reference fonts against the drum groups, wide pitch search, both polarities |
| `member_check.py` (+ `member_check_lib.py`) | each member of one group against named font samples |
| `pair_check.py` | members of one cluster against members of another (finds split edits of one recording) |
| `bank_check.py` | groups against samples of credited game rips in the product bank |
| `mod_check.py`, `deep_mod_hits.py` | groups against tracker-module samples (Modland scans) |
| `modnames.py` | print sample and instrument names of MOD/XM/IT files |
| `build_sources.py` | write `../SOURCES.json` and `../SOURCES.md` from all of the above plus the curated readings |
