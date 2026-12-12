# Cut each capture to the Opening: start at music onset, 70 s + 1 s fade (JoshW tag length), save FLAC.
import numpy as np,soundfile as sf,sys,os
D=sys.argv[1]
src=[('01_2001_VBA-family_22kHz_boot','vba/rom_22k.raw',44100,'raw'),
     ('02_2002-2004_VBA1x_44kHz_boot','vba/rom_44k.raw',44100,'raw'),
     ('03_2005-2013_GSF_VBAcore_44kHz','vba/gsf_44k.raw',44100,'raw'),
     ('04_2014-2019_GSF_VBA-Mcore_48kHz','med/gsf_48k.wav',48000,'wav'),
     ('05_2020-2026_GSF_mGBA_48kHz_current_best','out/mgba_48k.wav',48000,'wav'),
     ('x1_mGBA_native_32768Hz','out/mgba_32768.wav',32768,'wav'),
     ('x2_Mednafen_VBA-M_48kHz_boot','med/rom_48k.wav',48000,'wav')]
os.makedirs(f'{D}/final',exist_ok=True)
r,rsr=sf.read(f'{D}/out/ref_opening.wav'); r=r.mean(1); rh=rsr//20; rn=len(r)//rh
REF=np.sqrt((r[:rn*rh].reshape(rn,rh)**2).mean(1))
REFON=0  # sample offset of music start within the matched window (ref starts at its 0.14 s onset)
for name,p,sr,kind in src:
    p=f'{D}/{p}'
    if not os.path.exists(p): print('missing',p); continue
    a=np.fromfile(p,np.int16).reshape(-1,2)/32768 if kind=='raw' else sf.read(p)[0]
    h=sr//20; mo=a.mean(1); n=len(mo)//h
    env=np.sqrt((mo[:n*h].reshape(n,h)**2).mean(1))
    best=max((np.corrcoef(env[l:l+600],REF[:600])[0,1],l) for l in range(0,min(700,n-600)))
    s=max(0,best[1]*h+REFON-int(0.05*sr)); L=70*sr; F=sr
    print('  align corr %.3f at %.2fs'%best[0:1]+(best[1]/20,) if False else '  align corr %.3f at %.2fs'%(best[0],best[1]/20))
    seg=a[s:s+L+F].copy()
    if len(seg)<L+F: print('SHORT',name,len(seg)/sr)
    seg[L:]*=np.linspace(1,0,len(seg)-L)[:,None]
    pk=np.abs(seg).max(); seg*=10**(-1/20)/pk
    sf.write(f'{D}/final/{name}.flac',seg,sr)
    print(name,'onset %.2fs'%(s/sr),'len %.1fs'%(len(seg)/sr),'gain %.1f dB'%(20*np.log10(10**(-1/20)/pk)))
