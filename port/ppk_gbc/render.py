"""FLACs (two loops and a fade; songs that end play once), playlists and zips under 100 MB for every game"""
import sys,os,json,pickle,subprocess,tempfile,zipfile,shutil,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from hw import tick
import os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME={'3':'Power Pro Kun Pocket 3','4':'Power Pro Kun Pocket 4','5':'Power Pro Kun Pocket 5','6':'Power Pro Kun Pocket 6','7':'Power Pro Kun Pocket 7','D':'Pawa Poke Dash'}
FADE=8; RATE=99.9; SR='44100'; LIMIT=96_000_000; OUT='deliver'
def plan(k):
    L=json.load(open('listed.json'))[k]; A=[o for o in pickle.load(open('arr.pkl','rb')) if o.k==k]; q=[]
    for i,o in enumerate(A):
        s=tick(o,2)[-1]/RATE; loop=o.loop is not None; q.append((i+1,L[i]['label'],s+(.15 if loop else 1.6),FADE if loop else .1,loop,s))
    return q
def main(k):
    T=NAME[k]+' (PPKP 1-2 GBC driver arrangement)'; F='%s/%s [FLAC]'%(OUT,T); G='%s/%s [GBS]'%(OUT,T); Q=plan(k)
    for d in(F,G): os.makedirs(d,exist_ok=True)
    def one(q):
        n,lab,s,f,loop,mus=q; o='%s/%02d %s.flac'%(F,n,lab)
        with tempfile.NamedTemporaryFile(suffix='.wav',dir=OUT) as w:
            subprocess.run([ROOT+'/tools/gbs2wav','out_%s.gbs'%k,w.name,str(n),'%.3f'%s,str(f),SR],check=True,capture_output=True)
            subprocess.run(['flac','-8','-s','-f','-o',o,'-T','TITLE='+lab,'-T','ALBUM='+T,'-T','ARTIST=Konami','-T','TRACKNUMBER=%d'%n,'-T','TRACKTOTAL=%d'%len(Q),'-T','COMMENT=Arranged for the sound driver of Power Pro Kun Pocket 1 and 2 (Game Boy Color)',w.name],check=True)
            x,r=sf.read(w.name,always_2d=True)
        db=lambda v:float(20*np.log10(v+1e-9)); m=x[:int(mus*r)]; b=[np.abs(m[i:i+r]).max() for i in range(0,max(1,len(m)-r),r)]
        return dict(k=k,p=n,label=lab,loop=loop,sec=len(x)/r,want=s+f,peak=db(np.abs(x).max()),rms=db(m.std()),end=db(np.abs(x[-r//20:]).max()),quiet=int(sum(v<.004 for v in b)),size=os.path.getsize(o))
    with ThreadPoolExecutor(2) as e: R=list(e.map(one,Q))
    shutil.copy('out_%s.gbs'%k,'%s/%s.gbs'%(G,T)); m=lambda s:'%d:%02d'%divmod(round(s),60)
    open(G+'/!playlist.m3u','w').write('\n'.join('%s.gbs::GBS,%d,%s - Konami - %s,%s,,%d'%(T,q[0]-1,q[1],T,m(q[2]),round(q[3])) for q in Q)+'\n')
    # zips: tracks in order, each part under the limit, with its own playlist
    parts=[[]]; c=0
    for r in R:
        if c+r['size']>LIMIT: parts.append([]); c=0
        parts[-1].append(r); c+=r['size']
    for i,P in enumerate(parts):
        z='%s/%s [FLAC]%s.zip'%(OUT,T,' part %d of %d'%(i+1,len(parts)) if len(parts)>1 else '')
        with zipfile.ZipFile(z,'w',zipfile.ZIP_STORED) as h:
            for r in P: f='%02d %s.flac'%(r['p'],r['label']); h.write(F+'/'+f,f)
            h.writestr('!playlist part %d.m3u'%(i+1) if len(parts)>1 else '!playlist.m3u','\n'.join('%02d %s.flac'%(r['p'],r['label']) for r in P)+'\n')
        assert zipfile.ZipFile(z).testzip() is None and os.path.getsize(z)<100_000_000
        for r in P: os.remove('%s/%02d %s.flac'%(F,r['p'],r['label']))
    os.rmdir(F); json.dump(R,open('render_%s.json'%k,'w'))
    print(k,len(R),'tracks',round(sum(r['sec'] for r in R)/60),'min',len(parts),'zips',round(sum(r['size'] for r in R)/1e6),'MB; wrong length',[r['p'] for r in R if abs(r['sec']-r['want'])>.1],'clipping',[r['p'] for r in R if r['peak']>-.05],'silent',[r['p'] for r in R if r['rms']<-60],'not silent at the end',[r['p'] for r in R if r['end']>-45],flush=True)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for k in sys.argv[1:] or '34567D': main(k)
