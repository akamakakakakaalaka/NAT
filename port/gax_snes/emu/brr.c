/* BRR decode for the sample tools: returns samples written (16 per block), *loop = loop start in samples or -1 */
#include <stdint.h>
static int cl(int x){ return x>32767?32767:x<-32768?-32768:x; }
int brr_len(const uint8_t*r,int a){ int n=0; for(;;){ if(a+9>65536||n>=7280) return -n; n++; if(r[a]&1) return n; a+=9; } }
int brr_dec(const uint8_t*b,int nb,int loopb,int total,int16_t*out){ /* plays through the loop until total samples */
  int p1=0,p2=0,k=0,i=0; while(k<total){ if(i>=nb){ if(loopb<0) break; i=loopb; } const uint8_t*q=b+i*9; int sh=q[0]>>4,f=(q[0]>>2)&3;
    for(int j=0;j<16&&k<total;j++){ int n=(j&1)?q[1+j/2]&15:q[1+j/2]>>4; if(n>7)n-=16; int s=sh<=12?(n<<sh)>>1:(n<0?-2048:0); int h2=p2>>1;
      if(f>=2){ s+=p1; s-=h2; if(f==2){ s+=h2>>4; s+=(p1*-3)>>6; } else { s+=(p1*-13)>>7; s+=(h2*3)>>4; } } else if(f==1){ s+=p1>>1; s+=(-p1)>>5; }
      s=(int16_t)(cl(s)*2); p2=p1; p1=s; out[k++]=s; } i++; } return k; }

#include <math.h>
static int G[512],ok=0;
static void mk(void){ double t[512]; for(int n=0;n<512;n++){ double k=.5+n, s=sin(M_PI*k*1.280/1024), a=(cos(M_PI*k*2.000/1023)-1)*.50, u=(cos(M_PI*k*4.000/1023)-1)*.08; t[511-n]=s*(a+u+1.0)/k; }
  for(int p=0;p<128;p++){ double sum=t[p]+t[p+256]+t[511-p]+t[255-p], sc=2048./sum; G[p]=(int)(t[p]*sc+.5); G[p+256]=(int)(t[p+256]*sc+.5); G[511-p]=(int)(t[511-p]*sc+.5); G[255-p]=(int)(t[255-p]*sc+.5); } ok=1; }
/* gaussian playback of decoded samples x (length n, loop start ls or -1) at a constant pitch register value */
void voice_play(const int16_t*x,int n,int ls,double pitch,int total,float*out){ if(!ok) mk(); double pos=0; int L=ls>=0?n-ls:0;
  for(int i=0;i<total;i++){ long k=(long)pos; int fr=(int)((pos-k)*256)&255; int s[4]; for(int j=0;j<4;j++){ long q=k+j; if(q>=n) q= L? ls+(q-ls)%L : -1; s[j]=q<0?0:x[q]; }
    out[i]=(G[255-fr]*s[0]+G[511-fr]*s[1]+G[256+fr]*s[2]+G[fr]*s[3])/2048.0f; pos+=pitch/4096.0; } }
