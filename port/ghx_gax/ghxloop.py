"""exact loop of a GHX transcript at row level."""
def row_signatures(T):
    rs=T['row_starts']; idx={f:i for i,f in enumerate(rs)}
    sig=[[] for _ in rs]
    for c in (0,1,3):
        for nt in T['notes'][c]:
            i=idx.get(nt['start'])
            if i is None: continue
            key=(c, round(nt['pitch'],1) if nt['pitch'] else None, nt['env'], tuple(round(x,1) if x is not None else None for x in nt['offs'][:12]), tuple(nt['noises'][:4]))
            sig[i].append(key)
    lens=[b-a for a,b in zip(rs,rs[1:])]+[None]
    return [ (tuple(sorted(s,key=str)), l) for s,l in zip(sig,lens)]
def find_loop(T, min_len=16):
    """(start_row, loop_rows): among loop lengths verified for at least one full repeat, the one with
    the earliest start (an intro before the loop is allowed), then the shortest."""
    s=row_signatures(T)[:-12]; n=len(s)
    cands=[]
    for L in range(min_len, n//2+1):
        t=n-L-1
        while t>=0 and s[t]==s[t+L]: t-=1
        start=t+1
        if n-L-start>=L: cands.append((start,L))
    return min(cands) if cands else None
