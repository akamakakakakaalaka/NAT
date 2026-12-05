import sf2,numpy as np,soundfile as sf,json,librosa
d=sf2.read('up/sbm.sf2'); out=[]
for i,s in enumerate(d['shdr']):
    raw=d['smpl'][s['start']:s['end']]; x=raw.astype(np.float32)/32768; r=s['rate']
    sf.write(f"sbm/{i:02d}_{s['name'].replace(' ','_')}.wav",x,r)
    nz=np.abs(raw[raw!=0].astype(int)); step=int(np.gcd.reduce(nz)) if len(nz) else 0
    fl=int(2**np.ceil(np.log2(r/30*2.2)))
    f,v,p=librosa.pyin(np.pad(x,(fl,fl)),fmin=32,fmax=min(2000,r/2-1),sr=r,frame_length=fl,hop_length=max(16,fl//8))
    g=f[v]; f0=float(np.median(g)) if len(g)>3 else None; vr=float(np.mean(v))
    env=[float(np.sqrt(np.mean(c**2))) for c in np.array_split(x,10)]
    S=np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; fr=np.fft.rfftfreq(len(x),1/r)
    cent=float((S*fr).sum()/S.sum()); roll=float(fr[np.searchsorted(np.cumsum(S)/S.sum(),0.85)])
    att=int(np.argmax(np.abs(x)>0.5*np.abs(x).max()))/r
    out.append(dict(i=i,name=s['name'],n=len(x),rate=r,dur=len(x)/r,root=s['root'],corr=s['corr'],ls=s['ls']-s['start'],le=s['le']-s['start'],
        f0=f0,voiced=vr,f0midi=None if not f0 else float(69+12*np.log2(f0/440)),levels=int(len(np.unique(raw))),step=step,
        peak=float(np.abs(x).max()),env=[round(e/max(env),2) for e in env],cent=cent,roll85=roll,attack_s=att))
    o=out[-1]; print(f"{i:2d} {s['name']:16s} {o['dur']:.2f}s@{r} root={o['root']} f0={f0 and round(f0,1)} ({o['f0midi'] and round(o['f0midi'],1)}) voiced={vr:.2f} lv={o['levels']} step={step} cent={cent:.0f} roll={roll:.0f} att={att:.3f} env={o['env']}")
json.dump(out,open('sbm/info.json','w'),indent=1)
