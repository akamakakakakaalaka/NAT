"""tempocheck.py <rom> <gsfdir> <prefix> <base> <first> <last> [frames] [--mash]: compare in-game vs rip tempo by sequence-address timing."""
import sys,struct,subprocess,glob
rom,gdir,prefix,base,first,last=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4],0),int(sys.argv[5]),int(sys.argv[6])
frames=int(sys.argv[7]) if len(sys.argv)>7 and sys.argv[7].isdigit() else 6000
mash='--mash' in sys.argv
T='/home/user/NAT/tools/gbarun'; W=13*0x74//4
def seq(f,n,o):
    args=[T,f,str(n),'--watch',o,hex(base),str(W)]+(['--mash'] if mash and f.endswith('.gba') else [])
    subprocess.run(args,check=True)
    raw=open(o,'rb').read(); v=struct.unpack('<%dI'%(len(raw)//4),raw)
    return [tuple(v[fr*W+i*0x74//4] for i in range(13)) for fr in range(len(v)//W)]
def firsts(s):
    d={}
    for i,t in enumerate(s):
        for x in t:
            if 0x08000000<=x<0x0a000000: d.setdefault(x,i)
    return d
g=seq(rom,frames,'test/tg.bin'); fg=firsts(g)
best=None
for n in range(first,last+1):
    f=f'{gdir}/{prefix}-{n:04d}.minigsf'
    r=seq(f,1800,'test/tr.bin'); fr=firsts(r)
    c=set(fg)&set(fr)
    if len(c)>20 and (best is None or len(c)>best[0]): best=(len(c),n,fr)
if not best: print('no rip song found in the game run'); sys.exit()
k,n,fr=best
c=sorted(set(fg)&set(fr),key=lambda x:fr[x])
x0,x1=c[0],c[-1]
print(f'song {n}: {k} shared addresses; frames first->last: game {fg[x1]-fg[x0]}  rip {fr[x1]-fr[x0]}')
