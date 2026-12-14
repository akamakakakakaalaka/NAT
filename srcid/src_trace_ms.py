"""src_trace.py with keyword rules taken from each Schioeler group's own label (the stock rules are SBM's)."""
import json, re, sys, runpy
sys.path.insert(0, '.')
import src_credit
I = json.load(open('sbm/info.json'))
R = [(r'snare|hiphopsnare', r'snare|\bsd\b|snr'), (r'side ?stick', r'side ?stick|rim'), (r'bassdrum|kick|\bbd', r'kick|bass ?drum|\bbd\b|kik'),
     (r'hi-?hat|hihat', r'hat|hh\b|cymbal'), (r'crash', r'crash|cymbal'), (r'bongo', r'bongo|conga|perc'), (r'tabla', r'tabla|perc'),
     (r'chinesedrum', r'taiko|chinese|tom|perc'), (r'timpani', r'timp'), (r'bass', r'bass'), (r'pizz', r'pizz'), (r'string', r'string|violin|viola|cello|ensemble'),
     (r'harp\b|harp1', r'harp'), (r'harpsichord', r'harpsi|cembalo'), (r'orch', r'orch|hit'), (r'marimba', r'marimba|mallet'), (r'guitar', r'guitar|gtr'),
     (r'oboe', r'oboe'), (r'choir', r'choir|voice|vox|aah|ooh'), (r'saw|synth|disty', r'synth|saw|lead|dist'), (r'clav', r'clav'), (r'trumpet', r'trumpet|tpt'),
     (r'brass', r'brass'), (r'horn', r'horn'), (r'glock', r'glock|bell|celest'), (r'flute', r'flute|fl\.'), (r'piccolo', r'piccolo|flute'),
     (r'banjo', r'banjo'), (r'accordion', r'accord|musette|bandone'), (r'pad', r'pad|string|synth')]
DR = r'snare|side|bassdrum|kick|\bbd|hat|crash|bongo|tabla|chinesedrum|timpani'
KW, DRUMS = {}, set()
for i, o in enumerate(I):
    lab = o['name'].split(' ', 1)[1].lower()
    for a, b in R:
        if re.search(a, lab): KW[i] = b; break
    if re.search(DR, lab): DRUMS.add(i)
src_credit.KW.clear(); src_credit.KW.update(KW); src_credit.DRUMS.clear(); src_credit.DRUMS.update(DRUMS)
runpy.run_path('src_trace.py', run_name='__main__')
