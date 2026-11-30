"""Review sheets for labelling every KCEO sample by ear-substitute: each sample is resampled to the pitch the games
play it at (median note; hits at their own rate), and drawn as a log-frequency spectrogram with its amplitude
envelope, titled with its id and usage. Also writes the numeric features used alongside the pictures.
usage: review.py <catalogue dir> <out dir> [skip game ...]"""
import sys, os, json, math
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
SR = 22050
NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
nn = lambda m: f'{NOTE[int(round(m)) % 12]}{int(round(m)) // 12 - 1}' if m is not None else '-'
ABBR = {'J-League Pocket': 'JLP1', 'J-League Pocket 2': 'JLP2', 'International Superstar Soccer Advance': 'ISSA', 'Pawa Poke Dash': 'PAWA',
        'Power Pro Kun Pocket 1&2': 'PP12', 'Power Pro Kun Pocket 3': 'PP3', 'Power Pro Kun Pocket 4': 'PP4', 'Power Pro Kun Pocket 5': 'PP5',
        'Power Pro Kun Pocket 6': 'PP6', 'Power Pro Kun Pocket 7': 'PP7'}


def play(pcm8, rate, loop_start, looped, ratio, secs=1.2):
    """the sample as heard at `ratio` x its rate, resampled (linear) to SR; loops repeat"""
    x = pcm8.astype(float) / 128.0
    out_n = int(secs * SR); step = rate * ratio / SR
    pos = np.arange(out_n) * step
    if looped and loop_start < len(x) - 4:
        L = len(x) - loop_start
        pos = np.where(pos >= len(x), loop_start + (pos - loop_start) % L, pos)
    else:
        pos = pos[pos < len(x) - 1]
    i = pos.astype(int); f = pos - i
    return x[i] * (1 - f) + x[np.minimum(i + 1, len(x) - 1)] * f


def features(y, f0):
    if len(y) < 512: return {}
    env = np.sqrt(np.convolve(y ** 2, np.ones(220) / 220, 'same')) + 1e-9
    pk = int(env.argmax()); peak = env[pk]
    att = pk / SR
    below = np.where(env[pk:] < peak * 0.25)[0]; dec = (below[0] / SR) if len(below) else len(env[pk:]) / SR
    sus = float(env[int(min(len(env) - 1, 0.8 * SR))] / peak) if len(env) > 0.8 * SR else 0.0
    n = min(len(y) - pk, 4096) if len(y) - pk > 1024 else min(len(y), 4096)
    seg = y[pk:pk + n] if len(y) - pk > 1024 else y[:n]
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 16384)) + 1e-9; f = np.fft.rfftfreq(16384, 1 / SR); P = S ** 2
    cen = float((P * f).sum() / P.sum()); flat = float(np.exp(np.log(S).mean()) / S.mean())
    hp = []; harm = 0.0
    for h in range(1, 9):
        band = (f > h * f0 * 0.96) & (f < h * f0 * 1.04)
        if h * f0 < SR / 2 - 200 and band.any(): hp.append(20 * np.log10(S[band].max())); harm += P[band].sum()
        else: hp.append(-99)
    m = max(hp); hp = [round(max(-60, v - m)) for v in hp]
    low = float(P[f < 200].sum() / P.sum())
    return dict(attack_ms=round(att * 1000), decay_ms=round(dec * 1000), sustain=round(sus, 2), centroid=round(cen),
                flat=round(flat, 3), harmonic=round(float(harm / P.sum()), 2), low=round(low, 2), hp=hp)


def main(cdir, out, skip):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json')))
    shifts = json.load(open(os.path.join(cdir, 'sample_shift.json'))) if os.path.exists(os.path.join(cdir, 'sample_shift.json')) else {}
    items = [(k, e) for k, e in cat['pcm'].items() if e['game'] not in skip]
    items.sort(key=lambda kv: (kv[1]['pitched'], kv[1]['midi_med'] if kv[1]['midi_med'] is not None else 60))
    os.makedirs(out, exist_ok=True)
    table = {}
    per = 30
    for page in range(0, len(items), per):
        fig, axs = plt.subplots(5, 6, figsize=(24, 17))
        for ax in axs.flat: ax.axis('off')
        for j, (key, e) in enumerate(items[page:page + per]):
            sid = f'S{page + j + 1:03d}'
            pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
            true_root = e.get('root', 60 + e['tuning_offset'] + shifts.get(key, 0))
            target = e['midi_med'] if e['pitched'] and e['midi_med'] is not None else true_root
            ratio = 2 ** ((target - true_root) / 12)
            y = play(pcm8, e['rate'], e['loop_start'], e['looped'], ratio)
            f0 = 440 * 2 ** ((target - 69) / 12)
            ft = features(y, f0)
            length_s = len(pcm8) / e['rate']
            table[sid] = dict(key=key, game=e['game'], notes=e['notes'], songs=e['songs'], pitched=e['pitched'], looped=e['looped'],
                              length_s=round(length_s, 2), range=f"{nn(e['midi_lo'])}-{nn(e['midi_hi'])}", median=nn(target),
                              dur_frames=e['dur_med'], **ft)
            ax = axs.flat[j]; ax.axis('on')
            if len(y) < 2048: y = np.pad(y, (0, 2048 - len(y)))
            if True:
                S = np.abs(np.array([np.fft.rfft(y[i:i + 1024] * np.hanning(1024)) for i in range(0, len(y) - 1024, 256)])).T + 1e-6
                fr = np.fft.rfftfreq(1024, 1 / SR)
                ax.pcolormesh(np.arange(S.shape[1]) * 256 / SR, fr[1:], 20 * np.log10(S[1:]), shading='auto', vmin=-60, vmax=20, cmap='magma')
                ax.set_yscale('log'); ax.set_ylim(40, 11000)
                env = np.sqrt(np.convolve(y ** 2, np.ones(512) / 512, 'same'))
                ax2 = ax.twinx(); ax2.plot(np.arange(len(env)) / SR, env / (env.max() + 1e-9), color='cyan', lw=1); ax2.set_ylim(0, 1.05); ax2.set_yticks([])
            ax.set_title(f"{sid} {ABBR.get(e['game'], e['game'][:4])} {key.split(':')[1][-6:]} n{e['notes']} {table[sid]['range']} "
                         f"{'loop' if e['looped'] else 'once'} {length_s:.2f}s dur{e['dur_med']:.0f}f", fontsize=8)
            ax.tick_params(labelsize=6)
        fig.tight_layout(); fig.savefig(os.path.join(out, f'page{page // per + 1:02d}.png'), dpi=55); plt.close(fig)
    json.dump(table, open(os.path.join(out, 'samples.json'), 'w'), indent=1)
    print(len(table), 'samples,', math.ceil(len(items) / per), 'pages')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]))
