#!/usr/bin/env python3
"""One hand-made arrangement per song. A plan holds only the bar form, chord symbols and accompaniment patterns written for
this project; the tunes themselves are read from the user's own rip at build time (Song.part)."""
from arr import *
from bank import MEL, PSG, KIT, NZ

PLANS, INFO = {}, {}


def plan(i, like, sounds):
    def w(f): PLANS[i] = f; INFO[i] = (like, sounds); return f
    return w


def kit(s, b0, b1, pats, k): s.put(9, s.drums(b0, b1, pats, KIT[k]))
def hats(s, b0, b1, pats): s.put(3, s.drums(b0, b1, pats, NZ))
def fill(s, bars, pat, k=None):
    """replace the end of a bar's drum line; '_' keeps what was there"""
    pat = pat.replace(' ', ''); f = len(pat) - len(pat.lstrip('_')); r = f * s.rpb / len(pat); slot, m = (9, KIT[k]) if k else (3, NZ)
    for b in (bars if isinstance(bars, (list, tuple, range)) else (bars,)):
        s.clear(slot, b, b, r); s.put(slot, [x for x in s.drums(b, b, pat.replace('_', '.'), m)])
def crash(s, *bars):
    for b in bars: s.clear(3, b, b, 0, s.rpb / 8); s.put(3, [n((b - 1) * s.rpb, (b - 1) * s.rpb + s.rpb / 8, 75)])
def bass(s, b0, b1, pats, p='bass', lo=36, slot=1, lv=None): s.put(slot, s.bass(b0, b1, pats, lo), PSG[p] if slot < 3 else MEL[p], lv)
def lead(s, ns, p, lv=None): s.put(8, ns, MEL[p], lv)
def sq(s, ns, p, lv=None, slot=0): s.put(slot, ns, PSG[p], lv)
def wv(s, ns, p='w', lv=None): s.put(2, ns, PSG[p], lv)
def at(s, b, *notes):
    """hand-written notes: (row, length, pitch[, level offset])"""
    return [n((b - 1) * s.rpb + x[0], (b - 1) * s.rpb + x[0] + x[1], x[2], x[3] if len(x) > 3 else 0) for x in notes]


@plan(0, 'Hachiemon 2 / 12 (steel drums over a shuffle)', 'steel drums, Hachiemon kit')
def coral_reef(src):
    s = Song(src, 12, 'G|G|G|G7|C|C|G|G7|D|D . C Am|G|G7|C|C|G|G|A7|A7|D . C .|D . D7 .|G|G|G|G7|C|C|D C|Bm Bbm Am .', [20, 21] + list(range(28)), 2)
    mel = s.part(157, 3, 22, ch=(3, 4)); mel = leg(mel, 3)
    a = [x for x in mel if x[0] < 12 * 12]; b = [x for x in mel if x[0] >= 12 * 12]
    lead(s, s.trem(s.dyad(a), 9, 5), 'steel'); lead(s, s.trem(s.dyad(b), 9, 4), 'steel')
    # solo over bars 21-28 of the original, which have no tune
    lead(s, s.dyad(s.arp(23, 28, ['4..5.4..3..2', '..3.45..6.5-', '4..5.4..6..4', '5.43..2.43--', '3..4.3..5..4', '6.54..3.54--'], 67)), 'steel')
    lead(s, s.trem(s.arp(29, 29, '5-----4-----', 67), 5, 2), 'steel'); lead(s, s.dyad(s.arp(30, 30, '4.34..4.3...', 67)), 'steel')
    # comping
    sq(s, s.stab(1, 10, ['..x..x..x..x', '..x..x.x...x'], 65), 'c25'); wv(s, s.stab(1, 10, ['..x..x..x..x', '..x..x.x...x'], 65, 1), 'wst')
    sq(s, lev(s.harm(leg(s.part(157, 11, 22, ch=(3, 4)), 2)), 0), 'h25'); wv(s, s.stab(11, 22, ['..x..x..x..x', '..x..x.x...x'], 63), 'wst')
    sq(s, s.arp(23, 28, ['0.12.10.23.2', '3.21.01.23.4'], 62), 'c25'); wv(s, s.stab(23, 28, ['X----x.x...x', '..x..xX-----'], 65), 'wst')
    sq(s, s.stab(29, 30, ['X-----X-----', 'X-.X-.x.....'], 65), 'c25', 9); wv(s, s.stab(29, 30, ['X-----X-----', 'X-.X-.x.....'], 65, 1), 'wst')
    bass(s, 1, 2, ['r-.5-.6-.5-.', 'r-.5-.6-.5.a']); bass(s, 3, 28, ['r-.3-.5-.6-.', 'R-.6-.5-.3.a', 'r-.R-.5-.3.5', 'r-.3-.5.5a-.']); bass(s, 29, 30, ['r-----r-----', 'r-.r-.r-.a-.'])
    kit(s, 1, 2, ['b.BB.bb.BB.b', 'b.BB.bk.ks.s'], 'hachi'); kit(s, 3, 28, ['k..s.kk..s..', 'k..s.kk.ks..', 'k..s.kk..s.b', 'k..s.kk.ks.B'], 'hachi')
    fill(s, (6, 14, 22), '______k.sS.S', 'hachi'); fill(s, (10, 18, 28), '______t.tu.v', 'hachi'); kit(s, 29, 30, ['k.....k..s.s', 'k..s..S.StuW'], 'hachi')
    hats(s, 1, 2, 's.ss.ss.ss.s'); hats(s, 3, 30, ['h.hp.hh.hp.h', 'h.hp.hh.hp.o']); crash(s, 3, 11, 23)
    return s


@plan(1, 'Medabots AX 25 / 17 (drive with synth brass)', 'synth brass, saw lead, AX kit')
def racing(src):
    ch = 'F Bb|F C|F Bb|G C|F Bb|F C|F Bb|G C|F Bb|F C|F Bb|G C|Bb|F . D/F# D|Gm C|F F7/A|Bb Bdim|F/C D7|Gm C|F'
    s = Song(src, 16, ch, None, 0, scale=(5, 7, 9, 10, 0, 2, 4))
    m = leg(s.part(120, 5, 12, ch=5), 1)
    lead(s, [x for x in m if x[0] < 128], 'sbrass3'); lead(s, [x for x in m if x[0] >= 128], 'sbrass')
    sq(s, s.arp(1, 4, ['0120120101201201'], 60), 'a25', 7); wv(s, s.stab(1, 4, 'xx.x..x..xx.x...', 66), 'wst')
    sq(s, s.arp(5, 8, '0120120101201201', 60), 'a25'); wv(s, s.stab(5, 8, 'X-----X---x-X---', 63), 'w2')
    sq(s, s.harm(leg(s.part(120, 9, 12, ch=5), 1)), 'h25'); wv(s, s.stab(9, 12, 'xx.x..x..xx.x.x.', 66), 'wst')
    lead(s, leg(s.part(8, 13, 20, ch=5), 1), 'axsaw')
    lead(s, s.stab(16, 16, '......x..x..x.x.', 74, full=True), 'sbrass'); lead(s, s.stab(20, 20, '....x..x..x.xxxx', 74, full=True), 'sbrass')
    sq(s, s.arp(13, 20, ['0-123-210-123-43', '4-321-234-321-01'], 60), 'c25'); wv(s, s.stab(13, 20, ['X-------X-------'], 66), 'w')
    bass(s, 1, 4, ['r.rR..r.r.rR..r5']); bass(s, 5, 12, ['r.r5r.R.r.r5r.Ra', 'r.r5r.R.r.r5R.5a']); bass(s, 13, 20, ['r.R.r.R.r.R.r.R.', 'r.R.r.Rrr.R.r.aa'])
    kit(s, 1, 20, ['k..k..k.S..k..k.', 'k..k..k.S.k.k.S.'], 'ax'); kit(s, 5, 12, ['k..kS..kk.k.S..k', 'k..kS..kk.k.S.SS'], 'ax'); kit(s, 13, 19, ['k...S...k.k.S...', 'k...S..kk.k.S..S'], 'ax')
    fill(s, (4, 12), '________S.S.tuvw', 'ax'); fill(s, 8, '____________S.SS', 'ax'); fill(s, 20, 'S.S.S.S.S.kSkSSS', 'ax'); fill(s, 16, '________S..S..SS', 'ax')
    hats(s, 1, 20, ['h.h.h.h.h.h.h.o.', 'hhh.hhh.hhh.h.o.']); crash(s, 1, 5, 9, 13, 17)
    return s


@plan(2, 'Telefang 2 32 / 41 (celesta, walking wave arpeggio, side stick)', 'sax, chiffer lead, xylophone, organ, Telefang 2 kit')
def bikini_bottom(src):
    A = 'B6|Bb7|B6|Ab|C#m7|F#7|B6|Bb7|'
    s = Song(src, 16, A + A + 'B|Em|D#m|G#7/C|C#m|F#7|B|Ab/C|B|Em|D#m|G#7/C|C#m|F#7|B|F#m/A|B|F#m/A', [32, 33] + list(range(34)), 2, scale=(11, 1, 3, 4, 6, 8, 10))
    m = leg(s.part(148, 3, 18, ch=3), 2)
    lead(s, s.dyad(s.arp(1, 2, '4.3.2.3.4.5.4.3.', 71)), 'xylo')
    lead(s, [x for x in m if x[0] < 160], 'sax'); lead(s, tr([x for x in m if x[0] >= 160], 12), 'chiff')
    lead(s, at(s, 9, (8, 1, 78), (9, 1, 80), (10, 2, 83), (12, 2, 80), (14, 2, 78)) + at(s, 10, (0, 2, 77), (2, 2, 74), (4, 2, 77), (6, 2, 80), (8, 4, 82)), 'xylo')     # answer in the rest
    lead(s, at(s, 17, (8, 1, 78), (9, 1, 80), (10, 2, 83), (12, 1, 87), (13, 1, 83), (14, 2, 80)) + at(s, 18, (0, 2, 82), (2, 2, 80), (4, 2, 77), (6, 2, 74), (8, 6, 70)), 'xylo')
    r = tr(s.part(138, 19, 34), 24); lead(s, s.dyad(r, minlen=1), 'xylo')
    lead(s, leg(s.part(126, 19, 34, ch=5), 1), 'organ1')
    sq(s, s.stab(1, 10, ['..x...x...x...x.', '..x...x...x..xx.'], 65), 'c25'); wv(s, s.arp(1, 10, ['0.2.1.23.2.1.2.3', '0.2.1.23.2.13.2.'], 59), 'wa')
    sq(s, lev(s.harm(tr([x for x in m if x[0] >= 160], 12), 3), 0), 'h25'); sq(s, s.stab(17, 18, '..x...x...x...x.', 65), 'c25'); wv(s, s.arp(11, 18, ['0123210321230123', '3210123012321032'], 59), 'wa')
    sq(s, lev(s.harm(delay(r, 1), 3), 0), 'd25', 6); wv(s, s.arp(19, 34, ['0-1-2-34--3-2-1-', '0-1-2-3-4-------'], 64), 'w2')
    for b in (23, 24, 31, 32): sq(s, s.arp(b, b, '0.2.1.23.2.1.2.3', 61), 'c25')
    lead(s, s.dyad(s.arp(35, 36, ['..4.3.4.5-..4.3.', '..4.3.4.6-..5.4.'], 71)), 'xylo'); sq(s, s.stab(35, 36, '..x...x...x...x.', 65), 'c25'); wv(s, s.arp(35, 36, '0.2.1.23.2.1.2.3', 59), 'wa')
    bass(s, 1, 36, ['r--.r.5.f--.f.5.', 'r--.r.5.f-.5r.a.']); bass(s, 19, 34, ['r--r--5-f--f--5-', 'r--r--5-f-5-r-a-'], 'bassp')
    kit(s, 1, 2, ['p..c..C.p..cc.C.', 'p..c..C.t.u.v.w.'], 'tf2'); kit(s, 3, 18, ['k..p..c.k.kp..C.', 'k..p..c.k.kp.cCc'], 'tf2'); kit(s, 19, 36, ['k..ks.c.k.k.s..C', 'k..ks..kk.k.s.cC'], 'tf2')
    fill(s, (10, 18), '________s.sstuvw', 'tf2'); fill(s, (26, 34), '____________sSsS', 'tf2')
    hats(s, 1, 18, 's.ss.sssss.ss.ss'); hats(s, 19, 36, ['h.hhh.h.h.hhh.o.', 'h.hhh.h.h.hhp.hh']); crash(s, 3, 11, 19, 27)
    return s


@plan(3, 'Medabots AX 10 / Telefang 2 25 (sneaking unison riff, squares trade pairs)', 'vibraphone, trumpet, clean guitar, brass, AX kit')
def trench(src):
    s = Song(src, 16, 'Am|Am|Am|Am|Am|Am|Am|Am|Am|Am|Am|Dm|Dm|Am|E7|Am . F E|FmM7|FmM7|AmM7|AmM7|FmM7|FmM7|AmM7|AmM7|CmM7|BmM7|DmM7|C#mM7|EmM7|D#mM7|EmM7|D#mM7', None, 0, scale=(9, 11, 0, 2, 4, 5, 8))
    o = s.part(162, 1, 16); m = leg(s.part(163, 9, 16, ch=4), 1); b = s.part(144, 17, 32, ch=5)
    lead(s, o[:64], 'vibes'); lead(s, m, 'trumpet'); lead(s, tr(at(s, 10, (12, 1, 64), (13, 1, 68), (14, 2, 71)) + at(s, 12, (12, 1, 69), (13, 1, 72), (14, 2, 77)), 12), 'vibes')
    sq(s, s.stab(5, 8, ['....x.x.......x.', '....x.x...x.x...'], 63), 'c50'); wv(s, s.stab(5, 8, ['....x.x.......x.', '....x.x...x.x...'], 66, 1), 'wst')
    sq(s, gate(o[64:], .5), 'c25', 6); wv(s, s.stab(9, 16, ['X-------x.x...x.', 'X-----x.X-----x.'], 65), 'w2')
    lead(s, s.stab(17, 24, ['X-----x.X-----x.', '................'], 72, full=True), 'axbrass'); lead(s, b, 'cgtr')
    sq(s, s.stab(17, 24, ['X-----x.X-----x.', '..x...x...x...x.'], 63, 1, full=True), 'h25', 8); wv(s, s.stab(17, 24, ['X-----x.X-----x.', 'X---------------'], 65, 2, full=True), 'w')
    s.clear(8, 25, 32); b = s.part(144, 25, 32, ch=5); sq(s, gate(tr(b, 12), .8), 'l25', 9); sq(s, gate(b, .8), 'c50', 8, 1)
    lead(s, tr(s.bass(25, 32, ['r-r.R.r-r.R.7.5.', 'r-r.R.r-r.R.5.a.'], 36), 0), 'sbass')
    wv(s, s.arp(25, 32, ['0-1-2-3-4-3-2-1-', '4-3-2-1-0-1-2-3-'], 60), 'w2')
    bass(s, 1, 11, 'r.r.3.3.5.5.2.2.'); bass(s, 12, 16, ['r.r.3.3.5.5.3.3.', 'r.r.5.5.R.R.5.5.', 'r.r.3.3.5.5.a.a.', 'r.r.3.3.5.5.3.3.', 'r.r.3.3.r.r.r.r.'])
    bass(s, 17, 24, ['r--r--5.r--r--7.', 'r.r.3.3.5.5.7.7.'], 'basss'); s.clear(1, 25, 32, 0, 0)
    kit(s, 1, 4, ['k...p...k...p.p.', 'k...p...k.k.p...'], 'ax'); kit(s, 5, 16, ['t.u.wSwSt.u.wSv.', 't.u.wSwSt.u.wSS.'], 'ax'); kit(s, 17, 32, ['k..kS..kk.t.S.u.', 'k..kS.kSt.u.S.SS'], 'ax'); fill(s, (8, 16, 24), '________tt.uu.vw', 'ax'); fill(s, 32, 'S.S.S.SSt.tu.uvw', 'ax')
    hats(s, 1, 32, ['h.h.h.hhh.h.h.o.', 'h.h.h.hhh.h.h.hh']); crash(s, 9, 17, 25, 29)
    return s


@plan(4, 'Medabots AX 9 / Hachiemon 6 (sitar and shamisen over tom patterns)', 'sitar, shamisen, bagpipe, flute, AX kit')
def desert(src):
    s = Song(src, 16, 'Bm|Bm F#|Bm|Bm F#|Bm|Bm F#|Bm|Bm F#|Bm|G A#dim|Bm|Bm F#7|Em|C|Bm|Bm F#7|Em|F#|G|F#|C|F#|C|F#', None, 0, scale=(11, 1, 2, 4, 6, 7, 10))
    d = s.part(159, 1, 8, ch=1); d2 = s.part(159, 1, 8, ch=2)
    sq(s, d, 'h25', 9); wv(s, d2 or s.harm(d), 'w')
    lead(s, s.dyad(at(s, 1, (0, 2, 71), (2, 1, 71), (3, 1, 73), (4, 2, 74), (6, 2, 73)) + at(s, 3, (0, 2, 71), (2, 1, 70), (3, 1, 71), (4, 2, 73), (6, 2, 71)) + at(s, 5, (0, 2, 78), (2, 1, 78), (3, 1, 79), (4, 2, 78), (6, 2, 76)) + at(s, 7, (0, 2, 74), (2, 1, 73), (3, 1, 74), (4, 2, 76), (6, 2, 74)), every=3, minlen=1), 'shami')
    for b, p in ((2, (73, 74, 73, 71, 70, 71)), (4, (70, 71, 70, 67, 66, 67)), (6, (78, 79, 78, 76, 74, 73)), (8, (70, 73, 76, 78, 82, 85))): lead(s, at(s, b, (8, 1, p[0]), (9, 1, p[1]), (10, 2, p[2]), (12, 1, p[3]), (13, 1, p[4]), (14, 2, p[5])), 'shami')
    m = leg(s.part(160, 9, 16), 1); lead(s, m, 'sitar'); f = [(78, 79, 78, 76), (76, 78, 79, 82), (78, 76, 74, 73)]
    for b, p in zip((9, 13, 15), f): lead(s, at(s, b, (12, 1, p[0]), (13, 1, p[1]), (14, 1, p[2]), (15, 1, p[3])), 'shami')
    g = s.part(144, 9, 16, ch=5); sq(s, tr(g, 12), 'c25', 7); sq(s, s.arp(9, 16, ['0.1.....3.2.....', '4.3.....2.1.....'], 61), 'c12', 5); sq(s, tr(g, 12), 'c25', 7); wv(s, s.stab(9, 16, 'X-------x.x..x..', 62), 'w2')
    a = leg(s.part(130, 17, 20), 1); lead(s, a, 'bagpipe'); sq(s, s.harm(a, 3), 'h25'); wv(s, s.stab(17, 20, ['X-----x.X-----x.'], 64), 'w2')
    fl = leg(s.part(141, 21, 24), 1); lead(s, tr(fl, 0), 'flute'); sq(s, delay(tr(fl, -12), 2), 'd25', 6); wv(s, s.stab(21, 24, ['x..x..x.x.x.x...', 'x..x..x.x..x..xx'], 62), 'wst')
    bass(s, 1, 24, ['r--r--5.r--r--5.', 'r--r--5.r-r-5-a.'], 'basss')
    kit(s, 1, 8, ['t.tuw.w.t.tuw.wu'], 'ax'); kit(s, 9, 16, ['k.tuS.w.k.ktS.wu', 'k.tuS.w.t.ktS.SS'], 'ax'); kit(s, 17, 20, ['k..tS..tk.t.S.tu'], 'ax'); kit(s, 21, 24, ['k..kS..kk.k.S.uu', 'k..kS..kk.SSttww'], 'ax'); fill(s, 8, '________S.S.SSSS', 'ax')
    hats(s, 1, 8, 's.s.s.s.s.s.s.ss'); hats(s, 9, 24, ['h.hhh.h.h.hhh.h.', 'h.hhh.h.h.hhh.o.']); hats(s, 1, 1, 's.s.s.s.s.s.s.ss'); crash(s, 9, 17, 21)
    return s


@plan(5, 'Medarot Navi 14 / Medabots AX 9 (unison stabs, march snares)', 'brass, synth brass, orchestra hit, Hachiemon kit')
def stageboss(src):
    s = Song(src, 16, 'Fm G|Fm Edim7|Fm C7|Fm|Fm G/F|C+/E C/E|Fm G/F|C#|Fm G/F|F#|Fm Fm Gm C7|Fm|C7/E B7/D#|C7 C#dim7|D7/F# G7/F|D7 D#dim7|C7/E B7/D#|D7/F# G7/F|E7/G# B7/A|AM7', None, 0)
    ln = s.part(162, 1, 4, ch=2); of = s.part(166, 1, 4); og = s.part(158, 5, 12, ch=(0, 1)); os_ = s.part(159, 5, 12); st = s.part(144, 13, 19); ped = s.part(167, 13, 20)
    lead(s, leg(ln, 0), 'brassl'); sq(s, gate(of, .7), 'c25', 9); wv(s, s.stab(1, 4, '..x...x...x...x.', 64, 1), 'wst')
    lead(s, tr(gate(og, .9), -12), 'sbrass2'); lead(s, s.arp(12, 12, '........0.1.2.34', 65), 'brass')
    for b in (5, 7, 9): lead(s, at(s, b, (0, 1, 65), (1, 1, 68), (2, 2, 72)), 'brass')
    sq(s, tr(os_, 0), 'c25', 7); wv(s, s.harm(tr(gate(og, .9), -12), 3), 'wst'); wv(s, s.arp(5, 12, ['4--3............', '4--3.....0-1-2--'], 60), 'w2')
    lead(s, fit(gate(st, .8), 64, 74), 'sbrass'); lead(s, s.arp(14, 14, '0123432101234543', 66), 'brass'); lead(s, s.arp(16, 16, '0123432101234543', 68), 'brass')
    sq(s, gate(s.harm(fit(gate(st, .8), 64, 74), 4), .9), 'c50', 9); sq(s, s.arp(14, 14, '3210123432101234', 59), 'a50'); sq(s, s.arp(16, 16, '3210123432101234', 61), 'a50')
    wv(s, tr(ped, -12), 'wa1'); sq(s, s.arp(20, 20, '7654654354324321', 57), 'a25', 7); lead(s, s.arp(20, 20, '4-------3-------', 60), 'hstr')
    bass(s, 1, 4, ['r-r.r-r.r-r.r-r.', 'r-r.r-r.r-r.r.r.']); bass(s, 5, 12, ['r.r.f.f.r.r.f.f.', 'r.r.f.f.r.rrf.a.'], 'bassp'); bass(s, 13, 20, ['r-r.r.R.r-r.r.R.', 'r-r.r.R.r-r.rrRa'], 'bassp')
    kit(s, 1, 4, ['k.S.S.SSk.S.S.SS', 'k.S.S.SSk.SSSSSS'], 'hachi'); kit(s, 5, 12, ['k..kS.SSk.k.S.S.', 'k..kS.SSk.SSS.SS'], 'hachi'); kit(s, 13, 20, ['k.k.S..kk.k.S.SS', 'k.k.S..kk.SSS.tu'], 'hachi')
    fill(s, (4, 12), '________SSS.tuvw', 'hachi'); fill(s, 20, 'S.S.S.SSSSSSSSSS', 'hachi'); hats(s, 1, 4, 'n.........n.....'); hats(s, 5, 20, ['h.h.h.hhh.h.h.h.', 'h.h.h.hhh.h.o.h.']); crash(s, 1, 5, 9, 13, 17)
    return s


@plan(6, 'Medabots AX 17 / 25 (disco: canon arpeggios over an octave bass)', 'marimba, saw leads, synth brass, AX kit')
def minigames(src):
    s = Song(src, 16, 'F|F|F|F|F|F|F|F Bb|F|F|F|F Bb|Bb7|Ab7|Eb7|C#7|Bb7|Ab7|GM7|F#M7', [0, 1] + list(range(20)), 2, scale=(5, 7, 9, 10, 0, 2, 4))
    o = s.part(108, 1, 14); lead(s, s.dyad(o[:96], every=4, minlen=1), 'marimba')
    m = fit(leg(s.part(80, 7, 14, ch=2), 1), 72, 82); lead(s, gate(m[:len(m) // 2], .8), 'saw2'); lead(s, m[len(m) // 2:], 'sbrass3')
    sq(s, s.stab(1, 2, '..x...x...x...x.', 66), 'c25'); wv(s, s.stab(1, 2, '..x...x...x...x.', 66, 1), 'wst'); sq(s, s.stab(3, 6, ['..x...x...x...x.', '..x...x...x.x.xx'], 66), 'c25'); wv(s, s.stab(3, 6, ['..x...x...x...x.', '..x...x...x.x.xx'], 66, 1), 'wst')
    sq(s, gate(o[96:], .9), 'a25'); wv(s, s.stab(7, 10, 'x..x..x...x.x...', 66), 'wst'); wv(s, s.harm(m[len(m) // 2:], 3), 'w'); 
    st = s.stab(15, 22, ['x..x..x.........', 'x..x..x.........'], 77, full=True); lead(s, st, 'sbrass'); lead(s, fit(s.part(192, 15, 22, ch=4), 74, 84), 'saw3')
    sq(s, s.stab(15, 22, 'x..x..x.x..x..x.', 68, 1, full=True), 'c25', 8); wv(s, s.stab(15, 22, 'x..x..x.x..x..x.', 68, 2, full=True), 'wst')
    bass(s, 1, 14, ['r.R.r.R.r.R.r.R.', 'r.R.r.R.r.RRr.3a']); bass(s, 15, 22, ['r.Rr.rR.r.Rr.rR.', 'r.Rr.rR.r.R.r.Ra'])
    kit(s, 1, 2, ['k...k...k...k...', 'k...k...k.P.k.PP'], 'ax'); kit(s, 3, 14, ['k...P...k...P...', 'k...P...k...P.k.'], 'ax'); kit(s, 7, 22, ['k...S...k...S...', 'k...S..kk...S.k.'], 'ax'); fill(s, (6, 14), '________S.S.S.SS', 'ax'); fill(s, (10, 18), '____________SSuv', 'ax'); fill(s, 22, '________SSuuvvww', 'ax')
    hats(s, 1, 22, 'h.o.h.o.h.o.h.oh'); crash(s, 3, 7, 11, 15, 19)
    return s


@plan(7, 'Hachiemon 2 (fast swing, steel drums against a sax tune)', 'alto sax, steel drums, xylophone, Hachiemon kit')
def shell_city(src):
    c = ['F'] * 12 + ['Bb6'] * 4 + ['C7'] * 4 + ['F'] * 8 + ['Bdim7'] * 4 + ['C7'] * 4 + ['F'] * 4 + ['Bb7'] * 4 + ['F'] * 4 + ['Bb7'] * 4 + ['F'] * 4 + ['Bb7'] * 2 + ['Bdim7'] * 2 + ['F/C'] * 2 + ['D7'] * 2 + ['G7'] * 2 + ['C7'] * 2 + ['F6'] * 8
    s = Song(src, 12, '|'.join(c), None, 8, scale=(5, 7, 9, 10, 0, 2, 4)); q = 12
    m = leg(s.part(188, 9, 40, ch=5), 2); lead(s, rng(m, 9, 24, q), 'sax'); lead(s, tr(rng(m, 25, 40, q), 12), 'chiff')
    d = s.part(159, 41, 70, ch=(4, 5)); lead(s, s.trem(s.dyad(d), 10, 5, 1 / 2), 'steel')
    for b, p in ((10, '..4.5.6..5.4'), (11, '3...........'), (15, '..5.4.3..4.5'), (16, '6...........')): lead(s, s.dyad(s.arp(b, b, p, 65)), 'steel')      # answers while the tune holds
    for b in (22, 23, 26, 27): lead(s, s.dyad(s.arp(b, b, '..4.5.6..5.4' if b % 2 == 0 else '3..5..4.....', 65)), 'steel')
    for b in (41, 44, 45, 48, 49, 52, 53): lead(s, s.arp(b, b, ['0.12.34.56.5', '6.54.32.12.3'][b % 2], 65), 'xylo')
    sq(s, s.stab(1, 40, ['..x..x..x..x', '..x.xx.....x'], 66), 'c25'); wv(s, s.stab(1, 24, ['..x..x..x..x', '..x.xx.....x'], 66, 1), 'wst')
    wv(s, s.harm(tr(rng(m, 25, 40, q), 12), 5), 'w2')
    sq(s, tr(s.part(159, 41, 56, ch=4), 0), 'h50', 7); wv(s, s.stab(41, 56, ['..x..x..x..x', '..x.xx.....x'], 66), 'wst')
    sq(s, s.arp(57, 68, ['0.12.32.10.1', '2-----..3.4.'], 62), 'c25', 9); wv(s, s.stab(57, 68, ['X-----------', '..x..x..x..x'], 66, 1), 'w')
    lead(s, s.dyad(s.arp(71, 76, ['4..5.4..3..2', '..3.45..6.5-', '4..5.4..6..7', '8-------....', '..4.5.6..5.4', '3.21.23.45.6'], 65)), 'steel'); sq(s, s.stab(69, 76, ['..x..x..x..x', '..x.xx.....x'], 66), 'c25'); wv(s, s.stab(69, 76, ['..x..x..x..x', '..x.xx.....x'], 66, 1), 'wst')
    bass(s, 1, 76, ['r-....3-....', '5-....6-....', 'R-....6-....', '5-....3-...a']); bass(s, 41, 68, ['r-....3-...3', '5-....a-...a'])
    kit(s, 1, 4, ['b..B.bB..b.B', 'b..B.bB.bB.b'], 'hachi'); kit(s, 5, 40, ['k.....s....k', 'k....ks.....', 'k.....s....k', 'k....ks..s.s'], 'hachi'); kit(s, 41, 76, ['k....ks....k', 'k....ks..k.s'], 'hachi')
    fill(s, (8, 24, 40, 56, 68, 76), '___s.st.uv.w', 'hachi'); fill(s, (16, 32, 48), '______s.sS.S', 'hachi')
    hats(s, 1, 76, ['h..h.hp..h.h']); hats(s, 41, 76, ['h..h.hp..h.h', 'h..h.hp..o.h']); crash(s, 9, 25, 41, 57, 69)
    return s


@plan(8, 'Hachiemon 6 / 12 and Telefang 2 41 (plucked lead, oom-pah squares)', 'shamisen, vibraphone, dulcimer, xylophone, Hachiemon kit')
def credits(src):
    c = ['E6'] * 4 + ['B7'] * 8 + ['E6'] * 8 + ['B7'] * 4 + ['F#7', 'F#7/A#', 'F#9/G#', 'F#7/A#'] + ['B7', 'F#m7/C#', 'Bdim7/D', 'B7/D#'] + ['A7'] * 4 + ['E'] * 4 + ['A7'] * 4 + ['E'] * 4 + ['A'] * 2 + ['A#dim'] * 2 + ['E/B'] * 2 + ['C#7'] * 2 + ['F#7'] * 2 + ['B7'] * 2 + ['E6'] * 4 + ['B7'] * 8 + ['E6'] * 4 + ['E'] * 2 + ['E9/D'] * 2 + ['A/C#'] * 2 + ['C7'] * 2 + ['E6'] * 2 + ['C7/Bb', 'B7/A'] + ['E6'] * 4
    s = Song(src, 12, '|'.join(c), None, 0, scale=(4, 6, 8, 9, 11, 1, 3)); q = 12
    m = s.part(43, 1, 92, ch=5); a, z = rng(m, 1, 32, q), rng(m, 61, 92, q)
    lead(s, s.dyad(strum(a, 4), every=1, minlen=2), 'shami'); lead(s, s.dyad(strum(leg(rng(z, 61, 76, q), 0), [4]), minlen=2), 'dulc'); lead(s, s.dyad(strum(rng(z, 77, 92, q), [4, 6, 10], -8, 8), minlen=2), 'dulc')
    lead(s, s.arp(8, 8, '..0.1.2.3.4.', 71), 'xylo'); lead(s, s.arp(16, 16, '0.1.2.3.4.5.', 66), 'xylo'); lead(s, s.arp(24, 24, '0.1.2.3.4.5.', 66), 'xylo'); lead(s, s.arp(68, 68, '..0.1.2.3.4.', 71), 'xylo'); lead(s, s.arp(76, 76, '5.4.3.2.1.0.', 66), 'xylo')
    lead(s, s.dyad(s.arp(90, 92, ['4---3-2---1-', '0---1-2---3-', '4-----......'], 64)), 'xylo')
    v = s.arp(33, 60, ['0-----1-----', '2-----3-----', '4-----3-----', '2-----1-----'], 57); lead(s, v, 'vibes')
    for b in (35, 36, 39, 40, 43, 44, 47, 48, 52, 56, 59, 60): lead(s, s.dyad(s.arp(b, b, ['4.5.6.5.4.3.', '4...6...5...'][b % 2], 64)), 'xylo')
    x = ['......x.....', '......x.x...', '......x.....', '......x.x.x.']
    sq(s, s.stab(1, 92, x, 65), 'c25'); wv(s, s.stab(1, 92, x, 65, 1), 'wst')
    sq(s, tr(s.harm(rng(a, 17, 32, q), 3), 0), 'h25', 7); sq(s, s.harm(rng(z, 69, 92, q), 3), 'h25', 7); wv(s, s.stab(17, 32, ['......x.....', 'x.....x.....'], 64), 'wst')
    wv(s, s.stab(33, 48, ['X-----------'], 65), 'w2'); sq(s, s.stab(33, 48, ['......x.....', '..x...x.x...'], 68), 'c12', 8)
    bass(s, 1, 92, ['r---..f---..', 'r---..f-..a.']); bass(s, 29, 32, 'r---..r---..'); bass(s, 77, 88, 'r---..R---..')
    kit(s, 1, 92, ['k.....s.....', 'k.....s...s.', 'k.....s.....', 'k...k.s.s.s.'], 'hachi'); kit(s, 33, 60, ['k.....p.....', 'k.....p...p.', 'k...k.p.....', 'k.....p.c.C.'], 'hachi')
    fill(s, (16, 32, 60, 76), 't.t.u.u.v.w.', 'hachi'); fill(s, 92, 'k.....ssssss', 'hachi'); hats(s, 1, 92, ['h...h.p...h.', 'h...h.p.h.h.']); crash(s, 1, 17, 33, 49, 61, 77)
    return s


@plan(9, 'Medabots AX 9 / Hachiemon 5 (canon scale runs, rock beat, string lead)', 'orchestra hit, saw leads, strings, synth brass, AX kit')
def final_boss(src):
    s = Song(src, 16, 'Cdim G#7|G F#dim|F D#7|B7|Cm F#dim|Cm F#dim|Cm F#dim|Cm F#dim|Cm|C#m|Cm|Bm|Cm|C#m|Cm|G7 . C .|Fm|Dm|C#|C|Fm|Dm|Edim7 Gdim7|A#dim7 C#dim7', None, 0); q = 16
    o = s.part(195, 1, 15, ch=(0, 1)); lead(s, at(s, 1, (0, 4, 60), (4, 4, 60), (8, 4, 68), (12, 4, 68)) + at(s, 2, (0, 4, 67), (4, 4, 67), (8, 4, 66), (12, 4, 66)) + at(s, 3, (0, 4, 65), (4, 4, 65), (8, 4, 63), (12, 4, 63)) + at(s, 4, (0, 4, 71), (4, 4, 71), (8, 2, 71), (10, 2, 71), (12, 2, 71), (14, 2, 71)), 'ohit')
    sq(s, gate(rng(o, 1, 4, q), .8), 'c25', 7); wv(s, s.arp(1, 4, '0123321001233210', 60), 'wa')
    lead(s, s.stab(5, 8, ['x..x..x...x.x...', 'x..x..x.X-------'], 72, full=True), 'sbrass'); sq(s, gate(rng(o, 5, 8, q), .8), 'c25', 7); wv(s, s.arp(5, 8, ['0-1-2-3-0-1-2-3-', '0123012301233210'], 60), 'wa')
    r = s.part(194, 9, 16, ch=4); ln = leg(s.part(128, 9, 16, ch=5), 2)
    lead(s, tr(rng(ln, 9, 16, q), 12), 'hstrhi'); lead(s, tr(rng(ln, 9, 12, q), 0), 'axsaw'); lead(s, tr(rng(r, 13, 16, q), 0), 'axsaw2')
    h = rng(r, 9, 12, q) + tr(rng(r, 13, 16, q), -12); sq(s, h, 'l25', 8); sq(s, delay(h, 1), 'd25', 5, 1)
    m = leg(s.part(197, 17, 22, ch=1), 1); m2 = leg(s.part(197, 17, 22, ch=2), 1); lead(s, m, 'strings'); wv(s, tr(m2, 0), 'w'); sq(s, s.arp(17, 22, ['0123432101234321', '2345654323456543'], 60), 'a25', 7)
    h = s.part(110, 23, 24); lead(s, strum(cap(leg(h), 4), 2, 0, 3), 'ohit'); sq(s, s.arp(23, 24, ['0-1-2-3-1-2-3-4-', '2-3-4-5-3-4-5-6-'], 59), 'c25', 9); wv(s, s.arp(23, 24, ['0123123423453456'], 60), 'wa1')
    bass(s, 1, 4, 'r.r.r.r.r.r.r.r.'); bass(s, 5, 8, ['r.r.r.r.r.r.r.r.'], 'bassp'); bass(s, 9, 16, ['r.rR.rr.r.rR.rR.', 'r.rR.rr.r.R.5.3.'], 'wb', slot=2); bass(s, 17, 24, ['r.r.R.r.r.r.R.r.', 'r.r.R.r.r.R.r.a.'], 'bassp')
    kit(s, 1, 4, ['k...S...k.k.S...', 'k...S..kk.k.S.SS'], 'ax'); kit(s, 5, 16, ['k.kkS..kk.k.S..k', 'k.kkS..kk.kkS.SS'], 'ax'); kit(s, 17, 24, ['k..kS.k.k..kS.k.', 'k..kS.k.k.k.S.SS'], 'ax'); fill(s, (8, 16), '________S.S.tuvw', 'ax'); fill(s, 24, 'S.S.S.S.SSSSSSSS', 'ax')
    hats(s, 1, 24, ['h.h.h.h.h.h.h.h.', 'h.h.h.h.h.h.h.o.']); hats(s, 9, 16, 'hhh.hhh.hhh.hhh.'); crash(s, 1, 5, 9, 13, 17, 21)
    return s


@plan(10, 'Telefang 2 42 / 41 (reed and xylophone jig over side stick)', 'bagpipe, flute, xylophone, violin, Telefang 2 kit')
def opening(src):
    c = ['G'] * 4 + ['C'] * 4 + ['G'] * 4 + ['C'] * 4 + ['G C', 'G', 'G C', 'G', 'G C', 'G', 'G C', 'D']
    s = Song(src, 12, '|'.join(c * 2 + ['G'] * 4 + ['G', 'G', 'G C', 'G D']), None, 0, scale=(7, 9, 11, 0, 2, 4, 6)); q = 12
    lo, hi, fl = s.part(1, 1, 48, ch=4), s.part(1, 1, 48, ch=5), s.part(8, 1, 56); up = tr(lo, 12)
    lead(s, up, 'bagpipe'); lead(s, rng(fl, 17, 24, q), 'flute'); lead(s, s.dyad(rng(up, 25, 32, q), minlen=1), 'xylo'); lead(s, rng(up, 33, 40, q), 'violin'); lead(s, rng(fl, 41, 56, q), 'flute')
    sq(s, tr(rng(fl, 1, 16, q), -12), 'h25', 7); sq(s, s.harm(rng(up, 9, 16, q), 3), 'h25', 7); sq(s, rng(lo, 25, 32, q), 'h50', 7); sq(s, s.harm(rng(up, 33, 40, q), 3), 'h25', 8)
    wv(s, s.stab(1, 56, ['..x...x...x.', '..x.x...x.x.'], 63), 'wst'); wv(s, tr(rng(fl, 33, 40, q), -12), 'w2')
    sq(s, s.arp(17, 24, ['0.1.2.3.2.1.', '1.2.3.4.3.2.'], 62), 'c25'); sq(s, s.arp(41, 48, ['4.3.2.3.2.1.', '3.4.5.4.3.2.'], 62), 'c25'); sq(s, s.harm(rng(fl, 49, 56, q), 3), 'd50', 6)
    lead(s, s.dyad(s.arp(18, 18, '........3.4.', 71)), 'xylo')
    lead(s, s.dyad(s.arp(55, 56, ['4.3.2.3.4.5.', '4.3.2.0.1.2.'], 67), minlen=2, every=2), 'xylo')
    bass(s, 1, 56, ['r---r-f---5-', 'r---r-f-5-a-']); bass(s, 17, 24, ['r---..r---..', 'r---..f---..']); bass(s, 41, 48, ['r---..r---..', 'r---..f---..']); bass(s, 49, 52, ['r-----------', 'r-----f-----'])
    kit(s, 1, 16, ['k...p.k...p.', 'k...p.k.p.p.'], 'tf2'); kit(s, 17, 24, ['b.b.B.b.b.B.', 'b.b.B.bBb.B.'], 'tf2'); kit(s, 25, 40, ['k...s.k...s.', 'k...s.k.s.s.'], 'tf2'); kit(s, 41, 48, ['k.b.B.k.b.B.', 'k.b.B.k.s.s.'], 'tf2'); kit(s, 49, 56, ['W.....Y.....', 'W...W.Y.Y...'], 'tf2')
    fill(s, (16, 40), '____s.s.t.u.', 'tf2'); fill(s, 56, 's.s.s.s.ssss', 'tf2'); hats(s, 1, 48, 'h.h.h.h.h.h.'); hats(s, 17, 24, 's.s.s.s.s.s.'); hats(s, 25, 40, 'h.h.h.h.o.h.'); crash(s, 1, 25, 33)
    return s


@plan(11, 'Telefang 2 23 / 31 (flute with a delayed square copy, side stick bossa)', 'flute, vibraphone, electric piano, Telefang 2 kit')
def mindys_shack(src):
    A = 'CM7|CM7|D7|D7|Dm7|G7+|CM7|CM7|'; s = Song(src, 16, A + A + 'F|Fm6|C/E|C G|F|Fm6|C/E|C G|F|Fm6|C|A7|D9|G7+|CM7|CM7', None, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 16
    m = leg(s.part(193, 1, 16, ch=5), 1); lead(s, m, 'flute'); sq(s, delay(tr(rng(m, 1, 16, q), -12), 2), 'd25', 5)
    for b, p in ((1, '0.1.2.3.........'), (2, '........5.4.3.2.'), (4, '....4.3.2.1.....'), (7, '4.3.2.1.........'), (8, '....0.1.2.3.4.5.'), (10, '......4.5.4.3.2.'), (12, '....4.3.2.1.....'), (16, '....5.4.3.2.1.0.')): lead(s, s.arp(b, b, p, 64), 'vibes')
    wv(s, s.stab(1, 16, ['....x.....x.....', 'x.....x.....x...'], 63), 'wst'); sq(s, s.stab(1, 1, '....x.....x.....', 63, 1), 'c25', 6)
    v = s.part(122, 17, 30); lead(s, leg(v, 2), 'vibes'); lead(s, s.dyad(s.arp(31, 32, ['4...3.2...3.4...', '5.4.3.2.1.0.....'], 64)), 'vibes')
    sq(s, s.stab(17, 32, ['X-----------x.x.', 'X-------x.x.x...'], 70), 'h25', 7); wv(s, s.stab(17, 32, ['....x.....x.....', 'x.....x.....x...'], 63), 'wst')
    for b, p in ((18, (77, 80, 77, 74)), (20, (76, 74, 72, 69)), (22, (80, 77, 74, 77)), (24, (79, 76, 74, 72)), (26, (74, 77, 80, 77)), (28, (73, 76, 79, 81))): sq(s, at(s, b, (10, 1, p[0]), (11, 1, p[1]), (12, 2, p[2]), (14, 2, p[3])), 'l12', 8)
    bass(s, 1, 32, ['r--.r.5--.5.f.5.', 'r--.r.5--.5.r.a.'], 'bassp'); bass(s, 31, 32, ['r--.r.5--.5.R.5.', 'r--.r.5--.r.....'], 'bassp')
    kit(s, 1, 32, ['k..p..k...pk..p.', 'k..p..kp..k.p...'], 'tf2'); kit(s, 17, 30, ['k..p..kk..p..kp.', 'k..p..kp..k.p.cC'], 'tf2'); fill(s, (16,), '________c.cCt.u.', 'tf2'); fill(s, 32, '________p.p.sstu', 'tf2')
    hats(s, 1, 32, 's.sss.sss.sss.ss'); hats(s, 17, 30, 'h.hhh.h.h.hhh.h.')
    return s


@plan(12, 'Telefang 2 32 / 41 (celesta and flute over two-beat jazz)', 'flute, celesta, xylophone, Telefang 2 kit')
def end_cinema(src):
    c = ['A6'] * 4 + ['E7'] * 8 + ['A6'] * 3 + ['A6/B A6/C'] + ['C#7'] * 4 + ['F#7'] * 2 + ['Adim7'] * 2 + ['A6/C#', 'Adim7/C'] + ['E9'] * 2 + ['A6'] * 4
    s = Song(src, 12, '|'.join(c), None, 0, scale=(9, 11, 1, 2, 4, 6, 8)); q = 12
    m = leg(s.part(191, 1, 32, ch=5), 1); lead(s, rng(m, 1, 16, q), 'flute'); lead(s, s.dyad(rng(m, 17, 28, q)), 'celesta'); lead(s, rng(m, 29, 32, q), 'flute')
    for b, p in ((4, '..4.5.6.5.4.'), (8, '..3.4.5.4.3.'), (16, '..0.1.2.3.4.'), (20, '......2.3.4.'), (30, '..5.4.3.2.1.'), (31, '0.....2.3.4.'), (32, '5.4.3.2.1.0.')): lead(s, s.arp(b, b, p, 69), 'xylo')
    x = ['......x.....', '......x...x.', '......x.....', '..x...x...x.']; sq(s, s.stab(1, 32, x, 65), 'c25'); wv(s, s.stab(1, 32, x, 65, 1), 'wst')
    sq(s, s.harm(rng(m, 17, 28, q), 3), 'h25', 7); wv(s, s.arp(17, 28, ['0.1.2.3.2.1.', '2.3.4.3.2.1.'], 57), 'wa1')
    bass(s, 1, 32, ['r---..5---..', 'r---..f---..', 'r---..5---..', 'r---..f-..a.']); bass(s, 17, 28, ['r-..3-..5-..', 'R-..5-..3-..'])
    kit(s, 1, 32, ['k.....p.....', 'k.....p...p.', 'k...k.p.....', 'k.....p.W.Y.'], 'tf2'); kit(s, 17, 28, ['k.....s...k.', 'k.....s...s.'], 'tf2'); fill(s, (16, 28), '____s.s.t.u.', 'tf2'); fill(s, 32, '____s.s.ssss', 'tf2')
    hats(s, 1, 32, ['h...h.p...h.', 'h...h.p.h.h.']); crash(s, 1, 17, 29)
    return s


@plan(13, 'Telefang 2 31 / Hachiemon 13 (sax, then steel drums; habanera bass)', 'alto sax, flute, steel drums, Hachiemon kit')
def game_mode_select(src):
    s = Song(src, 16, 'E6|E6|E6|E6|B|B|B|B', list(range(8)) * 2, 0, scale=(4, 6, 8, 9, 11, 1, 3)); q = 16
    m = leg(s.part(177, 1, 16), 2); f = leg(s.part(168, 1, 16), 1)
    lead(s, rng(m, 1, 4, q), 'sax'); lead(s, tr(rng(f, 5, 8, q), 0), 'flute'); lead(s, s.trem(s.dyad(tr(rng(m, 9, 12, q), 12)), 6, 4), 'steel'); lead(s, s.trem(s.dyad(rng(f, 13, 16, q), minlen=1), 4, 2), 'steel')
    lead(s, s.dyad(s.arp(5, 7, ['4.3.2.3.........', '................', '4.3.2.3.........'], 66), minlen=1), 'steel')
    x = ['..x...x...x...x.', '..x...x...x..xx.']; sq(s, s.stab(1, 8, x, 65), 'c25'); wv(s, s.stab(1, 8, x, 65, 1), 'wst')
    wv(s, s.arp(9, 16, ['0.2.1.23.2.1.2.3', '0.2.1.23.2.13.2.'], 59), 'wa1'); sq(s, s.harm(tr(rng(m, 9, 12, q), 12), 3), 'h25', 7); sq(s, s.harm(rng(f, 13, 16, q), 3), 'h25', 7)
    bass(s, 1, 16, ['r--.r.5.f--.f.5.', 'r--.r.5.f-.5r.a.'])
    kit(s, 1, 16, ['k..k..B.k..kb.B.', 'k..k..B.k..kb.bB'], 'hachi'); kit(s, 9, 16, ['k..ks.b.k.k.s..B', 'k..ks.b.k.k.s.bB'], 'hachi'); fill(s, (8, 16), '________s.sstuvw', 'hachi'); hats(s, 1, 8, 's.ss.sssss.ss.ss'); hats(s, 9, 16, ['h.hhh.h.h.hhh.o.']); crash(s, 1, 9)
    return s


@plan(14, 'Medabots AX 10 (staccato unison riff with brass answers)', 'saw lead, synth brass, overdriven guitar, AX kit')
def troublemakers(src):
    s = Song(src, 16, 'G#m|G#m|Gm|Gm|G#m|G#m|E7|E7|C#m|D#7|G#m|G#m|G#m|G#m', list(range(14)) + list(range(10)) + [10, 11], 0, scale=(8, 10, 11, 1, 3, 4, 7)); q = 16
    r = s.part(144, 1, 26); lead(s, rng(r, 1, 8, q), 'axsaw'); lead(s, rng(r, 15, 22, q), 'sbrass')
    for b in (2, 4, 6, 8, 16, 18, 20, 22): lead(s, s.stab(b, b, '......x...x..x..', 69, full=True), 'sbrass2')
    g = s.part(27, 1, 26, ch=0); sq(s, gate(tr(rng(g, 1, 26, q), 12), .7), 'c25', 7)
    lead(s, s.stab(9, 10, ['x..x..X-----x.x.', 'x..x..X---......'], 72, full=True), 'sbrass'); lead(s, s.stab(23, 24, ['x..x..X-----x.x.', 'x..x..X---......'], 76, full=True), 'sbrass')
    lead(s, at(s, 11, (8, 1, 80), (9, 1, 80), (10, 1, 78), (11, 1, 75), (12, 2, 74), (14, 2, 73)) + at(s, 12, (0, 4, 71), (8, 2, 68), (10, 2, 71), (12, 4, 73)) + at(s, 13, (0, 2, 75), (2, 2, 73), (4, 2, 71), (6, 2, 68), (8, 1, 80), (9, 1, 80), (10, 1, 78), (11, 1, 75), (12, 2, 74), (14, 2, 73)) + at(s, 14, (0, 6, 71)), 'axsaw')
    lead(s, at(s, 25, (8, 1, 80), (9, 1, 80), (10, 1, 78), (11, 1, 75), (12, 2, 74), (14, 2, 73)) + at(s, 26, (0, 4, 71), (8, 1, 75), (9, 1, 75), (10, 1, 78), (11, 1, 78), (12, 1, 80), (13, 1, 80), (14, 1, 83), (15, 1, 83)), 'axsaw')
    wv(s, s.stab(1, 26, ['....X-------x...', '....X-------x.x.'], 65), 'w2'); wv(s, s.harm(rng(r, 15, 22, q), 3), 'wst')
    bass(s, 1, 26, ['r.5.r.....r.3.5.', 'r.5.r.5.r.a.r...']); bass(s, 15, 26, ['r.rR.r5.r.rR.rR.', 'r.rR.r5.r.R.5.a.'])
    kit(s, 1, 26, ['k...k.kkS...S.S.', '..Sk..S.S.k.S...'], 'ax'); kit(s, 15, 26, ['k..kS..kk.k.S.S.', 'k..kS..kk.kkS.SS'], 'ax'); fill(s, (8, 14, 22), '________S.S.tuvw', 'ax'); fill(s, 26, 'S.S.S.SSS.SSSSSS', 'ax')
    hats(s, 1, 26, ['h.h.h.h.h.h.h.h.', 'h.h.h.h.h.h.o.h.']); crash(s, 1, 9, 15, 23)
    return s


@plan(15, 'Hachiemon 6 (shamisen breaks over a swinging two-beat)', 'shamisen, dulcimer, xylophone, bassoon, Hachiemon kit')
def receive_password(src):
    s = Song(src, 16, 'C|F6|C|F6|A7|Dm|G7|C7 . C7 G7', list(range(8)) * 2, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 16
    a = s.part(176, 1, 16); t = s.part(12, 1, 16)
    lead(s, s.dyad(tr(rng(a, 1, 8, q), 12), minlen=2), 'shami'); lead(s, s.dyad(rng(t, 9, 16, q)), 'xylo'); lead(s, s.dyad(tr(rng(a, 9, 16, q), 12), minlen=2), 'shami')
    for b in range(9, 16): s.clear(8, b, b, 0, 10); lead(s, s.dyad(strum(rng(t, b, b, q), [3, 4])), 'xylo')
    sq(s, rng(t, 1, 8, q), 'h25', 9); wv(s, s.harm(rng(t, 1, 8, q), 3), 'w'); x = ['....x...x...x...', '....x...x...x.x.']
    sq(s, s.stab(9, 16, ['..x...x...x...x.', '..x...x...x..xx.'], 66), 'c25'); wv(s, s.stab(9, 16, ['..x...x...x...x.', '..x...x...x..xx.'], 66, 1), 'wst')
    for b in (3, 7): sq(s, at(s, b, (0, 1, 79), (1, 1, 78), (2, 2, 77)), 'l25', 7)
    bass(s, 1, 16, ['r.3.5.3.r.7.6.5.', 'r.3.5.R.5.3.r.a.', 'r.3.5.3.r.7.6.5.', 'r.3.5.R.5.3.r.a.', 'r.3.5.7.R.7.5.a.', 'r.f.r.3.5.3.r.a.', 'r.3.5.7.R.5.3.a.', 'r.3.5.7.R.7.5.a.'])
    kit(s, 1, 8, ['k...W...k.k.W...', 'k...W...k.k.W.Y.'], 'hachi'); kit(s, 9, 16, ['k...s...k.k.s...', 'k...s..kk.k.s.ss'], 'hachi'); fill(s, (8, 16), '________s.sst.uw', 'hachi')
    hats(s, 1, 16, ['s...s.s.s...s.s.']); hats(s, 9, 16, ['h.h.p.h.h.h.p.h.', 'h.h.p.h.h.h.p.o.']); crash(s, 1, 9)
    return s


@plan(16, 'Medarot Navi 14 / 30 (galloping chords under trumpets)', 'trumpet, strings, Navi kit')
def after_battle(src):
    s = Song(src, 12, 'C|Cdim7|F/C|C|Dm/C|Bdim7/C|C|C|Ab/C|Bb/C|Cm|Bb/C|C|C|C|C', None, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 12
    m = s.part(205, 1, 14, ch=(1, 2, 4)); lead(s, gate(m, .95), 'trumpet'); m2 = s.part(205, 1, 14, ch=(1, 2, 4), k=1); wv(s, m2, 'w')
    lead(s, s.arp(15, 16, ['4-----4-4-5-', '6-----------'], 67), 'trumpet'); wv(s, s.arp(15, 16, ['3-----3-3-4-', '4-----------'], 67), 'w')
    sq(s, s.arp(1, 8, ['0.1.2.3.2.1.'], 62), 'c25', 8); sq(s, s.arp(9, 14, ['012321012321', '123432123432'], 62), 'a25', 8); sq(s, s.arp(15, 16, ['012321234543', '432123454321'], 62), 'a25', 8)
    bass(s, 1, 16, ['r-....r-r-r.', 'r-....r-..f-'], 'bass75'); bass(s, 9, 14, ['r-r-r-r-r-r-'], 'bass75')
    kit(s, 1, 8, ['k...S.S.k.S.', 'k...S.S.S.SS'], 'navi'); kit(s, 9, 16, ['k...S.k.S.SS', 'k.S.S.k.SSSS'], 'navi'); fill(s, (8, 14), '____t.t.uuvw', 'navi'); fill(s, 16, 'k.....SSSSSS', 'navi')
    hats(s, 1, 16, ['h...h.h.h.h.']); crash(s, 1, 9, 13, 16)
    return s


@plan(17, 'Hachiemon 2 / 12 (shuffle with horn dyads)', 'brass, vibraphone, steel drums, Hachiemon kit')
def insert_password(src):
    s = Song(src, 12, '|'.join(['A7'] * 16 + ['E7'] * 8 + ['D7'] * 8), None, 0, scale=(9, 11, 1, 2, 4, 6, 7)); q = 12
    t, u = s.part(172, 1, 32, ch=1), s.part(172, 1, 32, ch=2); top = s.part(172, 1, 32, ch=(1, 2)); low = s.part(172, 1, 32, ch=(1, 2), k=1)
    lead(s, leg(top, 1), 'vibes'); wv(s, leg(low, 1), 'w')
    for b, p in ((4, '0...1.2...3.'), (5, '4...........'), (8, '4...3.2...1.'), (12, '0...1.2...3.'), (13, '4...3.4.....'), (16, '5...4.3...2.'), (20, '0...1.2...3.'), (21, '4...........'), (24, '4...3.2...1.'), (28, '0...1.2...3.'), (29, '4...3.4.....'), (32, '5...4.3...4.')): lead(s, s.dyad(s.arp(b, b, p, 67)), 'steel')
    sq(s, s.stab(1, 32, ['......x.....', '....x.....x.', '......x.....', '....x.....x.'], 65), 'c25'); sq(s, s.stab(17, 32, ['....x.....x.', '......x...x.'], 65), 'c25', 8)
    for b in (4, 8, 12, 16, 20, 24, 28, 32): wv(s, s.stab(b, b, '....x.....x.', 63, 1), 'wst')
    bass(s, 1, 32, ['r---..r-..r-', '3---..3-..3-', '5---..5-..5-', '3---..3-..3-']); bass(s, 9, 16, ['r---..r-..r-', '3---..3-..3-', '5---..5-..5-', '6---..5-..a-']); bass(s, 17, 32, ['r---..r-..r-', '3---..3-..3-', '5---..6-..6-', '7---..6-..5-'])
    kit(s, 1, 32, ['k.....s...k.', 'k.....s.....', 'k.....s...k.', 'k...k.s...s.'], 'hachi'); fill(s, (16, 24), '____s.s.t.u.', 'hachi'); fill(s, 32, '____s.sss.ss', 'hachi'); hats(s, 1, 32, ['h...h.p...h.']); crash(s, 1, 17, 25)
    return s


@plan(18, 'Hachiemon 17 / Medabots AX 9 (slow menace, string tune)', 'strings, synth brass, AX kit')
def caught_final_boss(src):
    s = Song(src, 16, 'C#|A7|Eb7|D7|C#|A7|Eb7|G#7 G#7 E/G# C7', list(range(8)) * 2, 0); q = 16
    m = s.part(169, 1, 16, ch=0); m2 = s.part(169, 1, 16, ch=1); z = []
    lead(s, leg(rng(m, 1, 8, q), 0), 'strings'); lead(s, rng(m, 9, 16, q), 'sbrass3')
    ar = s.arp(9, 16, ['0123210101232101', '3210123432101234'], 59); wv(s, cap(rng(m2, 1, 8, q), 2), 'wst2'); sq(s, delay(ar, 2), 'd25', 5, 1); sq(s, s.arp(1, 8, ['0-1-2-3-2-1-0-1-', '3-2-1-0-1-2-3-2-'], 61), 'c25', 7); sq(s, s.arp(9, 16, ['0123210101232101', '3210123432101234'], 61), 'a25', 7)
    lead(s, s.stab(8, 8, '............x.x.', 72), 'sbrass3')
    bass(s, 1, 16, ['r-r-f-f-r-r-f-f-'], 'bassp'); bass(s, 9, 16, ['r-rRf-f.r-rRf-a.'], 'wb', slot=2)
    kit(s, 1, 8, ['k.......S.......', 'k.....k.S.....k.'], 'ax'); kit(s, 9, 16, ['k..kS..kk.k.S..k', 'k..kS..kk.k.S.SS'], 'ax'); fill(s, 8, '________S.S.tuvw', 'ax'); fill(s, 16, '________SSSSSSSS', 'ax')
    hats(s, 1, 8, 'q.q.h.q.q.q.h.q.'); hats(s, 9, 16, 'h.h.h.h.h.h.h.o.'); crash(s, 1, 9)
    return s


@plan(19, 'Medabots AX 10 / 52 (riff in unison, sitar and guitar)', 'sitar, overdriven guitar, marimba, AX kit')
def nojob(src):
    s = Song(src, 12, 'C7|C7|C7|F7|C7|C7|C7|C7|C7|C7|C7|C7', None, 0); q = 12; v = s.part(96, 1, 12); b1 = s.part(139, 1, 4); b2 = s.part(84, 5, 8)
    lead(s, tr(rng(v, 1, 4, q), 12), 'odgt'); lead(s, tr(rng(v, 5, 8, q), 12), 'sitar'); lead(s, rng(v, 9, 12, q), 'sitar'); lead(s, s.part(112, 6, 8), 'marimba')
    s.put(1, tr(b1, 0), PSG['basss']); s.put(1, tr(b2, 0), PSG['basss']); bass(s, 9, 12, ['r-----......', 'r-----....r-', 'r-----......', 'r---..r-r-r-'], 'basss')
    gt = s.part(114, 1, 4, ch=5); sq(s, gate(tr(gt, 12), .5), 'c25', 7); wv(s, gate(tr(s.part(114, 1, 4, ch=4), 12), .5), 'wst2')
    mr = s.part(112, 5, 8); sq(s, tr(mr, 12), 'c12', 8); wv(s, tr(rng(v, 5, 8, q), 0), 'w2'); sq(s, s.part(112, 9, 12, bars=[5, 6]), 'c25', 6); sq(s, delay(tr(rng(v, 9, 12, q), 12), 2), 'd25', 6); wv(s, tr(rng(v, 9, 12, q), 12), 'w3')
    kit(s, 1, 8, ['k.....S...k.', 'k.....S.S.k.', 'k.....S...kk', 'k...k.S.SSk.'], 'ax'); kit(s, 9, 12, ['t.t.t.u.u.u.', 'v.v.v.v.v.v.', 't.t.t.u.u.u.', 'v.v.v.S.S.SS'], 'ax'); fill(s, 8, '______S.tuvw', 'ax')
    hats(s, 1, 12, ['h.hhh.h.h.h.', 'h.hhh.h.h.o.']); crash(s, 1, 5, 9)
    return s


@plan(20, 'Medarot Navi 14 (fanfare in unison stabs)', 'trumpet, synth brass, Navi kit')
def beat_final_boss(src):
    s = Song(src, 12, 'C|F#|Eb|A|C C G C C C|C', None, None); q = 12
    t = s.part(183, 1, 5); lead(s, gate(t, .9), 'trumpet'); wv(s, gate(s.part(183, 1, 5, k=1), .9), 'wst')
    sq(s, s.arp(1, 4, ['0123210123212321', '1234321234323432'], 60), 'a25', 8); sq(s, s.arp(5, 5, '..01234567..', 62), 'a25', 9); sq(s, s.arp(6, 6, '7-------....', 62), 'h25', 9)
    lead(s, at(s, 5, (7, 5, 84)) + at(s, 6, (0, 8, 84)), 'trumpet'); wv(s, at(s, 5, (6, 6, 76)) + at(s, 6, (0, 8, 76)), 'w')
    bass(s, 1, 4, ['r----.r.r.r.', 'r---r---r---'], 'bass75'); bass(s, 5, 6, ['r.r.f.r-----', '--------....'], 'bass75'); bass(s, 5, 5, 'r.r.r.r-----', 'bass75')
    kit(s, 1, 4, ['k.SSS.k.S.S.', 'k...S...k.SS'], 'navi'); kit(s, 5, 6, ['S.S.S.k.SSSS', 'SSSSSSk.....'], 'navi'); crash(s, 1, 3); hats(s, 6, 6, '......z-----')
    return s


@plan(21, 'Medarot Navi / Telefang 2 jingles (rising arpeggio over a snare roll)', 'trumpet, celesta, Navi kit')
def stage_completed(src):
    s = Song(src, 16, 'C . G G/B|C', None, None)
    m = s.part(158, 1, 2); lead(s, gate(tr(m, -12), .95), 'trumpet'); wv(s, gate(tr(s.part(158, 1, 2, k=1), -12), .95), 'wst')
    sq(s, s.arp(1, 1, '0123123423453456', 60), 'a25', 9); sq(s, s.arp(2, 2, '7-------........', 60), 'h25', 9)
    bass(s, 1, 2, ['r---r-r-r---r---', 'r---....r---....'], 'bass75'); bass(s, 2, 2, 'r-------........', 'bass75')
    kit(s, 1, 2, ['S.SSS.S.S.SSSSSS', 'k.......k.......'], 'navi'); kit(s, 2, 2, 'k...............', 'navi'); crash(s, 2)
    return s


@plan(22, 'Hachiemon 13 (steel drum phrase, little answer)', 'steel drums, xylophone, Hachiemon kit')
def objectives_met(src):
    s = Song(src, 16, 'C . D#dim7 . G7 . C6 .|C6', None, None)
    t = s.part(1, 1, 1); lead(s, s.dyad(t, minlen=1), 'steel'); lead(s, s.arp(1, 1, '.............234', 72), 'xylo'); lead(s, s.arp(2, 2, '5-------........', 72), 'xylo')
    sq(s, s.part(179, 1, 1, ch=4), 'h25', 9); wv(s, s.part(179, 1, 1, ch=5), 'w'); sq(s, s.arp(2, 2, '1...1...........', 65), 'c25', 8); wv(s, s.stab(2, 2, 'x...x...........', 66, 1), 'wst')
    bass(s, 1, 2, ['r--r--r--r--r-r-', 'r---r...........']); kit(s, 1, 2, ['k..sk.k..s.ksBbB', 'k...s...........'], 'hachi'); hats(s, 1, 2, ['h.hh.hh.hh.hh.hh', 'z---z-----------'])
    return s


@plan(23, 'Hachiemon 5 / Medarot Navi game over (falling line with a delayed copy)', 'bassoon, vibraphone, Hachiemon kit')
def gameover(src):
    s = Song(src, 20, 'F7|B F D# . .', None, None)
    m = s.part(186, 1, 2); lead(s, tr(m, -12), 'saw3'); sq(s, delay(tr(m, -12), 1, -1), 'd25', 6); a = s.part(185, 1, 2); wv(s, a, 'w2')
    bass(s, 1, 2, ['r---....r---....r---', '....................']); s.put(1, tr(s.part(6, 1, 2), 0), PSG['bass75']); kit(s, 1, 2, ['k.......k.......k...', 't.u.v.w.............'], 'hachi')
    hats(s, 1, 2, ['s.s.s.s.s.s.s.s.s.s.', 's.s.z---............'])
    return s


@plan(24, 'Telefang 2 32 (celesta bells)', 'celesta, tubular bells')
def challenge01(src):
    s = Song(src, 25, 'C#m7 . . . . . . . . . . . . . . . FM7 . . . . . . . .|FM7', None, None)
    m = s.part(200, 1, 1); lead(s, s.arp(1, 1, '0.1.2.3.4.5.6.7.5.6.7.8..', 61), 'celesta'); lead(s, s.arp(2, 2, '9--------................', 61), 'celesta')
    sq(s, leg(m, 1), 'h12', 9); wv(s, leg(s.part(201, 1, 1), 3), 'w'); s.put(1, s.part(106, 1, 2), PSG['bassp']); hats(s, 1, 1, 's...s...s...s...z--------')
    return s


@plan(25, 'Medarot Navi victory jingles (thirds in brass over a walking bass)', 'synth brass, saw lead, Navi kit')
def beat_stage_boss(src):
    s = Song(src, 25, 'C . . . . . . . G7 . . . F . . . G7 . C . . . . . .|C', None, None)
    m = s.part(181, 1, 1); lead(s, gate(m, .95), 'trumpet'); sq(s, s.arp(1, 1, '0123012312341234234567789', 59), 'a25', 8); wv(s, gate(s.part(202, 1, 1), .95), 'w')
    s.put(1, tr(s.part(196, 1, 1), 12), PSG['bass75']); kit(s, 1, 1, 'k.S.k.S.k.S.k.SSSSk......', 'navi'); hats(s, 1, 1, 'h.h.h.h.h.h.h.h.hhz------')
    return s


@plan(26, 'Telefang 2 xylophone jingles', 'marimba, xylophone, woodblock')
def challenge03(src):
    s = Song(src, 25, 'C7 . F . C7 . F . . . . . . . . . . . . . . . . . .|F', None, None)
    lead(s, s.dyad(s.part(135, 1, 1), minlen=1), 'marimba'); lead(s, at(s, 1, (7, 1, 77), (8, 1, 81), (9, 5, 84)), 'xylo'); sq(s, s.part(203, 1, 1, ch=1), 'c25', 9); wv(s, s.part(203, 1, 1, ch=0), 'wst')
    s.put(1, s.part(106, 1, 1), PSG['bass']); kit(s, 1, 1, 'W.Y.W.Y.WYW..............', 'tf2'); hats(s, 1, 1, 's.s.s.s.z----------------')
    return s


@plan(27, 'Hachiemon 2 (swing pickup)', 'alto sax, vibraphone, Hachiemon kit')
def challenge02(src):
    s = Song(src, 16, 'C7 . . . F C7 F .|F6', None, None)
    m = s.part(204, 1, 1); lead(s, leg(m, 1), 'sax'); sq(s, s.part(207, 1, 1, ch=1), 'h25', 9); wv(s, s.part(207, 1, 1, ch=0), 'w'); lead(s, s.dyad(s.arp(2, 2, '4...3.4.........', 65)), 'steel')
    s.put(1, s.part(106, 1, 1), PSG['bass']); kit(s, 1, 2, ['k...s...k.k.s.ss', 'k...............'], 'hachi'); hats(s, 1, 2, ['h.hhp.h.h.hhp.h.', 'z---------------'])
    return s


@plan(28, 'Telefang 2 41 / 32 (marimba runs, then a whistly tune over them)', 'marimba, chiffer lead, xylophone, Telefang 2 kit')
def spongy_star(src):
    s = Song(src, 16, 'CM7 Dm7|Em7 Dm7|CM7 Dm7|Em7 Dm7|CM7 Dm7|Em7 Dm7|Em7/G Dm7/G|Em7 . . D#m7 . . Dm7 . . . . . . . . .', list(range(8)) * 2, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 16
    a = s.part(19, 1, 16); p = s.part((17, 18), 1, 16); p1 = s.part((17, 18), 1, 16, k=1)
    lead(s, s.dyad(rng(a, 1, 8, q), every=4, minlen=1), 'marimba'); lead(s, leg(rng(p, 9, 15, q), 1), 'chiff'); lead(s, s.dyad(rng(a, 16, 16, q), minlen=1), 'xylo')
    for b in (10, 12, 14): lead(s, s.dyad(s.arp(b, b, '..........6.5.4.', 60)), 'xylo')
    sq(s, gate(rng(p, 1, 8, q), .6), 'c25', 8); wv(s, gate(p1, .6), 'wst'); sq(s, tr(rng(a, 9, 15, q), 0), 'a25', 7); sq(s, gate(rng(p, 16, 16, q), .8), 'c25', 9)
    bass(s, 1, 16, ['r-.5-.r.r-.5-.r.', 'r-.5-.r.r-.5-.ra']); s.clear(1, 8, 8); s.clear(1, 16, 16); g = s.part(44, 1, 16); s.put(1, rng(g, 8, 8, q) + rng(g, 16, 16, q), PSG['bass'])
    kit(s, 1, 16, ['k..kp..kk..kp...', 'k..kp..kk..kp.Wk'], 'tf2'); kit(s, 9, 16, ['k..ks..kk..ks...', 'k..ks..kk..ks.ss'], 'tf2'); kit(s, 8, 8, 'k..k..k...t.u.vw', 'tf2'); kit(s, 16, 16, 'k..k..k...s.sstu', 'tf2')
    hats(s, 1, 8, ['s.sss.sss.sss.ss']); hats(s, 9, 16, ['hhh.hhh.hhh.hho.']); crash(s, 1, 9)
    return s


@plan(29, 'Hachiemon 13 (steel drums, habanera bass, bongos)', 'steel drums, celesta, Hachiemon kit')
def treasure_room(src):
    s = Song(src, 12, 'C|C6|CM7|C6|C|C6|CM7|C6|Dm|Dm6|Dm7|Dm6|G#dim|G#dim7|G7|G7', list(range(16)) * 2, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 12
    m = s.part(26, 1, 32); lead(s, s.dyad(leg(rng(m, 1, 16, q), 3), every=2), 'steel'); lead(s, s.dyad(leg(rng(m, 17, 32, q), 3), every=2), 'celesta')
    for b in (4, 8, 12, 16): lead(s, s.dyad(s.arp(b, b, '....4.5.4.3.', 65)), 'steel')
    for b in (20, 24, 28, 32): lead(s, s.dyad(s.arp(b, b, '....5.4.3.4.', 65)), 'steel')
    p = s.part(25, 1, 32); wv(s, gate(rng(p, 1, 16, q), .6), 'wst'); sq(s, s.stab(1, 16, ['..x...x...x.', '..x.x...x.x.'], 65), 'c25'); sq(s, s.arp(17, 32, ['01..23..21..', '12..34..32..'], 60), 'c25', 8); sq(s, s.arp(17, 32, ['..21..32..10', '..32..43..21'], 60), 'c50', 7, 1)
    bass(s, 1, 16, ['r-..5-R-....', 'f-..r-5-..a.']); bass(s, 17, 32, ['r--.5-R--.5.', 'f--.r-5--.a.'], 'wb', slot=2)
    kit(s, 1, 32, ['k..b..Bb.c..', 'k..b.B.b.cB.'], 'hachi'); kit(s, 17, 32, ['k..k..s..k..', 'k..k..s.bB.b'], 'hachi'); fill(s, (16, 32), '____s.s.tuvw', 'hachi'); hats(s, 1, 32, ['p..p..p.p..p', '..p..p.p..p.']); hats(s, 17, 32, 'h..h..h.h..h'); crash(s, 1, 17)
    return s


@plan(30, 'Medabots AX 25 / 17, Medarot Navi 30 (synth brass anthem, galloping chords)', 'synth brass, saw leads, strings, AX kit')
def hasselhof(src):
    s = Song(src, 16, 'C|C|C|C|F|F|Am|Am|F|F|G|G|C|C|Am|G|D7/F#|D7/F#|F|G|C|C|Em|Bm/E|Em|Bm/E|F|G/F|G|G|Bb|Bb|G7|G7|Bb|Bb|G7|G7', None, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 16
    a = leg(s.part(33, 1, 12, ch=2), 0); lead(s, a, 'sbrass'); wv(s, s.harm(a, 3), 'w')
    g = s.part(34, 1, 12); sq(s, gate(tr(g, 12), .7), 'c25', 7); b = leg(s.part(36, 13, 21, ch=2), 1); lead(s, b, 'saw2')
    lead(s, at(s, 21, (0, 6, 72)) + at(s, 22, (0, 1, 67), (1, 1, 72), (2, 1, 76), (3, 1, 79), (4, 4, 84), (8, 2, 82), (10, 2, 79), (12, 2, 76), (14, 2, 74)), 'saw2')
    sq(s, tr(s.part(52, 13, 21), 12), 'h25', 7); wv(s, s.stab(13, 22, ['x.xx.xx...x..x..', 'x.xx.xx..xx.x.x.'], 66), 'wst'); sq(s, s.arp(22, 22, '0-1-2-3-4-3-2-1-', 62), 'c25', 8)
    c = s.part(48, 23, 30); lead(s, tr(leg(c, 0), -12), 'strings'); sq(s, s.arp(23, 30, ['0123432101234321', '1234543212345432'], 59), 'a25', 8); wv(s, tr(s.part(52, 23, 30), 0), 'wa1')
    d = s.part(52, 31, 38); lead(s, d, 'axsaw'); sq(s, delay(d, 1), 'd25', 6); wv(s, s.stab(31, 38, ['X-------X---x.x.', 'X-------x.x.x.x.'], 64), 'w')
    bass(s, 1, 12, ['r.r.r.r.r.r.r.R.', 'r.r.r.r.r.r.R.5.']); bass(s, 13, 30, ['r.R.r.r.R.r.R.r.', 'r.R.r.r.R.r.R.5.']); bass(s, 31, 38, ['r.r.R.r.r.r.R.r.', 'r.r.R.r.r.r.5.a.'])
    kit(s, 1, 12, ['k.k.S...k.k.S..k', 'k.k.S..kk.k.S...'], 'ax'); kit(s, 13, 22, ['k...S..k.kk.S..k', 'k...S..k.kk.S.S.'], 'ax'); kit(s, 23, 30, ['k...S...k.k.S...', 'k...S..kk.k.S..S'], 'ax'); kit(s, 31, 38, ['k.k.S.kkk.k.S.k.', 'k.k.S.kkk.k.S.SS'], 'ax')
    fill(s, (4, 8, 16), '____________S.SS', 'ax'); fill(s, (12, 22, 34), '________S.S.tuvw', 'ax'); fill(s, 30, 'S.S.S.S.SSkSkSSS', 'ax'); fill(s, 38, '____S.S.SSSStuvw', 'ax')
    hats(s, 1, 38, ['h.h.h.h.h.h.h.h.', 'h.h.h.h.h.h.h.o.']); hats(s, 23, 30, 'hhh.hhh.hhh.hho.'); crash(s, 1, 5, 9, 13, 17, 23, 27, 31, 35)
    return s


@plan(31, 'Telefang 2 31 / 29 (flute, then xylophone, over a hopping bass)', 'flute, xylophone, celesta, Telefang 2 kit')
def world_map(src):
    s = Song(src, 12, 'CM7|CM7|Em7|Em7|Dm7|Dm7|G7|G7', list(range(8)) * 2, 0, scale=(0, 2, 4, 5, 7, 9, 11)); q = 12
    m = leg(s.part(56, 1, 16, ch=5), 1); lead(s, rng(m, 1, 8, q), 'flute'); lead(s, s.trem(s.dyad(tr(rng(m, 9, 16, q), 0)), 4, 2), 'xylo')
    lead(s, at(s, 1, (0, 2, 79), (3, 2, 83)), 'celesta')
    sq(s, s.stab(1, 8, ['...x.....x..', '...x.x...x.x'], 66), 'c25'); wv(s, s.stab(1, 8, ['...x.....x..', '...x.x...x.x'], 66, 1), 'wst')
    sq(s, s.harm(rng(m, 9, 16, q), 3), 'h25', 7); wv(s, s.arp(9, 16, ['0.12.32.12.3', '4.32.12.32.1'], 60), 'wa1')
    for b, p in ((2, (76, 79, 83)), (4, (79, 83, 86)), (6, (77, 81, 84)), (8, (74, 77, 83))): sq(s, at(s, b, (8, 1, p[0]), (9, 2, p[1]), (11, 1, p[2])), 'l12', 8)
    bass(s, 1, 16, ['r--..5f--..5', 'r--..5f--.5a'])
    kit(s, 1, 8, ['k..p.kk..p..', 'k..p.kk..p.W'], 'tf2'); kit(s, 9, 16, ['k..s.kk..s..', 'k..s.kk..s.s'], 'tf2'); fill(s, 8, '______s.stuv', 'tf2'); fill(s, 16, '______s.ssss', 'tf2')
    hats(s, 1, 16, ['s.ss.ss.ss.s']); hats(s, 9, 16, ['h.hh.hh.hh.o']); crash(s, 9)
    return s
