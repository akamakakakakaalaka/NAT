"""botkeys.py <out> <frames> [mash_until] [right|left]: Start/A mash for menus, then walk right + attack/jump + A for dialogs."""
import sys
out,frames=sys.argv[1],int(sys.argv[2]); mash=int(sys.argv[3]) if len(sys.argv)>3 else 1700
A,B,SEL,START,RIGHT,LEFT,UP,DOWN,R,L=1,2,4,8,0x10,0x20,0x40,0x80,0x100,0x200
with open(out,'w') as o:
    for f in range(frames):
        if f<mash:
            p=f%90; k=START if p<4 else (A if 45<=p<49 else 0)
        else:
            p=f%24
            k=RIGHT
            if p<3: k|=B
            elif 8<=p<10: k|=A
            elif 16<=p<19: k|=B
            if f%1800<3: k=START          # occasional Start (e.g. 'continue' screens); pauses are undone 1800 frames later
            if f%1800 in range(900,903): k=START
        o.write(f'{f} {k:x}\n')
