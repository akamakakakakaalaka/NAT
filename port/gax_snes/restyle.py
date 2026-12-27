"""a GAX song played the way its own SNES game plays: that game's drum bars, bass rhythms, chord and arpeggio figures on the song's own tune, chords and form"""
import os,math,pickle,collections,numpy as np
import parts as PT
from pat import grp,bar,fold
HH='work/snes'; FR=PT.FR; PAT=None; HOME={}
W=dict(K=1.,S=1.2,M=.4,T=.5,P=.3); MET='HOR'
def pats(i):
    """bars of one SNES set, song by song"""
    global PAT
    if PAT is None: PAT=pickle.load(open(HH+'/pat.pkl','rb'))
    if i in HOME: return HOME[i]
    o=[]
    for g in PAT.get(i,[]):
        if g['q']<.74 or g['r']<.45: continue
        S=g['S']; c=collections.Counter(); ev={}; lv=collections.defaultdict(list)
        for b,L in g['drums'].items():
            if b<0: continue
            sg=frozenset((s,grp(k)) for s,k,*_ in L); c[sg]+=1; ev.setdefault(sg,sorted(L)); [lv[grp(x[1])].append(x[4]) for x in L]
        db=[(n,sg,ev[sg]) for sg,n in c.most_common(40)]; bb=collections.Counter(); be={}
        for b,L in g['bass'].items():
            if b<0: continue
            z=collections.Counter(); [z.update({round(k):min(4,d)}) for s,d,k,l in L]; r=max(z,key=lambda k:(z[k],-k)); q=tuple(sorted({s:(s,min(8,max(.25,round(d*4)/4)),round(k)-r) for s,d,k,l in L}.values())); bb[q]+=1; be.setdefault(q,[l for s,d,k,l in sorted(L)])
        bs=[(n,q,be[q]) for q,n in bb.most_common(30)]; bk=[]
        for h,v in g['back'].items():
            B={b:sorted(L) for b,L in v['bars'].items() if b>=0}
            if not B: continue
            nt=[x for L in B.values() for x in L]; on=sum(len({x[0] for x in L}) for L in B.values()); inn=np.mean([x[2]<3 for x in nt]); bk.append(dict(h=h,lead=v['lead'],poly=len(nt)/on,ons=on/len(B),inn=float(inn),bars=B,med=float(np.median([x[3] for x in nt])),n=len(B)))
        o.append(dict(song=g['song'],S=S,dur=g['bar'],db=db,bass=bs,back=bk,lv={k:float(np.median(v)) for k,v in lv.items()},nb=g['nb'],bh=g['bh'],drums=g['drums']))
    HOME[i]=o; return o
class Grid:
    """the song's own rows as steps of a bar"""
    def __init__(s,song,N,D,E,bassk):
        R=song['rows']; s.ok=False
        if len(R)<24: return
        s.tk=np.array([r[2] for r in R]+[R[-1][2]+R[-1][3]],float); s.tk=s.tk[np.r_[True,np.diff(s.tk)>0]]; n=len(s.tk)-1; ln=float(np.median(np.diff(s.tk))); u=ln/FR; X=np.zeros((n,14)); kick,snare,low,new=[np.zeros(n) for _ in range(4)]; last=None
        for t,k,a in D:
            i=s.row(t); x=grp(k)
            if 0<=i<n: X[i,'KSHOCRTP'.index(x)]=1; kick[i]+=x=='K'; snare[i]+=x=='S'; new[i]+=x=='C'
        for m in N:
            i=s.row(m['t'])
            if not 0<=i<n: continue
            if (m['c'],m['e'],0)==bassk: X[i,8]=1; low[i]=1; new[i]+=.5*(last!=round(m['k'])); last=round(m['k']); X[i,9+last%4]+=.3
            else: X[i,13]=1
            if (m['z']-m['t'])>7*ln: new[i]+=.5
        z=bar(X,u,kick,snare,low,new,.7)
        if not z: return
        L,o,r=z
        if r<.35: return
        S,f=fold(L,u); oc=np.nonzero(X.any(1))[0]
        if f==.5 and L==24 and ((oc-o)%2!=0).mean()>.12: return
        s.S=S; s.f=f; s.o=o; s.L=L; s.r=r; s.n=n; s.dur=S*u/f; s.ok=True; s.u=u
    def row(s,t): return int(np.searchsorted(s.tk,t+max(1,.25*1),'right'))-1
    def pos(s,t):
        """tick -> (bar, step)"""
        i=s.row(t); i=min(max(i,0),s.n-1); fr=(t-s.tk[i])/(s.tk[i+1]-s.tk[i]); x=round((i+max(0,fr)-s.o)*s.f*2)/2; b=math.floor(x/s.S); return b,int(x-b*s.S)
    def tick(s,b,st):
        x=s.o+(b*s.S+st)/s.f
        if x<0: return int(round(s.tk[0]+x*(s.tk[1]-s.tk[0])))
        i=min(int(x),s.n); return int(round(s.tk[i]+(x-i)*(s.tk[i+1]-s.tk[i] if i<s.n else s.tk[-1]-s.tk[-2])))
def sig(L): return frozenset((s,grp(k)) for s,k,*_ in L)
def met(q): return frozenset((s,'M' if g in MET else g) for s,g in q if g!='C')
def dist(A,Bm):
    a,b=met(A),met(Bm); m=sum(W[g] for _,g in a-b); e=sum(W[g] for _,g in b-a); return (m+.8*e)/(sum(W[g] for _,g in a)+sum(W[g] for _,g in b)+.6)
def mask(A,B):
    """what the game's bar may add: layers the song has at this point"""
    g={x for _,x in A}; full='K' in g and 'S' in g; ok={'K','S','T'}&g|({'H','O','R'} if g&set(MET) or full else set())|({'P'} if 'P' in g or full else set()); return ok
def drums(D,G,H,B,home,info,ens={}):
    """every drum bar becomes the nearest bar the SNES game plays, on that game's own kit"""
    bars=collections.defaultdict(list); out=[]
    for t,k,a in D: b,st=G.pos(t); bars[b].append((st,k,a,t))
    sg={b:sig(L) for b,L in bars.items()}; cnt=collections.Counter(sg.values()); hs=[g for g in H if g['S']==G.S and len(g['db'])>=1 and .55<g['dur']/G.dur<1.8]
    if not hs or len(D)<8: return None,None
    best=None; 
    for g in hs:
        if not any(('K' in {x for _,x in q}) for _,q,_ in g['db']): continue
        tot=0; pick={}
        for q,n in cnt.items():
            m=mask(q,None); c=[]
            for j,(k,p,ev) in enumerate(g['db']):
                p2=frozenset(x for x in p if x[1] in m); c.append((dist(q,p2)-.025*math.log(k+1),j))
            pick[q]=min(c); tot+=n*max(0,min(c)[0])
        e=tot/sum(cnt.values())+.22*abs(math.log(g['dur']/G.dur))-.9*ens.get(g['song'],0)
        if best is None or e<best[0]: best=(e,g,pick)
    if best is None: return None,None
    e,g,pick=best; ag=collections.defaultdict(list); [ag[grp(k)].append(a) for t,k,a in D]; ag={k:float(np.median(v)) for k,v in ag.items()}; base=ag.get('K') or ag.get('S') or float(np.median([a for *_,a in D])); tp=lambda h,p:p if p>B.S[h]['med']/8 else B.S[h]['med']; en=lambda h,p:B.energy(h,12*math.log2(tp(h,p)/4096)); hl={}      # some games set the pitch just after the key-on: then the sound's usual one
    for n,p,ev in g['db']:
        for s,k,h,p2,l in ev: hl.setdefault(grp(k),[]).append(l*en(h,p2))
    hl={k:float(np.median(v)) for k,v in hl.items()}; hk=hl.get('K') or hl.get('S') or max(hl.values()) or 1e-9; new=0; keep=0
    lay={k:(ag[k] if k in ag else base)*float(np.clip((hl[k]/hk)/(ag.get(k,base)/base),.6,1.5)) if k in ag else base*float(np.clip(hl[k]/hk,.2,.8)) for k in hl}
    used=set()
    for b,L in bars.items():
        q=sg[b]; d,j=pick[q]; ev=g['db'][j][2]; m=mask(q,None); T=sum(x=='T' for _,x in q)
        if T>=3 and not any(x=='T' for _,x in g['db'][j][1]): d=9                                # a fill the game has no answer to stays
        hyb=d>.52
        for st,k,a,t in L:                                                                    # crashes and, where nothing fits, the song's own beat
            x=grp(k)
            if x=='C' or (hyb and (x in 'KSTP' or not m&set(MET)&set(hl))): out.append((t,k,a)); keep+=1
        # a bar entered or left halfway keeps its silence
        a0=min(x[0] for x in L); a1=max(x[0] for x in L); lo=0 if a0<=G.S//4 else a0; hi=G.S if a1>=G.S*5//8 else a1+1
        for s,k,h,p,l in ev:
            x=grp(k)
            if x=='C' or x not in m or not lo<=s<hi or (hyb and x not in MET): continue
            out.append((G.tick(b,s),k,lay[x]*float(np.clip(l*en(h,p)/max(hl[x],1e-9),.35,1.5)),h,round(12*math.log2(tp(h,p)/B.S[h]['med']),1))); new+=1
    info.update(groove=g['song'],gfit=round(e+.9*ens.get(g['song'],0),2),gnew=round(new/max(1,new+keep),2)); q={}
    for d in out:
        if d[0]>=0: z=(d[0],d[1]); q[z]=max(q.get(z,d),d,key=lambda x:x[2])
    return sorted(q.values(),key=lambda d:(d[0],d[1])),g
def rhythm(bars,G,cand,lim,wt=lambda n:.02*math.log(n+1)):
    """nearest rhythm the game has for every bar: {bar: pattern or None}"""
    o={}; C={}
    for b,on in bars.items():
        k=tuple(sorted(on))
        if k not in C:
            a=set(k); best=None
            for n,q,x in cand:
                p={y[0] for y in q}; d=(len(a-p)+.8*len(p-a)+.6*(0 in a and 0 not in p))/(len(a)+len(p))-wt(n)
                if best is None or d<best[0]: best=(d,q,x)
            C[k]=best if best and best[0]<=lim else None
        o[b]=C[k]
    return o
def at(L,t,slack):
    """the note of a one-voice part at a tick: the one sounding, or just ended"""
    c=[n for n in L if n['t']<=t+1 and n['z']>t-slack]; return c[-1] if c else None
def bass(N,k,G,H,main,ch,info):
    L=sorted([n for n in N if (n['c'],n['e'],0)==k],key=lambda n:n['t'])
    if len(L)<8 or np.mean([a['z']<=b['t']+3 for a,b in zip(L,L[1:])])<.85: return N
    hs=[g for g in H if g['S']==G.S and g['bass'] and .5<g['dur']/G.dur<2]
    if not hs: return N
    cand=[(n*(3 if main is not None and g['song']==main['song'] else 1),q,x) for g in hs for n,q,x in g['bass'] if len(q)]
    bars=collections.defaultdict(set); own=collections.defaultdict(list)
    for n in L: b,s=G.pos(n['t']); bars[b].add(s); own[b].append(n)
    R=rhythm(bars,G,cand,.55); o=[]; stp=G.tk[1]-G.tk[0]; ch_=G.chord(ch); chg=0; gr=[]
    for b,on in own.items():
        r=R[b]; dif=len({round(n['k']) for n in on}); 
        if r is None or any(max(abs(v) for _,v in n['bend'])>.6 for n in on) or any(n.get('ph') for n in on): o+=on; continue
        q=r[1]; lv=r[2]; med=float(np.median(lv)) or 1; aa=float(np.median([n['a'] for n in on]))
        if dif>4 or dif>=len(on)>3 and dif>3:                                                   # a walking or tuneful bass keeps its notes and takes the game's touch
            z=np.median([min(1.,d/max(.5,(q[i+1][0] if i+1<len(q) else G.S)-s)) for i,(s,d,_) in enumerate(q)])
            for i,n in enumerate(on):
                nx=L[L.index(n)+1]['t'] if n is not L[-1] else n['z']; e=n['t']+max(3,int((nx-n['t'])*z)); o.append(dict(n,z=min(nx,max(e,n['t']+3)) if nx>n['t'] else n['z']))
            continue
        st=dict((s,(d,iv,l)) for (s,d,iv),l in zip(q,lv)); c=collections.Counter(); [c.update({round(n['k']):n['z']-n['t']}) for n in on]; root=c.most_common(1)[0][0]; F=min(s for s in bars[b]); Z=max(n['z'] for n in on); ev={}
        for s in set(st)|set():
            t=G.tick(b,s)
            if t<on[0]['t']-1 and F>1: continue
            m=at(L,t,3.1*stp/G.f)
            if m is None or t>=max(Z,on[-1]['t']+4*stp/G.f): continue
            d,iv,l=st[s]; kk=m['k']; z=ch_(t)
            if round(kk)==root:
                if abs(iv)==12 and 24<=kk+iv<=58: kk+=iv
                elif iv in(7,-5) and z and z[2]==round(kk)%12 and z[4]>.6: kk+=iv if 24<=kk+iv<=58 else 0
            ev[s]=[t,kk,d,l/med]
        prev=None                                                                             # each change of note in the song is still heard at its place
        for n in on:
            s=G.pos(n['t'])[1]
            if prev is None or round(prev)!=round(n['k']):
                e=ev.get(s)
                if e is None: ev[s]=[n['t'],n['k'],max(1.,(n['z']-n['t'])/stp*G.f),1.]
                elif round(e[1])%12!=round(n['k'])%12: e[1]=n['k']
            prev=n['k']
        E=sorted(ev.items()); T=[x[1][0] for x in E]+[max(Z,G.tick(b,G.S) if max(bars[b])>=G.S*5//8 else Z)]
        for i,(s,(t,kk,d,l)) in enumerate(E):
            z=min(T[i+1] if T[i+1]>t else t+4,G.tick(b,s+d)); z=max(z,t+3); o.append(dict(on[0],t=t,z=z,k=kk,a=aa*float(np.clip(l,.7,1.25)),bend=[(t,0.)],vol=[(t,1.)]))
        chg+=1
    info['bassbars']=round(chg/len(own),2); return sorted([n for n in N if (n['c'],n['e'],0)!=k]+o,key=lambda n:(n['t'],-n['k']))
def backing(N,keys,G,H,main,ch,info):
    """chord parts take the game's chord rhythms, running chord figures the game's figures"""
    ch_=G.chord(ch); stp=(G.tk[1]-G.tk[0])/G.f; done=0; tot=0
    for k in keys:
        L=sorted([n for n in N if (n['c'],n['e'],0)==k],key=lambda n:n['t'])
        if len(L)<12 or any(n.get('ph') for n in L): continue
        by=collections.defaultdict(list); [by[G.pos(n['t'])].append(n) for n in L]; poly=len(L)/len(by); own=collections.defaultdict(dict)
        for (b,s),x in by.items(): own[b][s]=x
        inn=np.mean([(lambda z:bool(z) and (round(n['k'])-z[2])%12 in (0,3 if z[3]=='min' else 4,7))(ch_(n['t']+1)) for n in L]); chordal=poly>=1.7; ons=len(by)/len(own)
        if not chordal and not (ons>=5 and inn>=.8): continue
        cand=[]
        for g in H:
            if g['S']!=G.S or not .5<g['dur']/G.dur<2: continue
            w=3 if main is not None and g['song']==main['song'] else 1
            for v in g['back']:
                if v['lead'] or (v['poly']>=1.5)!=chordal or (not chordal and v['inn']<.75): continue
                for b,x in list(v['bars'].items())[:24]: cand.append((w,[(s,d,dg,ky,l) for s,d,dg,ky,l,c in x],v))
        if not cand: continue
        tot+=len(own); R=rhythm({b:set(v) for b,v in own.items()},G,cand,.5 if chordal else .45,lambda n:.02*n); o=[]
        for b,ev in own.items():
            r=R[b]; on=[n for x in ev.values() for n in x]
            if r is None or any(max(abs(v) for _,v in n['bend'])>.6 for n in on): o+=on; continue
            q=r[1]; aa=float(np.median([n['a'] for n in on])); F=min(ev); La=max(ev); Z=max(n['z'] for n in on); lm=float(np.median([x[4] for x in q])) or 1; steps={}
            for x in q: y=steps.setdefault(x[0],[x[1],x[4],[]]); y[2].append((x[2],x[3]))
            res={}
            if chordal:
                for s,(d,l,_) in steps.items():
                    t=G.tick(b,s)
                    if t<on[0]['t']-1 and F>1: continue
                    c=[n for n in L if n['t']<=t+1 and n['z']>t+1] or [n for n in ev.get(max([e for e in ev if e<=s],default=-1),[]) if t-n['z']<4.1*stp]
                    if c: res[s]=(t,sorted({round(n['k'],2) for n in c}),d,l/lm)
                pv=None
                for s,x in sorted(ev.items()):
                    ks=sorted({round(n['k'],2) for n in x})
                    if ks!=pv: res[s]=(x[0]['t'],ks,res[s][2] if s in res else max(1.,(x[0]['z']-x[0]['t'])/stp),res[s][3] if s in res else 1.)
                    pv=ks
            else:
                med=float(np.median([n['k'] for n in on])); hm=float(np.median([x[3] for x in q])); 
                for s,(d,l,nt) in steps.items():
                    t=G.tick(b,s); z=ch_(t+1)
                    if (t<on[0]['t']-1 and F>1) or (La<G.S*5//8 and t>=Z) or not z or z[4]<.55: continue
                    dg,ky=nt[0]; pc=[(z[2]+i)%12 for i in (PT.MAJ if z[3]=='maj' else PT.MIN)]; w=ky-hm+med; kk=min([p+12*e for p in ([pc[dg]] if dg<3 else pc) for e in range(2,9)],key=lambda x:abs(x-w)); res[s]=(t,[kk],d,l/lm)
                if len(res)<.6*len(ev): o+=on; continue
            T=sorted(res.items())
            for i,(s,(t,ks,d,l)) in enumerate(T):
                nx=T[i+1][1][0] if i+1<len(T) else max(Z,G.tick(b,G.S)) if La>=G.S*5//8 or chordal and Z>=G.tick(b,G.S)-2 else Z
                z=max(t+3,min(nx if nx>t else t+4,G.tick(b,s+d)))
                for kk in ks: o.append(dict(on[0],t=t,z=z,k=kk,a=aa*float(np.clip(l,.7,1.25)),bend=[(t,0.)],vol=[(t,1.)]))
            done+=1
        N=[n for n in N if (n['c'],n['e'],0)!=k]+o
    if tot: info['backbars']=round(done/tot,2)
    return sorted(N,key=lambda n:(n['t'],-n['k']))
def figure(G,E,main,H,ch,B,sounding):
    """the SNES game's own backing figure, moved onto the song's chords -> notes on that game's sample"""
    hs=([main] if main else [])+[g for g in H if g['S']==G.S and g is not main and .6<g['dur']/G.dur<1.6]; best=None
    for r,g in enumerate(hs):
        for v in g['back']:
            if v['lead'] or v['inn']<.78 or v['n']<max(4,.3*g['nb']) or not 45<=v['med']<=84 or v['h'] not in B.S or not B.S[v['h']]['pitched'] or B.S[v['h']]['key'][0]<.6: continue
            sc=v['inn']+.3*min(1,v['n']/g['nb'])-(.25 if r else 0)-.1*max(0,v['poly']-3)
            if best is None or sc>best[0]: best=(sc,g,v)
    if best is None: return [],None
    _,g,v=best; bl=[v['bars'][b] for b in sorted(v['bars'])]; bl=bl[:len(bl)//4*4][:8] or bl; out=[]; ch_=G.chord(ch); lm=float(np.median([x[4] for b in bl for x in b])) or 1; nb=G.pos(E-1)[0]
    for b in range(0,nb+1):
        if not sounding(G.tick(b,0),G.tick(b,G.S)): continue
        L=bl[b%len(bl)]; at_={}
        for s,d,dg,ky,l,c in L:
            t=G.tick(b,s); z=ch_(t+1)
            if t>=E or t<0 or not z or z[4]<.68 or z[5]<2 or dg>=3: continue
            pc=(z[2]+(PT.MAJ if z[3]=='maj' else PT.MIN)[dg])%12; kk=min((pc+12*e for e in range(2,9)),key=lambda x:abs(x-ky))
            if kk in at_.get(s,()): continue
            at_.setdefault(s,set()).add(kk); out.append(dict(t=t,z=max(t+3,min(E,G.tick(b,s+min(d,G.S)))),k=float(kk),c=48,e='fig',a=float(np.clip(l/lm,.6,1.4)),bend=[(t,0.)],vol=[(t,1.)],ch='pad',h=v['h']))
    return out,v
def chordat(self,ch):
    T=[c[0] for c in ch]
    def f(t):
        i=int(np.searchsorted(T,t,'right'))-1; return ch[i] if 0<=i<len(ch) else None
    return f
Grid.chord=chordat
