"""Arrange Iridion 3D's 22 songs for GHX and build a multi-bank GBS on Spider-Man 2's GHX driver.

usage: build.py <Iridion 3D GSF set dir (JoshW)> <Spider-Man 2 GBS> <out dir> [host features json]

Each bank is a copy of the host's driver bank (code, instruments, waveforms, sound effects) with the
music area replaced by arranged songs; a stub in bank 0 selects the bank and song (GBS init)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gax1, arrange, ghx
HERE = os.path.dirname(os.path.abspath(__file__))
SET_TABLE = 0x54AB
# the host bank's music area (song table, sequences, pattern / instrument tables, patterns, free tail);
# 0x54ED-0x54EE stay: the driver reads an idle channel's "frequency" there
FREE = [(0x54B9, 0x54ED), (0x54EF, 0x5EEC), (0x647B, 0x7358), (0x79A1, 0x8000)]


def song_steps(T, info):
    N = info['rows']; L = info['loop_row']
    start = arrange.chunks(T, 0, N)
    loop = arrange.chunks(T, L, N) if L % arrange.ROWS else start[L // arrange.ROWS:]
    return start, loop


def need_bytes(group, n_inst):
    seen = set(); size = 0; steps = 0
    for st, lp in group:
        for step in st + lp:
            for ch in range(4):
                key = tuple(step[ch])
                if key not in seen: seen.add(key); size += len(ghx.encode_pattern(step[ch])) + 2
        steps += len(st) + len(lp)
    return size + 7 * steps + 12 + 6 * len(group) + 2 * n_inst


def write_bank(host_bank, inst_ptrs, group):
    b = ghx.Bank(bytes(host_bank.b))
    for a, e in FREE: b.put(a, bytes(e - a))
    al = ghx.Alloc(FREE); pats, cache, sg = [], {}, []
    for st, lp in group:
        def ids(steps):
            res = []
            for step in steps:
                t = []
                for ch in range(4):
                    key = tuple(step[ch])
                    if key not in cache: cache[key] = len(pats); pats.append(step[ch])
                    t.append(cache[key])
                res.append((t[0], 0, t[1], 0, t[2], 0, t[3]))
            return res
        sg.append(dict(start=ids(st), loop=ids(lp)))
    ghx.write_set(b, al, SET_TABLE, sg, pats, inst_ptrs, arrange.ROWS)
    return b


def pack(host_bank, inst_ptrs, songs):
    room = sum(e - a for a, e in FREE) - 64
    banks, mp, group = [], [], []
    for sg in songs:
        if group and need_bytes(group + [sg], len(inst_ptrs)) > room:
            banks.append(write_bank(host_bank, inst_ptrs, group)); group = []
        group.append(sg); mp.append((len(banks) + 1, len(group) - 1))
    banks.append(write_bank(host_bank, inst_ptrs, group))
    return banks, mp


def build(setdir, host_gbs, out, features=None, opts_all=None):
    opts_all = opts_all or {}
    rom = gax1.Rom(setdir + '/AGB-AI3E-USA.gsflib')
    bank, g = ghx.from_gbs(host_gbs); h = ghx.parse_set(bank, SET_TABLE)
    host = arrange.Host(bank, h['inst_ptrs'], json.load(open(features or f'{HERE}/data/host_features.json')))
    songs, meta = [], []
    for name, p in gax1.song_pointers(setdir):
        s = gax1.song(rom, p); T, rows, info = arrange.arrange(s, host, opts_all.get(name[:2]))
        songs.append(song_steps(T, info))
        intro = rows[info['loop_row']][2] / 59.7275 if info['loop_row'] else 0
        total = (rows[-1][2] + rows[-1][3]) / 59.7275
        meta.append(dict(name=name, intro=intro, loop=total - intro, info=info))
        print('%-46s bass %s lead %s %s, pulse 2 %s' % (name[:46], info['bass'], sorted(set(info['lead_blocks'].values())), info['lead_ins'], info['p2']))
    banks, mp = pack(bank, h['inst_ptrs'], songs)
    os.makedirs(out, exist_ok=True)
    ghx.build_gbs(f'{out}/iridion3d_ghx.gbs', banks, mp, 'Iridion 3D (GHX arrangement)', 'Manfred Linzner', "2001 Shin'en / GHX: Spider-Man 2", sp=0xC8FE)
    json.dump(dict(map=mp, songs=meta), open(f'{out}/info.json', 'w'), indent=1, default=str)
    print(len(banks), 'banks')
    return banks, mp, meta


if __name__ == '__main__':
    build(*sys.argv[1:4], *(sys.argv[4:5] or [None]))
