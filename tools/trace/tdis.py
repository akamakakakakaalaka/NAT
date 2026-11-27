from capstone import *
import struct,sys
mt=Cs(CS_ARCH_ARM, CS_MODE_THUMB); mt.detail=False
def dis(rom,a,n,base=0x8000000):
    out=[]
    for i in mt.disasm(rom[a-base:a-base+n],a):
        s='  %x %s %s'%(i.address,i.mnemonic,i.op_str)
        if i.mnemonic=='ldr' and '[pc' in i.op_str:
            imm=int(i.op_str.split('#')[1].rstrip(']'),16); la=((i.address+4)&~3)+imm
            if 0<=la-base<len(rom)-4: s+='   ; =%08x'%struct.unpack('<I',rom[la-base:la-base+4])[0]
        out.append(s)
    return '\n'.join(out)
