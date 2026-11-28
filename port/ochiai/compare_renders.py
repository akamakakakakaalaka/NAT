"""render original + arrangement pairs and compare (aligned).  usage: cmp.py <orig_set> <arr_set> <secs> [file-prefix,...]"""
import sys,os,glob,subprocess
import numpy as np,soundfile as sf,librosa
from concurrent.futures import ThreadPoolExecutor
G='/home/user/NAT/tools/gsf2wav'
orig_dir,arr_dir,secs=sys.argv[1],sys.argv[2],float(sys.argv[3])
only=sys.argv[4].split(',') if len(sys.argv)>4 else None
out=os.path.join(arr_dir,'wav'); os.makedirs(out,exist_ok=True)
arr=sorted(f for f in os.listdir(arr_dir) if f.endswith('.minigsf'))
orig=sorted(f for f in os.listdir(orig_dir) if f.endswith('.minigsf'))
def title(f): return f.split(' - ',1)[1][:-8] if ' - ' in f else f.split(' ',1)[1][:-8]
pairs=[]
for a in arr:
    t=title(a); o=[x for x in orig if title(x)==t]
    if not o or (only and not any(a.startswith(p) for p in only)): continue
    pairs.append((t,os.path.join(orig_dir,o[0]),os.path.join(arr_dir,a)))
def render(j):
    t,o,a=j
    for src,tag in ((o,'orig'),(a,'arr')):
        w=os.path.join(out,f'{tag}_{t}.wav')
        if tag=='orig' and os.path.exists(w): continue
        subprocess.run([G,src,w,'32768',str(secs),'0'],check=True,capture_output=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(render,pairs))
def feats(p):
    x,sr=sf.read(p,dtype='float32'); x=x.mean(1) if x.ndim>1 else x
    S=np.abs(librosa.stft(x,n_fft=4096,hop_length=1024))**2
    return librosa.feature.chroma_stft(S=S,sr=sr,tuning=0.0), librosa.power_to_db(librosa.feature.melspectrogram(S=S,sr=sr,n_mels=64)), 10*np.log10(np.mean(x**2)+1e-12), x, sr
def cosm(a,b):
    n=min(a.shape[1],b.shape[1]); a,b=a[:,:n],b[:,:n]
    num=(a*b).sum(0); den=np.linalg.norm(a,axis=0)*np.linalg.norm(b,axis=0)+1e-9; m=den>1e-6
    return float(np.mean(num[m]/den[m])) if m.any() else 0
res=[]
for t,o,a in pairs:
    co,mo,ro,xo,sr=feats(os.path.join(out,f'orig_{t}.wav')); ca,ma,ra,xa,_=feats(os.path.join(out,f'arr_{t}.wav'))
    # align: lag (frames) maximizing chroma similarity, arrangement may start later
    def sh(A,B,L): return (A[:,:A.shape[1]-40],B[:,L:]) if L>=0 else (A[:,-L:],B[:,:B.shape[1]-40])
    best=max(((cosm(*sh(co,ca,L)),L) for L in range(-40,40)),key=lambda x:x[0])
    L=best[1]
    mel=cosm(*sh(mo-mo.min(),ma-ma.min(),L))
    res.append((t,best[0],mel,ra-ro,L*1024/sr))
    print(f'{t[:34]:34s} chroma {best[0]:.3f}  mel {mel:.3f}  level {ra-ro:+5.1f} dB  lag {L*1024/sr:.2f}s')
if res: print(f'MEAN chroma {np.mean([r[1] for r in res]):.3f}  mel {np.mean([r[2] for r in res]):.3f}  level {np.mean([r[3] for r in res]):+.1f} dB')
