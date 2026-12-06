import sys, glob, subprocess, numpy as np, librosa
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
per=64; t=np.arange(8192); saw=((t%per)/per*2-1)*0.8
B=hostlib.Bank(); S=W.Song(1,64); S.put(0,0,None,0,15,6)
a=B.instrument(mkins.ins_raw(0,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(saw)])
S.put(0,1,49,a); S.put(0,3,None,0,11,8); S.put(0,4,None,0,11,8)          # B 08 two rows
S.put(0,9,49,a,12,128); S.put(0,11,None,0,10,8); S.put(0,12,None,0,10,8)  # C80 then A 08
S.put(0,17,49,a,12,255); S.put(0,19,None,0,11,0x40)                       # B 40
S.put(0,25,None,0,15,40); S.put(0,26,49,a); S.put(0,27,1); S.put(0,28,None,0,15,6); S.put(0,29,49,a); S.put(0,31,1)  # speed 40 test
S.length=40
hostlib.write_set('set5',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
F=1/59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav','set5/c.minigsf','c5.wav','32768','%.1f'%(80*6*F+1),'0'],check=True)
y,sr=librosa.load('c5.wav',sr=32768); hop=int(sr*F)
e=np.array([np.sqrt(np.mean(y[i:i+hop]**2)) for i in range(0,len(y)-hop,hop)]); edb=20*np.log10(e+1e-9)
for r0 in (1,9,17):
    f0=r0*6; print(r0,' '.join('%.1f'%x for x in edb[f0:f0+48:2]))
on=np.where(edb>-60)[0]; 
# find onsets after frame 24*6
segs=[]; prev=False
for i,x in enumerate(edb>-60):
    if x and not prev: segs.append(i)
    prev=x
print('onsets(frames)',segs)
