"""SNSF -> ROM image + start SRAM: unp.py file.minisnsf -> (rom, sram, tags)"""
import sys,zlib,struct,os,glob
def one(p,rom=None,sram=None,depth=0):
    b=open(p,'rb').read(); assert b[:3]==b'PSF'; ver=b[3]; r,c,crc=struct.unpack('<III',b[4:16]); res=b[16:16+r]; z=b[16+r:16+r+c]; t=b[16+r+c:]; tags={}
    if t[:5]==b'[TAG]':
        for l in t[5:].decode('latin1').split('\n'):
            k,_,v=l.partition('='); k=k.strip().lower()
            if k: tags[k]=v.strip()
    rom=bytearray(rom or b''); sram=bytearray(sram or b'\xff'*0x20000)
    if '_lib' in tags and depth<8: rom,sram,_=one(os.path.join(os.path.dirname(p),tags['_lib']),rom,sram,depth+1)
    if z:
        d=zlib.decompress(z); off,n=struct.unpack('<II',d[:8]); e=off+n
        if len(rom)<e: rom+=bytes(e-len(rom))
        rom[off:e]=d[8:8+n]
        if depth==0 and '-v' in sys.argv: print('  patch',hex(off),n,d[8:8+min(n,12)].hex())
    i=0
    while i+8<=len(res):
        ty,n=struct.unpack('<II',res[i:i+8]); q=res[i+8:i+8+n]
        if ty==0: o=struct.unpack('<I',q[:4])[0]; sram[o:o+len(q)-4]=q[4:]
        if '-v' in sys.argv: print('  reserved',ty,n,q[:16].hex())
        i+=8+n
    k=2
    while '_lib%d'%k in tags and depth<8: rom,sram,_=one(os.path.join(os.path.dirname(p),tags['_lib%d'%k]),rom,sram,depth+1); k+=1
    return rom,sram,tags
if __name__=='__main__':
    for d in('ww','wolf'):
        F=sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/'+d+'/**/*.*snsf*',recursive=True)); print(d,len(F),[os.path.basename(f) for f in F][-3:])
        for f in F[:3]:
            rom,sr,t=one(f); print(os.path.basename(f),len(rom),t); 
            for h,m in((0x7fc0,'lo'),(0xffc0,'hi')):
                if len(rom)>h+64: print('   ',m,bytes(rom[h:h+21]),'map %02x type %02x size %02x reset %04x nmi %04x irq %04x'%(rom[h+21],rom[h+22],rom[h+23],*[rom[h+0x3c-0+i]|rom[h+0x3d+i]<<8 for i in(0,)],rom[h+0x2a]|rom[h+0x2b]<<8,rom[h+0x2e]|rom[h+0x2f]<<8))
