# Trim every era render. Iridion: 70 s + 1 s fade from the Opening's first note (aligned to the
# community rip). Sigma #40: exactly one pass (36.432 s loop) from the first note, no fade.
import numpy as np, soundfile as sf, os, glob, json
SP='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad'; R=SP+'/emu/raw'; OUT=SP+'/emu/final'
os.makedirs(OUT+'/iridion',exist_ok=True); os.makedirs(OUT+'/sigma',exist_ok=True)
def load(p):
    if p.endswith('.raw'):
        sr=22050 if '22k' in p else 44100
        return np.fromfile(p,np.int16).reshape(-1,2)/32768., sr
    a,sr=sf.read(p); return a,sr
def env(a,sr,hop=0.005):
    h=int(sr*hop); m=a.mean(1); n=len(m)//h; return np.sqrt((m[:n*h].reshape(n,h)**2).mean(1)+1e-12)
def align(a,sr,ref_env,search,win,refsig=None,rsr=None):
    # coarse: 50 ms envelopes over the whole search range
    ec=env(a,sr,0.05); rc=env(refsig,rsr,0.05); W=win//10
    c0,l0=max((np.corrcoef(ec[l:l+W],rc[:W])[0,1],l) for l in range(0,min(search//10,len(ec)-W)))
    # fine: 5 ms envelopes within +-0.3 s of the coarse hit
    e=env(a,sr); lo=max(0,l0*10-60); hi=min(len(e)-win,l0*10+60)
    c,l=max((np.corrcoef(e[l:l+win],ref_env[:win])[0,1],l) for l in range(lo,hi))
    return (c0,l)
info={}
# --- Iridion reference: community rip, music starts at its onset
r,rsr=sf.read(SP+'/ihist/out/ref_opening.wav'); ron=np.argmax(np.abs(r).max(1)>0.01); REF=env(r[ron:],rsr)
# add the earlier distro VBA 1.8.0 capture for 2005
srcs=sorted(glob.glob(R+'/ir_*'))+[SP+'/ihist/vba/rom_44k.raw']
for p in srcs:
    name=os.path.basename(p).split('.raw')[0].split('.wav')[0] if 'rom_44k' not in p else 'ir_vba1.8.0'
    if name.endswith('.') : name=name[:-1]
    a,sr=load(p); c,l=align(a,sr,REF,int(40/0.005),int(12/0.005),r[ron:],rsr); s=int(l*0.005*sr)
    L=70*sr; seg=a[s:s+L+sr].copy(); seg[L:]*=np.linspace(1,0,len(seg)-L)[:,None]
    pk=np.abs(seg).max(); seg*=10**(-1/20)/pk; sf.write(f'{OUT}/iridion/{name}.flac',seg,sr)
    info[name]=dict(start=round(s/sr,3),corr=round(float(c),3),rate=sr,gain_db=round(float(20*np.log10(10**(-1/20)/pk)),1)); print(name,info[name])
# --- Sigma reference: mGBA 0.10.5 render, song start = first note - 10 ms
P=36.43212
q,qsr=sf.read(R+'/ss_mgba0.10.5.wav'); qon=np.argmax(np.abs(q).max(1)>1e-3)-int(0.01*qsr); QREF=env(q[qon:],qsr)
for p in sorted(glob.glob(R+'/ss_*')):
    name=os.path.basename(p).rsplit('.',1)[0]
    if p.endswith('.wav') and name.count('.')>0 and not name[-1].isdigit(): pass
    a,sr=load(p); c,l=align(a,sr,QREF,int(30/0.005),int(10/0.005),q[qon:],qsr); s=int(l*0.005*sr)
    seg=a[s:s+int(round(P*sr))].copy()
    if len(seg)<int(P*sr)-1: print('SHORT',name,len(seg)/sr)
    pk=np.abs(seg).max(); seg*=10**(-1/20)/pk; sf.write(f'{OUT}/sigma/{name}.flac',seg,sr)
    info[name]=dict(start=round(s/sr,3),corr=round(float(c),3),rate=sr,len=round(len(seg)/sr,3),gain_db=round(float(20*np.log10(10**(-1/20)/pk)),1)); print(name,info[name])
json.dump(info,open(OUT+'/info.json','w'),indent=1)
