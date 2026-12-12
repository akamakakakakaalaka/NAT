// Headless VBA-M (blargg-sound era) renderer: boots a .gba image, dumps 16-bit stereo PCM.
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include "System.h"
#include "common/SoundDriver.h"
#include "gba/GBA.h"
#include "gba/Sound.h"
#include "gba/Globals.h"
static FILE *g_out; static long g_bytes, g_max;
class FileDriver : public SoundDriver { public:
  bool init(long) { return true; } void pause() {} void reset() {} void resume() {}
  void write(u16 *w, int len) { fwrite(w,1,len,g_out); g_bytes+=len; if(g_bytes>=g_max){ fclose(g_out); exit(0);} }
  void setThrottle(unsigned short) {}
};
SoundDriver *systemSoundInit() { return new FileDriver(); }
void systemOnWriteDataToSoundBuffer(const u16 *, int) {}
void systemOnSoundShutdown() {}
void log(const char *,...) {}
bool systemPauseOnFrame() { return false; }
void systemGbPrint(u8 *,int,int,int,int) {}
void systemScreenCapture(int) {}
void systemDrawScreen() {}
bool systemReadJoypads() { return true; }
u32 systemReadJoypad(int) { return 0; }
static u32 clk; u32 systemGetClock() { return clk++; }
void systemMessage(int, const char *m, ...) { va_list a; va_start(a,m); vfprintf(stderr,m,a); va_end(a); fputc('\n',stderr); }
void systemSetTitle(const char *) {}
void systemScreenMessage(const char *) {}
void systemUpdateMotionSensor() {}
int systemGetSensorX() { return 0; } int systemGetSensorY() { return 0; }
bool systemCanChangeSoundQuality() { return true; }
void systemShowSpeed(int) {} void system10Frames(int) {} void systemFrame() {} void systemGbBorderOn() {}
void Sm60FPS_Init() {} bool Sm60FPS_CanSkipFrame() { return false; } void Sm60FPS_Sleep() {}
void DbgMsg(const char *, ...) {} void winlog(const char *,...) {}
void (*dbgOutput)(const char *s, u32 addr); void (*dbgSignal)(int,int);
u16 systemColorMap16[0x10000]; u32 systemColorMap32[0x10000]; u16 systemGbPalette[24];
int systemRedShift=19, systemGreenShift=11, systemBlueShift=3, systemColorDepth=32, systemDebug=0, systemVerbose=0;
int systemFrameSkip=0, systemSaveUpdateCounter=0, systemSpeed=0;
int emulating=1;
int main(int argc, char **argv) {
  if(argc<4){ fprintf(stderr,"usage: %s rom.gba out.raw seconds [rate]\n",argv[0]); return 1; }
  long rate = argc>4 ? atol(argv[4]) : 44100;
  g_out=fopen(argv[2],"wb"); g_max=atol(argv[3])*rate*4;
  if(!CPULoadRom(argv[1])) { fprintf(stderr,"load failed\n"); return 1; }
  soundInit();
  soundSetSampleRate(rate);
  CPUInit(NULL,false); CPUReset();
  for(;;) CPULoop(250000);
}
