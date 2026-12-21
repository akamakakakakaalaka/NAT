"""Probe remote SoundFonts (HTTP range requests): presets, banks, melodic programs in bank 0, drum kits, sample count.
usage: refprobe.py <listing.json> <out.json> [coll ...]"""
import sys, os, json, struct, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sf2slim


def probe(url):
    try:
        L = sf2slim.read_layout(url)
        po, pn = L[b'pdta']
        # phdr is the first pdta sub-chunk
        h = sf2slim.fetch(url, po, po + 8); n = struct.unpack_from('<I', h, 4)[0]
        ph = sf2slim.fetch(url, po + 8, po + 8 + n)
        recs = [struct.unpack_from('<20sHHHIII', ph, i * 38) for i in range(n // 38 - 1)]
        banks = {}
        for r in recs: banks.setdefault(r[2], set()).add(r[1])
        return dict(presets=len(recs), banks={str(b): len(v) for b, v in sorted(banks.items())},
                    gm=len(banks.get(0, ())), kits=len(banks.get(128, ())), sdta=L[b'sdta'][1], pdta=pn)
    except Exception as e:
        return dict(error=str(e)[:200])


def main(lp, outp, colls):
    L = json.load(open(lp))
    todo = [x for x in L if x['kind'] == 'sf2' and (not colls or x['coll'] in colls)]
    res = json.load(open(outp)) if os.path.exists(outp) else {}
    todo = [x for x in todo if x['url'] not in res]
    with cf.ThreadPoolExecutor(8) as ex:
        for x, r in zip(todo, ex.map(lambda x: probe(x['url']), todo)):
            r.update(coll=x['coll'], name=x['name'], size=x['size']); res[x['url']] = r
            if len(res) % 25 == 0: json.dump(res, open(outp, 'w'), indent=0); print(len(res), flush=True)
    json.dump(res, open(outp, 'w'), indent=0)
    print('done', len(res), sum(1 for r in res.values() if 'error' in r), 'errors')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
