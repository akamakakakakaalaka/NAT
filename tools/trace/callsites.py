import struct,sys
sys.path.insert(0,'.')
from xref import bl_targets
from capstone import *
mt=Cs(CS_ARCH_ARM, CS_MODE_THUMB)
def r0_before(rom, addr, back=12, base=0x8000000):
    """best-effort: find 'movs r0,#imm' (or mov/adds r0 from imm) in the instructions just before a BL at addr."""
    lo=max(addr-back*2, base)
    ins=list(mt.disasm(rom[lo-base:addr-base], lo))
    for i in reversed(ins):
        if i.mnemonic in ('movs','mov') and i.op_str.startswith('r0, #'):
            return int(i.op_str.split('#')[1],0)
        if i.op_str.startswith('r0,') or i.mnemonic in ('bl','blx','bx','pop','b'):
            return None
    return None
def sites(rom, target):
    out=[]
    for a,t in bl_targets(rom):
        if t==target: out.append((a, r0_before(rom,a)))
    return out
