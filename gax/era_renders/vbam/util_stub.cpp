// Minimal replacements for VBA-M's Util.cpp (plain-file loading only; no archives/PNG).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include "System.h"
#include "Util.h"
static int utilGetSize(int size){ int res=1; while(res<size) res<<=1; return res; }
u8 *utilLoad(const char *file, bool (*)(const char *), u8 *data, int &size) {
  FILE *f=fopen(file,"rb"); if(!f) return NULL;
  fseek(f,0,SEEK_END); int fileSize=ftell(f); fseek(f,0,SEEK_SET);
  if(size==0) size=fileSize;
  u8 *image=data;
  if(!image){ image=(u8*)malloc(utilGetSize(size)); size=fileSize; }
  int rd=fileSize<=size?fileSize:size; fread(image,1,rd,f); fclose(f); size=fileSize; return image;
}
bool utilIsGBAImage(const char *) { return true; }
void utilPutDword(u8 *p, u32 v){ p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24; }
gzFile utilGzOpen(const char *f, const char *m){ return gzopen(f,m); }
gzFile utilMemGzOpen(char *, int, const char *){ return NULL; }
int utilGzWrite(gzFile f, const voidp b, unsigned int l){ return gzwrite(f,b,l); }
int utilGzRead(gzFile f, voidp b, unsigned int l){ return gzread(f,b,l); }
int utilGzClose(gzFile f){ return gzclose(f); }
z_off_t utilGzSeek(gzFile f, z_off_t o, int w){ return gzseek(f,o,w); }
long utilGzMemTell(gzFile){ return 0; }
void utilWriteData(gzFile, variable_desc *){}
void utilReadData(gzFile, variable_desc *){}
void utilReadDataSkip(gzFile, variable_desc *){}
int utilReadInt(gzFile){ return 0; }
void utilWriteInt(gzFile, int){}
bool utilWritePNGFile(const char *, int, int, u8 *){ return false; }
bool utilWriteBMPFile(const char *, int, int, u8 *){ return false; }
bool elfRead(const char *, int &, FILE *){ return false; }
void elfCleanUp(){}
