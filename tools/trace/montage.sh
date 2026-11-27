#!/bin/sh
# montage.sh out.png files...  (labels each tile with its file name)
out=$1; shift
i=0; args=""; filt=""
for f in "$@"; do args="$args -i $f"; lab=$(basename $f .ppm | sed 's/.*_s/song /;s/_/ f/'); filt="$filt[$i:v]scale=480:320:flags=neighbor,drawtext=text='$lab':x=4:y=4:fontsize=22:fontcolor=yellow:box=1:boxcolor=black[v$i];"; i=$((i+1)); done
n=$i; cols=3; [ $n -lt 3 ] && cols=$n; rows=$(( (n+cols-1)/cols ))
st=""; j=0; while [ $j -lt $n ]; do st="$st[v$j]"; j=$((j+1)); done
ffmpeg -v error -y $args -filter_complex "${filt}${st}xstack=inputs=$n:layout=$(python3 -c "
n=$n;c=$cols
print('|'.join(f'{(k%c)*480}_{(k//c)*320}' for k in range(n)))"):fill=black" "$out"
