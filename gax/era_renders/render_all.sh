set -u
SP=/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad; E=$SP/emu; B=$E/bin
IROM="$SP/irom/Iridion 3D (USA, Europe).gba"; IMIN=$SP/ihist/rip_v1/gameintro.minigsf; IIMG=$SP/ihist/gsfimg_opening.gba
SMIN="$SP/gax/sets2/Sigma Star Saga (2005-08-16)(WayForward)(Namco)[GBA]/40 BGM #40.minigsf"; SIMG=$SP/sss/gsfimg_bgm40.gba
O=$E/raw; mkdir -p $O
vba(){ VBA_OUT=$O/$1.raw VBA_SECS=$4 VBA_SQ=$3 $B/vba-$2 "$5" >/dev/null 2>&1; echo "done $1"; }
# Iridion: VBA 1.x booting the real cartridge (period method: record the game)
vba ir_vba1.2_22k 1.2 2 100 "$IROM"
vba ir_vba1.3.1 1.3.1 1 100 "$IROM"
vba ir_vba1.5.1 1.5.1 1 100 "$IROM"
vba ir_vba1.7.2 1.7.2 1 100 "$IROM"
# Sigma: VBA 1.7.2 / 1.8.0-era booting the GSF image
vba ss_vba1.7.2 1.7.2 1 50 "$SIMG"
# playgsf 0.7.1 (Highly Advanced 0.11 core)
(cd $E/pgout && rm -f output.wav && $E/pg/playgsf-0.7.1/playgsf -W -i -t 100000 "$IMIN" >/dev/null 2>&1 && mv output.wav $O/ir_playgsf.wav); echo done ir_playgsf
(cd $E/pgout && rm -f output.wav && $E/pg/playgsf-0.7.1/playgsf -W -i -t 50000 "$SMIN" >/dev/null 2>&1 && mv output.wav $O/ss_playgsf.wav); echo done ss_playgsf
# VBA-M 2010 (blargg sound) on GSF images
$B/vbam-2010 "$IIMG" $O/ir_vbam2010.raw 100 44100 >/dev/null 2>&1; echo done ir_vbam
$B/vbam-2010 "$SIMG" $O/ss_vbam2010.raw 50 44100 >/dev/null 2>&1; echo done ss_vbam
# mGBA versions on the minigsf
for t in 0.5.2 0.6.3 0.7.3 0.8.4 0.9.3 0.10.0 0.10.3 0.10.5; do
  $B/gsf2wav-$t "$IMIN" $O/ir_mgba$t.wav 48000 90 0 >/dev/null 2>&1; $B/gsf2wav-$t "$SMIN" $O/ss_mgba$t.wav 48000 45 0 >/dev/null 2>&1; echo done mgba $t
done
/home/user/NAT/tools/gsf2wav "$IMIN" $O/ir_mgba0.10.2.wav 48000 90 0 >/dev/null 2>&1; /home/user/NAT/tools/gsf2wav "$SMIN" $O/ss_mgba0.10.2.wav 48000 45 0 >/dev/null 2>&1; echo done mgba 0.10.2
# VBA 1.8.0 (distro) real-time capture of the Sigma GSF image
rm -f $O/ss_vba1.8.0.raw; SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=$O/ss_vba1.8.0.raw timeout 55 VisualBoyAdvance -c $SP/ihist/vba/q1.cfg "$SIMG" >/dev/null 2>&1; echo done ss_vba1.8.0
echo RENDER_ALL_DONE
