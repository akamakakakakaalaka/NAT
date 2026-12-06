import sys, glob, subprocess, numpy as np, librosa
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
per=64; t=np.arange(8192); saw=((t%per)/per*2-1)*0.8
B=hostlib.Bank(); S=W.Song(1,96); S.put(0,0,None,0,15,6)
i=B.instrument(mkins.ins_raw(0,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(saw)])
# block1: note 49 rows 1..; slide up 1,04 for rows 3..6 (4 rows x 6 ticks)
S.put(0,1,49,i)
for r in range(3,7): S.put(0,r,None,0,1,4)
S.put(0,12,1)
# block2: note 61 with slide down 2,08 rows 17..18 speed 6
S.put(0,16,61,i)
for r in range(18,20): S.put(0,r,None,0,2,8)
S.put(0,28,1)
# block3: high note 73, slide up 1,04 rows 33..36  (unit linear in pitch or period?)
S.put(0,32,73,i)
for r in range(34,38): S.put(0,r,None,0,1,4)
S.put(0,44,1)
# block4: tone porta: note 49 then note 53 with 3,10
S.put(0,48,49,i); S.put(0,50,53,i,3,16); S.put(0,60,1)
S.length=64
hostlib.write_set('set3',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
F=1/59.7275; subprocess.run(['/home/user/NAT/tools/gsf2wav','set3/c.minigsf','c3.wav','32768','%.1f'%(64*6*F+1),'0'],check=True)
y,sr=librosa.load('c3.wav',sr=32768)
hop=int(sr*F)  # one frame
f0,v,pp=librosa.pyin(y,fmin=60,fmax=4000,sr=sr,frame_length=2048,hop_length=hop)
m=69+12*np.log2(f0/440)
for r0,r1 in ((1,12),(16,28),(32,44),(48,60)):
    seg=m[r0*6:r1*6]; print(r0, ' '.join('%.2f'%x if x==x else '-' for x in seg[::2]))
