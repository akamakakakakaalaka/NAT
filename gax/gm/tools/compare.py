"""songs of the MIDI + soundfont sets against the real game in an emulator.
compare.py ref <k>/<n>          features of the emulator recordings (cached in refs_song/)
compare.py test <dir> <k>/<n>   renders every MIDI with its font, compares -> logs/cmp_<dir>_<k>.json"""
import os,sys; GM=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GAX=os.path.dirname(GM); ROOT=os.path.dirname(GAX)
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,glob,pickle,json,subprocess,tempfile,time,numpy as np,warnings; warnings.filterwarnings('ignore'); sys.path[:0]=[GM,GAX,os.path.dirname(os.path.abspath(__file__))]
import soundfile as sf, scipy.signal as sg
S=os.environ.get('GM_WORK','.'); SEC=24; SR=22050; HOP=735; N=4096                       # 30 frames a second
F=np.fft.rfftfreq(N,1/SR); W=np.hanning(N+1)[:N]
def semis():
    m=np.zeros((73,len(F)),np.float32)
    for i in range(73):
        f=440*2**((28+i-69)/12); q=np.abs(12*np.log2(np.maximum(F,1)/f)); w=np.maximum(0,1-q/.6)
        if w.sum()<1: w[np.argmin(np.abs(F-f))]=1
        m[i]=w/w.sum()**.5
    return m
def mels(n=40,lo=50,hi=10500):
    e=np.linspace(np.log(lo),np.log(hi),n+2); e=np.exp(e); m=np.zeros((n,len(F)),np.float32)
    for i in range(n): m[i]=np.interp(F,[e[i],e[i+1],e[i+2]],[0,1,0]); m[i,np.argmin(np.abs(F-e[i+1]))]=1
    return m
SM,MM=semis(),mels()
def feats(y):
    y=np.pad(y,(N//2,N//2)); n=1+(len(y)-N)//HOP; X=np.lib.stride_tricks.sliding_window_view(y,N)[::HOP][:n]; P=np.abs(np.fft.rfft(X*W,axis=1)).astype(np.float32)**2/ (N/4)**2
    return 10*np.log10(P@SM.T+1e-9),10*np.log10(P@MM.T+1e-9)
def load(p):
    y,r=sf.read(p,dtype='float32',always_2d=True); y=y.mean(1)
    if r!=SR: g=np.gcd(r,SR); y=sg.resample_poly(y,SR//g,r//g).astype(np.float32)
    return y
def games(part):
    a,b=map(int,part.split('/')); return [os.path.basename(p)[:-4] for p in sorted(glob.glob(S+'/use/*.pkl'),key=lambda p:-os.path.getsize(p))][a::b]
def ref(part):
    import build as BD
    os.makedirs(S+'/refs_song',exist_ok=True); t=time.time()
    for g in games(part):
        o=S+'/refs_song/%s.npz'%g
        if os.path.exists(o): continue
        r=pickle.load(open(S+'/sets/%s.pkl'%g,'rb')); T=BD.titles(r['songs']); D={}
        for s,n in zip(r['songs'],T):
            if n is None: continue
            w=tempfile.mktemp('.wav',dir=S+'/tmp')
            subprocess.run([os.path.join(ROOT,'tools/gsf2wav'),s['file'],w,'32768',str(SEC+2),'0'],capture_output=True)
            try: y=load(w)
            except Exception: continue
            finally:
                if os.path.exists(w): os.remove(w)
            a,b=feats(y); D['s|'+n]=np.round(a,1).astype(np.float16); D['m|'+n]=np.round(b,1).astype(np.float16)
        np.savez_compressed(o,**D); print(g,len(D)//2,round(time.time()-t),flush=True)
def cut(src,dst,sec):
    """the first seconds of a MIDI file"""
    import mido
    m=mido.MidiFile(src); tempo=[]; now=0
    for x in m.tracks[0]:
        now+=x.time
        if x.type=='set_tempo': tempo.append((now,x.tempo))
    t=0; last=0; cur=500000; end=None
    for tick,u in tempo+[(10**9,0)]:
        d=(tick-last)*cur/1e6/m.ticks_per_beat
        if t+d>=sec: end=last+(sec-t)*1e6*m.ticks_per_beat/cur; break
        t+=d; last=tick; cur=u
    out=mido.MidiFile(ticks_per_beat=m.ticks_per_beat)
    for tr in m.tracks:
        now=0; q=mido.MidiTrack(); held=set()
        for x in tr:
            if now+x.time>end: break
            now+=x.time; q.append(x)
        out.tracks.append(q)
    out.save(dst)
def rel(a):                                                                     # each frame against its own loudest band
    a=np.maximum(a-a.max(1,keepdims=True),-50)+50; return a
def cosine(a,b): return (a*b).sum(1)/np.sqrt((a*a).sum(1)*(b*b).sum(1)+1e-9)
def compare(rs,rm,ts,tm):
    """offset by the course of the loudness and its rises, then likeness of the semitone spectra (also shifted) and of the band levels"""
    def on(m): d=np.maximum(0,np.diff(m,axis=0)).mean(1); return (d-d.mean())/(d.std()+1e-6)
    a,b=on(rm),on(tm)
    def corr(k):
        i0,i1=max(0,k),min(len(a),len(b)+k); return float((a[i0:i1]*b[i0-k:i1-k]).mean()) if i1-i0>=60 else -9
    def cutout(k): i0,i1=max(0,k),min(len(rs),len(ts)+k); A,B,Am,Bm=rs[i0:i1],ts[i0-k:i1-k],rm[i0:i1],tm[i0-k:i1-k]; la,lb=Am.max(1),Bm.max(1); return A,B,Am,Bm,la,lb,(la>la.max()-45)&(lb>-85)
    def like(k):
        A,B,*_,ok=cutout(k)
        if ok.sum()<20: return -1
        ra,rb=rel(A[ok]),rel(B[ok]); return float(cosine(ra-ra.mean(1,keepdims=True),rb-rb.mean(1,keepdims=True)).mean())
    for R in (range(-6,31),range(-90,151)):                                      # beats repeat: the spectra decide between the likely offsets
        top=sorted(R,key=corr)[::-1][:5]; k=max(top,key=like)
        if like(k)>.6: break
    c=corr(k); A,B,Am,Bm,la,lb,ok=cutout(k)
    if ok.sum()<20: return dict(ok=int(ok.sum()))
    A,B,Am,Bm=A[ok],B[ok],Am[ok],Bm[ok]; ra,rb=rel(A),rel(B); mu=ra.mean(0); ca,cb=ra-ra.mean(1,keepdims=True),rb-rb.mean(1,keepdims=True); S_={}
    for d in (-12,-7,-5,-4,-3,-2,-1,0,1,2,3,4,5,7,12):
        x,y=(ca[:,d:],cb[:,:73-d]) if d>=0 else (ca[:,:73+d],cb[:,-d:]); S_[d]=round(float(cosine(x,y).mean()),3)       # test moved up by d
    db=(Bm-Am).mean(0); return dict(on=round(c,3),off=k,sim=S_[0],sh=S_,lev=round(float(db.mean()),1),band=[round(float(x-db.mean()),1) for x in db.reshape(8,5).mean(1)],mel=round(float(cosine(Am-Am.mean(1,keepdims=True),Bm-Bm.mean(1,keepdims=True)).mean()),3),var=round(float(np.corrcoef(la[ok],lb[ok])[0,1]),3),fr=int(ok.sum()))
def render(font,mid,wav): subprocess.run(['fluidsynth','-ni','-R','0','-C','0','-g','0.35','-r',str(SR),'-o','synth.polyphony=512','-F',wav,font,mid],capture_output=True)
def test(d,part,only=None):
    R=[]; t=time.time()
    for g in games(part):
        f='%s/%s/%s GM.sf2'%(d,g,g); o=S+'/refs_song/%s.npz'%g
        f=os.environ.get('FONT') or f                      # another soundfont for every song
        if only and only.lower() not in g.lower(): continue
        if not os.path.exists(f) or not os.path.exists(o): print('missing',g); continue
        Z=np.load(o)
        for p in sorted(glob.glob(glob.escape('%s/%s/MIDI/'%(d,g))+'*.mid')):
            n=os.path.basename(p)[:-4]
            if 's|'+n not in Z: R.append(dict(g=g,n=n,miss=1)); continue
            m=tempfile.mktemp('.mid',dir=S+'/tmp'); w=m[:-4]+'.wav'; cut(p,m,SEC); render(f,m,w)
            try: a,b=feats(load(w)[:SR*SEC]); q=compare(Z['s|'+n].astype(np.float32),Z['m|'+n].astype(np.float32),a,b)
            except Exception as e: q=dict(err=repr(e))
            for x in (m,w):
                if os.path.exists(x): os.remove(x)
            R.append(dict(g=g,n=n,**q))
        json.dump(R,open(S+'/logs/cmp_%s_%s.json'%(os.path.basename(d)+os.environ.get('TAG',''),part.split('/')[0]),'w'))
    print(len(R),'songs',round(time.time()-t),'s'); return R
if __name__=='__main__':
    if sys.argv[1]=='ref': ref(sys.argv[2])
    else: test(sys.argv[2],sys.argv[3],sys.argv[4] if len(sys.argv)>4 else None)
