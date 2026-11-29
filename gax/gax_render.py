#!/usr/bin/env python3
"""Render GSF sets to tagged 48 kHz FLAC on the mGBA core and pack them into zips under 100 MB.

    python3 gax/gax_render.py SETS_DIR OUT_DIR [--jobs 4] [--cap-mb 95]

SETS_DIR holds one extracted GSF set per folder. Every (mini)gsf is rendered with tools/gsf2wav
using the set's own length/fade tags; nothing is resampled, filtered or remixed. Tracks quieter
than -45 dB RMS are reported as suspect (a broken rip renders, but near-silent). The output is
OUT_DIR/flac/<set>/<track>.flac, OUT_DIR/qc.json and OUT_DIR/zips/<prefix>_PartNN_of_MM.zip, each
zip stored (FLAC does not compress further) and split only between files.
"""
import argparse, glob, json, os, re, struct, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

GSF2WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav')


def tags(path):
    b = open(path, 'rb').read()
    rl, pl = struct.unpack('<II', b[4:12])
    t = b[16 + rl + pl:]
    return dict(re.findall(r'^\s*([^=\n]+?)\s*=(.*)$', t[5:].decode('utf-8', 'replace'), re.M))


def all_tags(path):
    """the track's tags over its _lib's (album, artist and so on are often only in the lib)."""
    t, acc = tags(path), {}
    lib = os.path.join(os.path.dirname(path), t.get('_lib', ''))
    if t.get('_lib') and os.path.exists(lib): acc.update(tags(lib))
    acc.update(t)
    return acc


def render(job, out):
    setname, idx, path = job
    t = all_tags(path)
    od = os.path.join(out, 'flac', setname); os.makedirs(od, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    flac = os.path.join(od, base + '.flac')
    if os.path.exists(flac): return flac, None
    wav = flac[:-5] + '.wav'
    r = subprocess.run([GSF2WAV, path, wav, '48000'], capture_output=True, text=True)
    if r.returncode or not os.path.exists(wav): return flac, 'gsf2wav: ' + r.stderr[-200:]
    meta = {'TITLE': t.get('title', base), 'ALBUM': t.get('game', setname), 'ARTIST': t.get('artist', ''),
            'DATE': t.get('year', ''), 'TRACKNUMBER': t.get('track', str(idx + 1)),
            'COMMENT': 'rendered on the mGBA core (gsf2wav); GSF by ' + t.get('gsfby', '?')}
    args = sum((['-T', f'{k}={v}'] for k, v in meta.items()), [])
    r = subprocess.run(['flac', '-8', '-s', '-f', '-o', flac] + args + [wav], capture_output=True, text=True)
    os.remove(wav)
    return flac, None if r.returncode == 0 else 'flac: ' + r.stderr[-200:]


def level(flac):
    raw = subprocess.run(['flac', '-d', '-s', '-c', '--force-raw-format', '--endian=little', '--sign=signed', flac],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32)
    if not len(a): return None, 0, 0.0
    return float(20 * np.log10(np.sqrt((a ** 2).mean()) / 32768 + 1e-9)), int(abs(a).max()), len(a) / 96000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sets'); ap.add_argument('out')
    ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--cap-mb', type=float, default=95)
    ap.add_argument('--prefix', default='GAX', help='zip name prefix')
    a = ap.parse_args()
    jobs = []
    for s in sorted(os.listdir(a.sets)):
        fs = sorted(f for f in glob.glob(glob.escape(os.path.join(a.sets, s)) + '/**/*gsf', recursive=True)
                    if f.lower().endswith(('.minigsf', '.gsf')))
        jobs += [(s, i, f) for i, f in enumerate(fs)]
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda j: render(j, a.out), jobs))
    for f, err in res:
        if err: print('ERROR', f, err)
    flacs = [f for f, err in res if not err]
    with ThreadPoolExecutor(a.jobs) as ex:
        qc = list(zip(flacs, ex.map(level, flacs)))
    suspect = [(f, r) for f, (r, p, s) in qc if r is None or r < -45]
    json.dump({'tracks': [[f, r, p, s] for f, (r, p, s) in qc], 'suspect': suspect},
              open(os.path.join(a.out, 'qc.json'), 'w'), indent=0)
    print(f'{len(qc)} tracks, {sum(s for _, (_, _, s) in qc) / 3600:.2f} h, {len(suspect)} suspect')
    for f, r in suspect: print('  suspect', f, r)
    cap, parts, size = a.cap_mb * 2 ** 20, [[]], 0
    for f in sorted(flacs):
        n = os.path.getsize(f)
        if size + n > cap and parts[-1]: parts.append([]); size = 0
        parts[-1].append(f); size += n
    zd = os.path.join(a.out, 'zips'); os.makedirs(zd, exist_ok=True)
    for i, part in enumerate(parts, 1):
        zp = os.path.join(zd, f'{a.prefix}_Part{i:02d}_of_{len(parts):02d}.zip')
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_STORED) as z:
            for f in part: z.write(f, os.path.relpath(f, os.path.join(a.out, 'flac')))
        print(os.path.basename(zp), f'{os.path.getsize(zp) / 2 ** 20:.1f} MB', len(part), 'tracks')


if __name__ == '__main__':
    main()
