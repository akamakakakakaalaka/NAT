import sys,os,glob,subprocess,struct,math,json,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from findtracks import find
from psf import load
T='/home/user/NAT/tools/gbarun'
FPS=59.7275
def layout(gdir):
    gsf,addrs,best=find(gdir, 'lay_'+re.sub(r'\W','',gdir)[:8])
    a=[int(x,16) for x in addrs if int(x,16)<0x03007f00]
    d=[y-x for x,y in zip(a,a[1:])]
    stride=0
    for x in d: stride=math.gcd(stride,x)
    if stride<0x40: stride=0x74  # fallback
    base=a[0]
    # walk back while previous slot plausible: just allow 4 slots before
    return base, stride
def prints(gdir, base, stride, slots=16, maxsec=200):
    words=slots*stride//4
    table={}
    for f in sorted(glob.glob(f'gsf/{gdir}/*.minigsf')):
        n=os.path.basename(f)[:-8]
        t=load(f)[3]
        def secs(s):
            v=0
            for x in s.split(':'): v=v*60+float(x)
            return v
        L=min(maxsec, secs(t.get('length','120'))+1)
        out=f'trace/p_{re.sub(r"\W","",gdir)[:10]}_{n}.bin'
        subprocess.run([T,f,str(int(L*FPS)),'--watch',out,hex(base-4*0),str(words)],check=True)
        raw=open(out,'rb').read(); os.remove(out)
        v=struct.unpack('<%dI'%(len(raw)//4),raw)
        seen=set()
        for fr in range(len(v)//words):
            row=v[fr*words:(fr+1)*words]
            for s in range(slots):
                p=row[s*stride//4]
                if 0x08000000<=p<0x0a000000: seen.add(p)
        table[n]=sorted(seen)
    return table
if __name__=='__main__':
    gdir=sys.argv[1]
    base,stride=layout(gdir)
    # extend base backwards by checking a couple slots earlier is unnecessary; take 2 slots margin
    base-=2*stride
    tab=prints(gdir, base, stride)
    json.dump({'base':base,'stride':stride,'songs':tab}, open(f'trace/{re.sub(r"\W","_",gdir)}.prints.json','w'))
    own={}
    for n,s in tab.items():
        for p in s: own.setdefault(p,set()).add(n)
    amb=sum(1 for p in own if len(own[p])>1)
    print(gdir, 'base',hex(base),'stride',hex(stride),'songs',len(tab),'addrs',len(own),'shared',amb, 'empty songs',[n for n,s in tab.items() if not s])
