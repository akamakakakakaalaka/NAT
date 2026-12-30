"""A small two-pass SPC700 assembler: enough for drv.asm"""
import re
T={}
def d(s):
    for l in s.strip().split('\n'):
        k,v=l.rsplit(' ',1); T[k.strip()]=int(v,16)
d('''mov a,#i E8
mov a,(x) E6
mov a,(x)+ BF
mov a,d E4
mov a,d+x F4
mov a,!w E5
mov a,!w+x F5
mov a,!w+y F6
mov a,[d+x] E7
mov a,[d]+y F7
mov x,#i CD
mov x,d F8
mov x,!w E9
mov y,#i 8D
mov y,d EB
mov y,d+x FB
mov y,!w EC
mov (x)+,a AF
mov d,a C4
mov d+x,a D4
mov !w,a C5
mov !w+x,a D5
mov !w+y,a D6
mov [d]+y,a D7
mov d,x D8
mov !w,x C9
mov d,y CB
mov d+x,y DB
mov !w,y CC
mov a,x 7D
mov a,y DD
mov x,a 5D
mov y,a FD
mov x,sp 9D
mov sp,x BD
mov d,d FA
mov d,#i 8F
adc a,#i 88
adc a,d 84
adc a,d+x 94
adc a,!w 85
adc a,!w+x 95
adc a,!w+y 96
sbc a,#i A8
sbc a,d A4
sbc a,d+x B4
sbc a,!w+x B5
sbc a,!w+y B6
cmp a,#i 68
cmp a,d 64
cmp a,d+x 74
cmp a,!w+x 75
cmp x,#i C8
cmp y,#i AD
and a,#i 28
and a,d 24
and a,!w+x 35
or a,#i 08
or a,d 04
or a,!w+x 15
eor a,#i 48
eor a,d 44
inc a BC
inc d AB
inc d+x BB
inc x 3D
inc y FC
dec a 9C
dec d 8B
dec d+x 9B
dec x 1D
dec y DC
asl a 1C
lsr a 5C
rol a 3C
ror a 7C
asl d 0B
rol d 2B
lsr d 4B
ror d 6B
xcn a 9F
movw ya,d BA
movw d,ya DA
addw ya,d 7A
subw ya,d 9A
incw d 3A
decw d 1A
cmpw ya,d 5A
mul ya CF
bra r 2F
beq r F0
bne r D0
bcs r B0
bcc r 90
bmi r 30
bpl r 10
dbnz d,r 6E
dbnz y,r FE
cbne d,r 2E
jmp !w 5F
jmp [!w+x] 1F
call !w 3F
ret 6F
push a 2D
push x 4D
push y 6D
pop a AE
pop x CE
pop y EE
clrc 60
setc 80
clrp 20
nop 00
di C0
ei A0''')
def asm(src,org,sym=None):
    """-> bytes, symbols. labels 'name:', equates 'name = expr', db/dw, ; comments"""
    L=[]; S=dict(sym or {})
    cur=''
    for l in src.split('\n'):
        l=l.split(';')[0].rstrip(); m=re.match(r'^(\w+):',l)
        if m: cur=m[1]
        l=re.sub(r'(?<![\w.])\.([a-z]\w*)',lambda q:cur+'__'+q[1],l); l=re.sub(r'(\w+)\.([a-z]\w*)',r'\1__\2',l)
        if not l.strip(): continue
        m=re.match(r'^(\w+):\s*(.*)$',l)
        if m: L.append(('label',m[1])); l=m[2]
        if not l.strip(): continue
        m=re.match(r'^\s*(\w+)\s*=\s*(.+)$',l)
        if m: L.append(('equ',m[1],m[2])); continue
        L.append(('op',l.strip()))
    def ev(e,strict):
        e=re.sub(r'\$([0-9a-fA-F]+)',r'0x\1',e)
        try: return int(eval(e,{'__builtins__':{},'lo':lambda x:x&255,'hi':lambda x:x>>8&255},S))
        except NameError:
            if strict: raise
            return 0x1234
    def enc(l,pc,strict):
        op,_,r=l.partition(' '); r=r.strip()
        if op=='db': return bytes(ev(x,strict)&255 for x in r.split(','))
        if op=='dw': return b''.join((ev(x,strict)&0xffff).to_bytes(2,'little') for x in r.split(','))
        args=[a.strip() for a in re.split(r',(?![^()]*\))',r)] if r else []; pat=[]; val=[]
        for i,a in enumerate(args):
            if a in('a','x','y','ya','sp','(x)','(x)+'): pat.append(a); continue
            if a[0]=='#': pat.append('#i'); val.append(('b',a[1:])); continue
            if op in('bra','beq','bne','bcs','bcc','bmi','bpl') or (op in('dbnz','cbne') and i==1): pat.append('r'); val.append(('r',a)); continue
            suf=''; br=a.startswith('[')
            if br:
                m=re.match(r'^\[(!?)([^\]]+?)(\+x)?\](\+y)?$',a); pat.append('['+('!w' if m[1] else 'd')+(m[3] or '')+']'+(m[4] or '')); val.append(('w' if m[1] else 'b',m[2])); continue
            m=re.match(r'^(!?)(.+?)(\+[xy])?$',a); pat.append(('!w' if m[1] else 'd')+(m[3] or '')); val.append(('w' if m[1] else 'b',m[2]))
        k=op+(' '+','.join(pat) if pat else '')
        if k not in T: raise SyntaxError('%s  (%s)'%(l,k))
        if k in('mov d,d','mov d,#i'): val=val[::-1]
        o=bytearray([T[k]]); n=1+sum(2 if t=='w' else 1 for t,_ in val)
        for t,e in val:
            v=ev(e,strict)
            if t=='w': o+=(v&0xffff).to_bytes(2,'little')
            elif t=='b':
                if strict and not -128<=v<=255: raise ValueError('byte %s = %x'%(l,v))
                o.append(v&255)
            else:
                q=v-(pc+n)
                if strict and not -128<=q<=127: raise ValueError('branch too far: '+l)
                o.append(q&255)
        return bytes(o)
    for strict in(False,False,True):
        pc=org; out=bytearray()
        for x in L:
            if x[0]=='label': S[x[1]]=pc
            elif x[0]=='equ': S[x[1]]=ev(x[2],strict)
            else: b=enc(x[1],pc,strict); out+=b; pc+=len(b)
    return bytes(out),S
