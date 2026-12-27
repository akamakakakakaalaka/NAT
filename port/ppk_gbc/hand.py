"""hand-read melody tracks (two bars each) and the score of the lead choice on them"""
DEV='''3:1:6 pcm1|3:3:6 pcm0|3:4:3 pcm1|3:13:6 pcm1|3:24:3 pcm0|3:14:3 pcm1|4:2:6 pcm1|4:4:6 pcm1|4:11:5 pcm1|4:16:4 pcm0|4:17:6 pcm0|4:27:5 pcm0|5:9:4 pcm1|6:1:1 pcm2|6:3:4 pcm2|6:4:5 pcm2|6:5:6 pcm2|6:7:5 pcm2|6:11:6 pcm2|6:22:6 pcm3|6:23:4 pcm2|6:24:5 pcm2|6:29:4 pcm2|7:5:6 pcm2|7:13:4 pcm2|7:15:6 pcm1|7:32:2 pcm2|D:2:8 pcm2|D:6:4 pcm2|D:9:4 pcm2|D:10:5 pcm2|D:16:5 pcm2|D:18:6 pcm2|D:22:5 pcm2|D:25:5 pcm2|6:75:2 pcm3'''
TEST='''3:45:12 pcm1|3:40:11 pcm1|3:28:3 pcm3|3:5:1 pcm0|3:41:19 pcm1|4:51:4 pcm1|4:70:2 pcm0,pcm1|5:15:1 pcm0,pcm1|5:8:1 pcm0|5:68:14 pcm0|5:73:1 pcm1|6:57:17 pcm2|6:36:3 pcm2,pcm3|6:42:8 pcm2|6:72:6 pcm2|6:38:23 pcm2|7:63:10 pcm0|7:27:14 pcm2|7:21:1 pcm0|7:50:1 pcm2,pcm3|7:79:1 pcm0|D:19:8 pcm2|D:54:1 pcm2|D:7:2 pcm2|D:28:1 pcm1,pcm2|D:27:5 pcm2'''
def parse(s):
    o=[]
    for x in s.split('|'):
        a,b=x.split(); k,p,w=a.split(':'); o.append((k,int(p),int(w),b.split(',')))
    return o
def extra(S,rep=3):
    """the hand-read bars as extra training songs for the lead choice"""
    import arr,voices,ref,model,hashlib,pickle,os
    f='cache_%s.pkl'%hashlib.md5((S+str(rep)+open(model.__file__).read()+open(voices.__file__).read()).encode()).hexdigest()[:10]
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    out=[]
    for k,p,w0,good in parse(S):
        r=voices.load(k,ref.ids(k,p)); ph=(96-(r.loop or 0)%96)%96; arr.shift(r,ph); r.end+=ph; F,REL,D=model.features(r); s=(ph>0); Y={}; F2={}
        for w in(w0+s,w0+1+s):
            if not any(D[g][w] for g in good if g in D and w<len(D[g])): continue
            for t in D:
                if (w,t) not in F or t[:3]!='pcm': continue
                d=max([0]+[max(REL[w].get((g,t),(0,0))[0],REL[w].get((t,g),(0,0))[0]) for g in good if g!=t]); F2[w,t]=F[w,t]; Y[w,t,'sq2']=(float(t in good or d>.7),5)
        out+=[dict(key=('hand',k,p),r=r,F=F2,REL=REL,D=D,Y=Y)]*rep
    pickle.dump(out,open(f+'.%d'%os.getpid(),'wb')); os.replace(f+'.%d'%os.getpid(),f); return out
def score(S,show=1):
    import arr,voices,ref,model,assign
    ok=tot=0; bad=[]
    for k,p,w0,good in parse(S):
        r=voices.load(k,ref.ids(k,p)); ph=(96-(r.loop or 0)%96)%96; arr.shift(r,ph); r.end+=ph; F,REL,D=model.features(r); F={q:arr.cut(f) for q,f in F.items()}
        L,_,_=assign.assign(r,arr.mdl(None),F,REL,D); s=(ph>0)
        for w in(w0+s,w0+1+s):
            if w>=len(L) or not any(D[g][w] for g in good if g in D): continue
            t=L[w]; d=max([0]+[max(REL[w].get((g,t),(0,0))[0],REL[w].get((t,g),(0,0))[0]) for g in good if t and g!=t]); tot+=1
            if t in good or d>.7: ok+=1
            else: bad.append('%s:%d@%d %s not %s'%(k,p,w,t,'/'.join(good)))
    return ok,tot,bad
if __name__=='__main__':
    for n,s in(('dev',DEV),('test',TEST)): ok,tot,bad=score(s); print(n,'%d of %d windows (%.0f %%)'%(ok,tot,100*ok/tot),bad[:40] if n=='dev' or 1 else '')
