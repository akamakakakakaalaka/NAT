import sys, glob, subprocess, numpy as np, librosa
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
per=64; t=np.arange(8192); saw=((t%per)/per*2-1)*0.8
B=hostlib.Bank(); S=W.Song(1,200); S.put(0,0,None,0,15,6)
E=mkins.env_bytes
# A: decay 255->0 over 120 frames, sustain at last point(1), release point 2 at +30 frames
a=B.instrument(mkins.ins_raw(0,(0,8192)),E([(0,255),(120,0),(150,0)],sustain=1),mkins.rows_raw(12),[mkins.to8(saw)])
# B: decay points 255 -> 64 (sustain idx 1) -> release 0 over 30
b=B.instrument(mkins.ins_raw(0,(0,8192)),E([(0,255),(120,64),(150,0)],sustain=1),mkins.rows_raw(12),[mkins.to8(saw)])
# C: no sustain point, envelope decays to 0 at 240
c=B.instrument(mkins.ins_raw(0,(0,8192)),E([(0,255),(240,0)]),mkins.rows_raw(12),[mkins.to8(saw)])
# D: many points (16) exponential
pts=[(int(f),int(255*0.5**(f/30))) for f in np.linspace(0,240,16)]
d=B.instrument(mkins.ins_raw(0,(0,8192)),E(pts),mkins.rows_raw(12),[mkins.to8(saw)])
S.put(0,1,49,a); S.put(0,5,1)       # note-off at frame 24 (before sustain point reached)
S.put(0,41,49,b); S.put(0,45,1)
S.put(0,81,49,c); S.put(0,85,1)
S.put(0,121,49,d); S.put(0,160,1)
S.length=200
hostlib.write_set('set4',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
F=1/59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav','set4/c.minigsf','c4.wav','32768','%.1f'%(200*6*F+1),'0'],check=True)
y,sr=librosa.load('c4.wav',sr=32768); hop=int(sr*F)
e=np.array([np.sqrt(np.mean(y[i:i+hop*3]**2)) for i in range(0,len(y)-hop*3,hop)]); edb=20*np.log10(e+1e-9)
for r0 in (1,41,81,121):
    f0=r0*6; print(r0,' '.join('%.0f'%x for x in edb[f0:f0+234:6]))
