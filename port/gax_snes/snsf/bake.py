"""Recorded SNSF song -> SPC with the game's own samples: bake.py <dir> <lo|hi> <out dir> [seconds]"""
import sys,os,re,glob,subprocess,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..']; import unp; from asm import asm
from concurrent.futures import ProcessPoolExecutor
FR=1364*262/21477272.0; SRC=open(H+'/play.asm').read()
def log(f,m,q,sec):
    rom,sr,t=unp.one(f); rom+=bytes(max(0,(1<<19)-len(rom))); open(q+'.rom','wb').write(rom); open(q+'.srm','wb').write(sr)
    r=subprocess.run([os.environ.get('SNSF_BIN',H+'/../emu/snsf'),q+'.rom',q+'.srm',m,q+'.snap',q+'.ref',str(sec)],capture_output=True,text=True,env=dict(os.environ,LG=q+'.log'))
    for x in('.rom','.srm','.snap'): 
        if os.path.exists(q+x): os.remove(q+x)
    return r.returncode,r.stderr.strip()[-150:],t
def frames(p,split=False):
    """-> samples, state before the first note, per frame a list of [keyoff bits, registers, key-on bits]; split: one entry for each key-on write in the frame, not one for all"""
    S=[]; E=[]; kk=[]; go=None
    for l in open(p):
        w=l.split()
        if w[0]=='S': S.append((bytes.fromhex(w[3]),int(w[2])))
        elif w[0]=='K': kk.append((int(w[1]),int(w[2])))
        elif w[0]=='#': go=len(E)-1
        elif len(w)==3: E.append((float(w[0]),int(w[1]),int(w[2]),kk)); kk=[]
    ph=np.sort(np.array([e[0]/FR%1 for e in E[go:]])); g=np.diff(np.concatenate([ph,[ph[0]+1]])); j=int(g.argmax()); off=(ph[j]+g[j]/2)%1; f0=int(np.floor(E[go][0]/FR-off))
    reg=np.zeros(128,int); st0=None; F={}; smp=[None]*8
    for i,(t,r,d,k) in enumerate(E):
        n=int(np.floor(t/FR-off))-f0
        if n<0: reg[r]=d; continue
        if st0 is None: st0=reg.copy()
        G=F.setdefault(n,[[0,{},0]])
        if split and G[-1][2]: G.append([0,{},0])
        x=G[-1]
        if r==0x5c: x[0]|=d; x[2]&=~d
        elif r==0x4c:
            x[2]|=d
            for v,s in k: x[1][v*16+4]=s
        elif r&15==4 or r in(0x5d,0x6d,0x7d,0x7c): pass
        else: x[1][r]=d
    return S,st0,F
def bake(S,st0,F,name,game,artist,sec,gap=0):
    reg=st0.copy(); reg[[i*16+4 for i in range(8)]]=255; N=max(F)+1; ev=[]; states=[]; last=0
    edl=int(st0[0x7d])&15
    for n in range(N):
        states.append(reg.copy()); x=F.get(n)
        if not x: ev.append(()); continue
        g=[]
        for x in x:
            c=tuple(sorted((r,v) for r,v in x[1].items() if reg[r]!=v))
            for r,v in c: reg[r]=v
            if x[0] or c or x[2]: g.append((x[0],c,x[2]))
            if x[2]: last=n
        ev.append(tuple(g))
    ids={}; h=np.array([ids.setdefault(e,len(ids)) for e in ev]); kon=np.array([any(x[2] for x in e) for e in ev]); loop=None; end=N
    if N-last>15*60: end=last+15*60
    else:
        for L in range(120,N*2//3):
            q=h[L:]==h[:-L]
            if not q[-600:].all(): continue
            z=np.nonzero(~q)[0]; i=int(z[-1])+1 if len(z) else 0
            if N-L-i>=max(900,L//2) and kon[i:i+L].sum()>=8: loop=(i,i+L); end=i+L; break
        if not loop:                                                          # the same, letting a frame of jitter pass now and then
            kb=np.array([sum({1<<b for x in e for b in range(8) if x[2]>>b&1}) for e in ev])
            for L in range(120,N*2//3):
                m=(kb[L:]>0)|(kb[:-L]>0); a=(kb[L:]==kb[:-L])[m]
                if len(a)<200: continue
                c=int(len(a)*.7)
                if a[-c:].mean()>=.99 and a[-100:].mean()>.95:
                    i=int(np.nonzero(m)[0][len(a)-c]); 
                    if kb[i:i+L].astype(bool).sum()>=8: loop=(i,i+L); end=i+L; break
    def toks(e):
        o=[]
        for x in e:
            if x[0]: o.append(bytes([0x5c,x[0]]))
            o+=[bytes(p) for p in x[1]]
            if x[2]: o.append(bytes([0x4c,x[2]]))
        return o
    out=[]; w=0; lpt=None
    def flush():
        nonlocal w
        while w>0: k=min(126,w); out.append(bytes([0x7f+k])); w-=k
    for n in range(end):
        if loop and n==loop[0]: flush(); lpt=len(out)
        o=toks(ev[n])
        if o: flush(); out+=o
        w+=1
    flush()
    if loop: out+=[bytes((r,int(states[loop[0]][r]))) for r in range(128) if r not in(0x4c,0x5c,0x7c,0x5d,0x6d,0x7d) and states[loop[0]][r]!=reg_at(states,end,reg)[r]]
    # samples actually used
    used=sorted({v for e in ev[:end] for x in e for r,v in x[1] if r&15==4}|set()); mp={s:i for i,s in enumerate(used)}; out=[bytes([t[0],mp.get(t[1],0)]) if len(t)==2 and t[0]&15==4 and t[0]<128 else t for t in out]
    # pool + references
    def pack(seq,pool,tab,brk):
        refs=[]; i=0; lit=None
        def key(i): 
            b=b''; j=i
            while len(b)<4 and j<len(seq): b+=seq[j]; j+=1
            return b[:4] if len(b)>=4 else None
        starts=pack.starts
        while i<len(seq):
            if i in brk: refs.append(('mark',len(refs))); lit=None
            k=key(i); best=(0,0,0); rest=b''.join(seq[i:i+200])[:255]
            lim=min([b-i for b in brk if b>i],default=10**9)
            for a in tab.get(k,())[-60:]:
                n=0; m=0
                while m<lim and i+m<len(seq):
                    t=seq[i+m]; 
                    if n+len(t)>255 or pool[a+n:a+n+len(t)]!=t: break
                    n+=len(t); m+=1
                if n>best[0]: best=(n,a,m)
            if best[0]>=(4 if lit is None else 7): refs.append((best[1],best[0])); i+=best[2]; lit=None; continue
            t=seq[i]; a=len(pool)
            if k: tab.setdefault(k,[]).append(a)
            pool+=t
            if lit is not None and refs[-1][1]+len(t)<=255: refs[-1]=(refs[-1][0],refs[-1][1]+len(t))
            else: refs.append((a,len(t)))
            lit=1; i+=1
        return refs
    pack.starts=None; pool=bytearray(); refs=pack(out,pool,{},{lpt} if lpt is not None else set()); R=[]; mk=0
    for r in refs:
        if r[0]=='mark': mk=len(R)
        else: R.append(r)
    if not loop: mk=len(R); stop=len(pool); pool+=b'\xfd'; R.append((stop,1))
    ebuf=edl*2048; esa=(0x10000-ebuf)>>8 if edl else 0xff; ini=[(0x5d,2),(0x6d,esa),(0x7d,edl),(0x4c,0),(0x5c,0xff),(0x6c,0x20)]+[(r,int(st0[r])) for r in range(128) if r not in(0x5d,0x6d,0x7d,0x4c,0x5c,0x6c,0x7c) and r&15 not in(4,8,9,10,11,14)]
    src='WARM = %d\nFLG1 = %d\nGAP = %d\n'%(max(1,edl+2),int(reg[0x6c])&0x3f,gap)+(SRC if gap else re.sub(r'(?s);gap<.*?;gap>','',SRC))+'dspt: '+'\n'.join('db %d,%d'%x for x in ini)+'\ndb 255\n'+'REFS: '+'\n'.join('dw POOL+%d\ndb %d'%r for r in R)+'\ndw REFS+%d\ndb 0\n'%(mk*3)+'POOL: '+'\n'.join('db '+','.join(map(str,pool[i:i+24])) for i in range(0,len(pool),24))+'\n'
    code,lab=asm(src,0x300); ram=bytearray(65536); ram[0x300:0x300+len(code)]=code; a=0x300+len(code)
    for i,s in enumerate(used):
        b,lp=S[s]; ram[0x200+i*4:0x204+i*4]=bytes([a&255,a>>8,(a+max(lp,0))&255,(a+max(lp,0))>>8]); ram[a:a+len(b)]=b; a+=len(b)
    if a>esa<<8: raise SystemExit('too big %x'%a)
    ram=ram[:65536]; f=bytearray(0x10200); f[:33]=b'SNES-SPC700 Sound File Data v0.30'; f[33]=f[34]=26; f[35]=26; f[36]=30; f[0x25:0x27]=bytes([0,3]); f[0x2b]=0xef; f[0x100:0x10100]=ram; f[0x10100+0x6c]=0xe0; f[0x10100+0x5d]=2; f[0x10100+0x6d]=esa
    T=(end+(loop[1]-loop[0] if loop else 0))*FR; 
    for o,n,v in((0x2e,32,name),(0x4e,32,game),(0xb1,32,artist),(0xa9,3,str(int(min(999,round(T))))),(0xac,5,'10000' if loop else '1000')): f[o:o+n]=v.encode('latin1')[:n].ljust(n,b'\0')
    return bytes(f),dict(end=end*FR,loop=loop and [x*FR for x in loop],ram=a,data=len(code),smp=len(used))
def reg_at(states,end,reg): return states[end] if end<len(states) else reg
def cmp_(q,sec):
    a=np.frombuffer(open(q+'.ref','rb').read(),'<i2').reshape(-1,2)[:32000*sec].astype(float); y=np.frombuffer(subprocess.run([os.environ.get('SPC_BIN',H+'/../emu/spc'),'render',q+'.spc','-',str(sec+1)],capture_output=True).stdout,'<i2').reshape(-1,2).astype(float); best=(0,0); w=1600
    S=lambda x:np.array([np.log1p(abs(np.fft.rfft(x[i:i+w].sum(1)*np.hanning(w)))[:600]/3000) for i in range(0,len(x)-w,w)])
    ea=np.sqrt(np.add.reduceat((a**2).sum(1),np.arange(0,len(a),160))); ey=np.sqrt(np.add.reduceat((y**2).sum(1),np.arange(0,len(y),160))); c=[np.corrcoef(ea[:len(ea)-1],ey[o:o+len(ea)-1])[0,1] if o+len(ea)-1<=len(ey) else 0 for o in range(0,190)]; o=int(np.argmax(c))*160; n=min(len(a),len(y)-o); p,s=S(a[:n]),S(y[o:o+n])
    return np.corrcoef(p.ravel(),s.ravel())[0,1],np.sqrt((a[:n]**2).mean()),np.sqrt((y[o:o+n]**2).mean())
def one(a):
    f,m,o,sec=a; b=os.path.basename(f).split('.')[0]; q=o+'/'+b; rc,e,t=log(f,m,q,sec)
    if rc: return '%s %d %s'%(b,rc,e)
    S,st,F=frames(q+'.log'); d,i=bake(S,st,F,b,t.get('game',"Wario's Woods" if m=='lo' else ''),t.get('artist',''),sec); open(q+'.spc','wb').write(d); c=cmp_(q,30); os.remove(q+'.ref'); os.remove(q+'.log')
    return '%s end %.1f s loop %s | data %d B, %d samples, RAM to %04x | match %.3f, rms %.0f/%.0f'%(b,i['end'],i['loop'] and '%.1f-%.1f'%tuple(i['loop']),i['data'],i['smp'],i['ram'],*c)
if __name__=='__main__':
    d,m,o=sys.argv[1:4]; sec=int(sys.argv[4]) if len(sys.argv)>4 else 240; os.makedirs(o,exist_ok=True); F=sorted(glob.glob(d+'/**/*.minisnsf',recursive=True)); F=F[:int(sys.argv[5])] if len(sys.argv)>5 else F
    with ProcessPoolExecutor(3) as p:
        for r in p.map(one,[(f,m,o,sec) for f in F]): print(r,flush=True)
