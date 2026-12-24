#!/bin/sh
# build.sh [DIR, default build/ next to this file]: fetches snes9x and game-music-emu sources from Ubuntu's archive and builds the native tools
set -e; H=$(cd "$(dirname "$0")" && pwd); W=${1:-"$H/build"}; mkdir -p "$W"; cd "$W"; P=http://archive.ubuntu.com/ubuntu/pool
[ -d snes9x-1.63+dfsg ] || { curl -sO $P/multiverse/libr/libretro-snes9x/libretro-snes9x_1.63+dfsg.orig.tar.xz; tar xf libretro-snes9x_1.63+dfsg.orig.tar.xz; }
[ -d game-music-emu-0.6.3 ] || { curl -sO $P/universe/g/game-music-emu/game-music-emu_0.6.3.orig.tar.xz; tar xf game-music-emu_0.6.3.orig.tar.xz; }
rm -rf core gme; cp -r snes9x-1.63+dfsg core; python3 "$H/patch_core.py" core; make -s -j4 -C core/libretro LTO= HAVE_EXCEPTIONS=1
cp -r game-music-emu-0.6.3/gme gme; sed -i 's/^inline void Spc_Dsp::write( int addr, int data )/void spc_kon_hook( const unsigned char *, int );\n&/; s/if ( addr == r_kon )/if ( addr == r_kon \&\& data ) spc_kon_hook( m.regs, data );\n\t\t&/' gme/Spc_Dsp.h
for t in spcnotes sfxnotes sfxspc; do g++ -O2 -Igme '-Ddebug_printf(...)=' -o $t "$H/$t.cpp" gme/Snes_Spc.cpp gme/Spc_Cpu.cpp gme/Spc_Dsp.cpp; done
