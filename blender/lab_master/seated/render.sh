#!/bin/bash
# render.sh "wide face rise type keys front": finished frames are skipped; two of these at once need 10 GB of memory
cd "$(dirname "$0")"; mkdir -p out
for k in $1; do case $k in wide) q="0 39";; face) q="40 71";; rise) q="72 149";; front) q="150 215";; type) q="216 241";; keys) q="242 263";; esac
THR=${THR:-.08} python -I -c "import sys; a,b=map(int,'$q'.split()); sys.argv=['x','out/','100','10']+[str(i) for i in range(a,b+1)]; exec(open('film.py').read())"; done
