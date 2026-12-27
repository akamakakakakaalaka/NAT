"""read one SNES set: every SPC is played on the emulator and turned into notes, samples and echo settings -> sets/<n>.pkl"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,subprocess,glob,json,pickle,hashlib,tempfile,shutil,re,ctypes,numpy as np,collections
H=os.path.dirname(os.path.abspath(__file__)); B=ctypes.CDLL(H+'/emu/brr.so'); SEC=32; FS=32000
D=np.dtype([('k','u1'),('v','u1'),('s','u1'),('e','u1'),('g','u1'),('f','u1'),('l','i1'),('r','i1'),('t','<u4'),('x','u1',16),('p','u1',4)])
def tags(b):
    def z(x): return x.split(b'\0')[0].decode('latin1').strip()
    try: sec=int(z(b[0xa9:0xac]) or 0)
    except ValueError: sec=0
    return dict(song=z(b[0x2e:0x4e]),game=z(b[0x4e:0x6e]),artist=z(b[0xb1:0xd1]) or z(b[0xb0:0xd0]),sec=sec)
def cents(p,q): return 1200*np.log2(np.maximum(p,1)/max(q,1))
def song(f,SM):
    b=open(f,'rb').read(); 
    if len(b)<0x10180 or not b.startswith(b'SNES-SPC700'): return None
    T=tags(b); sec=min(SEC,T['sec']+2) if T['sec']>=8 else SEC; tmp=tempfile.mktemp(dir='/dev/shm'); r=subprocess.run([H+'/emu/spc','log',f,tmp,str(sec)],capture_output=True)
    if r.returncode: 
        if os.path.exists(tmp): os.remove(tmp)
        return None
    E=np.fromfile(tmp,D); os.remove(tmp); ram=np.frombuffer(b[0x100:0x10100],np.uint8); rb=ram.tobytes(); K=E[E['k']==1]; S=E[E['k']==2]; C=E[E['k']==3]; N=[]; ids={}
    for v in range(8):
        kv=K[K['v']==v]; sv=S[S['v']==v]; st=sv['t'].astype(np.int64); pit=sv['x'][:,0].astype(int)|sv['x'][:,1].astype(int)<<8
        kt=kv['t'].astype(np.int64)
        for i in range(len(kv)):
            k=kv[i]; t0=int(kt[i]); t1=int(kt[i+1]) if i+1<len(kv) else sec*FS; a,z=np.searchsorted(st,(t0+1,t1)); 
            if z-a<2: continue
            x=k['x']; sa=int(x[4])|int(x[5])<<8; lo=int(x[6])|int(x[7])<<8; key=(sa,lo)
            if key not in ids:
                n=B.brr_len(rb,sa)
                if n<=0 or n>7000: ids[key]=None
                else:
                    raw=rb[sa:sa+9*n]; lp=raw[-9]&2; lb=(lo-sa)//9 if lp and sa<=lo<sa+9*n and (lo-sa)%9==0 else (-2 if lp else -1); h=hashlib.sha1(raw+bytes([lb&255,lb>>8&255])).hexdigest()[:14]; ids[key]=h
                    if h not in SM: SM[h]=dict(brr=raw,loop=lb,n=n)
            h=ids[key]
            if h is None: continue
            seg=sv[a:z]; P=pit[a:z]; env=seg['e'].astype(int); 
            if not env.any(): continue
            on=np.nonzero(env)[0]; last=on[-1]; m=seg['x'][:,4]; rel=np.nonzero((m[:last+1]==3)&(np.arange(last+1)>1))[0]; gate=int(rel[0]) if len(rel) else last+1; g=max(1,min(gate,last+1)); q=min(len(seg)-1,3)
            gl=min(g,250); o=SM[h].get('cur')
            if o is None or gl>o[0]+12: SM[h]['cur']=(gl,int(np.median(P[min(1,g-1):g][:12]) if g>1 else P[0]),env[:400].astype(np.uint8),np.maximum(abs(seg['l'][:400].astype(int)),abs(seg['r'][:400].astype(int))).astype(np.uint8),g,int(seg['x'][min(3,len(seg)-1),2]),int(seg['x'][min(3,len(seg)-1),3]),int(seg['g'][min(3,len(seg)-1)]))
            w=P[min(1,g-1):g]; p0=int(np.median(w[:12])) if len(w) else int(P[q]); vibd=vibr=vibt=0.0; slide=0.0
            if len(w)>=60:
                c=cents(w,p0); y=c[10:]; y=y-np.convolve(np.pad(y,(20,20),'edge'),np.ones(41)/41,'valid'); F=abs(np.fft.rfft(y*np.hanning(len(y)),1024)); fr=np.fft.rfftfreq(1024,128/FS); o=(fr>3)&(fr<12)
                if y.std()>3 and F[o].sum()>.45*F[1:200].sum(): vibr=float(fr[o][F[o].argmax()]); vibd=float(np.percentile(abs(y),95)); big=np.nonzero(abs(c)>.4*vibd)[0]; vibt=float(big[0]*.004) if len(big) else 0
                slide=float(np.median(c[-10:])-0)
            elif len(w)>3: slide=float(cents(w,p0)[-1])
            s2=seg[q]; N.append((t0,v,h,p0,g*128,(last+1)*128,int(s2['l']),int(s2['r']),int(s2['x'][2]),int(s2['x'][3]),int(s2['g']),int(s2['f'])|int(k['f']),int(env[:g].max()),vibd,vibr,vibt,slide))
    if not N: return None
    N.sort(); c=C[-1] if len(C) else None; cc=C[np.argmax(np.bincount(np.searchsorted(C['t'],S['t'][::50],'right')-1,minlength=len(C)))] if len(C) and len(S) else c
    ec=dict(edl=int(cc['v']),efb=int(np.int8(cc['s'])),evl=int(np.int8(cc['e'])),evr=int(np.int8(cc['g'])),flg=int(cc['f']),eon=int(cc['l'])&255,fir=[int(np.int8(q)) for q in cc['x'][:8]]) if cc is not None else {}
    k=K[len(K)//2]; return dict(T,file=os.path.basename(f),dur=sec,notes=N,echo=ec,mvol=(int(np.int8(k['x'][8])),int(np.int8(k['x'][9]))),nz=int(k['x'][10]))
def run(i,src=None):
    o=H+'/sets/%d.pkl'%i
    if os.path.exists(o): return i,'have'
    d=tempfile.mkdtemp(dir='/dev/shm'); subprocess.run(['7z','x','-y','-o'+d,src or H+'/rips/%d.7z'%i],capture_output=True); SM={}; R=[]; n=0
    FF=sorted(glob.glob(d+'/**/*.sp[c0-9]',recursive=True)); FF=FF if len(FF)<=40 else [FF[int(k*len(FF)/40)] for k in range(40)]
    for f in FF:
        n+=1; s=song(f,SM)
        if s: R.append(s)
    shutil.rmtree(d); pickle.dump(dict(id=i,songs=R,samples=SM),open(o+'.t','wb'),4); os.replace(o+'.t',o); return i,n,len(R),len(SM),sum(len(s['notes']) for s in R)
if __name__=='__main__':
    os.makedirs(H+'/sets',exist_ok=True)
    if sys.argv[1]=='all':
        import time; from multiprocessing import Pool; W=[int(x) for x in open(H+'/want.txt').read().split()]; W=[int(a) for a in sys.argv[3:]] or W; todo=[i for i in W if not os.path.exists(H+'/sets/%d.pkl'%i)]
        with Pool(int(sys.argv[2])) as p:
            while todo:
                r=[i for i in todo if os.path.exists(H+'/rips/%d.7z'%i)]
                if not r:
                    if subprocess.run(['pgrep','-f','^python3 fetch.py'],capture_output=True).returncode: print('not fetched:',todo); break
                    time.sleep(5); continue
                for x in p.imap_unordered(run,r[:24]): print(*x,flush=True)
                todo=[i for i in todo if i not in r[:24]]
        print('finished',flush=True)
    else:
        for i in sys.argv[1:]: print(*run(int(i)))
