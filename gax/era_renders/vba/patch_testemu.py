# Turn VBA's TestEmu frontend into a headless WAV-dump renderer.
import sys,re
p=sys.argv[1]; s=open(p,encoding='latin1').read()
hdr='''
#ifndef USE_TICKS_AS
#define USE_TICKS_AS 380
#endif
#include <stdio.h>
#include <stdlib.h>
extern int soundQuality; extern int soundBufferLen; extern u16 soundFinalWave[];
extern int SOUND_CLOCK_TICKS; extern int soundTicks; extern int emulating;
static FILE *g_out=0; static long g_bytes=0, g_max=0;
static void harnessQuality(){ const char*q=getenv("VBA_SQ"); if(q){ soundQuality=atoi(q); SOUND_CLOCK_TICKS=soundTicks=soundQuality*USE_TICKS_AS; } }
'''
s=s.replace('extern bool soundEcho;',hdr+'extern bool soundEcho;',1)
s=re.sub(r'void systemWriteDataToSoundBuffer\(\)\s*\{\s*\}','''void systemWriteDataToSoundBuffer()
{
  if(!g_out){ g_out=fopen(getenv("VBA_OUT"),"wb"); } g_max=atol(getenv("VBA_SECS"))*(44100/soundQuality)*4;
  fwrite(soundFinalWave,1,soundBufferLen,g_out); g_bytes+=soundBufferLen;
  if(g_bytes>=g_max){ fclose(g_out); exit(0); }
}''',s)
s=s.replace('bool systemSoundOn = false;','bool systemSoundOn = true;').replace('bool debugger = true;','bool debugger = false;')
n=s.count('  soundInit();')
s=s.replace('  soundInit();','  harnessQuality();\n  soundInit();')
assert 'g_bytes+=' in s and n>=1, (n,)
open(p,'w',encoding='latin1').write(s); print('patched',p,n)
