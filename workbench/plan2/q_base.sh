cd /home/user/work/plan2; PY=../timeplan/venv/bin/python; L=$1
for a in 0.5 0.0166667; do for m in none m mb m3 mb3; do timeout 300 $PY search.py $m $a plain 95 7 $L v_${m}_$a.json > v_${m}_$a.out 2>&1; done; done
