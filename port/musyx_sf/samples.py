"""every sample of a game's MusyX project(s): (header offset, length, loop, rate, base key, flags, share of the data that is not blank)"""
import sys,os,struct,glob,zlib,gzip,pickle,re
import numpy as np
def image(d):
    d2=open(glob.glob(glob.escape(d)+'/*.gsflib')[0],'rb').read(); r,c=struct.unpack_from('<II',d2,4); p=zlib.decompress(d2[16+r:16+r+c]); return p[12:12+struct.unpack_from('<I',p,8)[0]]
def projects(b):
    """project headers [0x20, t1, t2, t3, 0, 0, songs, sampledir]"""
    out=[]
    a=np.frombuffer(b[:len(b)//4*4],'<u4')
    for i in np.flatnonzero(a==0x20):
        if i+8>len(a): continue
        h=a[i:i+8]
        if h[4]==0 and h[5]==0 and 0x20<=h[1]<=h[2]<=h[3]<=h[6]<h[7]<0x800000 and i*4+h[7]<len(b): out.append(int(i)*4)
    return out
def directory(b,P):
    o=struct.unpack_from('<I',b,P+28)[0]; out=[]; i=0; first=None
    while P+o+4*i+4<=len(b):
        q=struct.unpack_from('<I',b,P+o+4*i)[0]
        if first is None: first=q
        if q==0xffffffff or q==0 or P+q+16>len(b) or (q<0x20) or i>4000: break
        h=P+q; size,loop=struct.unpack_from('<Ii',b,h); hz,base,flag=struct.unpack_from('<HBB',b,h+8); z=b[h+12:h+16]
        if not (0<size<0x200000 and -1<=loop<=size and 1000<=hz<=48000 and z==b'\0\0\0\0'): break
        x=np.frombuffer(b[h+16:h+16+size],np.int8); out.append((h,size,loop,hz,base,flag,float(np.count_nonzero(x))/size)); i+=1
    return out
if __name__=='__main__':
    for d in sys.argv[1:]:
        b=image(d); P=projects(b)
        print(os.path.basename(d)[:40],'projects',[hex(p) for p in P][:6])
        for p in P[:4]:
            S=directory(b,p); print('   ',hex(p),'samples',len(S),'present',sum(s[6]>.5 for s in S),'part',sum(.02<s[6]<=.5 for s in S),'blank',sum(s[6]<=.02 for s in S),'flags',sorted({s[5] for s in S}))
