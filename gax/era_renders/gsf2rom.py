# Flatten a minigsf + its gsflib into a plain .gba image (what GSF players load).
import sys,zlib,struct,os
def rd(p):
    b=open(p,'rb').read(); assert b[:3]==b'PSF' and b[3]==0x22
    rs,ps=struct.unpack('<II',b[4:12]); data=zlib.decompress(b[16+rs:16+rs+ps]) if ps else b''
    tags={}
    t=b[16+rs+ps:]
    if t.startswith(b'[TAG]'):
        for l in t[5:].decode('latin1').splitlines():
            if '=' in l: k,v=l.split('=',1); tags[k.strip().lower()]=v.strip()
    return data,tags
def load(p,img):
    d,t=rd(p)
    if '_lib' in t: load(os.path.join(os.path.dirname(p),t['_lib']),img)
    if d:
        entry,off,size=struct.unpack('<III',d[:12]); off&=0x1ffffff
        if len(img)<off+size: img.extend(bytes(off+size-len(img)))
        img[off:off+size]=d[12:12+size]
img=bytearray(); load(sys.argv[1],img); open(sys.argv[2],'wb').write(img); print(len(img))
