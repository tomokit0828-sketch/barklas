. /tmp/claude-0/s/080231893408/scratchpad/env.sh
S=/tmp/claude-0/s/080231893408/scratchpad; O=$S/pano; mkdir -p $O
W=2560; H=1280; N=3; SAMP=18
run(){  # name x y
  [ -f "$O/$1.png" ] && { echo "済 $1"; return; }
  for k in $(seq 0 $((N-1))); do
    [ -f "$O/_${1}_$k.png" ] && continue
    $P $S/strip.py "$O/_${1}_$k.png" $2 $3 1.55 $k $N $W $H $SAMP >> $S/pano3.log 2>&1 || echo "失敗 $1 $k"
  done
  python3 - "$1" <<'PY'
import sys,glob
from PIL import Image
n=sys.argv[1]; O='/tmp/claude-0/s/080231893408/scratchpad/pano'
fs=sorted(glob.glob(f'{O}/_{n}_*.png'))
ims=[Image.open(f).convert('RGB') for f in fs]
if not ims: raise SystemExit(1)
w=sum(i.size[0] for i in ims); h=ims[0].size[1]
im=Image.new('RGB',(w,h)); x=0
for a in ims: im.paste(a,(x,0)); x+=a.size[0]
im.save(f'{O}/{n}.png'); im.convert('RGB').save(f'{O}/{n}.jpg',quality=82,optimize=True)
print('できた',n,im.size)
PY
  rm -f $O/_${1}_*.png
}
run 01_entry 6.2 -7.4
run 02_aisle 2.0 -4.2
run 05_machine_south 3.2 -5.6
run 03_cleanroom_front 0.3 -3.0
run 04_cleanroom_in -2.4 -5.4
run 06_machine_east 5.4 -3.6
run 07_incubator 6.4 -5.6
run 08_furnace 6.6 -3.3
run 09_shelf -0.6 -7.4
run 10_desk 4.0 0.9
run 11_winder 2.6 1.9
run 13_keeper 3.6 -0.5
run 14_dock -0.84 1.6
run 12_north 1.0 3.0
touch $S/pano.done
echo ぜんぶ終わり
