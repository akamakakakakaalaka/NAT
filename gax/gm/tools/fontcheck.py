"""is every soundfont sound? structure of the file, all programs and kits there, loops inside their samples: fontcheck.py <dir> [game]"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import sys,glob,os,struct,collections,numpy as np; sys.path[:0]=[os.path.join(ROOT,'port/kceo_sf')]; import sf2
from joblib import Parallel,delayed
def one(p):
    g=os.path.basename(os.path.dirname(p)); bad=[]; r=sf2.Reader(p); n=len(r.shdr)-1; q=r.presets(); s={(b,c) for _,b,c in q}
    miss=[c for c in range(128) if (0,c) not in s]; kits=[c for b,c in s if b==128]
    if miss: bad.append('missing programs %d'%len(miss))
    if 0 not in kits: bad.append('no standard kit')
    if len(s)!=len(q): bad.append('double presets')
    if any(not x[0].strip() for x in q): bad.append('unnamed preset')
    clip=0; dc=0; names=collections.Counter()
    looped=set(); smp=None
    for op,v in r.igen:                                                           # sampleModes 1/3 comes before the sampleID of the same zone
        if op==54: smp=v
        elif op==53:
            if smp in(1,3): looped.add(v)
            smp=None
    for i in range(n):
        name,a,z,ls,le,rate,key,corr,link,typ=r.shdr[i]; names[r.nm(name)]+=1; o=r.smpl_off; x=np.frombuffer(r.b,'<i2',z-a,o+2*a)
        if not (400<=rate<=50000): bad.append('rate %d'%rate)
        if ls!=le and le>ls and not (a<=ls<le<=z): bad.append('loop outside %s'%r.nm(name))
        if i in looped and (z-le<8 or ls-a<8): bad.append('loop too near the edge %s %d %d'%(r.nm(name),ls-a,z-le))
        if len(x)<16: bad.append('tiny %s'%r.nm(name))
        if not x.any(): bad.append('silent %s'%r.nm(name))
        clip+=int((np.abs(x)>=32767).sum()>3)
    # every generator within its range
    lim={33:(-12000,5000),34:(-12000,8000),35:(-12000,5000),36:(-12000,8000),37:(0,1440),38:(-12000,8000),48:(0,1440),51:(-120,120),52:(-99,99),57:(0,127),58:(-1,127),6:(-12000,12000),24:(-16000,4500),23:(-12000,5000),13:(-960,960)}
    for op,v in r.igen:
        if op in lim:
            w=struct.unpack('<h',struct.pack('<H',v))[0]
            if not lim[op][0]<=w<=lim[op][1]: bad.append('generator %d = %d'%(op,w))
    # does each key of the keyboard play in every melodic preset?
    return g,n,len(q),kits,clip,collections.Counter(bad).most_common(6),os.path.getsize(p)
if __name__=='__main__':
    F=[p for p in sorted(glob.glob(sys.argv[1]+'/*/*.sf2')) if len(sys.argv)<3 or sys.argv[2].lower() in p.lower()]; R=Parallel(3)(delayed(one)(p) for p in F); tot=0
    for g,n,m,k,c,b,s in R:
        tot+=s
        if b or c>0: print(g[:40],n,'samples',m,'presets','kits',len(k),'clipped',c,b)
    print(len(R),'fonts',sum(not b for *_,b,_ in R),'without faults',round(tot/1e6),'MB, biggest',max((s,g) for g,*_,s in R),'presets',sum(x[2] for x in R),'samples',sum(x[1] for x in R))
