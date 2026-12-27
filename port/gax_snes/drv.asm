; SNES music driver. One tick = 1/59.70 s (timer 0). X = voice 0-7, voice bits in "bit".
; zero page
pend = $00          ; ticks still to play
konm = $01
kofm = $02
bit  = $03
sp0  = $04          ; stream pointer (word)
t0   = $06
t1   = $07
t2   = $08
t3   = $09
vreg = $0a          ; DSP address of the voice (x*16)
eon  = $0b
warm = $0c          ; ticks until echo writes start
t4   = $0d
ptrl = $10
ptrh = $18
wait = $20
key  = $28          ; note pitch, 1/256 semitone (word)
keyh = $30
bndl = $38          ; bend, signed 8.8 semitones
bndh = $40
bdl  = $48          ; bend change per tick
bdh  = $50
bcnt = $58
vll  = $60          ; left volume 8.8
vlh  = $68
vrl  = $70
vrh  = $78
dlh  = $80
drh  = $88
vcnt = $90
ins  = $98
vdel = $a0          ; vibrato: delay left, phase, rate, depth
vph  = $a8
vrat = $b0
vdep = $b8
tunl = $c0
tunh = $c8
retl = $d0
reth = $d8
cnt  = $e0
vdl0 = $e8          ; vibrato delay to reload
dll  = $0100
drl  = $0108
subl = $0110
subh = $0118
adsa = $0120
adsb = $0128
; set by the builder: HEAD (voice start pointers), INST (8 bytes each), ECHO settings
start:  clrp
        mov x,#$ef
        mov sp,x
        mov a,#0
        mov x,#0
.z:     mov (x)+,a
        cmp x,#$f0
        bne .z
        mov y,#0
.dl:    mov a,!dspt+y          ; initial DSP registers: address, value
        bmi .dd
        mov $f2,a
        inc y
        mov a,!dspt+y
        mov $f3,a
        inc y
        bra .dl
.dd:    mov x,#0
.vi:    mov a,x
        asl a
        mov y,a
        mov a,!HEAD+y
        mov ptrl+x,a
        mov a,!HEAD+1+y
        mov ptrh+x,a
        mov a,#1
        mov wait+x,a
        inc x
        cmp x,#8
        bne .vi
        mov warm,#WARM
        mov eon,#EON0
        mov $fa,#134
        mov $f1,#1
main:   mov a,$fd
        beq main
        mov pend,a
.tk:    call !tick
        dbnz pend,.tk
        bra main
tick:   mov konm,#0
        mov kofm,#0
        mov x,#0
        mov bit,#1
.v:     dec wait+x
        bne .n
        call !parse
.n:     inc x
        asl bit
        bcc .v
        mov $f2,#$5c           ; key off
        mov $f3,kofm
        mov x,#0
        mov bit,#1
.u:     mov a,konm             ; sounding voices first
        and a,bit
        bne .un
        call !update
.un:    inc x
        asl bit
        bcc .u
        mov a,konm
        beq .ek
        mov x,#0
        mov bit,#1
.w:     mov a,konm
        and a,bit
        beq .wn
        call !newnote
        call !update
.wn:    inc x
        asl bit
        bcc .w
.ek:    mov $f2,#$4d
        mov $f3,eon
        mov $f2,#$5c
        mov $f3,#0
        mov $f2,#$4c
        mov $f3,konm
        mov a,warm
        beq .r
        dec warm
        bne .r
        mov $f2,#$6c
        mov $f3,#FLG1
        mov $f2,#$2c
        mov $f3,#EVL
        mov $f2,#$3c
        mov $f3,#EVR
.r:     ret
; --- read commands until a wait
parse:  mov a,ptrl+x
        mov sp0,a
        mov a,ptrh+x
        mov sp0+1,a
.next:  mov y,#0
        mov a,[sp0]+y
        incw sp0
        cmp a,#$a0
        bcs .wt
        cmp a,#$60
        bcs .cmd
        call !setkey           ; 00-5f: note on
        mov a,#0
        mov bndl+x,a
        mov bndh+x,a
        mov bcnt+x,a
        mov vph+x,a
        mov a,vdl0+x
        mov vdel+x,a
        mov a,konm
        or a,bit
        mov konm,a
        mov a,kofm
        or a,bit
        mov kofm,a
        bra .next
.wt:    setc                   ; a0-ff: wait 1-96 ticks
        sbc a,#$9f
        mov wait+x,a
        mov a,sp0
        mov ptrl+x,a
        mov a,sp0+1
        mov ptrh+x,a
        ret
.cmd:   mov t2,x
        asl a
        and a,#$1f
        mov x,a
        jmp [!cmds+x]
cmds:   dw c_ins,c_vol,c_off,c_vsl,c_bnd,c_bsl,c_call,c_ret,c_jmp,c_vib,c_leg,c_ads,c_echo
get:    mov y,#0
        mov a,[sp0]+y
        incw sp0
        ret
c_ins:  mov x,t2               ; 60 i
        call !get
        mov ins+x,a
        call !iptr
        mov a,!INST+3+y
        mov tunl+x,a
        mov a,!INST+4+y
        mov tunh+x,a
        mov a,!INST+5+y
        mov vdl0+x,a
        mov a,!INST+6+y
        mov vrat+x,a
        mov a,!INST+7+y
        mov vdep+x,a
        mov a,!INST+1+y
        mov !adsa+x,a
        mov a,!INST+2+y
        mov !adsb+x,a
        jmp !parse.next
c_vol:  mov x,t2               ; 61 l r
        call !get
        mov vlh+x,a
        call !get
        mov vrh+x,a
        mov a,#0
        mov vcnt+x,a
        mov vll+x,a
        mov vrl+x,a
        jmp !parse.next
c_off:  mov x,t2               ; 62
        mov a,kofm
        or a,bit
        mov kofm,a
        jmp !parse.next
c_vsl:  mov x,t2               ; 63 n dl dl dr dr
        call !get
        mov vcnt+x,a
        call !get
        mov !dll+x,a
        call !get
        mov dlh+x,a
        call !get
        mov !drl+x,a
        call !get
        mov drh+x,a
        jmp !parse.next
c_bnd:  mov x,t2               ; 64 lo hi
        call !get
        mov bndl+x,a
        call !get
        mov bndh+x,a
        mov a,#0
        mov bcnt+x,a
        jmp !parse.next
c_bsl:  mov x,t2               ; 65 n lo hi
        call !get
        mov bcnt+x,a
        call !get
        mov bdl+x,a
        call !get
        mov bdh+x,a
        jmp !parse.next
c_call: mov x,t2               ; 66 lo hi n
        call !get
        mov !subl+x,a
        call !get
        mov !subh+x,a
        call !get
        mov cnt+x,a
        mov a,sp0
        mov retl+x,a
        mov a,sp0+1
        mov reth+x,a
.go:    mov a,!subl+x
        mov sp0,a
        mov a,!subh+x
        mov sp0+1,a
        jmp !parse.next
c_ret:  mov x,t2               ; 67
        dec cnt+x
        bne c_call.go
        mov a,retl+x
        mov sp0,a
        mov a,reth+x
        mov sp0+1,a
        jmp !parse.next
c_jmp:  mov x,t2               ; 68 lo hi
        call !get
        mov t0,a
        call !get
        mov sp0+1,a
        mov a,t0
        mov sp0,a
        jmp !parse.next
c_vib:  mov x,t2               ; 69 delay rate depth
        call !get
        mov vdl0+x,a
        call !get
        mov vrat+x,a
        call !get
        mov vdep+x,a
        jmp !parse.next
c_leg:  mov x,t2               ; 6a key: change pitch without a new key-on
        call !get
        call !setkey
        jmp !parse.next
c_ads:  mov x,t2               ; 6b a b
        call !get
        mov !adsa+x,a
        call !get
        mov !adsb+x,a
        jmp !parse.next
c_echo: mov x,t2               ; 6c 0/1
        call !get
        beq .no
        mov a,eon
        or a,bit
        mov eon,a
        jmp !parse.next
.no:    mov a,bit
        eor a,#$ff
        and a,eon
        mov eon,a
        jmp !parse.next
setkey: clrc                   ; a = key: pitch = key*256 + tuning
        adc a,tunh+x
        mov keyh+x,a
        mov a,tunl+x
        mov key+x,a
        ret
iptr:   mov a,ins+x            ; y = instrument * 8
        asl a
        asl a
        asl a
        mov y,a
        ret
; --- a keyed voice: sample and envelope
newnote: mov a,x
        xcn a
        or a,#4
        mov t0,a
        call !iptr
        mov a,!INST+y
        mov $f2,t0
        mov $f3,a
        inc t0
        mov a,!adsa+x
        mov $f2,t0
        mov $f3,a
        inc t0
        mov a,!adsb+x
        mov $f2,t0
        mov $f3,a
        inc t0
        mov $f2,t0
        mov $f3,a              ; GAIN: used when ADSR is off
        ret
; --- volume slide, bend, vibrato, pitch
update: mov a,x
        xcn a
        mov vreg,a
        mov a,vcnt+x
        beq .vs
        dec vcnt+x
        clrc
        mov a,vll+x
        adc a,!dll+x
        mov vll+x,a
        mov a,vlh+x
        adc a,dlh+x
        mov vlh+x,a
        clrc
        mov a,vrl+x
        adc a,!drl+x
        mov vrl+x,a
        mov a,vrh+x
        adc a,drh+x
        mov vrh+x,a
.vs:    mov $f2,vreg
        mov a,vlh+x
        mov $f3,a
        inc vreg
        mov $f2,vreg
        mov a,vrh+x
        mov $f3,a
        inc vreg
        mov a,bcnt+x
        beq .bs
        dec bcnt+x
        clrc
        mov a,bndl+x
        adc a,bdl+x
        mov bndl+x,a
        mov a,bndh+x
        adc a,bdh+x
        mov bndh+x,a
.bs:    mov a,bndl+x
        mov t0,a
        mov a,bndh+x
        mov t1,a
        mov a,key+x
        mov y,keyh+x
        addw ya,t0
        movw t0,ya             ; t0 = pitch
        mov a,vdep+x
        beq .p
        mov a,vdel+x
        beq .vb
        dec vdel+x
        bra .p
.vb:    clrc
        mov a,vph+x
        adc a,vrat+x
        mov vph+x,a
        lsr a
        lsr a
        mov y,a
        mov a,!sine+y
        bmi .neg
        mov y,a
        mov a,vdep+x
        mul ya
        mov a,y                ; sine(0-127) * depth / 256 -> up to half the depth byte
        mov y,#0
        addw ya,t0
        movw t0,ya
        bra .p
.neg:   eor a,#$ff
        mov y,a
        mov a,vdep+x
        mul ya
        mov t2,y
        mov t3,#0
        movw ya,t0
        subw ya,t2
        movw t0,ya
; pitch: t1 = semitone, t0 = fraction -> 14-bit DSP pitch
.p:     mov a,t1
        cmp a,#132
        bcc .ok
        mov a,#131
        mov t0,#255
.ok:    mov y,#0
        mov t3,#10
.o:     cmp a,#12
        bcc .od
        setc
        sbc a,#12
        dec t3
        bra .o
.od:    asl a
        mov t4,a
        mov y,a
        mov a,!dtab+1+y        ; step to the next semitone * fraction / 256
        push a
        mov a,!dtab+y
        mov y,t0
        mul ya
        mov t1,y
        pop a
        mov y,t0
        mul ya
        clrc
        adc a,t1
        mov t0,a
        mov a,y
        adc a,#0
        mov t1,a
        mov y,t4
        clrc
        mov a,!ptab+y
        adc a,t0
        mov t0,a
        mov a,!ptab+1+y
        adc a,t1
        mov t1,a
        mov a,t3
        beq .wr
.sh:    lsr t1
        ror t0
        dec a
        bne .sh
        bcc .wr                ; round
        inc t0
        bne .wr
        inc t1
.wr:    mov $f2,vreg
        mov $f3,t0
        inc vreg
        mov $f2,vreg
        mov $f3,t1
        ret
