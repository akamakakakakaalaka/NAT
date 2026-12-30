; plays a recorded list of sound chip writes. One tick = 133/8000 s (one video frame)
ptr = $00
rp  = $02
cnt = $04
pend = $05
lft = $06
reg = $07
start:  clrp
        mov x,#$ef
        mov sp,x
        mov $f1,#0
        mov y,#0
.dl:    mov a,!dspt+y
        bmi .dd
        mov $f2,a
        inc y
        mov a,!dspt+y
        mov $f3,a
        inc y
        bra .dl
.dd:    mov a,#REFS&255
        mov rp,a
        mov a,#REFS>>8
        mov rp+1,a
        mov a,#0
        mov cnt,a
        mov pend,a
        mov $fa,#133
        mov a,$fd
        mov $f1,#1
;gap<
        mov $fc,#GAP
        mov $f1,#5
;gap>
        mov y,#WARM             ; echo memory is clean before echo writes start
.w0:    mov a,$fd
        beq .w0
        dec y
        bne .w0
        mov $f2,#$6c
        mov $f3,#FLG1
        mov $f2,#$5c
        mov $f3,#0
main:   call !get
        cmp a,#$80
        bcs .wait
        mov reg,a
        call !get
        mov x,reg
        cmp x,#$4c
        beq .kon
        mov $f2,x
        mov $f3,a
        bra main
.kon:   mov reg,a
;gap< at least GAP/64000 s after the last key-on, as in the game
.k0:    mov a,$ff
        beq .k0
;gap>
        mov x,#24               ; key-off has to stay for two samples before it is taken back
.k1:    dec x
        bne .k1
        mov $f2,#$5c
        mov $f3,#0
        mov a,reg
        mov $f2,#$4c
        mov $f3,a
;gap<
        mov $f1,#1
        mov $f1,#5
;gap>
        bra main
.wait:  setc
        sbc a,#$7f
        mov lft,a
.w1:    mov a,pend
        bne .w3
.w2:    mov a,$fd
        beq .w2
        mov pend,a
.w3:    dec pend
        dec lft
        bne .w1
        bra main
get:    mov a,cnt
        bne .g
.n:     mov y,#0
        mov a,[rp]+y
        mov ptr,a
        inc y
        mov a,[rp]+y
        mov ptr+1,a
        inc y
        mov a,[rp]+y
        mov cnt,a
        beq .jump
        mov a,#3
        mov y,#0
        addw ya,rp
        movw rp,ya
        bra .g
.jump:  mov a,ptr
        mov rp,a
        mov a,ptr+1
        mov rp+1,a
        bra .n
.g:     mov y,#0
        mov a,[ptr]+y
        incw ptr
        dec cnt
        ret
