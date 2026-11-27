#!/usr/bin/env python3
"""Render every GSF set listed in tracklists/ to tagged FLAC files.

usage: render_all.py <gsf_root> <out_root> [--gsf2wav PATH] [--rate 48000] [-j N]

<gsf_root>/<Game>/ holds the extracted gsf.joshw.info set (gsflib + minigsfs +
!playlist.m3u).  tracklists/<Game>.json maps each minigsf to its title.
Audio is written exactly as the emulated GBA produced it: no normalisation,
no ReplayGain applied, no resampling beyond the band-limited capture.
"""
import argparse, json, os, re, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TRACKLISTS = os.path.join(HERE, '..', 'tracklists')


def tags_of(path):
    b = open(path, 'rb').read()
    rl, pl = struct.unpack('<II', b[4:12])
    t = b[16 + rl + pl:]
    if t[:5] != b'[TAG]':
        return {}
    return dict(re.findall(r'^\s*([^=\n]+?)\s*=(.*)$', t[5:].decode('utf-8', 'replace'), re.M))


def safe(s):
    return re.sub(r'[\\/:*?"<>|]', '_', s).strip()


def render(job):
    gsf2wav, rate, src, dst, meta = job
    if os.path.exists(dst):
        return dst, 'skip'
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, 'o.wav')
        r = subprocess.run([gsf2wav, src, wav, str(rate)], capture_output=True, text=True)
        if r.returncode:
            return dst, 'FAIL ' + r.stderr.strip()
        args = ['flac', '-s', '-8', '-f', '-o', dst + '.part']
        for k, v in meta.items():
            if v:
                args += ['-T', f'{k}={v}']
        r = subprocess.run(args + [wav], capture_output=True, text=True)
        if r.returncode:
            return dst, 'FAIL flac ' + r.stderr.strip()
    os.replace(dst + '.part', dst)
    return dst, 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('gsf_root'); ap.add_argument('out_root')
    ap.add_argument('--gsf2wav', default=os.path.join(HERE, 'gsf2wav'))
    ap.add_argument('--rate', type=int, default=48000)
    ap.add_argument('-j', type=int, default=os.cpu_count())
    ap.add_argument('--only', help='render only this game')
    a = ap.parse_args()
    jobs = []
    for fn in sorted(os.listdir(TRACKLISTS)):
        if not fn.endswith('.json'):
            continue
        tl = json.load(open(os.path.join(TRACKLISTS, fn), encoding='utf-8'))
        game = tl['game']
        if a.only and a.only != game:
            continue
        gdir = os.path.join(a.gsf_root, tl.get('gsf_dir', game))
        odir = os.path.join(a.out_root, safe(tl.get('album', game)))
        os.makedirs(odir, exist_ok=True)
        tracks = [t for t in tl['tracks'] if not t.get('skip')]
        n = len(tracks)
        for i, t in enumerate(tracks, 1):
            src = os.path.join(a.gsf_root, t['gsf_dir'], t['file']) if 'gsf_dir' in t else os.path.join(gdir, t['file'])
            gt = tags_of(src)
            title = t.get('title') or f"[untitled] {os.path.splitext(t['file'])[0]}"
            meta = {
                'TITLE': title, 'ALBUM': tl.get('album', game), 'TRACKNUMBER': str(i), 'TRACKTOTAL': str(n),
                'ARTIST': tl.get('composers', ''), 'DATE': gt.get('year', ''), 'COPYRIGHT': gt.get('copyright', ''),
                'COMMENT': f"Rendered from {t['file']} (GSF by {gt.get('gsfby','?')}) on mGBA core; title source: {t.get('title_source') or 'none found'}",
            }
            jobs.append((a.gsf2wav, a.rate, src, os.path.join(odir, f'{i:02d} - {safe(title)}.flac'), meta))
    with ThreadPoolExecutor(a.j) as ex:
        bad = 0
        for dst, st in ex.map(render, jobs):
            if st.startswith('FAIL'):
                bad += 1; print(st, dst, file=sys.stderr)
    print(f'{len(jobs)} tracks, {bad} failed')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
