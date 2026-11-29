"""Transcribe every song of the Lost Spatula GBS and find its exact loop.

usage: prepare.py <CGB-BQPE-USA.gbs> <work dir>
writes <work>/transcripts.pkl and <work>/loops.json (register logs are cached in <work>/logs)."""
import sys, os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA
import extract as X, ghxloop


def main(gbs, work):
    os.makedirs(f'{work}/logs', exist_ok=True)
    songs = json.load(open(f'{DATA}/songs.json')); TT = {}; loops = {}
    for s in songs:
        T = X.transcribe(gbs, s['gbs'], 2 * s['length'] + 30, logdir=f'{work}/logs'); TT[s['gbs']] = T
        st, L = ghxloop.find_loop(T); rs = T['row_starts']
        loops[s['gbs']] = dict(start_row=st, rows=L, start_frame=rs[st], end_frame=rs[st + L])
        print('%2d %-11s loop rows %3d..%3d (%3d rows, %.2f s)' % (s['gbs'], s['name'], st, st + L, L, (rs[st + L] - rs[st]) / 59.7275))
    pickle.dump(TT, open(f'{work}/transcripts.pkl', 'wb'))
    json.dump(loops, open(f'{work}/loops.json', 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:3])
