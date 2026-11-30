"""Review sheets per unique sound (labels_auto.json), grouped by first-guess label, for labelling by eye: each sound
played at the pitch it is heard at in the games (median note; hits at their root), as a log-frequency spectrogram
with its amplitude envelope (cyan), a few cycles of its waveform (inset), and its usage in the title.
usage: sheets.py <catalogue dir> <labels_auto.json> <out dir> [labels.json] [descriptors.json]"""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from review import play, SR, nn, ABBR


def main(cdir, lp, out, lab2=None, descp=None):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json'))); L = json.load(open(lp))
    D = json.load(open(descp)) if descp else {}
    if lab2:
        for h, v in json.load(open(lab2)).items(): L[h]['label'] = v['label']
    rows = sorted(L.values(), key=lambda r: (r['label'], r['median']))
    os.makedirs(out, exist_ok=True); per = 20; index = {}
    for page in range(0, len(rows), per):
        fig, axs = plt.subplots(4, 5, figsize=(26, 17))
        for ax in axs.flat: ax.axis('off')
        for j, r in enumerate(rows[page:page + per]):
            k0 = max(r['keys'], key=lambda k: cat['pcm'][k]['notes']); e = cat['pcm'][k0]
            pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
            root = e.get('root', 60 + e['tuning_offset'])
            target = r['median'] if r['pitched'] else root
            y = play(pcm8, e['rate'], e['loop_start'], e['looped'], 2 ** ((target - root) / 12), 1.5)
            if len(y) < 2048: y = np.pad(y, (0, 2048 - len(y)))
            ax = axs.flat[j]; ax.axis('on')
            S = np.abs(np.array([np.fft.rfft(y[i:i + 2048] * np.hanning(2048)) for i in range(0, max(1, len(y) - 2048), 256)])).T + 1e-6
            fr = np.fft.rfftfreq(2048, 1 / SR)
            ax.pcolormesh(np.arange(S.shape[1]) * 256 / SR, fr[1:], 20 * np.log10(S[1:]), shading='auto', vmin=-55, vmax=20, cmap='magma')
            ax.set_yscale('log'); ax.set_ylim(40, 11000)
            if r['pitched']: ax.axhline(440 * 2 ** ((target - 69) / 12), color='w', lw=0.4, alpha=0.5)
            env = np.sqrt(np.convolve(y ** 2, np.ones(512) / 512, 'same'))
            ax2 = ax.twinx(); ax2.plot(np.arange(len(env)) / SR, env / (env.max() + 1e-9), color='cyan', lw=1); ax2.set_ylim(0, 1.05); ax2.set_yticks([])
            # waveform inset: 3 cycles at the played pitch (or 30 ms) from the loudest part
            f0 = 440 * 2 ** ((target - 69) / 12); n = int(min(0.03, 3 / f0) * SR) if r['pitched'] else int(0.03 * SR)
            pk = int(np.argmax(env)); a = min(max(0, pk), max(0, len(y) - n - 1))
            ins = ax.inset_axes([0.62, 0.02, 0.37, 0.28]); ins.plot(y[a:a + n], color='lime', lw=0.8); ins.set_xticks([]); ins.set_yticks([])
            ins.set_facecolor('black')
            games = '/'.join(ABBR.get(g, g[:4]) for g in r['games'])
            roles = ','.join(f"{k[0]}{int(v * 100)}" for k, v in list(r['roles'].items())[:3])
            ax.set_title(f"{r['sound']} [{r['label']}] {games[:22]}\nn{r['notes']} {r['range']} med {nn(r['median'])} {roles} "
                         f"{'loop' if r['looped'] else 'once'} {r['length_s']:.2f}s dur{r['dur']:.0f}f vib{r['vib']:.0f}"
                         + (f"\natt{D[r['sound']].get('attack_ms')} dec{D[r['sound']].get('own_decay_s')} sl{D[r['sound']].get('slope_db_oct')} oe{D[r['sound']].get('odd_even_db')} "
                            f"nh{D[r['sound']].get('nharm30')} nz{D[r['sound']].get('noise')} am{D[r['sound']].get('am_depth_db')}" if r['sound'] in D else ''), fontsize=8)
            ax.tick_params(labelsize=6)
            index[r['sound']] = page // per + 1
        fig.tight_layout(); fig.savefig(os.path.join(out, f'sheet{page // per + 1:02d}.png'), dpi=52); plt.close(fig)
    json.dump(index, open(os.path.join(out, 'index.json'), 'w'), indent=1)
    print(len(rows), 'sounds on', max(index.values()), 'sheets')


if __name__ == '__main__':
    main(*sys.argv[1:6])
