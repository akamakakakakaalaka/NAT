set -u
D=$PWD; ROM="$D/../irom/Iridion 3D (USA, Europe).gba"; IMG="$D/gsfimg_opening.gba"; T=112
cap_vba(){ # cfg rom out
  rm -f "$3"; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$3" timeout $T VisualBoyAdvance -c "$1" "$2" >/dev/null 2>&1; echo "vba $3 done"; }
cap_med(){ rm -f "$2"; HOME=$D/med SDL_VIDEODRIVER=dummy timeout -s INT $T /usr/games/mednafen -sound.driver dummy -sound.rate 48000 -soundrecord "$2" -video.driver softfb "$1" >/dev/null 2>&1; echo "med $2 done"; }
cap_vba vba/q2.cfg "$ROM" vba/rom_22k.raw
cap_vba vba/q1.cfg "$ROM" vba/rom_44k.raw
cap_vba vba/q1.cfg "$IMG" vba/gsf_44k.raw
cap_med "$ROM" "$D/med/rom_48k.wav"
cap_med "$IMG" "$D/med/gsf_48k.wav"
echo CAPS_DONE
