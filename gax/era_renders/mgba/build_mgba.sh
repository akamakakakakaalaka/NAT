# build_mgba.sh <tag> : minimal shared libmgba for <tag> + gsf2wav linked against it -> bin/gsf2wav-<tag>
T=$1; E=$PWD; S=$E/mgba-src/$T; B=$E/mgba-build/$T
mkdir -p $S $B; [ -f $S/CMakeLists.txt ] || git -C mgba archive $T | tar x -C $S
OFF="BUILD_QT BUILD_SDL BUILD_GL BUILD_GLES2 BUILD_GLES3 BUILD_PYTHON BUILD_TEST BUILD_SUITE BUILD_CINEMA BUILD_EXAMPLE BUILD_PERF BUILD_STATIC USE_FFMPEG USE_PNG USE_LIBZIP USE_MINIZIP USE_EPOXY USE_SQLITE3 USE_ELF USE_LUA USE_EDITLINE USE_DEBUGGERS USE_GDB_STUB USE_DISCORD_RPC USE_LZMA USE_MAGICK USE_BLIP M_CORE_GB ENABLE_SCRIPTING USE_JSON_C BUILD_LIBRETRO BUILD_OPENEMU"
F=""; for o in $OFF; do F="$F -D$o=OFF"; done
cmake -S $S -B $B -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED=ON -DUSE_ZLIB=ON -DCMAKE_C_FLAGS="-w -fcommon" $F > $B/cmake.log 2>&1 || { echo "$T cmake FAIL"; tail -5 $B/cmake.log; exit 1; }
make -C $B -j3 > $B/make.log 2>&1 || { echo "$T make FAIL"; grep -m5 -E 'error' $B/make.log; exit 1; }
L=$(ls $B/libmgba.so* 2>/dev/null | head -1); [ -n "$L" ] || { echo "$T no lib"; exit 1; }
gcc -O2 -w -I$S/include -I$B/include -I$S/src -o $E/bin/gsf2wav-$T /home/user/NAT/tools/gsf2wav.c -L$B -lmgba -lz -lm -Wl,-rpath,$B > $B/gsf2wav.log 2>&1 || { echo "$T gsf2wav FAIL"; grep -m8 -E 'error' $B/gsf2wav.log; exit 1; }
echo "$T OK $(git -C mgba log -1 --format=%ad --date=short $T)"
