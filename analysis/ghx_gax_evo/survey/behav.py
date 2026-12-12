import json, os, numpy as np, collections, math, sys
dt=[('f','<u4'),('c','<u4'),('a','u1'),('v','u1')]
G=json.load(open('games.json'))
def midi(reg): return 69+12*math.log2(131072/(2048-reg)/440) if reg<2048 else 0
def song_feats(path):
    r=np.fromfile(path,dt)
    if len(r)==0: return None
    F=collections.defaultdict(dict)   # frame -> reg -> last value
    trig=collections.Counter(); wram=collections.Counter(); nr51=set(); nr50=[]; nr10=0
    for f,c,a,v in r:
        F[int(f)][int(a)]=int(v)
        if a in (0x14,0x19,0x1E,0x23) and v&0x80: trig[(int(a),int(f))]+=1
        if 0x30<=a<=0x3F: wram[int(f)]+=1
        if a==0x25: nr51.add(int(v))
        if a==0x24: nr50.append(int(v))
        if a==0x10 and (v&0x70) and (v&7): nr10+=1
    frames=max(F)+1; secs=frames/59.73
    out=dict(secs=secs)
    for ch,(lo,hi,tr,duty,env) in {'sq1':(0x13,0x14,0x14,0x11,0x12),'sq2':(0x18,0x19,0x19,0x16,0x17),'wave':(0x1D,0x1E,0x1E,None,None)}.items():
        reg=0; notes=0; vib=0; arp=0; dch=0; venv=0; cur=None; seq=[]
        for f in range(frames):
            d=F.get(f,{})
            if lo in d: reg=(reg&0x700)|d[lo]
            if hi in d: reg=(reg&0xFF)|((d[hi]&7)<<8)
            t=(tr,f) in trig
            if t: notes+=1
            if duty and duty in d and not t: dch+=1
            if env and env in d and not t: venv+=1
            seq.append((reg,t))
        # pitch moves within notes: per frame change in semitones
        for (r0,t0),(r1,t1) in zip(seq,seq[1:]):
            if t1 or r0==r1 or r0==0 or r1==0: continue
            dm=abs(midi(r1)-midi(r0))
            if dm<0.6: vib+=1
            else: arp+=1
        out[ch]=dict(notes=notes/secs, vib=vib/secs, arp=arp/secs, duty=dch/secs, vol=venv/secs)
    nz=sum(1 for (a,f) in trig if a==0x23)
    out['noise']=dict(notes=nz/secs, nr43=sum(1 for f in F if 0x22 in F[f])/secs)
    out['wave_ram_frames']=len(wram)/secs
    out['wave_ram_writes_per_frame_max']=max(wram.values()) if wram else 0
    out['pan_values']=len(nr51); out['nr50_changes']=len(set(nr50)); out['sweep']=nr10
    return out
res={}
for g in G:
    nm=g['game'].split(' (')[0]
    k=0; res[g['game']]=[]
    while True:
        k+=1; p='../ghxhost/regs/%s_%03d.bin'%(nm,k)
        if not os.path.exists(p): break
        s=song_feats(p)
        if s: res[g['game']].append(s)
    print(g['ver'], nm[:30], len(res[g['game']]), file=sys.stderr)
json.dump(res,open('behav.json','w'))
