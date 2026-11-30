"""Export every catalogued instrument as WAV: PCM samples at their native rate (8-bit as the games store them, loop
points in a 'smpl' chunk), PSG voices as the hardware makes them (one second at A4 / their setting), plus index.csv.
With a work dir, each PCM file is named by what it is (labels.json) and its true pitch, and ISS 1 is left out.
usage: export_samples.py <catalogue dir> <out dir> [work dir]"""
import sys, os, json, csv, struct, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import instruments


def write_wav(path, pcm16, rate, loop=None, root=60):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(rate)); w.writeframes(np.asarray(pcm16, '<i2').tobytes())
    if loop:                                       # smpl chunk: root key and loop, read by samplers
        smpl = struct.pack('<9I', 0, 0, int(1e9 / rate), root, 0, 0, 0, 1, 0) + struct.pack('<6I', 0, 0, loop[0], loop[1] - 1, 0, 0)
        with open(path, 'r+b') as f:
            f.seek(0, 2); f.write(b'smpl' + struct.pack('<I', len(smpl)) + smpl)
            size = f.tell() - 8; f.seek(4); f.write(struct.pack('<I', size))


NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def main(cdir, out, W=None):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json')))
    lab = {}
    if W:
        LA = json.load(open(os.path.join(W, 'labels_auto.json'))); LB = json.load(open(os.path.join(W, 'labels.json')))
        lab = {k: LB[h]['label'] for h, x in LA.items() for k in x['keys']}
    skip = {'International Superstar Soccer'} if W else set()
    shifts = json.load(open(os.path.join(cdir, 'sample_shift.json'))) if os.path.exists(os.path.join(cdir, 'sample_shift.json')) else {}
    rows = []
    for key, e in cat['pcm'].items():
        if e['game'] in skip: continue
        game, addr = key.split(':'); gd = os.path.join(out, game.replace('&', 'and'), 'pcm'); os.makedirs(gd, exist_ok=True)
        pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
        root = e.get('root', 60 + e['tuning_offset'] + shifts.get(key, 0))
        loop = (e['loop_start'], len(pcm8)) if e['looped'] and e['loop_start'] < len(pcm8) - 4 else None
        r = int(round(root))
        fn = (f"{addr} {lab.get(key, '?')} {NOTE[r % 12]}{r // 12 - 1}.wav" if lab else f"{addr}{'_drum' if not e['pitched'] else ''}.wav").replace('#', 's')
        write_wav(os.path.join(gd, fn), pcm8.astype(np.int16) * 256, round(e['rate']), loop, int(round(root)))
        rows.append(dict(game=game, kind='pcm', id=addr, label=lab.get(key, ''), file=os.path.relpath(os.path.join(gd, fn), out), rate=round(e['rate']),
                         root_midi=round(root, 2), looped=bool(loop), pitched=e['pitched'], notes=e['notes'], songs=e['songs'],
                         midi_range=f"{e['midi_lo']}-{e['midi_hi']}" if e['midi_lo'] is not None else ''))
    for kind in ('pulse', 'wave', 'noise'):
        for key, e in cat[kind].items():
            if e['game'] in skip: continue
            game, k = key.split(':'); gd = os.path.join(out, game.replace('&', 'and'), 'psg'); os.makedirs(gd, exist_ok=True)
            inst, smp = instruments.psg_instrument(kind, k, e, f'{kind}{k}')
            reps = max(1, int(smp.rate / len(smp.pcm)))
            pcm = np.tile(smp.pcm, reps)
            fn = f'{kind}_{k}.wav'
            write_wav(os.path.join(gd, fn), pcm, smp.rate, (0, len(smp.pcm)), smp.root)
            rows.append(dict(game=game, kind=kind, id=k, label=f"{kind}_psg" if lab else "", file=os.path.relpath(os.path.join(gd, fn), out), rate=smp.rate, root_midi=smp.root,
                             looped=True, pitched=kind != 'noise', notes=e['notes'], songs=e['songs'],
                             midi_range=f"{e['midi_lo']}-{e['midi_hi']}" if e.get('midi_lo') is not None else ''))
    with open(os.path.join(out, 'index.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(len(rows), 'samples')


if __name__ == '__main__':
    main(*sys.argv[1:4])
