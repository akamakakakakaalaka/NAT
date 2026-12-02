"""usage: mkpalette.py <games.json {name: gsflib path}> <palette.pkl> [probe dir]
Without a probe dir: harvest + features. With one (after probe.py): apply the measured tuning and loudness."""
import sys, os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import palette
if len(sys.argv) > 3:
    P = pickle.load(open(sys.argv[2], 'rb')); d = sys.argv[3]
    P = palette.apply_probe(P, json.load(open(os.path.join(d, 'tune.json'))), loud=json.load(open(os.path.join(d, 'loud.json'))))
    pickle.dump(P, open(sys.argv[2].replace('.pkl', '_t.pkl'), 'wb'))
else:
    P = {}
    for name, lib in json.load(open(sys.argv[1])).items():
        h = palette.harvest(name, lib)
        if h['inst']: P[name] = palette.features(h); print(name, len(h['songs']), 'songs', len(h['inst']), 'instruments')
    pickle.dump(P, open(sys.argv[2], 'wb'))
