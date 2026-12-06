import sys, glob, json, subprocess, numpy as np
sys.path[:0]=['..','/home/user/NAT/port/gax_restyle','/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, mkins
H='/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxrom/sets/Herbie - Fully Loaded (USA)'
lib=glob.glob(glob.escape(H)+'/*.gsflib')[0]; mini=sorted(glob.glob(glob.escape(H)+'/*.minigsf'))[0]
per=64; t=np.arange(8192); saw=((t%per)/per*2-1)*0.8
B=hostlib.Bank(); S=W.Song(1,128); S.put(0,0,None,0,15,6)
A=B.instrument(mkins.ins_raw(0,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(saw)])      # looped
Bo=B.instrument(mkins.ins_raw(0,None),mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(saw[:2000])])  # one-shot short
Cs=B.instrument(mkins.ins_raw(0,(0,8192)),mkins.env_bytes([(0,255),(10,128),(40,0)],sustain=1),mkins.rows_raw(12),[mkins.to8(saw)])  # sustain then release
D=B.instrument(mkins.ins_raw(640,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(12),[mkins.to8(saw)])   # pitch +5 semis
E=B.instrument(mkins.ins_raw(0,(0,8192)),mkins.env_bytes([(0,255)]),mkins.rows_raw(24),[mkins.to8(saw)])   # rel +24
S.put(0,1,49,A); S.put(0,13,1); S.put(0,17,61,A); S.put(0,29,1)
S.put(0,33,49,Bo); S.put(0,49,49,Cs); S.put(0,61,1); S.put(0,81,49,D); S.put(0,93,1); S.put(0,97,49,E); S.put(0,109,1)
S.length=128
hostlib.write_set('set',lib,mini,[('c',S,dict(rate=15769,volume=0x100,loop_pattern=0),{'title':'c'},B)],lib_name='cal.gsflib')
subprocess.run(['/home/user/NAT/tools/gsf2wav','set/c.minigsf','c.wav','32768','14','0'],check=True)
