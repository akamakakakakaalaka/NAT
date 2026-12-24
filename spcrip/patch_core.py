#!/usr/bin/env python3
"""Adds the ripping hooks (rip.cpp) to a snes9x 1.63 source tree: python3 patch_core.py <snes9x dir>, then
make -C <snes9x dir>/libretro. Idempotent only on a fresh tree."""
import sys, os, shutil
R = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))


def sub(f, a, b, n=1):
    p = os.path.join(R, f); s = open(p).read(); assert s.count(a) == n, (f, a, s.count(a)); open(p, 'w').write(s.replace(a, b))


shutil.copy(os.path.join(H, 'rip.cpp'), os.path.join(R, 'rip.cpp'))
sub('libretro/Makefile.common', '$(CORE_DIR)/bsx.cpp \\', '$(CORE_DIR)/rip.cpp \\\n\t\t\t\t $(CORE_DIR)/bsx.cpp \\')
sub('libretro/link.T', 'retro_*;', 'retro_*; rip_*;')
# before every CPU instruction
sub('cpuexec.cpp', 'void S9xMainLoop (void)\n{', 'extern void RipStep (void); extern int RipIntDepth;\nvoid S9xMainLoop (void)\n{')
sub('cpuexec.cpp', '\t\tuint8\t\t\t\tOp;\n\t\tstruct\tSOpcodes\t*Opcodes;\n\n\t\tif (CPU.PCBase)', '\t\tuint8\t\t\t\tOp;\n\t\tstruct\tSOpcodes\t*Opcodes;\n\n\t\tRipStep();\n\t\tif (CPU.PCBase)')
sub('cpuexec.cpp', 'S9xOpcode_NMI();', '{ RipIntDepth++; S9xOpcode_NMI(); }')
sub('cpuexec.cpp', 'S9xOpcode_IRQ();', '{ RipIntDepth++; S9xOpcode_IRQ(); }')
# the sound chip's ports
sub('apu/apu.cpp', 'void S9xAPUWritePort(int port, uint8 byte)\n{', 'extern void RipPort(int port, int byte, int write);\nvoid S9xAPUWritePort(int port, uint8 byte)\n{\n    RipPort(port, byte, 1);')
sub('apu/apu.cpp', 'uint8 S9xAPUReadPort(int port)\n{', 'extern void RipPort(int port, int byte, int write);\nuint8 S9xAPUReadPort(int port)\n{\n    RipPort(port, 0, 0);')
# a key-on write of the sound driver: the state right before that instruction
sub('apu/bapu/smp/core.cpp', '  if(opcode_cycle == 0)\n  {', '  if(opcode_cycle == 0)\n  {\n    rip_regs = regs;')
sub('apu/bapu/smp/smp.hpp', '  } regs;\n', '  } regs;\n  Regs rip_regs; void rip_save(uint8 *);\n')
p = os.path.join(R, 'apu/bapu/smp/memory.cpp'); s = open(p).read(); i = s.rindex('  case 0xf3:') + len('  case 0xf3:')
open(p, 'w').write(s[:i] + '\n    if(status.dsp_addr == 0x4c && data) RipKeyOn(data);' + s[i:])
sub('apu/bapu/smp/smp.cpp', '#define SMP_CPP\nnamespace SNES {', '#define SMP_CPP\nextern void RipKeyOn(int);\nnamespace SNES {')
