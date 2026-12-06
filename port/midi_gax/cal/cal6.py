import sys, glob, subprocess, struct, numpy as np, librosa
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
x=np.zeros(1200); x[1000:1200]=np.linspace(-0.8,0.8,200)   # silence then one ramp; loop = ramp
B=hostlib.Bank(); S=W.Song(1,40); S.put(0,0,None,0,15,6)
ins=[]
for mode in (0,1,2):
    raw=mkins.ins_raw(0,(1000,1200)); raw[0x1B]=mode
    ins.append(B.instrument(raw,mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(x)]))
for k,i in enumerate(ins): S.put(0,k*10+1,61,i); S.put(0,k*10+9,1)
S.length=40
hostlib.write_set('set6',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
F=6/59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav','set6/c.minigsf','c6.wav','32768','%.1f'%(40*F+1),'0'],check=True)
y,sr=librosa.load('c6.wav',sr=32768)
for k in range(3):
    s=y[int((k*10+2)*F*sr):int((k*10+8)*F*sr)]
    f0,v,p=librosa.pyin(s,fmin=40,fmax=3000,sr=sr,frame_length=4096); g=f0[v]
    print('mode',k,'rms',20*np.log10(np.sqrt(np.mean(s**2))+1e-9), 'pitch', np.median(69+12*np.log2(g/440)) if len(g) else None)
