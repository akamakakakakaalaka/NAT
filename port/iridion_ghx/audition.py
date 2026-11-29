"""Audition every instrument the host's songs use, on its own channel, through the real GHX driver,
and measure it (decay, sustain, arpeggio/vibrato offsets, duty, waveforms, noise settings).

usage: audition.py <Spider-Man 2 GBS> <out dir>   -> <out>/features.json, <out>/usage.json"""
import sys, os, json, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghx, audit
TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')
SET_TABLE = 0x54AB
FREE = [(0x54B9, 0x54ED), (0x54EF, 0x5EEC), (0x647B, 0x7358), (0x79A1, 0x8000)]


def usage(h):
    use = collections.defaultdict(lambda: dict(ch=collections.Counter(), notes=collections.Counter()))
    for s in h['songs']:
        seen = set()
        for st in s['start'] + s['loop']:
            for c, (pi, tr) in enumerate(((st[0], st[1]), (st[2], st[3]), (st[4], st[5]), (st[6], 0))):
                if (c, pi, tr) in seen: continue
                seen.add((c, pi, tr)); tr = tr - 256 if tr > 127 else tr
                for note, ins, fx in h['patterns'][pi]:
                    if ins is not None and ins & 0x3F:
                        use[ins & 0x3F]['ch'][c] += 1
                        if note: use[ins & 0x3F]['notes'][note + tr] += 1
    out = {}
    for i, u in use.items():
        ns = sorted(u['notes'].elements()) or [13]
        out[i] = dict(ch=max(u['ch'], key=lambda c: u['ch'][c]), med=ns[len(ns) // 2], n=sum(u['ch'].values()))
    return out


def main(gbs, out):
    os.makedirs(out, exist_ok=True)
    bank, g = ghx.from_gbs(gbs); h = ghx.parse_set(bank, SET_TABLE); U = usage(h)
    nb = ghx.Bank(bytes(bank.b))
    for a, e in FREE: nb.put(a, bytes(e - a))
    al = ghx.Alloc(FREE); R = 16
    pats = [[(0, None, None)] * R]; steps = []; order = []
    for i in sorted(U):
        pats.append([(U[i]['med'], i, 0xFF)] + [(0, None, None)] * (R - 1))     # speed 15: 240 frames per instrument
        st = [0] * 7; st[[0, 2, 4, 6][U[i]['ch']]] = len(pats) - 1; steps.append(tuple(st)); order.append((i, U[i]['ch'], U[i]['med']))
    steps.append((0,) * 7)
    ghx.write_set(nb, al, SET_TABLE, [dict(start=steps, loop=[(0,) * 7])], pats, h['inst_ptrs'], R)
    ghx.build_gbs(f'{out}/audition.gbs', [nb], [(1, 0)], 'audition', '', '', sp=0xC8FE)
    secs = len(steps) * R * 15 / 59.7275 + 2
    subprocess.run([f'{TOOLS}/gbs2wav', f'{out}/audition.gbs', f'{out}/audition.wav', '1', str(secs), '0.1', '48000'], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([f'{TOOLS}/gbs2wav', '--regs', f'{out}/audition.gbs', f'{out}/audition.bin', '1', str(int(secs * 59.7275))], check=True)
    res = audit.analyse(f'{out}/audition.bin', f'{out}/audition.wav', order)
    json.dump(res, open(f'{out}/features.json', 'w'), indent=1); json.dump(U, open(f'{out}/usage.json', 'w'), indent=1)
    return res


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
