/* cap: runs a (mini)GSF of a game with the MusyX GBA sound driver on mGBA and writes, after every video frame, one 60-byte record per sounding voice (layout: capture.py, DT).
 * build, next to tools/gsf2wav.c: gcc -O2 -w -o cap cap.c -lmgba -lz -lm
 * usage: cap <file.minigsf> <frames> > records; the first line on stderr gives the driver's state address and its project
 * The driver's state is found by its shape: a pointer to a project (first word 0x20) at +0x110 and RAM pointers at +0xC0..+0xCC, +0x114, +0x118. */
#define main gsf2wav_main
#include "../../tools/gsf2wav.c"
#undef main
static struct mCore *core;
static uint32_t r32(uint32_t a){return core->busRead32(core,a);}
static uint32_t r16(uint32_t a){return core->busRead16(core,a);}
static uint32_t r8(uint32_t a){return core->busRead8(core,a);}
static int ram(uint32_t a){return (a>=0x02000000&&a<0x02040000)||(a>=0x03000000&&a<0x03008000);}
static int hdr(uint32_t s){ uint32_t n=r8(s),rate=r16(s+2); return n>=1&&n<=28&&rate>=4000&&rate<=25000; }      /* DirectSound voices and mixing rate */
static int head;                                    /* they sit 4 bytes later in one version of the driver */
static int okS(uint32_t s){ if(hdr(s)) head=0; else if(hdr(s+4)) head=4; else return 0;
	uint32_t P=r32(s+0x110); if(P<0x08000000||P>=0x0a000000||(P&3)||r32(P)!=0x20) return 0;
	return ram(r32(s+0xc0))&&ram(r32(s+0xc4))&&ram(r32(s+0xc8))&&ram(r32(s+0xcc))&&ram(r32(s+0x114))&&ram(r32(s+0x118)); }
static uint32_t findS(void){
	for(uint32_t s=0x03000000;s<0x03008000-0x120;s+=4) if(okS(s)) return s;
	for(uint32_t s=0x02000000;s<0x02040000-0x120;s+=4) if(okS(s)) return s;
	return 0; }
typedef struct { uint32_t f; uint8_t v, kind; uint16_t macro; uint32_t hdr, loop, llen, pos; uint16_t step, env, age, pitch; uint8_t vol, vbase, key, vel, chan, chvol; uint16_t rate; uint8_t wave[16]; uint32_t timer; } Rec;
int main(int argc,char**argv){
	uint32_t romSize=loadGame(argv[1]); core=bootCore(romSize); core->reset(core);
	int frames=atoi(argv[2]); uint32_t S=0;
	for(int f=0;f<frames;f++){ core->runFrame(core);
		if(!S){ if(f<600) S=findS(); if(!S){ if(f>=600) break; continue; }
			fprintf(stderr,"S=%x frame=%d n=%u rate=%u P=%x\n",S,f,r8(S+head),r16(S+head+2),r32(S+0x110)); }
		int n=r8(S+head); if(n>28) n=28;
		uint32_t Ms=r32(S+0x114), Vs=r32(r32(S+0x118)+0x110), A=r32(S+0xc4), Ds=r32(S+0xc0), Cs=r32(S+0xcc);
		for(int i=0;i<n+4;i++){ Rec r; memset(&r,0,sizeof r); r.f=f; r.v=i; r.rate=r16(S+head+2);
			uint32_t m=Ms+16*i, v=Vs+12*i;
			if(i<4){ if(!r32(m)) continue; r.kind=1; r.macro=r16(m+12);
				struct GBA *gba=core->board; struct GBAudio *p=&gba->audio.psg;
				int on[4]={p->playingCh1,p->playingCh2,p->playingCh3,p->playingCh4};
				int rt[4]={p->ch1Right|p->ch1Left<<1,p->ch2Right|p->ch2Left<<1,p->ch3Right|p->ch3Left<<1,p->ch4Right|p->ch4Left<<1};
				static const int wv[4]={0,16,8,4};
				int lv=i==0?p->ch1.envelope.currentVolume:i==1?p->ch2.envelope.currentVolume:i==2?(p->ch3.enable?(p->ch3.volume>3?12:wv[p->ch3.volume&3]):0):p->ch4.envelope.currentVolume;
				r.vol=(on[i]&&rt[i])?lv:0; r.vbase=rt[i];
				r.hdr=i==0?p->ch1.control.frequency:i==1?p->ch2.control.frequency:i==2?p->ch3.rate:(p->ch4.ratio|(p->ch4.frequency&15)<<4|p->ch4.power<<8);
				r.pitch=i==0?p->ch1.envelope.duty:i==1?p->ch2.envelope.duty:i==2?(p->ch3.size<<2|p->ch3.bank<<1):0;
				if(i==2) memcpy(r.wave,p->ch3.wavedata32,16);
			} else { int d=i-4; if(!r32(A+4*d)) continue;
				uint32_t D=Ds+28*d, C=r32(Cs+4*d);
				r.kind=0; r.macro=r16(m+12); r.hdr=r32(D); r.pos=r32(D+4); r.loop=r32(D+12); r.llen=r32(D+16); r.step=r16(D+20);
				if(ram(C)){ r.pitch=r16(C); r.env=r16(C+0x28); r.vol=r8(C+0x2a); r.vbase=r8(C+0x2b); r.age=r16(C+0x36); }
			}
			r.timer=r32(v); r.key=r8(v+7); r.vel=r8(v+8); r.chan=r8(v+5); r.chvol=r8(v+6);
			fwrite(&r,sizeof r,1,stdout); }
	}
	return 0;
}
