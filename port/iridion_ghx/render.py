"""Render the built GBS to tagged FLACs (intro + 2 loops + 10 s fade) and write a GBS playlist.

usage: render.py <out dir from build.py> [flac dir]"""
import sys, os, json, subprocess
TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools')


def main(out, flac=None):
    flac = flac or f'{out}/flac'; os.makedirs(flac, exist_ok=True)
    info = json.load(open(f'{out}/info.json')); lines = []; jobs = []
    for k, sg in enumerate(info['songs'], 1):
        title = sg['name'][3:]; L = sg['intro'] + 2 * sg['loop']
        if L < 8: L = sg['intro'] + sg['loop'] * max(2, int(8 / max(sg['loop'], 0.5)))
        m, s = divmod(L, 60)
        lines.append('iridion3d_ghx.gbs::GBS,%d,%s,%d:%06.3f,-,10' % (k - 1, title.replace(',', ' '), m, s))
        jobs.append((k, title, L))
    open(f'{out}/Iridion 3D (GHX).m3u', 'w', encoding='latin-1').write('\n'.join(lines) + '\n')
    ps = [subprocess.Popen([f'{TOOLS}/gbs2wav', f'{out}/iridion3d_ghx.gbs', f'{flac}/{k:02d}.wav', str(k), '%.3f' % L, '10', '48000'], stdout=subprocess.DEVNULL) for k, t, L in jobs]
    [p.wait() for p in ps]
    for k, title, L in jobs:
        w = f'{flac}/{k:02d}.wav'
        subprocess.run(['flac', '-8', '-f', '-s', '-o', f'{flac}/{k:02d} {title.replace("/", "-")}.flac', w, f'--tag=TITLE={title}', '--tag=ARTIST=Manfred Linzner',
                        '--tag=ALBUM=Iridion 3D - GHX arrangement (Game Boy Color)', f'--tag=TRACKNUMBER={k}',
                        "--tag=COMMENT=Iridion 3D (GBA, GAX) arranged for GHX, the Shin'en Game Boy Color sound engine: played by the GHX driver and instruments of Spider-Man 2: The Sinister Six (mGBA GB core render)"], check=True)
        os.remove(w)


if __name__ == '__main__':
    main(*sys.argv[1:3])
