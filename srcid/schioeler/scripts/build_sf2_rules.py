import re
# labels of synthetic sounds: these get a resynthesized recreation when their game copy is steady and periodic
SYNTH = re.compile(r'^wave|^\?sustained|^\?plucked|plucked tone|sine|saw|moog|synth|square|pulse|lead|suspence|^ice', re.I)
