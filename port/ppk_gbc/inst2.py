import pickle,json,bisect
from collections import Counter,defaultdict
import flat,ref
from align2 import fp
from inst import cap,tmap,RT
from concurrent.futures import ProcessPoolExecutor
LB=json.load(open('../kceo/labels.json')); LA=json.load(open('../kceo/labels_auto.json')); LG=json.load(open('../kceo/labels_gm.json'))
A2S={k.rsplit(':',1)[1]+'|'+k.rsplit(':',1)[0]:s for s,v in LA.items() for k in v['keys']}
def one(k):
    d=pickle.load(open(cap(k)[0],'rb')); by={s['song_id']:s for s in d['songs']}
    W=5 if k=='3' else 2.5; vote=defaultdict(Counter); off=defaultdict(Counter); ps=Counter(); chk={}
    for i,s in enumerate(ref.L[k]):
        c=by.get(s['id']); S=ref.gsong(k,i+1)
        if not c or not S: continue
        CN=defaultdict(list)
        for n in c['notes']: CN[(n['kind'],n['ch'] if n['kind']=='pcm' else 0)].append((n['f0'],n['midi'],n.get('wave')))
        # common frame offset
        best=None
        for t,v in S.items():
            N=fp(v)
            if not N: continue
            key=('pcm',int(t[3])) if t[:3]=='pcm' else (t,0)
            X=sorted(CN.get(key,[]),key=lambda x:x[0]); f=tmap(v,RT.get(k,62.45)); fr=[x[0] for x in X]
            if not X: chk[(i+1,t)]=(0,len(N)); continue
            f0s=[f(n.t)*59.7275 for n in N]
            o=Counter(round(x-y) for y in f0s[:6] for x in fr if 0<=x-y<40)
            bo=max(o,key=lambda q:sum(1 for y in f0s if (j:=bisect.bisect_left(fr,y+q-W))<len(fr) and fr[j]<=y+q+W)) if o else 0
            h=0;lim=c['frames']-10; tot=0
            for n,y in zip(N,f0s):
                if y+bo>lim: break
                if t=='noise' or (t[:2] in('sq','wa') and n.vol-n.att<=0): continue
                tot+=1
                j=bisect.bisect_left(fr,y+bo-W)
                if j<len(fr) and fr[j]<=y+bo+W:
                    x=min(X[j:j+3],key=lambda q:abs(q[0]-y-bo))
                    if t[:3]=='pcm':
                        vote[n.inst[:2]][x[2]]+=1; off[n.inst[:2]][round((x[1]-n.pitch-n.det/64)*2)/2]+=1; h+=1
                    elif abs(x[1]-n.pitch-(24 if t=='wave' else 36))<.6: h+=1
            chk[(i+1,t)]=(h,tot)
    out={}
    for q,v in vote.items():
        w,c1=v.most_common(1)[0]; s=A2S.get('%08x|%s'%(w,d['game']))
        o,c2=off[q].most_common(1)[0]
        out['%d:%s'%q]=dict(wave='%08x'%w,share=round(c1/sum(v.values()),2),n=sum(v.values()),sound=s,label=LB.get(s,{}).get('label'),fam=LB.get(s,{}).get('family'),gm=LG.get(s,{}).get('name'),off=o,oshare=round(c2/sum(off[q].values()),2))
    return k,out,chk
if __name__=='__main__':
    R={}
    with ProcessPoolExecutor(3) as ex:
        for k,o,c in ex.map(one,ref.L): R[k]=(o,c)
    pickle.dump(R,open('inst.pkl','wb'))
    for k,(o,c) in R.items():
        cat=defaultdict(lambda:[0,0])
        for (i,t),(h,n) in c.items(): cat[t][0]+=h; cat[t][1]+=n
        print(k,{t:'%.1f%% of %d'%(100*a/max(1,b),b) for t,(a,b) in cat.items()},'instruments',len(o),'unlabelled',[q for q,v in o.items() if not v['label']])
        print('   low tracks',[(i,t,h,n) for (i,t),(h,n) in c.items() if n>8 and h/n<.8][:12])
