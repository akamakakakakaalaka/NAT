"""General MIDI / Roland GS reference data: program names and families, drum keys and their roles, GS drum-kit
programs, the GS variation tones, and a preset-name reader that guesses a GM program (or family) from a name."""
import re

GM = """Acoustic Grand Piano|Bright Acoustic Piano|Electric Grand Piano|Honky-tonk Piano|Electric Piano 1|Electric Piano 2|
Harpsichord|Clavinet|Celesta|Glockenspiel|Music Box|Vibraphone|Marimba|Xylophone|Tubular Bells|Dulcimer|Drawbar Organ|
Percussive Organ|Rock Organ|Church Organ|Reed Organ|Accordion|Harmonica|Tango Accordion|Acoustic Guitar (nylon)|
Acoustic Guitar (steel)|Electric Guitar (jazz)|Electric Guitar (clean)|Electric Guitar (muted)|Overdriven Guitar|
Distortion Guitar|Guitar Harmonics|Acoustic Bass|Electric Bass (finger)|Electric Bass (pick)|Fretless Bass|Slap Bass 1|
Slap Bass 2|Synth Bass 1|Synth Bass 2|Violin|Viola|Cello|Contrabass|Tremolo Strings|Pizzicato Strings|Orchestral Harp|
Timpani|String Ensemble 1|String Ensemble 2|Synth Strings 1|Synth Strings 2|Choir Aahs|Voice Oohs|Synth Voice|
Orchestra Hit|Trumpet|Trombone|Tuba|Muted Trumpet|French Horn|Brass Section|Synth Brass 1|Synth Brass 2|Soprano Sax|
Alto Sax|Tenor Sax|Baritone Sax|Oboe|English Horn|Bassoon|Clarinet|Piccolo|Flute|Recorder|Pan Flute|Blown Bottle|
Shakuhachi|Whistle|Ocarina|Lead 1 (square)|Lead 2 (sawtooth)|Lead 3 (calliope)|Lead 4 (chiff)|Lead 5 (charang)|
Lead 6 (voice)|Lead 7 (fifths)|Lead 8 (bass + lead)|Pad 1 (new age)|Pad 2 (warm)|Pad 3 (polysynth)|Pad 4 (choir)|
Pad 5 (bowed)|Pad 6 (metallic)|Pad 7 (halo)|Pad 8 (sweep)|FX 1 (rain)|FX 2 (soundtrack)|FX 3 (crystal)|
FX 4 (atmosphere)|FX 5 (brightness)|FX 6 (goblins)|FX 7 (echoes)|FX 8 (sci-fi)|Sitar|Banjo|Shamisen|Koto|Kalimba|
Bagpipe|Fiddle|Shanai|Tinkle Bell|Agogo|Steel Drums|Woodblock|Taiko Drum|Melodic Tom|Synth Drum|Reverse Cymbal|
Guitar Fret Noise|Breath Noise|Seashore|Bird Tweet|Telephone Ring|Helicopter|Applause|Gunshot"""
GM = [x.strip() for x in GM.replace('\n', '').split('|')]
assert len(GM) == 128
FAMILIES = ['Piano', 'Chromatic Percussion', 'Organ', 'Guitar', 'Bass', 'Strings', 'Ensemble', 'Brass', 'Reed', 'Pipe',
            'Synth Lead', 'Synth Pad', 'Synth Effects', 'Ethnic', 'Percussive', 'Sound Effects']
def family(p): return p // 8

DRUMS = {27: 'High Q', 28: 'Slap', 29: 'Scratch Push', 30: 'Scratch Pull', 31: 'Sticks', 32: 'Square Click',
         33: 'Metronome Click', 34: 'Metronome Bell', 35: 'Acoustic Bass Drum', 36: 'Bass Drum 1', 37: 'Side Stick',
         38: 'Acoustic Snare', 39: 'Hand Clap', 40: 'Electric Snare', 41: 'Low Floor Tom', 42: 'Closed Hi-Hat',
         43: 'High Floor Tom', 44: 'Pedal Hi-Hat', 45: 'Low Tom', 46: 'Open Hi-Hat', 47: 'Low-Mid Tom', 48: 'Hi-Mid Tom',
         49: 'Crash Cymbal 1', 50: 'High Tom', 51: 'Ride Cymbal 1', 52: 'Chinese Cymbal', 53: 'Ride Bell', 54: 'Tambourine',
         55: 'Splash Cymbal', 56: 'Cowbell', 57: 'Crash Cymbal 2', 58: 'Vibraslap', 59: 'Ride Cymbal 2', 60: 'Hi Bongo',
         61: 'Low Bongo', 62: 'Mute Hi Conga', 63: 'Open Hi Conga', 64: 'Low Conga', 65: 'High Timbale', 66: 'Low Timbale',
         67: 'High Agogo', 68: 'Low Agogo', 69: 'Cabasa', 70: 'Maracas', 71: 'Short Whistle', 72: 'Long Whistle',
         73: 'Short Guiro', 74: 'Long Guiro', 75: 'Claves', 76: 'Hi Wood Block', 77: 'Low Wood Block', 78: 'Mute Cuica',
         79: 'Open Cuica', 80: 'Mute Triangle', 81: 'Open Triangle', 82: 'Shaker', 83: 'Jingle Bell', 84: 'Bell Tree',
         85: 'Castanets', 86: 'Mute Surdo', 87: 'Open Surdo'}
# a drum key's role: keys of one role are interchangeable up to tuning (toms) or length (mute / open)
ROLE = {27: 'fx', 28: 'fx', 29: 'scratch', 30: 'scratch', 31: 'sticks', 32: 'click', 33: 'click', 34: 'bell',
        35: 'kick', 36: 'kick', 37: 'rim', 38: 'snare', 39: 'clap', 40: 'snare', 41: 'tom', 42: 'hat_closed', 43: 'tom',
        44: 'hat_pedal', 45: 'tom', 46: 'hat_open', 47: 'tom', 48: 'tom', 49: 'crash', 50: 'tom', 51: 'ride', 52: 'china',
        53: 'ride_bell', 54: 'tambourine', 55: 'splash', 56: 'cowbell', 57: 'crash', 58: 'vibraslap', 59: 'ride',
        60: 'bongo', 61: 'bongo', 62: 'conga', 63: 'conga', 64: 'conga', 65: 'timbale', 66: 'timbale', 67: 'agogo',
        68: 'agogo', 69: 'shaker', 70: 'shaker', 71: 'whistle', 72: 'whistle', 73: 'guiro', 74: 'guiro', 75: 'claves',
        76: 'woodblock', 77: 'woodblock', 78: 'cuica', 79: 'cuica', 80: 'triangle', 81: 'triangle', 82: 'shaker',
        83: 'jingle', 84: 'bell_tree', 85: 'castanets', 86: 'surdo', 87: 'surdo'}
ROLES = sorted(set(ROLE.values()))
# GS drum sets (bank 128 program): Standard, Room, Power, Electronic, TR-808, Jazz, Brush, Orchestra, SFX
KITS = {0: 'Standard', 8: 'Room', 16: 'Power', 24: 'Electronic', 25: 'TR-808', 32: 'Jazz', 40: 'Brush',
        48: 'Orchestra', 56: 'SFX'}
ROLE_KITS = (0, 8, 16, 24, 25, 32, 40)         # kits whose keys follow the GM drum map (Orchestra / SFX move things)

# preset-name reading ---------------------------------------------------------------------------------------------
_FAM = [
    (0, r'piano|pno|grand|honky|e\.? ?p(iano)?\b|rhodes|wurli|harpsi|clav|\bep ?\d'),
    (1, r'celest|glock|music ?box|vibe|vibra|marimba|xylo|tubular|\bbells?\b|dulcimer|chime|santur|carillon'),
    (2, r'organ|accordi?on|harmonica|bandone|tango|harmonium|musette'),
    (3, r'guit|gtr|nylon|steel ?str|jazz ?g|clean ?g|muted ?g|overdriv|distort|\bdist\b|feedback|\bpower ?g'),
    (4, r'bass(?!oon)|fretless|slap|\bpick\b|finger ?b|\bacou?stic ?b'),
    (5, r'violin|viola|cello|contrabass|tremolo|pizz|\bharp\b|timpani|fiddle(?! ?\()'),
    (6, r'strings?|ensemble|choir|aahs?|oohs?|\bvoice|\bvox|orch(estra)? ?hit|\bhit\b'),
    (7, r'trumpet|trombone|tuba|\bhorns?\b|brass|cornet|flugel'),
    (8, r'\bsax|oboe|english ?horn|bassoon|clarinet|\breed'),
    (9, r'piccolo|flute|recorder|pan ?pipe|bottle|shakuhachi|whistle|ocarina'),
    (10, r'\blead\b|square|saw|calliope|chiff|charang|fifths?|\bpulse'),
    (11, r'\bpad\b|new ?age|warm|polysynth|bowed|metallic|halo|sweep'),
    (12, r'\brain\b|soundtrack|crystal|atmos|bright|goblin|echoes|sci-?fi'),
    (13, r'sitar|banjo|shamisen|koto|kalimba|bag ?pipe|shanai|shehnai|erhu|pipa|oud'),
    (14, r'tinkle|agogo|steel ?drum|wood ?block|taiko|melodic ?tom|synth ?drum|revers'),
    (15, r'fret ?noise|breath|seashore|bird|telephone|phone|helicopter|applause|gun ?shot|gunshot'),
]
_FAM = [(f, re.compile(r, re.I)) for f, r in _FAM]


def name_families(name):
    """GM families a preset name points to (empty: the name says nothing useful)"""
    n = re.sub(r'^[A-Z]\) ', '', name or '')
    return {f for f, rx in _FAM if rx.search(n)}


def name_agrees(name, prog):
    fs = name_families(name)
    return (not fs) or family(prog) in fs


_GENERIC = {'acoustic', 'electric', 'synth', 'lead', 'pad', 'fx', 'guitar', 'bass', 'piano', 'drum', 'drums', 'organ',
            'strings', 'string', 'ensemble', 'sax'}
# names that are not a melodic GM program at all (drum hits, kits, SFX, placeholders): never used as a label
_SKIP = re.compile(r'scratch|\bsfx\b|drum ?kit|\bkit\b|\bperc(ussion)?\b|perc\b|unkn|unused|\bwip\b|^p\) |\brim\b|snare|'
                   r'\bkick|bass ?drum|hi-?hat|\bhh\b|cym|shaker|tamb|conga|bongo|timbale|guiro|cowbell|\bclap|'
                   r'cabasa|maraca|\bclaves?\b|vibraslap|triangle ?(mute|open)|^(synth|unused synth) ?\d*$|\bmix\b|'
                   r'orchestra$|full orch|piano ?bass', re.I)
_ABBR = [(r'\bgt\b\.?|\bgtr\b\.?|\bguit\b\.?', 'guitar '), (r'\bbs\b\.?', 'bass '), (r'-?\bstr\b\.?', ' strings '),
         (r'\borg\b\.?', 'organ '), (r'\bpno\b\.?', 'piano '), (r'\bsyn\b\.?(?! ?vox)', 'synth '), (r'\bens\b\.?', 'ensemble '),
         (r'\btpt\b\.?', 'trumpet '), (r'\btbn\b\.?', 'trombone '), (r'\bvln\b\.?', 'violin ')]
_ABBR = [(re.compile(a, re.I), b) for a, b in _ABBR]
_ALIAS = {r'revers': 119, r'gun ?shot': 127, r'syn ?vox|synth ?vo(x|ice)': 54, r'\bvox\b': 53,
          r'tenor ?sax': 66, r'bari(tone)? ?sax': 67, r'soprano ?sax': 64, r'e\.? ?piano ?2|\bep ?2|e-piano ?2': 5,
          r'steel-? ?strings?|steel ?guitar': 25, r'\bmetal': 93, r'\bvibes?\b': 11, r'\bglock': 9, r'\bj-?bass|jazz ?bass': 33, r'poly ?bass': 38, r'\berhu': 110,
          r'distort|\bdist\b': 30, r'overdr': 29, r'\bsquare': 80, r'\bsaw': 81, r'mute.*trumpet|trumpet.*mute': 59,
          r'brass ?(section|ens)': 61, r'\bsynth ?drum|\belec(tronic)? ?tom': 118, r'\btaiko': 116,
          r'hurdy': 110, r'\bpizz': 45, r'tremolo': 44, r'synth ?str|syn ?str': 50, r'slow ?str|strings? ?2': 49, r'\bharp\b': 46,
          r'choir|aahs': 52, r'oohs|doo|solo voice|\bvoice tenor': 53, r'string ?section|strings?\b(?! ?(bass|lead))': 48,
          r'\bsax(ophone)?\b': 65, r'\bnylon|classical ?g': 24, r'steel ?g|folk ?g|acoustic ?g': 25, r'clean ?g': 27,
          r'jazz ?g': 26, r'mute(d)? ?g|palm ?mute': 28, r'fretless': 35, r'slap': 36, r'pick(ed)? ?bass|bass\W*pick': 34,
          r'finger(ed)? ?bass|\belec(tric)? ?bass': 33, r'acoustic ?bass|upright|contrabass|double ?bass': 32,
          r'synth ?bass|\bsyn ?bass': 38, r'e\.? ?piano|e-piano|rhodes|\bep\b|tine|fm ?e': 4, r'harpsi': 6, r'\bclav(inet|i)?\b': 7,
          r'melodica|harmonica|blues ?harp': 22, r'accord': 21, r'bandoneon': 23, r'mandolin': 25,
          r'wood ?block': 115, r'steel ?drum|steel ?pan': 114, r'\bkalimba|mbira': 108, r'music ?box': 10,
          r'celest': 8, r'xylo': 13, r'marimba': 12, r'tubular|chimes?\b': 14, r'dulcimer|santur': 15,
          r'bright.*piano|piano.*bright': 1, r'honky': 3, r'^(acoustic |grand |concert |stage |solo )?piano( \d+| extended)?$': 0,
          r'\b(sine|triangle|tri)\b': 80, r'\bpulse\b': 80, r'\bocarina': 79, r'\bwhistle': 78, r'pan ?flute|pan ?pipe': 75,
          r'piccolo(?! ?snare)': 72, r'recorder': 74, r'english ?horn': 69, r'french ?horns?|\bhorns?\b|horn section': 60,
          r'orch(estra(l)?)? ?hit': 55, r'timpani': 47, r'bagpipe': 109, r'\bsitar': 104, r'\bbanjo': 105, r'shamisen': 106,
          r'\bkoto\b': 107, r'shakuhachi': 77, r'\bfiddle': 110, r'violin': 40, r'viola': 41, r'cello': 42}
_ALIAS = [(re.compile(k, re.I), v) for k, v in _ALIAS.items()]
_PROG = []
for i, n in enumerate(GM):
    base = re.sub(r'\(|\)', ' ', n.lower())
    _PROG.append((i, [w for w in re.split(r'[^a-z+]+', base) if w]))


def _word_in(w, toks):
    """a GM-name word appears among the preset name's tokens: whole word, plural, or an abbreviation of 4+ letters"""
    for t in toks:
        if t == w or t == w + 's' or t + 's' == w: return True
        if len(t) >= 4 and w.startswith(t) and len(w) - len(t) <= 3: return True
        if len(w) >= 5 and t.startswith(w) and len(t) - len(w) <= 3: return True
    return False


def name_program(name):
    """best GM program for a free-form preset name, or None (also None for drum hits, kits and SFX)"""
    n = re.sub(r'^[A-Za-z]+\) ', '', name or '').strip().lower()
    if re.search('revers', n): return 119
    if not n or _SKIP.search(n) or _SKIP.search(name or ''): return None
    for rx, b in _ABBR: n = rx.sub(b, n)
    n = re.sub(r'\s+', ' ', n).strip()
    for rx, p in _ALIAS:
        if rx.search(n): return p
    fs = name_families(n)
    toks = [t for t in re.split(r'[^a-z+]+', n) if t]
    best = (0.0, None)
    for i, words in _PROG:
        if fs and family(i) not in fs: continue
        hit = [w for w in words if _word_in(w, toks)]
        if not hit: continue
        if all(w in _GENERIC for w in hit) and len(hit) < len(words): continue    # 'Guitar', 'Synth Lead': family only
        s = sum((0.5 if w in _GENERIC else 1.0) for w in hit)
        s -= 0.05 * len(words) + 0.01 * i / 128              # ties go to the family's first (plain) program
        if s > best[0]: best = (s, i)
    if best[1] is None and len(fs) == 1: return min(fs) * 8
    return best[1]
