import os, glob, sys
sys.path.insert(0, "../ms")
import sf2
rates = {}
def rate_of(game, name):
    k = (game, name)
    if k in rates: return rates[k]
    f = [p for p in glob.glob('../ms_in/**/*.sf2', recursive=True) if os.path.basename(p).startswith(game)]
    for p in f:
        d = sf2.read(p)
        for s in d['shdr']:
            if s['name'].strip() == name: rates[k] = s['rate']; return s['rate']
    return None
