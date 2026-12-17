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
| `group_consistency.py` | every distinct member recording of each group against the group's longest member |
| `subgroups.py`, `recheck_pairs.py` | all member pairs inside the mixed groups; the recheck starts the deep comparator at octave stretches, which the high-passed search misses for low sounds |
| `bank_fast.py` | fast scan of every product-bank sample for chosen targets, then the deep check |
| `name_check.py` | deep check of every sample in a local SoundFont whose name matches a pattern, at octave stretches from the pitch ratio, without the fast matcher (used to test the Choir Organ lead against the reference fonts' organs) |
| `build_sources.py` | write `../SOURCES.json` and `../SOURCES.md` from all of the above plus the curated readings |

`srcid/match.py` drops targets 15 and 19 (`DUP`), which were duplicates in the SpongeBob study. For these groups
`DUP` has to be empty, or groups G0015 and G0019 are skipped. Extra targets for the main recording of a mixed group
are added as entries 1433 and up in `sbm/info.json`, with their own `sbm/NNNN_*.wav`.
