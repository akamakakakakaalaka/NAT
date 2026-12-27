import pickle,json,os,numpy as np,snd as SN
S=pickle.load(open('snd.pkl','rb')); my=json.load(open('mylab.json')) if os.path.exists('mylab.json') else {}; n=0; two=0
for h,s in S.items():
    if s['loop']>=0: continue
    x,_=SN.unroll(s['brr'],-1); x=x.astype(float); pk=abs(x).max()
    if len(x)<1500 or pk<1: continue
    t=min(400,len(x)//8); a=abs(x[-t:]).max(); r=np.sqrt((x[-6*t:-t]**2).mean())+1
    if a>7*r and a>.25*pk: my[h]=dict(c=[],bad=1,why='click'); n+=1; continue
    if len(x)>6000:                                   # a second sound after silence
        w=320; e=np.sqrt((x[:len(x)//w*w].reshape(-1,w)**2).mean(1)); m=e.max(); q=np.nonzero(e<.03*m)[0]
        for i in q:
            if i>0 and e[:i].max()>.5*m and i+3<len(e) and e[i:].max()>.3*m: my[h]=dict(c=[],bad=1,why='two sounds'); two+=1; break
K=sorted(S,key=lambda h:S[h]['x']); my[K[6663]]=dict(c=[],bad=1); my[K[7104]]=dict(c=[],bad=1); json.dump(my,open('mylab.json','w')); print(len(S),'click',n,'two',two,K[6663] in my)
