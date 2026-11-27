import sys,glob,struct
from capstone import *
def fulldis(romfile, out, lo=0xc0, hi=None):
    mt=Cs(CS_ARCH_ARM, CS_MODE_THUMB); mt.skipdata=True
    rom=open(romfile,'rb').read(); hi=hi or min(len(rom),0x100000)
    with open(out,'w') as o:
        for i in mt.disasm(rom[lo:hi],0x8000000+lo):
            s='%x %s %s'%(i.address,i.mnemonic,i.op_str)
            if i.mnemonic=='ldr' and '[pc' in i.op_str:
                try:
                    imm=int(i.op_str.split('#')[1].rstrip(']'),16); la=((i.address+4)&~3)+imm
                    if la-0x8000000<len(rom)-4: s+=' ;=%08x'%struct.unpack('<I',rom[la-0x8000000:la-0x7fffffc])[0]
                except Exception: pass
            o.write(s+'\n')
if __name__=='__main__':
    fulldis(sys.argv[1], sys.argv[2], hi=int(sys.argv[3],0) if len(sys.argv)>3 else None)
