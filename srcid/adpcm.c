#include <stdlib.h>
#include <stdint.h>
#include <string.h>
static int clamp16(int x){return x<-32768?-32768:x>32767?32767:x;}
/* PS1/PS2 SPU ADPCM: decode nb blocks of 16 bytes; returns samples written */
int vag_decode(const uint8_t*in,int nb,float*out){
  static const int f0[5]={0,60,115,98,122},f1[5]={0,0,-52,-55,-60};
  int p1=0,p2=0,k=0;
  for(int b=0;b<nb;b++){const uint8_t*q=in+16*b;int sh=q[0]&15,fl=(q[0]>>4)&7; if(fl>4)fl=0; if(sh>12)sh=9;
    for(int i=0;i<28;i++){int nib=(q[2+i/2]>>((i&1)*4))&15; int s=(int16_t)(nib<<12)>>sh;
      int v=s+((p1*f0[fl]+p2*f1[fl]+32)>>6); v=clamp16(v); p2=p1;p1=v; out[k++]=v/32768.f;}}
  return k;}
/* scan for runs of valid SPU ADPCM blocks; writes (start,nblocks) pairs; sample ends at block with end flag */
int vag_scan(const uint8_t*in,int n,int*res,int maxres,int minblocks){
  int nr=0; int nb=n/16;
  for(int b=0;b<nb && nr<maxres;){
    const uint8_t*q=in+16*b;
    /* start candidate: previous block all-zero (VB convention) or flags==4/6 start marker */
    int ok=((q[0]>>4)<=4)&&((q[0]&15)<=12)&&(q[1]<=7);
    if(!ok){b++;continue;}
    int e=b; int good=1;
    while(e<nb){const uint8_t*r=in+16*e; if(!(((r[0]>>4)<=4)&&((r[0]&15)<=12)&&(r[1]<=7))){good=0;break;} if(r[1]&1){e++;break;} e++; if(e-b>200000)break;}
    if(good && e-b>=minblocks){ /* trim leading zero blocks */
      int s=b; while(s<e){int z=1; for(int j=0;j<16;j++) if(in[16*s+j]){z=0;break;} if(!z)break; s++;}
      if(e-s>=minblocks){res[2*nr]=s;res[2*nr+1]=e-s;nr++;}
    }
    b=(e>b)?e:b+1;
  }
  return nr;}
/* SNES BRR: decode from ram at start until end flag (max blocks); returns samples */
int brr_decode(const uint8_t*ram,int start,int maxblk,float*out,int*nblk){
  int p1=0,p2=0,k=0,b=0,a=start;
  for(b=0;b<maxblk;b++){ if(a+9>65536)break; uint8_t h=ram[a]; int sh=h>>4,fl=(h>>2)&3;
    for(int i=0;i<16;i++){int nib=(ram[a+1+i/2]>>((i&1)?0:4))&15; int s=(nib^8)-8;
      if(sh<=12) s=(s<<sh)>>1; else s=(s<0)?-2048:0;
      int v=s;
      if(fl==1) v+=p1+((-p1)>>4);
      else if(fl==2) v+=(p1<<1)+((-((p1<<1)+p1))>>5)-p2+(p2>>4);
      else if(fl==3) v+=(p1<<1)+((-(p1+(p1<<2)+(p1<<3)))>>6)-p2+(((p2<<1)+p2)>>4);
      v=clamp16(v); v=(int16_t)(v<<1); v>>=1;
      p2=p1;p1=v; out[k++]=v/16384.f;}
    a+=9; if(h&1){b++;break;}}
  *nblk=b; return k;}
/* N64 VADPCM: decode nframes 9-byte frames with codebook (order 2, npred predictors, s16 book[npred][2][8]) */
int vadpcm_decode(const uint8_t*in,int nframes,const int16_t*book,int npred,float*out){
  int16_t last[2]={0,0}; int k=0;
  for(int f=0;f<nframes;f++){const uint8_t*q=in+9*f; int sc=1<<(q[0]>>4); int pi=q[0]&15; if(pi>=npred) pi=0;
    const int16_t*b0=book+pi*16,*b1=b0+8;
    int ins[16]; for(int i=0;i<16;i++){int nib=(q[1+i/2]>>((i&1)?0:4))&15; if(nib&8) nib-=16; ins[i]=nib*sc;}
    for(int half=0;half<2;half++){int o[8]; const int*iv=ins+8*half;
      for(int j=0;j<8;j++){ long acc=(long)b0[j]*last[0]+(long)b1[j]*last[1];
        for(int m=0;m<j;m++) acc+=(long)b1[j-1-m]*iv[m];
        acc+=(long)iv[j]<<11; acc>>=11; o[j]=acc<-32768?-32768:acc>32767?32767:acc;}
      for(int j=0;j<8;j++) out[k++]=o[j]/32768.f;
      last[0]=o[6]; last[1]=o[7];}}
  return k;}
#include <math.h>
/* run lengths of valid VADPCM frame headers with stride 9; returns starts/len pairs of runs >= minf frames */
int vadpcm_runs(const uint8_t*in,int n,int minf,int*res,int maxres){
  int*run=(int*)calloc(n+9,sizeof(int)); int nr=0;
  for(int p=n-9;p>=0;p--){uint8_t h=in[p]; int ok=!(h&8)&&((h>>4)<=12);
    /* frame of all zero bytes doesn't count as signal but keeps run */
    run[p]=ok?1+run[p+9]:0;}
  for(int p=0;p<n-9&&nr<maxres;p++){ if(run[p]>=minf&&(p<9||run[p-9]==0)){ /* require some non-zero */
      int nzf=0; for(int f=0;f<run[p];f++){const uint8_t*q=in+p+9*f; int z=1; for(int j=0;j<9;j++) if(q[j]){z=0;break;} if(!z)nzf++;}
      if(nzf>=minf){res[2*nr]=p;res[2*nr+1]=run[p];nr++;}}}
  free(run); return nr;}
/* score each book on a chunk: roughness of decoded signal (lower = better), 9 if clipping */
void vadpcm_score(const uint8_t*in,int nf,const int16_t*books,const int*npred,int nb,float*score){
  float buf[16*256]; if(nf>256)nf=256;
  for(int b=0;b<nb;b++){int k=vadpcm_decode(in,nf,books+128*b,npred[b],buf);
    double s=0,d=0,m=0; int clip=0; for(int i=0;i<k;i++){m+=buf[i];} m/=k;
    for(int i=0;i<k;i++){double v=buf[i]-m; s+=v*v; if(fabs(buf[i])>0.97)clip++; if(i)d+=fabs(buf[i]-buf[i-1]);}
    s=sqrt(s/k); score[b]=(clip>k/100||s<1e-4)?9.f:(float)(d/(k-1)/s);}}
/* NDS IMA-ADPCM: 4-byte header (s16 sample, u8 index), then nibbles low first */
static const int ima_step[89]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
static const int ima_idx[8]={-1,-1,-1,-1,2,4,6,8};
int ima_decode(const uint8_t*in,int n,float*out){
  if(n<4)return 0; int s=(int16_t)(in[0]|in[1]<<8), id=in[2]; if(id>88)id=88; int k=0;
  for(int p=4;p<n;p++) for(int h=0;h<2;h++){int nib=(in[p]>>(4*h))&15; int st=ima_step[id]; int d=st>>3;
    if(nib&1)d+=st>>2; if(nib&2)d+=st>>1; if(nib&4)d+=st; s=(nib&8)?s-d:s+d; s=clamp16(s);
    id+=ima_idx[nib&7]; if(id<0)id=0; if(id>88)id=88; out[k++]=s/32768.f;}
  return k;}
/* GameCube/Wii/3DS DSP-ADPCM: 8-byte frames, header (pred<<4|scale), 14 nibbles */
int dsp_decode(const uint8_t*in,int nsamp,const int16_t*coef,int h1,int h2,float*out){
  int k=0; for(int f=0;k<nsamp;f++){const uint8_t*q=in+8*f; int ps=q[0]; int sc=1<<(ps&15); int pi=(ps>>4)&7;
    int c1=coef[2*pi],c2=coef[2*pi+1];
    for(int i=0;i<14&&k<nsamp;i++){int nib=(q[1+i/2]>>((i&1)?0:4))&15; if(nib>=8)nib-=16;
      int v=((nib*sc)<<11)+1024+c1*h1+c2*h2; v>>=11; v=clamp16(v); h2=h1;h1=v; out[k++]=v/32768.f;}}
  return k;}
/* GameCube DTK (.adp) stereo stream: 32-byte frames -> mono mix */
int dtk_decode(const uint8_t*in,int nframes,float*out){
  static const int t[4][2]={{0,0},{60,0},{115,-52},{98,-55}};
  int l1=0,l2=0,r1=0,r2=0,k=0;
  for(int f=0;f<nframes;f++){const uint8_t*q=in+32*f;
    for(int i=0;i<28;i++){int L_,R_;
      for(int ch=0;ch<2;ch++){int hdr=q[ch]; int fi=(hdr>>4)&3, sh=hdr&15; int nib=(ch==0)?(q[4+i]&15):(q[4+i]>>4);
        if(nib&8)nib-=16; int*h1=ch?&r1:&l1,*h2=ch?&r2:&l2;
        int pred=(t[fi][0]* *h1 + t[fi][1]* *h2 + 32)>>6; int v=((nib<<12)>>sh)+pred; v=clamp16(v); *h2=*h1;*h1=v; if(ch)R_=v; else L_=v;}
      out[k++]=(L_+R_)/65536.f;}}
  return k;}
/* PC Engine DDA heuristic: runs of bytes <= 0x1F; returns start/len pairs */
int dda_runs(const uint8_t*in,int n,int minlen,int*res,int maxres){int nr=0;
  for(int p=0;p<n&&nr<maxres;){ if(in[p]>0x1F){p++;continue;} int e=p; while(e<n&&in[e]<=0x1F)e++;
    if(e-p>=minlen){ /* require variety */ int mn=31,mx=0,ch=0; for(int i=p;i<e;i++){if(in[i]<mn)mn=in[i];if(in[i]>mx)mx=in[i]; if(i>p&&in[i]!=in[i-1])ch++;}
      if(mx-mn>=8 && ch>(e-p)/4){res[2*nr]=p;res[2*nr+1]=e-p;nr++;}}
    p=e+1;}
  return nr;}
