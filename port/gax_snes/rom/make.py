"""SPC sets of four games whose sound chip never holds the whole song: make.py <dir with cg2.bin dum.bin jbj.bin car.bin> <work dir> <out dir>
(emulators: SNSF_BIN = emu/snsf, SPC_BIN = emu/spc). Each SPC keeps the game's own sound program, samples and score; Carmen Sandiego's is a recording of its chip writes."""
import sys,os,subprocess,math,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..',H+'/../snsf']; import songs,onchip,bake as B
from concurrent.futures import ThreadPoolExecutor
FR=1364*262/21477272.0
CG=dict(name='California Games II',rom='cg2',list=[('Title',0),('Pre-Game',6),('Game Success',7),('Game Failure',8),('Hang Gliding',1),('Jet Surfing',5),('Snow Boarding',3),('Body Boarding',4),('Skate Boarding',2),('Game Totals',9)])
D=[('Parking Lot',3),('Boss',7),('Crash Test',4),('Construction Zone',5),('Artillery Range',6),('Junk Kastle',2)]
DU=dict(name='The Incredible Crash Dummies',rom='dum',list=[('Title',9,0),('Intro',8,0)]+[x for n,s in D for x in((n,s,0),(n+' (Fast)',s,2))]+[(n+' (Slightly Fast)',s,4) for n,s in D]+[('Short Loop 1 (extra)',1,0),('Unused (extra)',10,0)])
JB=dict(name='James Bond Jr.',rom='jbj',list=[('Title',0),('Password',1),('Villains',5),('Level 01',11),('Copter',2),('Level 02',3),('Snake Charmer',13),('Stage Clear',6),('Boat Race',7),('Level 03',9),('Ending',12),('Unused 1',8),('Unused 2',10),('Jingle (extra)',4)])
CA=dict(name='Where in Time Is Carmen Sandiego',rom='car',list=[('Title',0x6cf51),('VILE Henchman 1',0x6e219),('VILE Henchman 2',0x6df61),('VILE Henchman 3',0x6e317),('VILE Henchman 4',0x6be1f),('VILE Henchman 5',0x6e059),('Danger 1',0x6dbdd),('Danger 2',0x6bc95),('Danger 3',0x6cdd7),('Danger 4',0x6baa3),('Danger 5',0x6dda7),('Suspect Escaped',0x6cce5),('Suspect Caught',0x6e433)])
def console(rom,w,q,stub,sec):
    t,b=stub; o=w+'/'+q; open(o+'.stub','wb').write(b); open(w+'/none.srm','ab').truncate(1<<17)
    r=subprocess.run([os.environ['SNSF_BIN'],rom,w+'/none.srm','lo',o+'.snap',o+'.ref',str(sec)],env=dict(os.environ,STUB=o+'.stub',HIJACK=str(t),LG=o+'.log'),capture_output=True,text=True)
    if r.returncode: raise SystemExit(q+r.stderr[-200:])
    return o
def tag(f,title,game,sec,fade):
    f=bytearray(f)
    for o,n,v in((0x2e,32,title),(0x4e,32,game),(0x6e,16,''),(0x7e,32,'made from the cartridge'),(0xb1,32,''),(0xa9,3,str(int(round(sec)))),(0xac,5,str(fade))): f[o:o+n]=v.encode('latin1')[:n].ljust(n,b'\0')
    return bytes(f)
def ticks(mid):
    p=22; end=22+int.from_bytes(mid[18:22],'big'); t=0
    while p<end:
        v=0
        while 1:
            b=mid[p]; p+=1; v=v<<7|b&127
            if b<128: break
        t+=v; s=mid[p]; p+=3+mid[p+2] if s==255 else 2 if s>>4 in(12,13) else 3
    return t
def one(a):
    d,w,o,g,i,x=a; f='%s/%s.bin'%(d,g['rom']); rom=open(f,'rb').read(); T='%02d %s'%(i+1,x[0]); once=False
    if g is CG:
        snap=open(w+'/cg2.snap','rb').read(); r,pc,top,mid=onchip.california(rom,snap,x[1]); L=ticks(mid)/snap[0x100+0x1ace+x[1]]/4.526; z=onchip.spc(r,pc,'','','',9,sp=0xff)
    elif g is CA:
        q=console(f,w,'car%02d'%i,songs.carmen(x[1]),132 if i==0 else 12); S,st,F=B.frames(q+'.log',True); z,inf=B.bake(S,st,F,'','','',9,30); top=inf['ram']; L=30.616; once=not inf['loop']
        if once: y=np.fromfile(q+'.ref','<i2').reshape(-1,2); L=(np.nonzero(abs(y).max(1)>40)[0][-1]+1)/32000+.3
    else: r,L,top=onchip.song(rom,g['rom'],x[1],x[2] if len(x)>2 else 0); z=onchip.spc(r,0x200,'','','',9)
    n=max(2,math.ceil(20/L)); p='%s/%s'%(o,g['name']); os.makedirs(p,exist_ok=True); open('%s/%s.spc'%(p,T),'wb').write(tag(z,x[0],g['name'],math.ceil(L) if once else n*L,0 if once else 10000)); return '%-34s %-30s one round %6.2f s%s, memory to %04x'%(g['name'],T,L,' (plays once)' if once else '',top)
if __name__=='__main__':
    d,w,o=sys.argv[1:4]; os.makedirs(w,exist_ok=True); console(d+'/cg2.bin',w,'cg2',songs.california(0),3)
    with ThreadPoolExecutor(3) as p:
        for r in p.map(one,[(d,w,o,g,i,x) for g in(CG,DU,JB,CA) for i,x in enumerate(g['list'])]): print(r,flush=True)
