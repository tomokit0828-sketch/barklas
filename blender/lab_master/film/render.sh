cd "$(dirname "$0")"; export THR=.05
for c in $1; do ../v/bin/python -I person.py $c out/ 100 16 >> r_$c.log 2>&1; done
