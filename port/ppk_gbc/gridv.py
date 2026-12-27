import sys,voices,ref,arr,numpy as np
from collections import Counter
NN=['C ','C#','D ','D#','E ','F ','F#','G ','G#','A ','A#','B ']
def view(k,p,w0,nb=2):
    r=voices.load(k,ref.ids(k,p)); ph=(r.loop or 0)%96; a=ph+w0*96; b=a+96*nb; print('=%s:%d end %d tempo %s @%d'%(k,p,r.end,r.tempo[0][1],w0))
    for t in sorted(r.tr):
        N=[n for n in r.tr[t] if a-3<=n.t<b-3 and n.net>1]
        if not N: continue
        g=['..']*((b-a)//6)
        for n in N:
            i=round((n.t-a)/6)
            if 0<=i<len(g) and g[i]=='..': g[i]=NN[round(n.midi)%12].strip().lower()[:2].ljust(1)+str(round(n.midi)//12-1)
        print('%-4s %-6s v%4.1f '%(t,Counter(n.sec for n in N).most_common(1)[0][0][:6],np.median([n.net for n in N]))+' '.join(x.ljust(3).replace('..','.') for x in g))
if __name__=='__main__':
    for q in sys.argv[1:]:
        k,p,w=q.split(':'); view(k,int(p),int(w))
