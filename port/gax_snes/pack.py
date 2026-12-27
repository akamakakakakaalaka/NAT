"""out/<v> -> one zip per game in deliver/zips: <Game>/SPC/*.spc, <Game>/MP3/*.mp3, 'About this set.txt' (more than one zip if it gets too big): pack.py <out dir> [nomp3]"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,json,glob,shutil,re,zipfile,collections,pickle,subprocess,numpy as np; from multiprocessing import Pool
OUT=sys.argv[1]; D='deliver/GAX_SNES'; G=json.load(open('games.json')); IX=json.load(open('snes_index.json')); ST=json.load(open('style.json'))
sys.path[:0]=['work/gm/bin','/home/user/NAT/gax/gm','/home/user/NAT/port/kceo_sf']
nm=lambda i:re.sub(r'\s*\[.*?\]','',IX[int(i)]['name']).strip()
def nice(i):
    n=nm(i); m=re.match(r'(.*?)\s*\((\d{4})',n); t=m[1].strip() if m else n.split('(')[0].strip(); k=re.match(r'(.*?), (The|A|An)\b(.*)$',t); t=k[2]+' '+k[1]+k[3] if k else t; return '%s (%s)'%(t,m[2]) if m else t
KEY=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']; mmss=lambda s:'%d:%02d'%divmod(int(round(s)),60)
LIM=95e6
def mp3(a):
    """once through and a fade"""
    spc,o,title,game,n,sec,once=a; t=sec+3 if once else sec+8
    y=np.frombuffer(subprocess.run(['emu/spc','render',spc,'-','%.2f'%t],capture_output=True).stdout,'<i2').reshape(-1,2).astype(float); k=min(len(y),int(32000*(.5 if once else 8))); y[-k:]*=np.linspace(1,0,k)[:,None]**1.5
    if once:                                            # no long silence after a jingle
        e=np.nonzero(abs(y).max(1)>40)[0]; y=y[:min(len(y),(e[-1] if len(e) else 0)+16000)]
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','32000','-ac','2','-i','-','-q:a','2','-metadata','title='+title,'-metadata','album='+game+' (SNES arrangement)','-metadata','track=%d'%n,o],input=y.astype('<i2').tobytes(),check=True); return len(y)/32000
if os.path.isdir(D): shutil.rmtree(D)
os.makedirs(D); J=[]; ov=[]; tot=0; S=pickle.load(open('snd.pkl','rb'))
for f in sorted(glob.glob(OUT+'/log/*.json')):
    g=os.path.basename(f)[:-5]; R=json.load(open(f)); x=G[g.replace(' (Prototype)','')]; d=D+'/'+g; os.makedirs(d+'/SPC'); P={p['si']:p for p in ST.get(g,[])}; ok=[r for r in R if 'peak' in r]; C=collections.Counter(r['home'] for r in ok); used=collections.Counter()
    for r in ok:
        for h,_ in r['pal'].values():
            for i in [int(r['out'])]*bool(r['out'])+[int(k) for k in x['picks']]:
                if i in S[h]['uses']: used[i]+=1; break
    q=list(P.values()); bpm=[p['bpm'] for p in q if p['sec']>8]; fam=collections.Counter()
    for p in q:
        for k,v in p['fam'].items(): fam[k]+=v*min(p['sec'],120)
    # names: the track's own number if the set has them, otherwise its place in the game
    own=sum(bool(re.match(r'\d{1,3}\b',r['title'])) for r in R)>.7*len(R); NM={}; seen=set(); w=max(2,len(str(len(R))))
    for r in R:
        a=r['title']; n=a if own and re.match(r'\d{1,3}\b',a) else '%0*d %s'%(w,r['i']+1,a); n=n.strip()
        if n.lower() in seen: n='%s (%d)'%(n,r['i']+1)
        seen.add(n.lower()); NM[r['i']]=n
    for r in ok: sp=d+'/SPC/'+NM[r['i']]+'.spc'; shutil.copy('%s/%s/%s'%(OUT,g,r['file']),sp); J.append((sp,d+'/MP3/'+NM[r['i']]+'.mp3',r['title'],g,r['i']+1,r['sec'],r['once']))
    t=sum(fam.values()) or 1; L=[g+' - arranged for the Super Nintendo','='*(len(g)+36),'','Genre:   '+x['genre'],'Setting: '+x['setting'],'Tone:    '+x['tone']]
    if bpm: L.append('Measured: %d tracks, tempo %d-%d BPM (middle %d), %d%% major keys, mostly %s'%(len(ok),min(bpm),max(bpm),np.median(bpm),100*np.mean([p['mode']=='maj' for p in q if p['sec']>8]),', '.join(k for k,v in fam.most_common(4) if v/t>.05)))
    L+=['','Every track is set up as if it came out of one SNES game: only that game\'s own','samples, its drum grooves, bass lines and backing figures, and the levels, panning,','envelopes and echo of one of its real songs. Tune, chords, key and form are the GBA','game\'s own.','','The ten SNES games picked for this set:']+['  %2d. %s'%(k+1,nice(i)) for k,i in enumerate(x['picks'])]+['']+(['Tracks unlike the rest of the game, each with an SNES game of its own (* below):']+['   +  %s  <-  %s'%(nice(r['out']),NM[r['i']]) for r in R if r['out'] and 'peak' in r] if any(r['out'] for r in R) else ['No track stands far enough apart from the others to need an SNES game of its own.'])+['','Tracks, their length, the SNES game each one is set in and the song it is modelled on:','']
    w=max(map(len,NM.values()))
    for r in R:
        if 'peak' not in r: L.append('  %s   (empty in the original game too)'%NM[r['i']]); continue
        p=P.get(r['i'],{}); L.append(' %s%-*s  %5s  %s%s'%('*' if r['out'] else ' ',w,NM[r['i']],mmss(r['sec']),nice(r['home']),', after "%s"'%r['song0'] if r.get('song0') else ''))
    open(d+'/About this set.txt','w').write('\r\n'.join(L)+'\r\n'); ov.append((g,len(ok),x,C,[(r['title'],r['out']) for r in ok if r['out']])); tot+=len(ok)
O=['# GAX games arranged for the Super Nintendo','','%d tracks in %d sets, one folder per game. Every file is a real SPC: 8 voices, 64 KB of sound memory, played by its own sound program. Each track uses only the samples of one SNES game and takes over its grooves, bass lines, backing figures, mix and echo; tune, chords and key stay.'%(tot,len(ov)),'']
for g,n,x,C,X in ov: O+=['## %s (%d)'%(g,n),'%s; %s; %s'%(x['genre'],x['setting'],x['tone']),'SNES sets: '+', '.join(nice(i) for i in x['picks']),('Outlier tracks: '+'; '.join('%s <- %s'%(t,nice(o)) for t,o in X)) if X else 'Outlier tracks: none','']
open(D+'/Overview.md','w').write('\n'.join(O)); Z='deliver/zips'
if os.path.isdir(Z): shutil.rmtree(Z)
os.makedirs(Z); big=0; hrs=0; by=collections.defaultdict(list); [by[j[3]].append(j) for j in J]
with Pool(4) as p:
    for g,*_ in ov:
        if 'nomp3' not in sys.argv: os.makedirs(D+'/'+g+'/MP3'); hrs+=sum(p.map(mp3,by[g],chunksize=2))/3600
        F=sorted(os.path.join(r,f) for r,_,fs in os.walk(D+'/'+g) for f in fs); F.sort(key=lambda q:('/MP3/' in q,q)); parts=[[]]; n=0
        for q in F:
            k=os.path.getsize(q)*(1 if q.endswith('.mp3') else .5)
            if n+k>LIM: parts.append([]); n=0
            parts[-1].append(q); n+=k
        for k,q in enumerate(parts):
            z='%s/%s%s.zip'%(Z,g,' (part %d of %d)'%(k+1,len(parts)) if len(parts)>1 else '')
            with zipfile.ZipFile(z,'w') as h:
                for f in q: h.write(f,os.path.relpath(f,D),zipfile.ZIP_STORED if f.endswith('.mp3') else zipfile.ZIP_DEFLATED,None if f.endswith('.mp3') else 9)
            big=max(big,os.path.getsize(z))
        if os.path.isdir(D+'/'+g+'/MP3'): shutil.rmtree(D+'/'+g+'/MP3')                 # they are in the zip now
print('MP3',round(hrs,1),'hours')
W=glob.glob(Z+'/*.zip'); print(tot,'tracks',len(ov),'games',len(W),'zips',round(sum(map(os.path.getsize,W))/1e6,1),'MB, biggest',round(big/1e6,1))
