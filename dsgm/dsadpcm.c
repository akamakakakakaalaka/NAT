/* Nintendo DS IMA-ADPCM (SWAV type 2): 4-byte header (int16 sample, uint8 step index, pad), low nibble first. */
#include <stdint.h>
static const int16_t step_tab[89]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,
 143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,
 2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,
 20350,22385,24623,27086,29794,32767};
static const int8_t idx_tab[8]={-1,-1,-1,-1,2,4,6,8};
int ds_ima_decode(const uint8_t*in,int n,int16_t*out){
  if(n<4)return 0; int s=(int16_t)(in[0]|in[1]<<8), id=in[2]&0x7f; if(id>88)id=88; int k=0;
  for(int p=4;p<n;p++) for(int h=0;h<2;h++){int nib=(in[p]>>(4*h))&15; int st=step_tab[id]; int d=st>>3;
    if(nib&1)d+=st>>2; if(nib&2)d+=st>>1; if(nib&4)d+=st;
    if(nib&8){s-=d; if(s<-0x7fff)s=-0x7fff;} else {s+=d; if(s>0x7fff)s=0x7fff;}
    id+=idx_tab[nib&7]; if(id<0)id=0; if(id>88)id=88; out[k++]=(int16_t)s;}
  return k;}
