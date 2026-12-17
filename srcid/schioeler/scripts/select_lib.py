import re
# commercial synth / sample-CD / sound-card / phone ROM dumps, and commercial libraries: not downloaded
DUMP = re.compile(r"(?i)(?<![a-z0-9])(roland|sc-?55|sc-?88|sc-?8820|sc-?8850|sound ?canvas|scc-?1|mt-?32|cm-?32|d-?50|jv-?\d|xv-?\d|sr-?jv|fantom|integra|korg|triton|trinity|\bm1\b|01/?w|x5d?r?\b|yamaha|xg\b|mu-?\d{2,4}|db50|motif|psr|dgx|tg-?\d|fb-?01|e-?mu|proteus|emulator|kurzweil|ensoniq|mirage|akai|casio|kawai|alesis|nord\b|fairlight|creative|awe ?\d|awe32|awe64|sb ?live|sound ?blaster|ct\d?mgm|\d+mbgm|ct8mgm|ct4mgm|ct2mgm|gm500|conexant|ess tech|gravis|ultrasound|microsoft gs|gs wavetable|windows.?midi|gm\.dls|sonivox|beatnik|mediatek|motorola|\blg\b|brew os|cmx|blackberry|nokia|samsung|leapfrog|vtech|kontakt|addictive|pianoteq|xln|spectrasonics|omnisphere|trilian|eastwest|garritan|vienna|vsl\b|siedlecz\w*|awe rom|shreddage|toontrack|superior drummer|ez ?drummer|steinberg|halion|native instruments|netigen|sample ?cd|rom ?dump|dumped|sampled from (?:a|my|the) (?:roland|korg|yamaha|e-?mu)|sc-?d70|s-?50|s-?550|s-?760|w-?30|u-?20|u-?110|rd-?\d|juno|jupiter|tr-?808|tr-?909|linndrum|rx\d|\d+ ?mb ?gm\w*|\d+gmgs\w*|realsound|eapci\w*|ensoniq|audiopci|android|sonic implants|razr|scc1\w*|gm_roland|db50xg\w*|32mbgmstereo|zzdenis)(?![a-z0-9])")
GAME = re.compile(r"(?i)(?<![a-z0-9])(gba|game ?boy|nds|nintendo|snes|super nintendo|n64|nintendo 64|gamecube|wii|psx|ps1|ps2|playstation|sega|genesis|mega ?drive|saturn|dreamcast|nes\b|famicom|doom|undertale|deltarune|touhou|sonic|mario|zelda|pokemon|kirby|earthbound|mother ?3|street fighter|cps|arcade|game soundfont|soundfont for|ripped from|rip\b|vgm|video ?game|neo ?geo|pc-?98|msx|amiga|tracker)(?![a-z0-9])")
PIANO = re.compile(r"(?i)(yamahac7|s&s model|piano|grand\b|steinway|fazioli|bösendorfer|bosendorfer|mason ?hamlin|upright|rhodes|e-?piano|epiano|essential keys|nice-keys)")
HARD = re.compile(r'(?i)(motorola|razr|sonic implants|sc-?55|sc-?88|sound ?canvas|zzdenis|addictive drums|shreddage|siedlecz)')
def verdict(text, name, size):
    if HARD.search(text): return 'skip:dump'
    if DUMP.search(text) and not GAME.search(text): return 'skip:dump'
    if size and size > 700e6: return 'skip:size'
    if PIANO.search(name) and not GAME.search(text): return 'skip:piano-only'
    return 'game' if GAME.search(text) else 'bank'
