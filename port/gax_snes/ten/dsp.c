/* The SNES sound chip (S-DSP) driven directly: eight voices, gaussian reading, hardware envelopes, echo with its eight-tap filter.
   Written for this project after ../emu/spc.c; samples come decoded (16 bit, loop start or -1).
   render(pcm, off, len, loop, ev, nev, n, mvol, echo, mask, out): ev = rows of five int32: time in samples, voice, op, a, b
   op 0 key on (a sample)  1 pitch (a)  2 volume (a left, b right)  3 ADSR (a = adsr1 | adsr2<<8)  4 GAIN (a)  5 key off  6 echo (a on/off)
   echo = edl, feedback, volume left, volume right, fir[8] */
#include <stdint.h>
#include <string.h>
#include <math.h>
typedef int16_t s16; typedef int32_t i32;
static int G[512], ok = 0;
static const uint16_t rates[32]={0,2048,1536,1280,1024,768,640,512,384,320,256,192,160,128,96,80,64,48,40,32,24,20,16,12,10,8,6,5,4,3,2,1};
static const uint16_t offs[32]={1,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,536,0,1040,0,0};
static void mk(void){ double t[512]; for(int n=0;n<512;n++){ double k=.5+n, s=sin(M_PI*k*1.280/1024), a=(cos(M_PI*k*2.000/1023)-1)*.50, u=(cos(M_PI*k*4.000/1023)-1)*.08; t[511-n]=s*(a+u+1.0)/k; }
  for(int p=0;p<128;p++){ double sum=t[p]+t[p+256]+t[511-p]+t[255-p], sc=2048./sum; G[p]=(int)(t[p]*sc+.5); G[p+256]=(int)(t[p+256]*sc+.5); G[511-p]=(int)(t[511-p]*sc+.5); G[255-p]=(int)(t[255-p]*sc+.5); } ok=1; }
static inline int cl(int x){ return x>32767?32767:x<-32768?-32768:x; }
typedef struct { int smp, on, delay, env, hidden, mode, a1, a2, gain, vl, vr, pitch, echo; int64_t pos; } V;
static void envelope(V*w, int counter){
  int e=w->env, r, ed=w->a2;
  if(w->mode==3){ e-=8; w->env=e<0?0:e; return; }
  if(w->a1&0x80){ if(w->mode>=1){ e--; e-=e>>8; r=ed&31; if(w->mode==1) r=((w->a1>>3)&14)+16; } else { r=(w->a1&15)*2+1; e+= r<31?32:1024; } }
  else { ed=w->gain; int m=ed>>5; if(m<4){ e=ed*16; r=31; } else { r=ed&31; if(m==4) e-=32; else if(m<6){ e--; e-=e>>8; } else { e+=32; if(m>6 && (unsigned)w->hidden>=0x600) e+=8-32; } } }
  if((e>>8)==(ed>>5) && w->mode==1) w->mode=2;
  w->hidden=e; if((unsigned)e>0x7ff){ e=e<0?0:0x7ff; if(w->mode==0) w->mode=1; }
  if(r && !((counter+offs[r])%rates[r])) w->env=e; }
int render(const s16*pcm, const i32*off, const i32*len, const i32*loop, const i32*ev, int nev, int n, int mvol, const i32*ec, int mask, s16*out, float*lev){
  if(!ok) mk(); V v[8]; memset(v,0,sizeof v); for(int i=0;i<8;i++){ v[i].smp=-1; v[i].mode=3; }
  static s16 eb[16*512*2]; memset(eb,0,sizeof eb); int el=ec[0]*512, ep=0, fL[8]={0}, fR[8]={0}, fp=0, k=0, counter=0, clip=0;
  for(int t=0;t<n;t++){
    while(k<nev && ev[k*5]<=t){ const i32*e=ev+k*5; V*w=&v[e[1]&7]; k++;
      switch(e[2]){ case 0: w->smp=e[3]; w->on=1; w->delay=5; w->env=0; w->hidden=0; w->mode=0; w->pos=0; break; case 1: w->pitch=e[3]<0?0:e[3]>0x3fff?0x3fff:e[3]; break; case 2: w->vl=e[3]; w->vr=e[4]; break;
        case 3: w->a1=e[3]&255; w->a2=e[3]>>8&255; break; case 4: w->gain=e[3]; w->a1=0; if(w->mode==0&&w->env>0) w->mode=1; break; case 5: w->mode=3; break; case 6: w->echo=e[3]; break; } }
    if(--counter<0) counter=30719;
    int mL=0,mR=0,eL=0,eR=0;
    for(int i=0;i<8;i++){ V*w=&v[i]; if(!w->on) continue; if(w->delay){ w->delay--; continue; }
      const s16*x=pcm+off[w->smp]; int L=len[w->smp], ls=loop[w->smp]; int64_t p=w->pos>>12; int fr=(w->pos>>4)&255, s[4];
      for(int j=0;j<4;j++){ int64_t q=p+j; if(q>=L) q= ls>=0 ? ls+(q-ls)%(L-ls) : -1; s[j]= q<0?0:x[q]; }
      int o=(G[255-fr]*s[0])>>11; o+=(G[511-fr]*s[1])>>11; o+=(G[256+fr]*s[2])>>11; o=(s16)o; o+=(G[fr]*s[3])>>11; o=cl(o)&~1;
      o=((o*w->env)>>11)&~1; if(lev && !(t&127)) lev[(t>>7)*8+i]=w->env/2047.f;
      if(p>=L && ls<0){ w->mode=3; w->env=0; w->on=0; }
      envelope(w,counter); if(w->mode==3 && w->env<=0) w->on=0; w->pos+=w->pitch;
      if(mask>>i&1){ int l=(o*w->vl)>>7, r=(o*w->vr)>>7; mL=cl(mL+l); mR=cl(mR+r); if(w->echo){ eL=cl(eL+l); eR=cl(eR+r); } } }
    int sl=0,sr=0;
    if(el){ fp=(fp+1)&7; fL[fp]=eb[ep*2]>>1; fR[fp]=eb[ep*2+1]>>1; for(int q=0;q<8;q++){ int c=ec[4+q]; int a=(fL[(fp+1+q)&7]*c)>>6, b=(fR[(fp+1+q)&7]*c)>>6; if(q<7){ sl=(s16)(sl+a); sr=(s16)(sr+b); } else { sl=cl(sl+a); sr=cl(sr+b); } } sl&=~1; sr&=~1; }
    int a=((mL*mvol)>>7)+((sl*ec[2])>>7), b=((mR*mvol)>>7)+((sr*ec[3])>>7); if(a>32767||a<-32768||b>32767||b<-32768) clip++; out[t*2]=cl(a); out[t*2+1]=cl(b);
    if(el){ eb[ep*2]=cl(eL+((sl*ec[1])>>7))&~1; eb[ep*2+1]=cl(eR+((sr*ec[1])>>7))&~1; if(++ep>=el) ep=0; }
  } return clip; }
