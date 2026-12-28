. /tmp/claude-0/s/080231893408/scratchpad/env.sh
S=/tmp/claude-0/s/080231893408/scratchpad
for a in "spc1000" "scan" "cleanroom" "incubator" "capsule" "dragon" "automaton" "dock" "keeper" "dog" "spc1000 explode" "scan explode"; do
  $P $S/part1.py $a >> $S/parts.log 2>&1 || echo "失敗 $a"
  python3 - "$a" <<'PY'
import sys,glob,os
from PIL import Image
a=sys.argv[1].split(); d='/tmp/claude-0/s/080231893408/scratchpad/part/'+a[0]+('_x' if len(a)>1 else '')
for f in sorted(glob.glob(d+'/*.png')):
    Image.open(f).convert('RGB').save(f[:-4]+'.jpg',quality=84,optimize=True); os.remove(f)
print('整えた',d)
PY
done
touch $S/parts.done; echo ぜんぶ終わり
