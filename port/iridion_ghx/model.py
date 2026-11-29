"""Iridion 3D instrument models: drum part and pitched part of each GAX instrument, with sounding
pitch from the per-sample tuning measured on the engine (tune2.py)."""
import gax1
KICK = {1, 8, 17, 23}; SNARE = {2, 4, 11, 20, 25}; HAT = {7, 10}; CRASH = {19, 26}
SAMPLE_OFFSET = {3: -22, 16: -14, 14: 10, 24: -1}      # pitch of rel 2 relative to the GAX note; default -2
def drum_type(smp):
    return 'kick' if smp in KICK else 'snare' if smp in SNARE else 'hat' if smp in HAT else 'crash' if smp in CRASH else None
def model(ins):
    """dict(drum=type or None, pitched=offset or None, rows=...)"""
    if ins is None: return dict(drum=None, offset=None)
    drums = []; off = None; arp = []
    for r in ins['rows']:
        if not r['smp']: continue
        smp = ins['sidx'][r['smp'] - 1]
        if r['fixed']:
            t = drum_type(smp)
            if t: drums.append(t)
        else:
            o = SAMPLE_OFFSET.get(smp, -2) + (r['rel'] - 2)
            if off is None: off = o
            arp.append(o - off)
    # a hybrid (drum attack + pitched body) counts as its lowest drum (Iridion's kick-on-the-bass);
    # a pure drum instrument as its first drum
    order = ['kick', 'snare', 'tom', 'crash', 'hat']
    drum = (min(drums, key=order.index) if off is not None else drums[0]) if drums else None
    # pitched instruments whose only sample is a drum sample played chromatically (e.g. a hat as an instrument)
    first = next((ins['sidx'][r['smp'] - 1] for r in ins['rows'] if r['smp']), None)
    if off is not None and drum is None and drum_type(first) in ('hat', 'crash', 'snare'):
        drum = drum_type(first); off = None
    return dict(drum=drum, offset=off, arp=sorted(set(arp)))
