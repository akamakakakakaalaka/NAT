import sys, glob, subprocess, numpy as np, librosa
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
per=64; t=np.arange(8192); saw=((t%per)/per*2-1)*0.8
tests=[(p,12,49) for p in (0,16,32,64,128,256,-320,1000,2000)]+[(0,12,n) for n in (2,13,25,37,73,85,97,109,120)]+[(0,1,49),(0,100,49)]
B=hostlib.Bank(); S=W.Song(1,len(tests)*8+4); S.put(0,0,None,0,15,6)
for k,(p,rel,n) in enumerate(tests):
    i=B.instrument(mkins.ins_raw(p,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(rel),[mkins.to8(saw)])
    S.put(0,k*8+1,n,i); S.put(0,k*8+7,1)
S.length=len(tests)*8+4
hostlib.write_set('set2',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
F=6/59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav','set2/c.minigsf','c2.wav','32768','%.1f'%(S.length*F+1),'0'],check=True)
y,sr=librosa.load('c2.wav',sr=32768)
for k,(p,rel,n) in enumerate(tests):
    s=y[int((k*8+1.5)*F*sr):int((k*8+6.5)*F*sr)]
    f0,v,pp=librosa.pyin(s,fmin=20,fmax=8000,sr=sr,frame_length=4096); g=f0[v]
    m=float(np.median(69+12*np.log2(g/440))) if len(g) else None
    print(p,rel,n,'sound',None if m is None else round(m,2),'expected(32/semi)',n+rel-72+68+p/32)
