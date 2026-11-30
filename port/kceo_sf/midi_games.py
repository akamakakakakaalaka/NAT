"""MIDI files of every KCE Osaka-variant song, written for KCEO_GM_v2.sf2.
  - timing: 1 tick = 1 GBA frame (the engines tick once per frame); the tempo meta comes from the beat period
    found in the onsets, so the bars line up in an editor;
  - instruments: every part plays its exact game instrument through the per-game bank (CC0 = bank, program =
    its GM program, so a GM/GS synth without the bank falls back to that program); drums on channel 10 with
    the game's own kit (bank 128, program 101+);
  - velocity from the game's channel level and envelope peak (FluidSynth: amplitude ~ (velocity/127)^2), pan from
    the left/right levels, pitch bend (range +-12) from the frequency traces: vibrato and slides;
  - loop: markers 'loopStart' / 'loopEnd' and CC111 at the loop point; the file plays intro + one loop.
PCM notes are at the pitch they are heard at (pitchfix.py). ISS 1 (nine streamed songs, no instruments) is left out.
usage: midi_games.py <trans dir> <KCEO_GM_v2.json> <out dir>"""
import sys, os, glob, json, pickle, math, collections, re
import numpy as np, mido
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalogue import psg_key
FPS = 59.7275
FRAME_US = 1e6 / FPS
BEND_RANGE = 12


def beat_frames(onsets):
    if len(onsets) < 16: return 30
    T = max(onsets) + 1; x = np.zeros(T); x[onsets] = 1
    lags = np.arange(int(FPS * 60 / 200), int(FPS * 60 / 60) + 1)
    ac = np.array([(x[:-l] * x[l:]).sum() for l in lags])
    return int(lags[int(ac.argmax())])


def write_song(song, game, meta, out):
    """v2 meta (build_v2.py): meta['game'][instrument key] = {bank, program[, drum_key]}"""
    G = meta['game']
    N = song['notes']
    if not N: return None
    t0 = max(0, min(n['f0'] for n in N) - 1)
    end = (song['loop'][0] + song['loop'][1]) if song['loop'] else max(n['f1'] for n in N) + 2
    loop0 = song['loop'][0] if song['loop'] else None
    parts = collections.defaultdict(list)
    for n in N:
        if n['f0'] >= end: continue
        if n['kind'] == 'pcm': key = f"{game}:{n['wave']:08x}"
        elif n['kind'] in ('sq1', 'sq2', 'noise'): key = f"{game}:{psg_key(n)}"
        elif n['kind'] == 'wave': key = f"{game}:{n.get('timbre', 0)}"
        else: continue
        if key in G: parts[key].append(n)
    inst = {k: dict(G[k], key=k) for k in parts}
    kit = next(({'program': G[k]['program']} for k in parts if 'drum_key' in G[k]), None)
    # channels: drums -> 9; melodic parts by note count, shared when they never overlap (program change between)
    drum_parts = [i for i in parts if 'drum_key' in G[i]]
    mel = sorted([i for i in parts if i not in drum_parts], key=lambda i: -len(parts[i]))
    chans = [c for c in range(16) if c != 9]
    occ = {c: [] for c in chans}; chan_of = {}
    def overlaps(c, i):
        a = [(n['f0'], n['f1']) for n in parts[i]]
        for j in occ[c]:
            b = [(n['f0'], n['f1']) for n in parts[j]]
            k = 0
            for s, e in sorted(a):
                while k < len(b) and b[k][1] <= s: k += 1
                if k < len(b) and b[k][0] < e: return True
        return False
    for i in mel:
        c = next((c for c in chans if not occ[c]), None)
        if c is None: c = next((c for c in chans if not overlaps(c, i)), None)
        if c is None: c = min(chans, key=lambda c: len(occ[c]))
        occ[c].append(i); chan_of[i] = c
    ev = []                                     # (tick, order, channel, message)
    bpf = beat_frames(sorted(set(n['f0'] - t0 for n in N if n['f0'] < end)))
    tpq = max(24, bpf)
    for c in chans:
        if occ[c]:
            ev.append((0, 0, c, mido.Message('control_change', channel=c, control=101, value=0)))
            ev.append((0, 0, c, mido.Message('control_change', channel=c, control=100, value=0)))
            ev.append((0, 0, c, mido.Message('control_change', channel=c, control=6, value=BEND_RANGE)))
            ev.append((0, 0, c, mido.Message('control_change', channel=c, control=91, value=0)))
            ev.append((0, 0, c, mido.Message('control_change', channel=c, control=93, value=0)))
    if drum_parts and kit:
        ev.append((0, 0, 9, mido.Message('control_change', channel=9, control=0, value=0)))
        ev.append((0, 1, 9, mido.Message('program_change', channel=9, program=kit['program'])))
        ev.append((0, 0, 9, mido.Message('control_change', channel=9, control=91, value=0)))
    cur_prog = {}; cur_pan = {}
    for i, ns in parts.items():
        x = inst[i]
        drum = i in drum_parts
        if drum:
            c = 9; note_fixed = x['drum_key']
        else:
            c = chan_of[i]
        for n in ns:
            a = n['f0'] - t0; b = min(n['f1'], end) - t0
            if b <= a: b = a + 1
            if n['kind'] == 'pcm':
                amp = (n['level'] / 254.0) * (max(n['env'] or [255]) / 255.0)
            else:
                amp = (n.get('peak_env') or 15) / 15.0
            vel = int(np.clip(round(127 * math.sqrt(max(amp, 1e-4))), 1, 127))
            if drum:
                ev.append((a, 3, 9, mido.Message('note_on', channel=9, note=note_fixed, velocity=vel)))
                ev.append((max(b, a + 2), 2, 9, mido.Message('note_off', channel=9, note=note_fixed, velocity=0)))
                continue
            if cur_prog.get(c) != i:
                bank, prog = x['bank'], x['program']
                ev.append((a, 1, c, mido.Message('control_change', channel=c, control=0, value=bank)))
                ev.append((a, 1, c, mido.Message('program_change', channel=c, program=prog)))
                cur_prog[c] = i
            if n.get('lr'):
                L, R = n['lr']; pan = int(np.clip(round(64 + 63 * (R - L) / max(1, L + R)), 0, 127))
                if cur_pan.get(c) != pan:
                    ev.append((a, 1, c, mido.Message('control_change', channel=c, control=10, value=pan))); cur_pan[c] = pan
            m = n['midi']; note = int(round(m))
            if not 0 <= note <= 127: continue
            # pitch trace -> bends (relative to the note), one event per change of > 3 cents
            if n['kind'] == 'pcm' and n.get('freqs') and n.get('freq'):
                tr = [12 * math.log2(f / n['freq']) + (m - note) if f > 0 else 0.0 for f in n['freqs']]
            elif n.get('pitch'):
                p0 = n['pitch'][0]; tr = [(p - p0) / 256.0 + (m - note) for p in n['pitch']]
            else: tr = [m - note]
            last = None
            for k, d in enumerate(tr[:max(1, b - a)]):
                v = int(np.clip(round(8192 + d / BEND_RANGE * 8192), 0, 16383))
                if last is None or abs(v - last) > 20:
                    ev.append((a + k, 2 if k == 0 else 4, c, mido.Message('pitchwheel', channel=c, pitch=v - 8192))); last = v
            ev.append((a, 3, c, mido.Message('note_on', channel=c, note=note, velocity=vel)))
            ev.append((b, 2, c, mido.Message('note_off', channel=c, note=note, velocity=0)))
    mf = mido.MidiFile(type=1, ticks_per_beat=tpq)
    head = mido.MidiTrack(); mf.tracks.append(head)
    head.append(mido.MetaMessage('track_name', name=f"{game} - {song['label']}"))
    head.append(mido.MetaMessage('set_tempo', tempo=int(round(tpq * FRAME_US))))
    hev = []
    if loop0 is not None:
        hev.append((loop0 - t0, mido.MetaMessage('marker', text='loopStart')))
        hev.append((end - t0, mido.MetaMessage('marker', text='loopEnd')))
    hev.append((end - t0, mido.MetaMessage('end_of_track')))
    t = 0
    for tick, msg in sorted(hev[:-1], key=lambda x: x[0]):
        msg.time = tick - t; t = tick; head.append(msg)
    head.append(mido.MetaMessage('end_of_track', time=max(0, end - t0 - t)))
    names = {9: 'Drums'}
    for c in sorted(set(e[2] for e in ev)):
        trk = mido.MidiTrack(); mf.tracks.append(trk)
        nm = names.get(c) or ' / '.join(f"{inst[i]['label']} {inst[i]['key'].split(':')[1]}" for i in occ.get(c, []))[:60]
        trk.append(mido.MetaMessage('track_name', name=nm))
        cev = sorted([e for e in ev if e[2] == c], key=lambda e: (e[0], e[1]))
        if loop0 is not None:
            cev.append((loop0 - t0, 1, c, mido.Message('control_change', channel=c, control=111, value=0)))
            cev.sort(key=lambda e: (e[0], e[1]))
        t = 0
        for tick, _, _, msg in cev:
            msg = msg.copy(time=tick - t); t = tick; trk.append(msg)
        trk.append(mido.MetaMessage('end_of_track', time=max(0, end - t0 - t)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mf.save(out)
    return dict(file=os.path.basename(out), channels=len(set(e[2] for e in ev)), tpq=tpq, bpm=round(60 * FPS / tpq, 1),
                frames=end - t0, loop=song['loop'])


def main(tdir, metap, out, skip=('International Superstar Soccer',)):
    meta = json.load(open(metap)); index = {}
    for pk in sorted(glob.glob(os.path.join(tdir, '*.pkl'))):
        G = pickle.load(open(pk, 'rb')); game = G['game']; gd = os.path.join(out, game)
        if game in skip: continue
        index[game] = []
        for k, s in enumerate(G['songs'], 1):
            lab = re.sub(r'[\\/:*?"<>|]', '-', s['label'])
            r = write_song(s, game, meta, os.path.join(gd, f"{k:03d} {lab}.mid"))
            if r: r.update(label=s['label'], listed=s['listed']); index[game].append(r)
        print(game, len(index[game]), 'MIDIs', flush=True)
    json.dump(index, open(os.path.join(out, 'index.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:4])
