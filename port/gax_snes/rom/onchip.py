"""James Bond Jr. and The Incredible Crash Dummies: the main processor reads the score and sends each note. Here the score goes into the sound chip's memory,
and a short reader (FEED) hands it to the game's own sound program: same program, same samples, same score, now without the main processor."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..']; from asm import asm
READER='''
tick = $e0
left = $e1
ptr  = $e2
fr   = $e4
cmdb = $e5
nine = $e6
init:   mov $fa,#133            ; one video frame = 133.11/8000 s: eight times 133, then 134
        mov nine,#9
        mov a,#SONG&255
        mov ptr,a
        mov a,#SONG>>8
        mov ptr+1,a
        jmp !BACK
feed:   mov a,$fd
        clrc
        adc a,tick
        mov tick,a
        beq .none
        dec tick
        mov $fa,#133
        dec nine
        bne .even
        mov nine,#9
        mov $fa,#134
.even:  call !step
        mov a,#FAST
        beq .none
        mov a,fr
        inc fr
        and a,#FAST-1
        bne .none
        call !step
.none:  ret
step:   mov a,left              ; the same steps as in the game's code
        beq .run
        dec left
        ret
.run:   call !get
        mov cmdb,a
        and a,#$f0
        cmp a,#$20
        beq .wait
        cmp a,#$40
        beq .again
        mov a,cmdb
        call !PLAY
        bra .run
.wait:  call !get
        beq .z
        dec a
.z:     mov left,a
        ret
.again: mov a,#SONG&255
        mov ptr,a
        mov a,#SONG>>8
        mov ptr+1,a
        ret
get:    push y
        mov y,#0
        mov a,[ptr]+y
        incw ptr
        pop y
        cmp a,#0
        ret
'''
u=lambda d,o:int.from_bytes(d[o:o+2],'little')
def blocks(d,o,ram):
    top=0
    while 1:
        n,a=u(d,o),u(d,o+2); o+=4
        if not n: return top
        ram[a:a+n]=d[o:o+n]; o+=n; top=max(top,a+n)
def score(d,o):
    s=o; f=0
    while 1:
        c=d[o]>>4
        if c==1: o+=4
        elif c==2: f+=d[o+1]; o+=2
        elif c==3: o+=2
        elif c==4: return d[s:o+1],f
        else: raise ValueError(hex(d[o]))
CFG={'dum':dict(prog=0x19*0x8000+0x9ebb,table=0x19*0x8000+0x15,base=0x19*0x8000+0x15,hello=0x242,back=0x24b,ctl=((0x261,5),(0x280,1),(0x28a,5)),poll=0x274,loop=0x264,get=0x596,play=0x389),
     'jbj':dict(prog=0xf*0x8000,table=0xe*0x8000,base=0xe*0x8000-0x8000,hello=0x244,back=0x24d,ctl=((0x265,5),(0x287,1),(0x293,5)),poll=0x27a,loop=0x269,get=0x4bc,play=0x387)}
def song(rom,k,i,fast=0):
    """-> 64 KB memory, seconds of one round"""
    c=CFG[k]; ram=bytearray(65536); top=blocks(rom,c['prog'],ram); sc,f=score(rom,c['base']+u(rom,c['table']+2*i)); E=dict(BACK=c['back'],PLAY=c['play'],FAST=fast)
    n=len(asm('SONG = 0\n'+READER,top,E)[0]); code,S=asm('SONG = %d\n'%(top+n)+READER,top,E); ram[top:top+n]=code; ram[top+n:top+n+len(sc)]=sc
    if top+n+len(sc)>0xffc0: raise SystemExit('too big')
    J=lambda a:bytes([0x5f,a&255,a>>8]); ram[c['hello']:c['hello']+3]=J(S['init']); ram[c['get']:c['get']+3]=J(S['get'])
    for a,v in c['ctl']: assert ram[a-1]==0xe8 and ram[a]==v-1; ram[a]=v
    p=c['poll']; ram[p:p+5]=bytes([0x3f,S['feed']&255,S['feed']>>8,0x2f,(c['loop']-p-5)&255]); return bytes(ram),f*(1364*262/21477272.0)/(1+1/fast if fast else 1),top+n+len(sc)
MIDI='''
ptr = $e8
start:  di
        mov x,#$ff
        mov sp,x
        call !$0332             ; the game's own start of the sound program
        mov x,#$29              ; and what its "play" command sets up for part 1
        mov a,#$ee
        mov $00+x,a
        mov a,#$16
        mov $01+x,a
        mov a,#NUM
        mov $02+x,a
        mov a,#$80
        mov $03+x,a
        mov a,#0
        mov $16+x,a
        mov a,#1
        mov $17+x,a
        mov a,#SONG&255
        mov ptr,a
        mov a,#SONG>>8
        mov ptr+1,a
        jmp !$0208
get:    mov y,#0
        mov a,[ptr]+y
        incw ptr
        mov y,a
        mov a,y
        ret
again:  mov a,#LOOP&255
        mov ptr,a
        mov a,#LOOP>>8
        mov ptr+1,a
        jmp !$1789
'''
def california(rom,snap,i,loop=1):
    """California Games II: the sound program is a player for standard MIDI files that gets 128 bytes at a time from the cartridge. Here the whole file is in its memory."""
    ram=bytearray(snap[0x100:0x10100]); e=4*0x8000+8*i; w=[u(rom,e+2*k) for k in range(3)]; b=(w[0]>>8)*0x8000-0x8000; mid=rom[b+w[1]:b+w[2]+(w[2]&1)]; assert mid[:4]==b'MThd'
    p=22                                                                      # where the game goes on after the last note: the first note, past the set-up events
    while mid[p]==0 and mid[p+1]>>4 in(15,11,12): p+=4+mid[p+3] if mid[p+1]>>4==15 else 4 if mid[p+1]>>4==11 else 3
    top=0xbe10; ram[top:]=bytes(65536-top); E=dict(NUM=i); n=len(asm('SONG = 0\nLOOP = 0\n'+MIDI,top,E)[0]); a=top+n; code,S=asm('SONG = %d\nLOOP = %d\n'%(a,a+p)+MIDI,top,E); ram[top:top+n]=code; ram[a:a+len(mid)]=mid
    if a+len(mid)>0xffc0: raise SystemExit('too big')
    J=lambda x:bytes([0x5f,x&255,x>>8]); ram[0x19de]=0x6f; ram[0x1a15:0x1a18]=J(S['get'])
    if loop: ram[0x1809:0x180c]=J(S['again'])
    return bytes(ram),S['start'],a+len(mid),mid
def spc(ram,pc,title,game,artist,sec,fade=10,sp=0xcf,dsp=None):
    f=bytearray(0x10200); f[:33]=b'SNES-SPC700 Sound File Data v0.30'; f[33]=f[34]=26; f[35]=26; f[36]=30; f[0x25:0x27]=pc.to_bytes(2,'little'); f[0x2b]=sp; f[0x100:0x10100]=ram
    if dsp: f[0x10100:0x10180]=dsp
    else: f[0x10100+0x6c]=0xe0; f[0x10100+0x5d]=0xff
    for o,n,v in((0x2e,32,title),(0x4e,32,game),(0xb1,32,artist),(0xa9,3,str(int(min(999,max(1,round(sec)))))),(0xac,5,str(fade*1000))): f[o:o+n]=v.encode('latin1')[:n].ljust(n,b'\0')
    return bytes(f)
