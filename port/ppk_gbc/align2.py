"""track-to-track match allowing key change, time scale and delay; first pass only"""
from collections import Counter,defaultdict
def fp(tr): return [n for n in tr['notes'] if n.t<tr['end'] and n.vol is not None]
def match(src,dst,scales=(1,),keys=range(12)):
    """share of src's notes that dst plays (same pitch class after a fixed key change); returns (share, share of dst used, scale, delay, key, octave counts)"""
    A=fp(src);B=defaultdict(list)
    for n in fp(dst): B[n.t].append(n)
    if len(A)<3 or len(B)<3: return None
    nB=sum(map(len,B.values())); best=(0,)
    for sc in scales:
        C=Counter()
        step=max(1,len(A)//60)
        us=sorted(B)
        for a in A[::step]:
            for u in us:
                d=u-a.t*sc
                if -30<=d<=30:
                    for b in B[u]: C[d,round(b.pitch-a.pitch)%12]+=1
        for (d,k),_ in C.most_common(8):
            if k not in keys: continue
            h=[(a,b) for a in A for b in B.get(a.t*sc+d,()) if round(b.pitch-a.pitch)%12==k]
            r=len({id(a) for a,b in h})/len(A)
            if r-abs(d)*.012>best[0]-abs(best[3] if len(best)>3 else 0)*.012: best=(r,len({id(b) for a,b in h})/nB,sc,d,k,Counter(round(b.pitch-a.pitch) for a,b in h).most_common(3),h)
    return best if best[0] else None
