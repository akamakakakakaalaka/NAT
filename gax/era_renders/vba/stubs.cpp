// Debugger/remote stubs for a headless build.
#include <stdlib.h>
typedef unsigned int u32;
void debuggerMain(){} void debuggerOutput(char*,u32){} void debuggerSignal(int,int){}
void remoteInit(){} void remoteCleanUp(){} void remoteStubMain(){} void remoteStubSignal(int,int){}
void remoteOutput(char*,u32){} void remoteSetProtocol(int){} void remoteSetPort(int){}

