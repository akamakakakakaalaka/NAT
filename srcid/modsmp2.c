/* modsmp: dump every sample of a module (any libxmp format) as float32 mono: header line per sample
   "name\tlen\tc5spd\tflags\n" then len*4 bytes. usage: modsmp file > out */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "xmp.h"
int main(int c,char**v){
  xmp_context x=xmp_create_context();
  if(xmp_load_module(x,v[1])<0){fprintf(stderr,"load fail\n");return 1;}
  struct xmp_module_info mi; xmp_get_module_info(x,&mi); struct xmp_module*m=mi.mod;
  for(int i=0;i<m->smp;i++){ struct xmp_sample*s=&m->xxs[i]; if(!s->data||s->len<16) continue;
    int len=s->len; float*f=malloc(len*4); int is16=s->flg&XMP_SAMPLE_16BIT;
    for(int k=0;k<len;k++) f[k]= is16? ((short*)s->data)[k]/32768.f : ((signed char*)s->data)[k]/128.f;
    int c5=8363; const char*nm=s->name; for(int j=0;j<m->ins;j++) for(int z=0;z<m->xxi[j].nsm;z++) if(m->xxi[j].sub[z].sid==i && !nm[0]) nm=m->xxi[j].name;
    printf("%s\t%d\t%d\t%d\t%d\t%d\n",nm,len,c5,s->flg,s->lps,s->lpe); fwrite(f,4,len,stdout); free(f);}
  xmp_release_module(x); xmp_free_context(x); return 0;}
