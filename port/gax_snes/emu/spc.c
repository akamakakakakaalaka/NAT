/* SNES sound module: SPC700 CPU, timers and S-DSP, written for this project.
   modes:  spc render <in.spc> <out.raw|-> <seconds> [mute mask]      16-bit stereo, 32000 Hz
           spc log    <in.spc> <out.bin> <seconds>                     key-ons, voice state every 4 ms, echo settings
   log records (little endian, 32 bytes each):
     type 1 key-on : u8 1, voice, srcn, adsr1, adsr2, gain, flags(1 echo 2 noise 4 pitch mod), 0; u32 sample; u16 pitch; s8 vl, vr; u16 start, loop; s8 mvl, mvr; u8 noise clock; pad
     type 2 state  : u8 2, voice, srcn, env (0-127), gain, flags, vl, vr; u32 sample; u16 pitch
     type 3 echo   : u8 3, edl, efb, evl, evr, flg, eon, esa; u32 sample; s8 fir[8] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int8_t s8; typedef int16_t s16;
static u8 ram[65536+16], dsp[128], ipl[64], hiram[64];
static u8 A,X,Y,SP,ctl,dspaddr,in[4],out_[4]; static u16 PC; static int N,V,P,B,H,I,Z,C; static int halted;
static int cyc;                          /* cycles into the current sample (32 per sample) */
static struct { int div,cnt,target,out,on,per; } T[3];
static FILE *lf; static u32 now; static int logging, voll_mute;
static int gauss[512];
/* ---------------- DSP */
typedef struct { int hist[12]; int hp; int pos; u16 addr; int off; int buf[12]; int env,mode,hidden,delay,out; int srcn; int ended; int kon; u16 start,loop; } Voice;
static Voice v[8]; static int noise=-0x4000, counter=0, konlat,koflat,every2, echoptr,echolen; static int firL[8],firR[8],firp; static u8 newkon;
static const u16 rates[32]={0,2048,1536,1280,1024,768,640,512,384,320,256,192,160,128,96,80,64,48,40,32,24,20,16,12,10,8,6,5,4,3,2,1};
static const u16 offs[32]={1,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,0,0};
static int tick(int r){ return r && !((counter+offs[r])%rates[r]); }
static inline int cl16(int x){ return x>32767?32767:x<-32768?-32768:x; }
static void mkgauss(void){ double t[512]; for(int n=0;n<512;n++){ double k=.5+n, s=sin(M_PI*k*1.280/1024), a=(cos(M_PI*k*2.000/1023)-1)*.50, u=(cos(M_PI*k*4.000/1023)-1)*.08; t[511-n]=s*(a+u+1.0)/k; }
  for(int p=0;p<128;p++){ double sum=t[p]+t[p+256]+t[511-p]+t[255-p], sc=2048./sum; gauss[p]=(int)(t[p]*sc+.5); gauss[p+256]=(int)(t[p+256]*sc+.5); gauss[511-p]=(int)(t[511-p]*sc+.5); gauss[255-p]=(int)(t[255-p]*sc+.5); } }
static void brr(Voice*w){ /* decode the next 4 samples into the 12-sample ring */
  u8 hd=ram[w->addr]; int sh=hd>>4, f=(hd>>2)&3; 
  for(int i=0;i<4;i++){ int by=ram[(u16)(w->addr+1+(w->off>>1))]; int n=(w->off&1)?by&15:by>>4; w->off++; if(n>7)n-=16;
    int s= sh<=12? (n<<sh)>>1 : (n<0?-2048:0);
    int p1=w->buf[(w->hp+11)%12], p2=w->buf[(w->hp+10)%12]>>1;
    if(f>=2){ s+=p1; s-=p2; if(f==2){ s+=p2>>4; s+=(p1*-3)>>6; } else { s+=(p1*-13)>>7; s+=(p2*3)>>4; } }
    else if(f==1){ s+=p1>>1; s+=(-p1)>>5; }
    s=cl16(s); w->buf[w->hp]=(s16)(s*2); w->hp=(w->hp+1)%12; } }
static void rec(u8*r){ fwrite(r,1,32,lf); }
static void logecho(void){ u8 r[32]={3,dsp[0x7d]&15,dsp[0x0d],dsp[0x2c],dsp[0x3c],dsp[0x6c],dsp[0x4d],dsp[0x6d]}; memcpy(r+8,&now,4); for(int i=0;i<8;i++) r[12+i]=dsp[i*16+15]; static u8 last[32]; if(memcmp(last,r,8)||memcmp(last+12,r+12,8)){ rec(r); memcpy(last,r,32); } }
static void logkon(int i){ Voice*w=&v[i]; u8*d=dsp+i*16; u8 r[32]={1,i,d[4],d[5],d[6],d[7],(dsp[0x4d]>>i&1)|(dsp[0x3d]>>i&1)<<1|(i?(dsp[0x2d]>>i&1)<<2:0),0}; memcpy(r+8,&now,4); r[12]=d[2];r[13]=d[3]&63;r[14]=d[0];r[15]=d[1]; memcpy(r+16,&w->start,2); memcpy(r+18,&w->loop,2); r[20]=dsp[0x0c]; r[21]=dsp[0x1c]; r[22]=dsp[0x6c]&31; rec(r); }
static void logstate(void){ for(int i=0;i<8;i++) if(v[i].env>0||v[i].kon){ u8*d=dsp+i*16; u8 r[32]={2,i,d[4],(u8)(v[i].env>>4),d[7],(dsp[0x4d]>>i&1)|(dsp[0x3d]>>i&1)<<1,d[0],d[1]}; memcpy(r+8,&now,4); r[12]=d[2]; r[13]=d[3]&63; r[14]=d[5]; r[15]=d[6]; r[16]=v[i].mode; r[17]=v[i].srcn; rec(r); } }
static void envelope(Voice*w,u8*d){ int e=w->env;
  if(w->mode==3){ e-=8; if(e<0)e=0; w->env=e; return; }
  int r,ed=d[6];
  if(d[5]&0x80){ if(w->mode>=1){ e--; e-=e>>8; r=ed&31; if(w->mode==1) r=((d[5]>>3)&14)+16; } else { r=(d[5]&15)*2+1; e+= r<31?32:1024; } }
  else { ed=d[7]; int m=ed>>5; if(m<4){ e=ed*16; r=31; } else { r=ed&31; if(m==4) e-=32; else if(m<6){ e--; e-=e>>8; } else { e+=32; if(m>6 && (unsigned)w->hidden>=0x600) e+=8-32; } } }
  if((e>>8)==(ed>>5) && w->mode==1) w->mode=2;      /* sustain level: ADSR2 bits, or GAIN bits when GAIN is in use */
  w->hidden=e; if((unsigned)e>0x7ff){ e=e<0?0:0x7ff; if(w->mode==0) w->mode=1; }
  if(tick(r)) w->env=e; }
static int outL,outR;
static void dspsample(void){
  every2^=1; if(--counter<0) counter=30720-1;
  int flg=dsp[0x6c]; if(every2){ koflat=dsp[0x5c]; konlat=newkon; newkon=0; }
  if(tick(flg&31)){ int fb=(noise<<13)^(noise<<14); noise=(fb&0x4000)^(noise>>1); }
  int mL=0,mR=0,eL=0,eR=0,prev=0; u8 endx=dsp[0x7c];
  for(int i=0;i<8;i++){ Voice*w=&v[i]; u8*d=dsp+i*16; int bit=1<<i; int pitch=d[2]|(d[3]&63)<<8; if(i&&(dsp[0x2d]&bit)) pitch+=((prev>>5)*pitch)>>10; if(pitch>0x3fff)pitch=0x3fff; if(pitch<0)pitch=0;
    if(w->kon){ if(w->kon==5){ u16 e=(dsp[0x5d]<<8)+d[4]*4; w->start=ram[e]|ram[(u16)(e+1)]<<8; w->loop=ram[(u16)(e+2)]|ram[(u16)(e+3)]<<8; w->addr=w->start; w->off=0; w->hp=0; w->pos=0; endx&=~bit; w->srcn=d[4]; if(logging) logkon(i); }
      w->env=0; w->hidden=0; w->pos=(--w->kon&3)?0x4000:0; pitch=0; }
    int out; { int o=w->pos>>12, fr=(w->pos>>4)&255; int*b=w->buf; int q=(w->hp+o)%12; int s0=b[q],s1=b[(q+1)%12],s2=b[(q+2)%12],s3=b[(q+3)%12];
      out=(gauss[255-fr]*s0)>>11; out+=(gauss[511-fr]*s1)>>11; out+=(gauss[256+fr]*s2)>>11; out=(s16)out; out+=(gauss[fr]*s3)>>11; out=cl16(out)&~1; }
    if(dsp[0x3d]&bit) out=(s16)(noise*2);
    out=((out*w->env)>>11)&~1; w->out=out; d[8]=w->env>>4; d[9]=(u8)(out>>8);
    if((flg&0x80)||((ram[w->addr]&3)==1&&!w->kon)){ w->mode=3; w->env=0; }
    if(every2){ if(koflat&bit) w->mode=3; if(konlat&bit){ w->kon=5; w->mode=0; w->ended=0; } }
    if(!w->kon) envelope(w,d);
    if(!(voll_mute&bit)){ int L=(out*(s8)d[0])>>7, R=(out*(s8)d[1])>>7; mL=cl16(mL+L); mR=cl16(mR+R); if(dsp[0x4d]&bit){ eL=cl16(eL+L); eR=cl16(eR+R); } }
    prev=out;
    /* advance */
    if(w->pos>=0x4000){ brr(w); if(w->off>=16){ if(ram[w->addr]&1){ endx|=bit; if((ram[w->addr]&3)==1) { w->ended=1; w->mode=3; w->env=0; } u16 e=(dsp[0x5d]<<8)+d[4]*4; w->addr=ram[(u16)(e+2)]|ram[(u16)(e+3)]<<8; } else w->addr+=9; w->off=0; } }
    w->pos=(w->pos&0x3fff)+pitch; if(w->pos>0x7fff) w->pos=0x7fff; }
  dsp[0x7c]=endx;
  /* echo */
  u16 ea=(dsp[0x6d]<<8)+echoptr; int l=(s16)(ram[ea]|ram[(u16)(ea+1)]<<8), r=(s16)(ram[(u16)(ea+2)]|ram[(u16)(ea+3)]<<8);
  firp=(firp+1)&7; firL[firp]=l>>1; firR[firp]=r>>1; int sl=0,sr=0; for(int k=0;k<8;k++){ int c=(s8)dsp[k*16+15]; int a=(firL[(firp+1+k)&7]*c)>>6, b=(firR[(firp+1+k)&7]*c)>>6; if(k<7){ sl=(s16)(sl+a); sr=(s16)(sr+b);} else { sl=cl16(sl+a); sr=cl16(sr+b);} } sl&=~1; sr&=~1;
  int oL=cl16(((mL*(s8)dsp[0x0c])>>7)+((sl*(s8)dsp[0x2c])>>7)), oR=cl16(((mR*(s8)dsp[0x1c])>>7)+((sr*(s8)dsp[0x3c])>>7));
  if(flg&0x40) oL=oR=0; outL=oL; outR=oR;
  int fb=(s8)dsp[0x0d]; eL=cl16(eL+((sl*fb)>>7))&~1; eR=cl16(eR+((sr*fb)>>7))&~1;
  if(!(flg&0x20)){ ram[ea]=eL; ram[(u16)(ea+1)]=eL>>8; ram[(u16)(ea+2)]=eR; ram[(u16)(ea+3)]=eR>>8; }
  if(!echoptr) echolen=(dsp[0x7d]&15)*2048; echoptr+=4; if(echoptr>=echolen) echoptr=0; }
/* ---------------- timing and memory */
static FILE*of; static s16 obuf[8192]; static int on_; static long want; static double sumsq;
static void step(int n){ for(int t=0;t<3;t++){ T[t].div+=n; while(T[t].div>=T[t].per){ T[t].div-=T[t].per; if(T[t].on){ if((++T[t].cnt&255)==(T[t].target&255)){ T[t].cnt=0; T[t].out=(T[t].out+1)&15; } } } }
  cyc+=n; while(cyc>=32){ cyc-=32; dspsample(); now++; if(logging&&!(now&127)){ logstate(); logecho(); } if(of){ obuf[on_++]=outL; obuf[on_++]=outR; if(on_==8192){ fwrite(obuf,2,on_,of); on_=0; } } } }
static void (*dsphook)(u8,u8); static u8 rd(u16 a){ step(1); if((a&0xfff0)==0xf0){ switch(a&15){ case 2: return dspaddr; case 3: return dsp[dspaddr&127]; case 4:case 5:case 6:case 7: return in[a&3]; case 8:case 9: return ram[a]; case 13:case 14:case 15:{ int t=(a&15)-13; int o=T[t].out; T[t].out=0; return o; } default: return 0; } } if(a>=0xffc0&&(ctl&0x80)) return ipl[a&63]; return ram[a]; }
static void wr(u16 a,u8 d){ step(1); ram[a]=d; if((a&0xfff0)==0xf0){ switch(a&15){ case 1:{ for(int t=0;t<3;t++){ int o=d>>t&1; if(o&&!T[t].on){ T[t].cnt=0; T[t].out=0; } T[t].on=o; } if(d&0x10) in[0]=in[1]=0; if(d&0x20) in[2]=in[3]=0; ctl=d; } break; case 2: dspaddr=d; break; case 3: if(dspaddr<128){ if(dspaddr==0x7c) dsp[0x7c]=0; else { dsp[dspaddr]=d; if(dspaddr==0x4c) newkon=d; if(dsphook) dsphook(dspaddr,d); } } break; case 4:case 5:case 6:case 7: out_[a&3]=d; break; case 10:case 11:case 12: T[(a&15)-10].target=d; break; } } }
static void idle(void){ step(1); }
#define F() rd(PC++)
#define DP(a) ((u16)((P?0x100:0)|(u8)(a)))
static void nz(int r){ N=(r>>7)&1; Z=!(r&255); }
static u16 F16(void){ u16 l=F(); return l|F()<<8; }
static void push(u8 d){ wr(0x100|SP--,d); } static u8 pop(void){ return rd(0x100|++SP); }
static u8 psw(void){ return N<<7|V<<6|P<<5|B<<4|H<<3|I<<2|Z<<1|C; } static void setp(u8 d){ N=d>>7&1;V=d>>6&1;P=d>>5&1;B=d>>4&1;H=d>>3&1;I=d>>2&1;Z=d>>1&1;C=d&1; }
static u8 alu(int op,u8 a,u8 b){ int r; switch(op){ case 0: a|=b; nz(a); return a; case 1: a&=b; nz(a); return a; case 2: a^=b; nz(a); return a; case 3: r=a-b; C=r>=0; nz(r); return a;
  case 5: b=~b; case 4: r=a+b+C; H=((a^b^r)&16)!=0; V=(~(a^b)&(a^r)&128)!=0; C=r>255; nz(r); return r; } return a; }
static u8 rmw(int op,u8 a){ int c; switch(op){ case 0: C=a>>7; a<<=1; break; case 1: c=a>>7; a=a<<1|C; C=c; break; case 2: C=a&1; a>>=1; break; case 3: c=a&1; a=a>>1|C<<7; C=c; break; case 4: a--; break; case 5: a++; break; } nz(a); return a; }
static void br(int c){ s8 d=F(); if(c){ idle(); idle(); PC+=d; } }
static void cpu(void){ u8 op=F(); int hi=op>>5, lo=op&31; u16 a; u8 t; int r;
  switch(op&15){ case 1: { idle();idle(); a=PC; idle(); push(a>>8); push(a); idle(); a=0xffde -(op>>4)*2; r=rd(a); PC=r|rd(a+1)<<8; return; }
    case 2: { t=F(); a=DP(t); u8 m=rd(a); int b=1<<(op>>5); if(op&16) m&=~b; else m|=b; wr(a,m); return; }
    case 3: { t=F(); u8 m=rd(DP(t)); idle(); int b=(m>>(op>>5))&1; if(op&16) b=!b; br(b); return; } }
  if(hi<6 && (lo==4||lo==5||lo==6||lo==7||lo==8||lo==9||lo==20||lo==21||lo==22||lo==23||lo==24||lo==25)){
    int o=hi; switch(lo){ case 4: A=alu(o,A,rd(DP(F()))); return; case 5: A=alu(o,A,rd(F16())); return; case 6: idle(); A=alu(o,A,rd(DP(X))); return; case 7: t=F(); idle(); a=rd(DP(t+X)); a|=rd(DP(t+X+1))<<8; A=alu(o,A,rd(a)); return; case 8: A=alu(o,A,F()); return;
      case 9: { u8 s=rd(DP(F())); u8 d=F(); u8 q=rd(DP(d)); r=alu(o,q,s); if(o!=3) wr(DP(d),r); else idle(); return; }
      case 20: t=F(); idle(); A=alu(o,A,rd(DP(t+X))); return; case 21: a=F16(); idle(); A=alu(o,A,rd(a+X)); return; case 22: a=F16(); idle(); A=alu(o,A,rd(a+Y)); return; case 23: t=F(); a=rd(DP(t)); a|=rd(DP(t+1))<<8; idle(); A=alu(o,A,rd(a+Y)); return;
      case 24: { u8 s=F(); u8 d=F(); u8 q=rd(DP(d)); r=alu(o,q,s); if(o!=3) wr(DP(d),r); else idle(); return; } case 25: { idle(); u8 s=rd(DP(Y)); u8 q=rd(DP(X)); r=alu(o,q,s); if(o!=3) wr(DP(X),r); else idle(); return; } } }
  if(hi<6 && (lo==11||lo==12||lo==27||lo==28)){ switch(lo){ case 11: a=DP(F()); wr(a,rmw(hi,rd(a))); return; case 12: a=F16(); wr(a,rmw(hi,rd(a))); return; case 27: t=F(); idle(); a=DP(t+X); wr(a,rmw(hi,rd(a))); return; case 28: idle(); A=rmw(hi,A); return; } }
  switch(op){
    case 0x00: idle(); return;
    case 0x10: br(!N); return; case 0x30: br(N); return; case 0x50: br(!V); return; case 0x70: br(V); return; case 0x90: br(!C); return; case 0xB0: br(C); return; case 0xD0: br(!Z); return; case 0xF0: br(Z); return; case 0x2F: br(1); return;
    case 0x20: idle(); P=0; return; case 0x40: idle(); P=1; return; case 0x60: idle(); C=0; return; case 0x80: idle(); C=1; return; case 0xA0: idle();idle(); I=1; return; case 0xC0: idle();idle(); I=0; return; case 0xE0: idle(); V=H=0; return; case 0xED: idle();idle(); C=!C; return;
    case 0x0A: case 0x2A: case 0x4A: case 0x6A: case 0x8A: case 0xAA: case 0xCA: case 0xEA: { a=F16(); int b=a>>13; a&=0x1fff; u8 m=rd(a); int x=(m>>b)&1; switch(op){ case 0x0A: idle(); C|=x; break; case 0x2A: idle(); C|=!x; break; case 0x4A: C&=x; break; case 0x6A: C&=!x; break; case 0x8A: idle(); C^=x; break; case 0xAA: C=x; break; case 0xCA: idle(); wr(a,(m&~(1<<b))|C<<b); break; case 0xEA: wr(a,m^(1<<b)); break; } return; }
    case 0x0E: a=F16(); t=rd(a); nz(A-t); rd(a); wr(a,t|A); return; case 0x4E: a=F16(); t=rd(a); nz(A-t); rd(a); wr(a,t&~A); return;
    case 0x0D: idle(); push(psw()); idle(); return; case 0x2D: idle(); push(A); idle(); return; case 0x4D: idle(); push(X); idle(); return; case 0x6D: idle(); push(Y); idle(); return;
    case 0x8E: idle();idle(); setp(pop()); return; case 0xAE: idle();idle(); A=pop(); return; case 0xCE: idle();idle(); X=pop(); return; case 0xEE: idle();idle(); Y=pop(); return;
    case 0x0F: idle(); push(PC>>8); push(PC); push(psw()); idle(); r=rd(0xffde); PC=r|rd(0xffdf)<<8; B=1; I=0; return;
    case 0x1F: a=F16(); idle(); a+=X; r=rd(a); PC=r|rd(a+1)<<8; return; case 0x5F: PC=F16(); return; case 0x3F: a=F16(); idle(); push(PC>>8); push(PC); idle();idle(); PC=a; return; case 0x4F: t=F(); idle(); push(PC>>8); push(PC); idle(); PC=0xff00|t; return;
    case 0x6F: idle();idle(); r=pop(); PC=r|pop()<<8; return; case 0x7F: idle();idle(); setp(pop()); r=pop(); PC=r|pop()<<8; return;
    case 0x2E: { t=F(); u8 m=rd(DP(t)); idle(); br(A!=m); return; } case 0xDE: { t=F(); idle(); u8 m=rd(DP(t+X)); idle(); br(A!=m); return; } case 0x6E: { a=DP(F()); t=rd(a)-1; wr(a,t); br(t!=0); return; } case 0xFE: idle(); Y--; idle(); br(Y!=0); return;
    case 0x1A: { t=F(); r=rd(DP(t)); r=(r-1); wr(DP(t),r); r=(r&0xff)|((rd(DP(t+1))+(r>>8))&255)<<8; wr(DP(t+1),r>>8); N=r>>15&1; Z=!(r&0xffff); return; }
    case 0x3A: { t=F(); r=rd(DP(t)); r=r+1; wr(DP(t),r); r=(r&0xff)|((rd(DP(t+1))+(r>>8))&255)<<8; wr(DP(t+1),r>>8); N=r>>15&1; Z=!(r&0xffff); return; }
    case 0x5A: { t=F(); r=rd(DP(t)); r|=rd(DP(t+1))<<8; int q=(Y<<8|A)-r; C=q>=0; N=q>>15&1; Z=!(q&0xffff); return; }
    case 0x7A: { t=F(); r=rd(DP(t)); idle(); r|=rd(DP(t+1))<<8; int ya=Y<<8|A; int q=ya+r; C=q>0xffff; H=((ya^r^q)&0x1000)!=0; V=(~(ya^r)&(ya^q)&0x8000)!=0; N=q>>15&1; Z=!(q&0xffff); A=q; Y=q>>8; return; }
    case 0x9A: { t=F(); r=rd(DP(t)); idle(); r|=rd(DP(t+1))<<8; int ya=Y<<8|A; int q=ya-r; C=q>=0; H=!(((ya^r^q)&0x1000)!=0); V=((ya^r)&(ya^q)&0x8000)!=0; N=q>>15&1; Z=!(q&0xffff); A=q; Y=q>>8; return; }
    case 0xBA: t=F(); A=rd(DP(t)); idle(); Y=rd(DP(t+1)); N=Y>>7; Z=!(A|Y); return; case 0xDA: t=F(); rd(DP(t)); wr(DP(t),A); wr(DP(t+1),Y); return;
    case 0x1E: X=alu(3,X,rd(F16())); return; case 0x3E: alu(3,X,rd(DP(F()))); return; case 0x5E: alu(3,Y,rd(F16())); return; case 0x7E: alu(3,Y,rd(DP(F()))); return; case 0xC8: alu(3,X,F()); return; case 0xAD: alu(3,Y,F()); return;
    case 0x1D: idle(); X--; nz(X); return; case 0x3D: idle(); X++; nz(X); return; case 0xDC: idle(); Y--; nz(Y); return; case 0xFC: idle(); Y++; nz(Y); return;
    case 0x5D: idle(); X=A; nz(X); return; case 0x7D: idle(); A=X; nz(A); return; case 0x9D: idle(); X=SP; nz(X); return; case 0xBD: idle(); SP=X; return; case 0xDD: idle(); A=Y; nz(A); return; case 0xFD: idle(); Y=A; nz(Y); return;
    case 0xCF: { for(int i=0;i<8;i++) idle(); r=Y*A; A=r; Y=r>>8; nz(Y); return; }
    case 0x9E: { for(int i=0;i<11;i++) idle(); int ya=Y<<8|A; V=Y>=X; H=(Y&15)>=(X&15); if(Y<(X<<1)){ A=ya/X; Y=ya%X; } else { A=255-(ya-(X<<9))/(256-X); Y=X+(ya-(X<<9))%(256-X); } nz(A); return; }
    case 0x9F: idle();idle();idle();idle(); A=A>>4|A<<4; nz(A); return;
    case 0xDF: idle();idle(); if(C||A>0x99){ A+=0x60; C=1; } if(H||(A&15)>9) A+=6; nz(A); return; case 0xBE: idle();idle(); if(!C||A>0x99){ A-=0x60; C=0; } if(!H||(A&15)>9) A-=6; nz(A); return;
    case 0xEF: case 0xFF: halted=1; idle(); idle(); PC--; return;
    case 0x8F: t=F(); a=DP(F()); rd(a); wr(a,t); return; case 0xFA: t=rd(DP(F())); wr(DP(F()),t); return;
    /* moves */
    case 0xE4: A=rd(DP(F())); nz(A); return; case 0xE5: A=rd(F16()); nz(A); return; case 0xE6: idle(); A=rd(DP(X)); nz(A); return; case 0xE7: t=F(); idle(); a=rd(DP(t+X)); a|=rd(DP(t+X+1))<<8; A=rd(a); nz(A); return; case 0xE8: A=F(); nz(A); return; case 0xE9: X=rd(F16()); nz(X); return; case 0xEB: Y=rd(DP(F())); nz(Y); return; case 0xEC: Y=rd(F16()); nz(Y); return;
    case 0xF4: t=F(); idle(); A=rd(DP(t+X)); nz(A); return; case 0xF5: a=F16(); idle(); A=rd(a+X); nz(A); return; case 0xF6: a=F16(); idle(); A=rd(a+Y); nz(A); return; case 0xF7: t=F(); a=rd(DP(t)); a|=rd(DP(t+1))<<8; idle(); A=rd(a+Y); nz(A); return; case 0xF8: X=rd(DP(F())); nz(X); return; case 0xF9: t=F(); idle(); X=rd(DP(t+Y)); nz(X); return; case 0xFB: t=F(); idle(); Y=rd(DP(t+X)); nz(Y); return;
    case 0xC4: a=DP(F()); rd(a); wr(a,A); return; case 0xC5: a=F16(); rd(a); wr(a,A); return; case 0xC6: idle(); a=DP(X); rd(a); wr(a,A); return; case 0xC7: t=F(); idle(); a=rd(DP(t+X)); a|=rd(DP(t+X+1))<<8; rd(a); wr(a,A); return; case 0xC9: a=F16(); rd(a); wr(a,X); return; case 0xCB: a=DP(F()); rd(a); wr(a,Y); return; case 0xCC: a=F16(); rd(a); wr(a,Y); return;
    case 0xD4: t=F(); idle(); a=DP(t+X); rd(a); wr(a,A); return; case 0xD5: a=F16()+X; idle(); rd(a); wr(a,A); return; case 0xD6: a=F16()+Y; idle(); rd(a); wr(a,A); return; case 0xD7: t=F(); a=rd(DP(t)); a|=rd(DP(t+1))<<8; idle(); a+=Y; rd(a); wr(a,A); return; case 0xD8: a=DP(F()); rd(a); wr(a,X); return; case 0xD9: t=F(); idle(); a=DP(t+Y); rd(a); wr(a,X); return; case 0xDB: t=F(); idle(); a=DP(t+X); rd(a); wr(a,Y); return;
    case 0xCD: X=F(); nz(X); return; case 0x8D: Y=F(); nz(Y); return; case 0xAF: idle(); wr(DP(X),A); idle(); X++; return; case 0xBF: idle(); A=rd(DP(X)); X++; idle(); nz(A); return;
  } fprintf(stderr,"op %02x at %04x\n",op,PC-1); exit(3); }
static int load(const char*f){ static u8 b[70000]; FILE*h=fopen(f,"rb"); if(!h) return 1; int n=fread(b,1,sizeof b,h); fclose(h); if(n<0x10180||memcmp(b,"SNES-SPC700",11)) return 2;
  PC=b[0x25]|b[0x26]<<8; A=b[0x27]; X=b[0x28]; Y=b[0x29]; setp(b[0x2a]); SP=b[0x2b]; memcpy(ram,b+0x100,65536); memcpy(dsp,b+0x10100,128); memcpy(ipl,b+0x101c0,64);
  u8 c=ram[0xf1]; for(int i=0;i<4;i++){ in[i]=ram[0xf4+i]; } dspaddr=ram[0xf2]; ctl=c; for(int t=0;t<3;t++){ T[t].on=c>>t&1; T[t].target=ram[0xfa+t]; T[t].out=ram[0xfd+t]&15; T[t].per=t==2?16:128; }
  /* the key-on register in the file restarts the notes that were sounding */ newkon=dsp[0x4c]; dsp[0x7c]=0; for(int i=0;i<8;i++){ v[i].mode=3; v[i].env=0; } return 0; }
int main(int c,char**a){ if(c<5){ fprintf(stderr,"spc render|log in out seconds [mute]\n"); return 1; } mkgauss(); if(!strcmp(a[1],"gauss")){ for(int i=0;i<512;i++) printf("%03x%c",gauss[i],i%16==15?'\n':' '); return 0; }
  int e=load(a[2]); if(e){ fprintf(stderr,"cannot load %s (%d)\n",a[2],e); return 2; } want=(long)(atof(a[4])*32000); if(c>5) voll_mute=strtol(a[5],0,0);
  if(!strcmp(a[1],"log")){ logging=1; lf=fopen(a[3],"wb"); logecho(); } else of=strcmp(a[3],"-")?fopen(a[3],"wb"):stdout;
  while(now<want&&!halted) cpu(); while(now<want) step(1); if(of){ fwrite(obuf,2,on_,of); fclose(of);} if(lf) fclose(lf); return 0; }
