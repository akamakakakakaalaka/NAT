"""Decode a gbs2wav --regs log into per-frame channel states."""
import numpy as np, math, subprocess, os
DT=[('f','<u4'),('c','<u4'),('a','u1'),('v','u1')]
import os as _os
GBS2WAV=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','..','tools','gbs2wav')
def log(gbs,song,frames,path):
    if not os.path.exists(path): subprocess.run([GBS2WAV,'--regs',gbs,path,str(song),str(frames)],check=True)
    return np.fromfile(path,DT)
def hz_sq(fr): return 131072.0/(2048-fr) if fr<2048 else 0
def hz_wave(fr): return 65536.0/(2048-fr) if fr<2048 else 0
def midi(hz): return 69+12*math.log2(hz/440) if hz>0 else None
def frames(r, nframes):
    """per-frame state: list of dicts per channel 0..3 with keys
    freq, trig (bool: triggered this frame), env (NRx2 at last trigger), duty, wvol, wave (bytes), noise (NR43), pan (NR51 bits)"""
    reg=[0]*0x40; wave=bytearray(16)
    out=[]
    idx=0; n=len(r)
    for fr in range(nframes):
        trig=[False]*4; envset=[None]*4
        while idx<n and r['f'][idx]==fr:
            a=int(r['a'][idx]); v=int(r['v'][idx]); reg[a-0x10 if a>=0x10 else a]=v
            off=a-0x10
            if 0x20<=off+0x10<=0x2F: pass
            if a in (0x14,0x19,0x1E,0x23) and v&0x80: trig[{0x14:0,0x19:1,0x1E:2,0x23:3}[a]]=True
            if a in (0x12,0x17,0x21): envset[{0x12:0,0x17:1,0x21:3}[a]]=v
            if 0x30<=a<=0x3F: wave[a-0x30]=v
            reg_abs[a]=v
            idx+=1
        st=[]
        R=reg_abs
        st.append(dict(freq=R[0x13]|(R[0x14]&7)<<8, trig=trig[0], env=R[0x12], duty=R[0x11]>>6, sweep=R[0x10]))
        st.append(dict(freq=R[0x18]|(R[0x19]&7)<<8, trig=trig[1], env=R[0x17], duty=R[0x16]>>6))
        st.append(dict(freq=R[0x1D]|(R[0x1E]&7)<<8, trig=trig[2], wvol=(R[0x1C]>>5)&3, dac=R[0x1A]>>7, wave=bytes(wave)))
        st.append(dict(noise=R[0x22], trig=trig[3], env=R[0x21]))
        out.append(dict(ch=st, pan=R[0x25], mvol=R[0x24]))
    return out
reg_abs=[0]*0x100
