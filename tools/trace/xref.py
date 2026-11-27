import struct
def bl_targets(rom, base=0x8000000):
    """yield (addr, target) for every Thumb BL pair (halfword aligned)."""
    n=len(rom)
    hw=struct.unpack('<%dH'%(n//2), rom[:n//2*2])
    for i in range(len(hw)-1):
        a,b=hw[i],hw[i+1]
        if (a&0xF800)==0xF000 and (b&0xF800)==0xF800:
            off=((a&0x7FF)<<12)|((b&0x7FF)<<1)
            if off&0x400000: off-=0x800000
            yield base+i*2, base+i*2+4+off
def callers(rom, target):
    return [a for a,t in bl_targets(rom) if t==target]
