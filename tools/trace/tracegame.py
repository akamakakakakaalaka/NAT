"""usage: tracegame.py <gsfdir> <frames> <tag> [--keys file] [--poke F A V]... [--shots]"""
import sys,os,glob,subprocess,struct,json,re,collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gamemap import G
T='/home/user/NAT/tools/gbarun'
def run(gdir, frames, tag, extra, shots=True, shot_delay=100):
    P=json.load(open(f'trace/{re.sub(r"\W","_",gdir)}.prints.json'))
    base,stride=P['base'],P['stride']; slots=16; words=slots*stride//4
    own={}
    for n,s in P['songs'].items():
        for p in s: own.setdefault(p,set()).add(n)
    rom=glob.glob('roms/'+G[gdir])[0]
    out=f'trace/{tag}.bin'
    subprocess.run([T,rom,str(frames),'--watch',out,hex(base),str(words)]+extra,check=True)
    raw=open(out,'rb').read(); v=struct.unpack('<%dI'%(len(raw)//4),raw)
    timeline=[]; cur=None
    for fr in range(len(v)//words):
        row=v[fr*words:(fr+1)*words]
        votes=collections.Counter()
        for s in range(slots):
            p=row[s*stride//4]
            if p in own and len(own[p])==1: votes[next(iter(own[p]))]+=1
        song=votes.most_common(1)[0][0] if votes else None
        if song!=cur:
            timeline.append((fr,song)); cur=song
    # collapse flicker (<10 frames)
    clean=[]
    for i,(fr,s) in enumerate(timeline):
        nxt=timeline[i+1][0] if i+1<len(timeline) else len(v)//words
        if nxt-fr>=10: 
            if not clean or clean[-1][1]!=s: clean.append((fr,s))
    if shots:
        args=[T,rom,str(frames)]+extra
        for fr,s in clean:
            if s is not None and fr+shot_delay<frames: args+=['--shot',str(fr+shot_delay),f'trace/{tag}_s{re.sub(r"\\W","",str(s))[-12:]}']
        subprocess.run(args,check=True)
    return clean
if __name__=='__main__':
    gdir,frames,tag=sys.argv[1],int(sys.argv[2]),sys.argv[3]
    extra=sys.argv[4:]
    tl=run(gdir,frames,tag,extra)
    for fr,s in tl: print(f'{fr:6d} {fr/59.7275:7.1f}s song {s}')
