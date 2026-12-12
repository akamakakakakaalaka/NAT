# build_vba.sh <srcdir-with-GBA.cpp> <testemu.cpp> <out-binary>

S=$1; T=$2; O=$3; B=$(mktemp -d)
F="-O2 -w -fpermissive -std=gnu++98 -DC_CORE -DFINAL_VERSION -DSDL -DHAVE_CONFIG_H=0 -I$S -I$S/.. -fno-strict-aliasing -include string.h -include stdlib.h -include unistd.h"
SRCS=$(ls $S/*.cpp | grep -vE '/(SDL|TestEmu|thumb|arm-new|debugger|remote|expr|exprNode|armdis|2xSaI|admame|motionblur|pixel|simple2x|tvmode|bilinear|interframe|scanline|hq2x|lq2x|hq_shared|getopt|win32)[^/]*$')
python3 $(dirname $0)/stubpng.py $S/Util.cpp
for f in $SRCS $(dirname $0)/stubs.cpp $S/gb/*.cpp $T; do g++ $F -c "$f" -o $B/$(basename $(dirname $f))_$(basename $f .cpp).o 2>>$B/err.log || { echo "FAIL $f"; tail -5 $B/err.log; }; done
for f in $S/memgzio.c; do [ -f $f ] && gcc -O2 -w -I$S -c $f -o $B/c_$(basename $f .c).o; done
g++ -o $O $B/*.o -lz > $B/link.log 2>&1; grep -oE "undefined reference to .[^ ]*|multiple definition of .[^ ]*|error.*" $B/link.log | sort | uniq -c | head -20
ls -l $O 2>/dev/null; echo BUILD_END
