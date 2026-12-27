"""share of time in which two channels sit a semitone apart: 69 real GBC songs against the 424 new ones"""
import pickle,numpy as np,flat
def cl(tr,end):
    K=np.full((3,end),-1.)
    for c,N in enumerate(tr):
        for t,l,p in N: K[c,t:min(end,t+l)]=p
    o=[]
    for a,b in((0,1),(0,2),(1,2)):
        m=(K[a]>=0)&(K[b]>=0); d=np.abs(np.round(K[a]-K[b]))[m]%12; o.append(np.isin(d,(1,11)).mean() if m.sum()>=192 else np.nan)
    return o
G=[]
for g,n in((1,29),(2,40)):
    for i in range(n):
        s=flat.gbc_song(g,i); T=[[(e.t,min(e.len,e.gate or e.len),e.pitch+k) for e in (s[c]['notes'] if s.get(c) else []) if e.vol>2] for c,k in(('sq1',36),('sq2',36),('wave',24))]; end=max([v['end'] for v in s.values() if v['end']] or [0])
        if end: G.append(cl(T,end))
M=[]; key=[]
for o in pickle.load(open('arr.pkl','rb')): M.append(cl([[(e.t,min(e.len,e.gate or e.len),e.n+k) for e in o.tr[c] if e.vol>2 or c=='wave'] for c,k in(('sq1',36),('sq2',36),('wave',24))],o.end)); key.append((o.k,o.p))
G=np.array(G); M=np.array(M)
for j,n in enumerate(('squares','sq1-bass','sq2-bass')):
    g=G[:,j][~np.isnan(G[:,j])]; m=M[:,j][~np.isnan(M[:,j])]; print('%-9s GBC p50/75/90/max %s | mine %s'%(n,' '.join('%.0f'%(100*v) for v in np.percentile(g,(50,75,90,100))),' '.join('%.0f'%(100*v) for v in np.percentile(m,(50,75,90,100)))),[(key[i],round(100*M[i,j])) for i in np.argsort(-np.nan_to_num(M[:,j]))[:8]])
