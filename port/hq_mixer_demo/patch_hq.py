# Build an HQ-mixer gsflib from the original: swaps m4a's SoundMainRAM for ipatix's mixer (US Emerald addresses).
import sys,struct,zlib
src,mix,dst=sys.argv[1:4]; FREQ=int(sys.argv[4]) if len(sys.argv)>4 else 0  # m4a FREQ code, e.g. 8 = 26758 Hz
b=open(src,'rb').read(); assert b[:4]==b'PSF\x22'
rs,ps=struct.unpack('<II',b[4:12]); d=zlib.decompress(b[16+rs:16+rs+ps]); tags=b[16+rs+ps:]
entry,off,size=struct.unpack('<III',d[:12]); img=bytearray(d[12:12+size]); base=off&0x1ffffff
m=open(mix,'rb').read() if mix!='-' else b''; assert len(m)<=0xCF4
ROMPOS=0xF00000; NEWBUF=0x03005000
def put32(romoff,old,new):
    o=romoff-base; v=struct.unpack('<I',img[o:o+4])[0]; assert v==old,(hex(romoff),hex(v)); img[o:o+4]=struct.pack('<I',new)
if m: put32(0x2E00F0,0x082DF0E1,0x08000000+ROMPOS+1)          # m4aSoundInit: CpuCopy32 source
if m: put32(0x2E00F4,0x03001AA8,NEWBUF)                         # CpuCopy32 dest (gRfu, unused in the rip)
n=(len(m)+3)//4
if m: put32(0x2E00F8,0x04000200,0x04000000|n) # word count
if m: put32(0x2DF0D0,0x03001AA9,NEWBUF+1)                       # SoundMain: jump target
if FREQ: put32(0x2E0104,0x0094C500,(0x0094C500&~0xF0000)|FREQ<<16)  # m4aSoundMode in m4aSoundInit
if FREQ:  # the rip keeps only the 13379 Hz entry of gPcmSamplesPerVBlankTable; restore the SDK values
    t=0x675B64-base; img[t:t+24]=struct.pack('<12H',96,132,176,224,264,304,352,448,528,608,672,704)
o=ROMPOS-base
if len(img)<o+len(m): img.extend(bytes(o+len(m)-len(img)))
assert not any(img[o:o+len(m)]); img[o:o+len(m)]=m
nd=struct.pack('<III',entry,off,len(img))+img; c=zlib.compress(nd,9)
open(dst,'wb').write(b'PSF\x22'+struct.pack('<III',0,len(c),zlib.crc32(c))+c+tags)
print('ok',hex(len(img)),n)
