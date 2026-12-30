/* SNSF -> SPC: runs a SNES music rip (ROM image) on a small 65816 + sound chip emulator until the music's first key-on and saves the sound
   chip's state as an SPC file.  snsf rom.bin sram.bin lo|hi out.spc ref.raw seconds [skip key-ons]     ref.raw = what the full console plays from that moment on */
#define main spc_main
#include "spc.c"
#undef main
static u8 wram[0x20000],sram_[0x20000],*rom; static u32 rsz; static int hirom; static uint64_t mc; static int trace;
static u16 rA,rX,rY,rS=0x1ff,rD; static u8 K,DB; static u16 pc; static int fN,fV,fM=1,fX=1,fD,fI=1,fZ,fC,fE=1,wai,stp;
static u16 m7a; static u8 m7l,m7b; static u32 m7r; /* the picture chip's multiplier */
static int armed=1; static u8 io[0x400],mdr; static u32 wmadd; static int nmi_pend,irq_pend,rdnmi,timeup; static uint64_t nextline=1364; static int line; static u16 mulr,divq; static int ncmd; static u8 port_seen[4];
/* --- boot protocol of the sound chip (waits for a program from the main processor) */
static int boot=1,bpend; static u16 baddr; static u8 bidx; static int bmode; static long sent; static uint64_t t_spc;
static void bootw(void){ if(bmode==0){ if(in[0]==0xcc){ baddr=in[2]|in[3]<<8; out_[0]=0xcc; if(in[1]){ bmode=1; bidx=0; } else { boot=0; PC=baddr; } } }
  else { if(in[0]==bidx){ ram[(u16)(baddr++)]=in[1]; out_[0]=bidx; bidx++; sent++; } else if((s8)(in[0]-bidx)>0){ u16 a=in[2]|in[3]<<8; out_[0]=in[0]; if(in[1]){ baddr=a; bidx=0; } else { boot=0; PC=a; A=0; X=0; Y=0; in[0]=in[0]; } } } }
static FILE*lg; static u8 kon0; static long nkon,skipk; static int snapped; static const char*outf,*reff;
static void snap(void){ static u8 f[0x10200]; memset(f,0,sizeof f); memcpy(f,"SNES-SPC700 Sound File Data v0.30",33); f[33]=f[34]=26; f[35]=26; f[36]=30; f[0x25]=PC; f[0x26]=PC>>8; f[0x27]=A; f[0x28]=X; f[0x29]=Y; f[0x2a]=psw(); f[0x2b]=SP;
  memcpy(f+0x100,ram,65536); u8*z=f+0x100; z[0xf1]=ctl; z[0xf2]=dspaddr; for(int i=0;i<4;i++) z[0xf4+i]=in[i]; for(int t=0;t<3;t++){ z[0xfa+t]=T[t].target; z[0xfd+t]=T[t].out; } memcpy(f+0x10100,dsp,128); f[0x10100+0x7c]=0; f[0x10100+0x4c]=kon0;
  FILE*h=fopen(outf,"wb"); fwrite(f,1,sizeof f,h); fclose(h); snapped=1; if(lg) fprintf(lg,"# start\n"); of=fopen(reff,"wb"); on_=0; }
static void sync(void){ uint64_t w=(uint64_t)((double)mc*1024000.0/21477272.0); if(boot){ if(t_spc<w) t_spc=w; return; }
  static uint64_t base; static int init; if(!init){ init=1; base=w+24-((uint64_t)now*32+cyc); }
  while((uint64_t)now*32+cyc+base<w && !halted){ dsp[0x4c]=0; cpu(); if(dsp[0x4c]&&!snapped&&armed){ nkon++; kon0=dsp[0x4c]; if(nkon>skipk) snap(); } } }
/* --- recording of every sound chip register write, with the samples as they are at each key-on */
static struct { u8*d; int n,lp; } sm[1024]; static int nsm; static double lgt(void){ return mc/21477272.0; }
static void hook(u8 r,u8 d){ if(r==0x4c&&d) for(int i=0;i<8;i++) if(d>>i&1){ u16 e=(dsp[0x5d]<<8)+dsp[i*16+4]*4; u16 st=ram[e]|ram[(u16)(e+1)]<<8, l=ram[(u16)(e+2)]|ram[(u16)(e+3)]<<8; int n=0; static u8 b[65600]; while(n<65500){ int h=ram[(u16)(st+n)]; for(int k=0;k<9;k++) b[n+k]=ram[(u16)(st+n+k)]; n+=9; if(h&1) break; } int lp=(b[n-9]&2)?(u16)(l-st):-1;
    int j; for(j=0;j<nsm;j++) if(sm[j].n==n&&sm[j].lp==lp&&!memcmp(sm[j].d,b,n)) break; if(j==nsm&&nsm<1024){ sm[j].d=malloc(n); memcpy(sm[j].d,b,n); sm[j].n=n; sm[j].lp=lp; nsm++; fprintf(lg,"S %d %d ",j,lp); for(int k=0;k<n;k++) fprintf(lg,"%02x",b[k]); fputc('\n',lg); } fprintf(lg,"K %d %d\n",i,j); }
  fprintf(lg,"%.6f %d %d\n",(now*32.0+cyc)/1024000.0,r,d); }
/* --- main bus */
static int PT_; static u8 *rp(u32 a){ u8 b=a>>16; u16 o=a; if(hirom){ if((b&0x40)||(o&0x8000)) return rom+((((b&0x3f)<<16)|o)%rsz); return 0; } if(o&0x8000) return rom+((((b&0x7f)<<15)|(o&0x7fff))%rsz); if((b&0x7f)>=0x40&&(b&0x7f)<0x70) return rom+((((b&0x7f)<<15)|(o&0x7fff))%rsz); return 0; }
static u8 *sp_(u32 a){ u8 b=a>>16; u16 o=a; if(hirom){ if(!(b&0x40)&&(b&0x20)&&o>=0x6000&&o<0x8000) return sram_+((((b&0x1f)<<13)|(o&0x1fff))&0x1ffff); return 0; } if((b&0x7f)>=0x70&&(b&0x7f)<0x7e&&!(o&0x8000)) return sram_+((((b&15)<<15)|o)&0x1ffff); return 0; }
static void ior(u16 a);
static u8 ird(u16 a){ if(a>=0x2140&&a<0x2180){ sync(); return out_[a&3]; } switch(a){ case 0x2180: { u8 d=wram[wmadd&0x1ffff]; wmadd++; return d; } case 0x2134: return m7r; case 0x2135: return m7r>>8; case 0x2136: return m7r>>16; case 0x213e: return 1; case 0x213f: return 1; case 0x2137: return mdr;
    case 0x4210: { u8 r=(rdnmi?0x80:0)|2; rdnmi=0; return r; } case 0x4211: { u8 r=timeup?0x80:0; timeup=0; irq_pend=0; return r; } case 0x4212: { int h=(int)(mc+1364-nextline)%1364; return (line>=225?0x80:0)|((h>1096||h<4)?0x40:0)|((line>=225&&line<228)?1:0); }
    case 0x4214: return divq; case 0x4215: return divq>>8; case 0x4216: return mulr; case 0x4217: return mulr>>8; case 0x4218: case 0x4219: case 0x421a: case 0x421b: case 0x421c: case 0x421d: case 0x421e: case 0x421f: return 0; case 0x4016: case 0x4017: return 0; }
  if(a>=0x4300&&a<0x4380) return io[a&0x3ff]; return mdr; }
/* --- own start-up program: STUB=file is read at bank $5f, and the main processor goes there HIJACK seconds after power-on (at the end of an interrupt).
   A write to $21fe says "the song starts now": from then on the next key-on starts the recording */
static u8 stub[4096]; static int stubn; static double hij=-1;
static u8 rb(u32 a); static void wb(u32 a,u8 d);
static void dma(u8 m){ static const u8 pat[8][4]={{0,0,0,0},{0,1,0,1},{0,0,0,0},{0,0,1,1},{0,1,2,3},{0,1,0,1},{0,0,0,0},{0,0,1,1}}; for(int c=0;c<8;c++) if(m>>c&1){ u8*r=io+0x300+c*16; int md=r[0]&7,dir=r[0]>>7,fx=r[0]>>3&1,dec=r[0]>>4&1; u16 ad=r[2]|r[3]<<8; int n=r[5]|r[6]<<8; if(!n) n=65536; for(int i=0;i<n;i++){ u16 b=0x2100|(u8)(r[1]+pat[md][i&3]); if(dir) wb(r[4]<<16|ad,rb(b)); else wb(b,rb(r[4]<<16|ad)); if(!fx) ad+=dec?-1:1; } r[2]=ad; r[3]=ad>>8; r[5]=r[6]=0; } }
static void iwr(u16 a,u8 d){ if(a>=0x2140&&a<0x2180){ sync(); if(PT_) fprintf(stderr,"%.4f %d w%d=%02x@%02x:%04x spc%04x o%02x%02x\n",mc/21477272.0,snapped,a&3,d,K,pc,PC,out_[0],out_[1]); in[a&3]=d; if(boot&&(a&3)==0) bpend=1; return; }
  switch(a){ case 0x211b: m7a=d<<8|m7l; m7l=d; m7r=(int)(s16)m7a*(s8)m7b; return; case 0x211c: m7b=d; m7l=d; m7r=(int)(s16)m7a*(s8)m7b; return; case 0x2180: wram[wmadd&0x1ffff]=d; wmadd++; return; case 0x2181: wmadd=(wmadd&0x1ff00)|d; return; case 0x2182: wmadd=(wmadd&0x100ff)|d<<8; return; case 0x2183: wmadd=(wmadd&0xffff)|(d&1)<<16; return;
    case 0x4200: if((d&0x80)&&!(io[0x200]&0x80)&&rdnmi) nmi_pend=1; io[0x200]=d; if(!(d&0x30)){ timeup=0; irq_pend=0; } return; case 0x4203: io[0x203]=d; mulr=io[0x202]*d; return; case 0x4206: { u16 n=io[0x204]|io[0x205]<<8; if(d){ divq=n/d; mulr=n%d; } else { divq=0xffff; mulr=n; } return; } case 0x420b: dma(d); return; }
  if(a==0x21fe){ armed=1; nkon=0; } if(a>=0x4200&&a<0x4400) io[a&0x3ff]=d; }
static void lines(void){ while(mc>=nextline){ nextline+=1364; line++; if(line==262){ line=0; rdnmi=0; } if(line==225){ rdnmi=1; if(io[0x200]&0x80) nmi_pend=1; } int vt=io[0x209]|(io[0x20a]&1)<<8; int m=io[0x200]>>4&3; if(m==1||(m>=2&&line==vt)){ timeup=1; irq_pend=1; } } }
static u8 rb(u32 a){ a&=0xffffff; u8 b=a>>16; u16 o=a; u8 d; if(b==0x5f&&stubn){ mc+=8; return mdr=stub[o&4095]; } if((b&0x7f)<0x40||0){ if(o<0x2000){ mc+=8; return mdr=wram[o]; } if(o>=0x2000&&o<0x6000){ mc+=6; return mdr=ird(o); } }
  if(b==0x7e||b==0x7f){ mc+=8; return mdr=wram[a&0x1ffff]; } u8*p=rp(a); mc+=((b&0x80)&&(io[0x20d]&1))?6:8; if(p) return mdr=*p; p=sp_(a); if(p) return mdr=*p; d=mdr; return d; }
static void wb(u32 a,u8 d){ a&=0xffffff; u8 b=a>>16; u16 o=a; mdr=d; if((b&0x7f)<0x40){ if(o<0x2000){ mc+=8; wram[o]=d; return; } if(o<0x6000){ mc+=6; iwr(o,d); return; } } mc+=8; if(b==0x7e||b==0x7f){ wram[a&0x1ffff]=d; return; } u8*p=sp_(a); if(p) *p=d; }
/* --- 65816 */
#define IO() (mc+=6)
static u8 f8(void){ return rb(K<<16|pc++); } static u16 f16_(void){ u16 l=f8(); return l|f8()<<8; } static u32 f24(void){ u32 l=f16_(); return l|f8()<<16; }
static u16 r16(u32 a){ u16 l=rb(a); return l|rb(a+1)<<8; } static u16 r16z(u16 a){ u16 l=rb(a); return l|rb((u16)(a+1))<<8; } static u32 r24z(u16 a){ u32 l=r16z(a); return l|rb((u16)(a+2))<<16; }
static void ph(u8 d){ wb(rS,d); rS--; if(fE) rS=0x100|(rS&0xff); } static u8 pl(void){ rS++; if(fE) rS=0x100|(rS&0xff); return rb(rS); } static void ph16(u16 d){ ph(d>>8); ph(d); } static u16 pl16(void){ u16 l=pl(); return l|pl()<<8; }
static u8 gp(void){ return fN<<7|fV<<6|fM<<5|fX<<4|fD<<3|fI<<2|fZ<<1|fC; } static void sp(u8 d){ fN=d>>7;fV=d>>6&1;fM=d>>5&1;fX=d>>4&1;fD=d>>3&1;fI=d>>2&1;fZ=d>>1&1;fC=d&1; if(fE) fM=fX=1; if(fX){ rX&=0xff; rY&=0xff; } }
static void nz8(u8 r){ fN=r>>7; fZ=!r; } static void nz16(u16 r){ fN=r>>15; fZ=!r; } static void nzm(u16 r){ if(fM) nz8(r); else nz16(r); } static void nzx(u16 r){ if(fX) nz8(r); else nz16(r); }
static void setA(u16 r){ if(fM) rA=(rA&0xff00)|(r&0xff); else rA=r; }
static u16 dp0(void){ u8 o=f8(); if(rD&0xff) IO(); return rD+o; }
static u32 ea(int m){ u16 a; switch(m){ case 0x01: a=dp0()+rX; IO(); return DB<<16|r16z(a); case 0x03: { u8 o=f8(); IO(); return (u16)(rS+o); } case 0x05: return dp0(); case 0x07: return r24z(dp0()); case 0x0d: return DB<<16|f16_(); case 0x0f: return f24();
    case 0x11: a=dp0(); return ((DB<<16|r16z(a))+rY)&0xffffff; case 0x12: return DB<<16|r16z(dp0()); case 0x13: { u8 o=f8(); IO(); a=r16z(rS+o); IO(); return ((DB<<16|a)+rY)&0xffffff; } case 0x15: a=dp0()+rX; IO(); return a; case 0x17: a=dp0(); return (r24z(a)+rY)&0xffffff;
    case 0x19: a=f16_(); IO(); return ((DB<<16|a)+rY)&0xffffff; case 0x1d: a=f16_(); IO(); return ((DB<<16|a)+rX)&0xffffff; case 0x1f: return (f24()+rX)&0xffffff; case 0x100: a=dp0()+rY; IO(); return a; } return 0; }
static u16 rm(u32 a){ return fM?rb(a):(a<0x10000?r16z(a):r16(a)); } static u16 rx(u32 a){ return fX?rb(a):(a<0x10000?r16z(a):r16(a)); } static void w16(u32 a,u16 d){ wb(a,d); wb(a<0x10000?(u16)(a+1):a+1,d>>8); } static void wm(u32 a,u16 d){ if(fM) wb(a,d); else w16(a,d); } static void wx(u32 a,u16 d){ if(fX) wb(a,d); else w16(a,d); }
static void adc(u16 b,int sub){ int n=fM?8:16; int mx=(1<<n)-1; int a=rA&mx; b&=mx; int r; if(sub) b^=mx; if(!fD){ r=a+b+fC; fV=(~(a^b)&(a^r))>>(n-1)&1; } else { r=0; int c=fC; for(int s=0;s<n;s+=4){ int t=((a>>s)&15)+((b>>s)&15)+c; if(s==n-4) fV=(~(a^b)&(a^(r|t<<s)))>>(n-1)&1; if(sub){ if(t<=15) t-=6; c=t>15||(t>=10&&0)?1:0; c=(((a>>s)&15)+((b>>s)&15)+(s?0:0))>=0?c:c; } else { if(t>9) t+=6; c=t>15; } r|=(t&15)<<s; } r|=c<<n; } fC=r>mx; setA(r); nzm(r&mx); }
static void cmp_(u16 a,u16 b,int m8){ int mx=m8?0xff:0xffff; int r=(a&mx)-(b&mx); fC=r>=0; if(m8) nz8(r); else nz16(r); }
static u16 rmw16(int o,u16 v){ int n=fM?8:16; int c; switch(o){ case 0: fC=v>>(n-1)&1; v<<=1; break; case 1: c=v>>(n-1)&1; v=v<<1|fC; fC=c; break; case 2: fC=v&1; v=(fM?v&0xff:v)>>1; break; case 3: c=v&1; v=(fM?v&0xff:v)>>1|fC<<(n-1); fC=c; break; case 6: v--; break; case 7: v++; break; } if(fM) v&=0xff; nzm(v); return v; }
static void intr(u16 vn,u16 ve,int brk){ if(!fE) ph(K); ph16(pc); ph(fE?(gp()&~0x10)|(brk?0x10:0):gp()); fI=1; fD=0; K=0; pc=r16(fE?ve:vn); }
static void bra(int c){ s8 d=f8(); if(c){ IO(); pc+=d; } }
static void hijack(void){ hij=-1; K=0x5f; pc=0; fE=0; fM=fX=1; rX&=0xff; rY&=0xff; rD=0; DB=0; fD=0; }
static void op65(void){ if(bpend){ bpend=0; if(boot) bootw(); } lines(); if(stp){ mc+=100; return; }
  if(nmi_pend){ nmi_pend=0; wai=0; IO();IO(); intr(0xffea,0xfffa,0); return; } if(irq_pend&&(!fI||wai)){ wai=0; if(!fI){ intr(0xffee,0xfffe,0); return; } } if(wai){ mc=nextline; return; }
  if(trace) fprintf(stderr,"%02x:%04x A%04x X%04x Y%04x S%04x D%04x B%02x P%02x\n",K,pc,rA,rX,rY,rS,rD,DB,gp());
  u8 op=f8(); int g=op>>5, m=op&0x1f; u32 a; u16 t;
  if((m&1)&&m!=0x0b&&m!=0x1b){ if(m==0x09){ if(op==0x89){ t=fM?f8():f16_(); fZ=!((rA&t)&(fM?0xff:0xffff)); return; } t=fM?f8():f16_(); } else { a=ea(m); if(g==4){ wm(a,rA); return; } t=rm(a); }
    switch(g){ case 0: setA(rA|t); nzm(rA); return; case 1: setA(rA&t); nzm(rA); return; case 2: setA(rA^t); nzm(rA); return; case 3: adc(t,0); return; case 5: setA(t); nzm(t); return; case 6: cmp_(rA,t,fM); return; case 7: adc(t,1); return; } }
  if(m==0x12){ a=ea(0x12); if(g==4){ wm(a,rA); return; } t=rm(a); switch(g){ case 0: setA(rA|t); nzm(rA); return; case 1: setA(rA&t); nzm(rA); return; case 2: setA(rA^t); nzm(rA); return; case 3: adc(t,0); return; case 5: setA(t); nzm(t); return; case 6: cmp_(rA,t,fM); return; case 7: adc(t,1); return; } }
  if((m==0x06||m==0x0e||m==0x16||m==0x1e)&&g!=4&&g!=5){ a=ea(m==0x06?0x05:m==0x0e?0x0d:m==0x16?0x15:0x1d); t=rm(a); IO(); wm(a,rmw16(g,t)); return; }
  switch(op){
    case 0x0a: case 0x2a: case 0x4a: case 0x6a: IO(); setA(rmw16(g,rA)); return; case 0x1a: IO(); setA(rmw16(7,rA)); return; case 0x3a: IO(); setA(rmw16(6,rA)); return;
    case 0x86: wx(ea(5),rX); return; case 0x8e: wx(ea(13),rX); return; case 0x96: wx(ea(0x100),rX); return; case 0x84: wx(ea(5),rY); return; case 0x8c: wx(ea(13),rY); return; case 0x94: wx(ea(0x15),rY); return;
    case 0x64: wm(ea(5),0); return; case 0x74: wm(ea(0x15),0); return; case 0x9c: wm(ea(13),0); return; case 0x9e: wm(ea(0x1d),0); return;
    case 0xa2: rX=fX?f8():f16_(); nzx(rX); return; case 0xa6: rX=rx(ea(5)); nzx(rX); return; case 0xae: rX=rx(ea(13)); nzx(rX); return; case 0xb6: rX=rx(ea(0x100)); nzx(rX); return; case 0xbe: rX=rx(ea(0x19)); nzx(rX); return;
    case 0xa0: rY=fX?f8():f16_(); nzx(rY); return; case 0xa4: rY=rx(ea(5)); nzx(rY); return; case 0xac: rY=rx(ea(13)); nzx(rY); return; case 0xb4: rY=rx(ea(0x15)); nzx(rY); return; case 0xbc: rY=rx(ea(0x1d)); nzx(rY); return;
    case 0xe0: cmp_(rX,fX?f8():f16_(),fX); return; case 0xe4: cmp_(rX,rx(ea(5)),fX); return; case 0xec: cmp_(rX,rx(ea(13)),fX); return; case 0xc0: cmp_(rY,fX?f8():f16_(),fX); return; case 0xc4: cmp_(rY,rx(ea(5)),fX); return; case 0xcc: cmp_(rY,rx(ea(13)),fX); return;
    case 0x24: case 0x2c: case 0x34: case 0x3c: t=rm(ea(op==0x24?5:op==0x2c?13:op==0x34?0x15:0x1d)); if(fM){ fN=t>>7&1; fV=t>>6&1; fZ=!(rA&t&0xff); } else { fN=t>>15; fV=t>>14&1; fZ=!(rA&t); } return;
    case 0x04: case 0x0c: a=ea(op==4?5:13); t=rm(a); fZ=!(rA&t&(fM?0xff:0xffff)); IO(); wm(a,t|rA); return; case 0x14: case 0x1c: a=ea(op==0x14?5:13); t=rm(a); fZ=!(rA&t&(fM?0xff:0xffff)); IO(); wm(a,t&~rA); return;
    case 0x10: bra(!fN); return; case 0x30: bra(fN); return; case 0x50: bra(!fV); return; case 0x70: bra(fV); return; case 0x90: bra(!fC); return; case 0xb0: bra(fC); return; case 0xd0: bra(!fZ); return; case 0xf0: bra(fZ); return; case 0x80: bra(1); return; case 0x82: t=f16_(); IO(); pc+=t; return;
    case 0x4c: pc=f16_(); return; case 0x5c: a=f24(); K=a>>16; pc=a; return; case 0x6c: t=f16_(); pc=r16z(t); return; case 0x7c: t=f16_(); IO(); t+=rX; pc=rb(K<<16|t); pc|=rb(K<<16|(u16)(t+1))<<8; return; case 0xdc: t=f16_(); a=r24z(t); K=a>>16; pc=a; return;
    case 0x20: t=f16_(); IO(); ph16(pc-1); pc=t; return; case 0x22: a=f24(); ph(K); IO(); ph16(pc-1); K=a>>16; pc=a; return; case 0xfc: t=f16_(); ph16(pc-1); IO(); t+=rX; pc=rb(K<<16|t); pc|=rb(K<<16|(u16)(t+1))<<8; return;
    case 0x60: IO();IO(); pc=pl16()+1; IO(); return; case 0x6b: IO();IO(); pc=pl16()+1; K=pl(); return; case 0x40: IO();IO(); sp(pl()); pc=pl16(); if(!fE) K=pl(); if(hij>=0&&mc>hij*21477272) hijack(); return;
    case 0x48: IO(); if(fM) ph(rA); else ph16(rA); return; case 0x68: IO();IO(); t=fM?pl():pl16(); setA(t); nzm(t); return; case 0xda: IO(); if(fX) ph(rX); else ph16(rX); return; case 0xfa: IO();IO(); rX=fX?pl():pl16(); nzx(rX); return; case 0x5a: IO(); if(fX) ph(rY); else ph16(rY); return; case 0x7a: IO();IO(); rY=fX?pl():pl16(); nzx(rY); return;
    case 0x08: IO(); ph(gp()); return; case 0x28: IO();IO(); sp(pl()); return; case 0x8b: IO(); ph(DB); return; case 0xab: IO();IO(); DB=pl(); nz8(DB); return; case 0x0b: IO(); ph16(rD); return; case 0x2b: IO();IO(); rD=pl16(); nz16(rD); return; case 0x4b: IO(); ph(K); return;
    case 0xf4: ph16(f16_()); return; case 0xd4: ph16(r16z(dp0())); return; case 0x62: t=f16_(); IO(); ph16(pc+t); return;
    case 0x18: IO(); fC=0; return; case 0x38: IO(); fC=1; return; case 0x58: IO(); fI=0; return; case 0x78: IO(); fI=1; return; case 0xb8: IO(); fV=0; return; case 0xd8: IO(); fD=0; return; case 0xf8: IO(); fD=1; return; case 0xc2: t=f8(); IO(); sp(gp()&~t); return; case 0xe2: t=f8(); IO(); sp(gp()|t); return;
    case 0xfb: { IO(); int c=fC; fC=fE; fE=c; if(fE){ fM=fX=1; rX&=0xff; rY&=0xff; rS=0x100|(rS&0xff); } return; } case 0xeb: IO();IO(); rA=rA>>8|rA<<8; nz8(rA); return;
    case 0xaa: IO(); rX=fX?rA&0xff:rA; nzx(rX); return; case 0xa8: IO(); rY=fX?rA&0xff:rA; nzx(rY); return; case 0x8a: IO(); setA(rX); nzm(rX); return; case 0x98: IO(); setA(rY); nzm(rY); return; case 0xba: IO(); rX=fX?rS&0xff:rS; nzx(rX); return; case 0x9a: IO(); rS=fE?0x100|(rX&0xff):rX; return; case 0x9b: IO(); rY=rX; nzx(rY); return; case 0xbb: IO(); rX=rY; nzx(rX); return;
    case 0x5b: IO(); rD=rA; nz16(rD); return; case 0x7b: IO(); rA=rD; nz16(rA); return; case 0x1b: IO(); rS=fE?0x100|(rA&0xff):rA; return; case 0x3b: IO(); rA=rS; nz16(rA); return;
    case 0xe8: IO(); rX++; if(fX) rX&=0xff; nzx(rX); return; case 0xc8: IO(); rY++; if(fX) rY&=0xff; nzx(rY); return; case 0xca: IO(); rX--; if(fX) rX&=0xff; nzx(rX); return; case 0x88: IO(); rY--; if(fX) rY&=0xff; nzx(rY); return;
    case 0xea: IO(); return; case 0x42: f8(); return; case 0x54: case 0x44: { u8 d=f8(),s=f8(); DB=d; u8 q=rb(s<<16|rX); wb(d<<16|rY,q); int i=op==0x54?1:-1; rX+=i; rY+=i; if(fX){ rX&=0xff; rY&=0xff; } IO();IO(); rA--; if(rA!=0xffff) pc-=3; return; }
    case 0xcb: IO();IO(); wai=1; return; case 0xdb: stp=1; return; case 0x00: f8(); intr(0xffe6,0xfffe,1); return; case 0x02: f8(); intr(0xffe4,0xfff4,1); return;
  } fprintf(stderr,"65816 op %02x at %02x:%04x\n",op,K,pc-1); exit(3); }
int main(int c,char**a){ if(c<7) return 1; mkgauss(); FILE*h=fopen(a[1],"rb"); fseek(h,0,2); rsz=ftell(h); rewind(h); rom=malloc(rsz); if(fread(rom,1,rsz,h)!=rsz) return 1; fclose(h); h=fopen(a[2],"rb"); if(fread(sram_,1,sizeof sram_,h)==0) return 1; fclose(h); hirom=!strcmp(a[3],"hi"); outf=a[4]; reff=a[5]; double sec=atof(a[6]); skipk=c>7?atol(a[7]):0; trace=c>8?atoi(a[8]):0;
  if(getenv("LG")){ lg=fopen(getenv("LG"),"w"); dsphook=hook; } PT_=getenv("PT")!=0; for(int t=0;t<3;t++) T[t].per=t==2?16:128; SP=0xef; out_[0]=0xaa; out_[1]=0xbb; ctl=0x80; dsp[0x6c]=0xe0; for(int i=0;i<8;i++){ v[i].mode=3; v[i].env=0; } pc=rom[hirom?0xfffc:0x7ffc]|rom[hirom?0xfffd:0x7ffd]<<8; long lim=0; uint64_t t0=0;
  if(getenv("STUB")&&(h=fopen(getenv("STUB"),"rb"))){ stubn=fread(stub,1,sizeof stub,h); fclose(h); armed=0; hij=getenv("HIJACK")?atof(getenv("HIJACK")):0; if(hij==0) hijack(); }
  while(1){ if(trace>0) trace--; op65(); if((++lim&255)==0) sync(); if(snapped&&!t0) t0=mc; if(t0&&mc-t0>(uint64_t)(sec*21477272)) break; if(!t0&&mc>(uint64_t)30*21477272){ fprintf(stderr,"no key-on in 30 s; sent %ld bytes, boot %d, spc pc %04x, cpu %02x:%04x key-ons %ld\n",sent,boot,PC,K,pc,nkon); return 4; } }
  if(getenv("PD")){ for(int i=0;i<128;i++) fprintf(stderr,"%02x%c",dsp[i],i%16==15?'\n':' '); fprintf(stderr,"env %d %d %d %d mode %d now %u\n",v[0].env,v[1].env,v[2].env,v[3].env,v[0].mode,now); }
  if(lg) fclose(lg); fwrite(obuf,2,on_,of); fclose(of); fprintf(stderr,"sent %ld bytes; key-on after %.2f s\n",sent,t0/21477272.0); return 0; }
