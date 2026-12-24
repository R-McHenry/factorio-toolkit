cd /home/user/work/plan2; PY=../timeplan/venv/bin/python; L=old/x_kinds.json
for g in 200000 20000; do for s in "0 0" "2 0" "0 1" "2 1"; do set -- $s; timeout 260 $PY sat.py $g $1 $2 0.5 $([ $1 = 2 ] && echo 170 || echo 60) n_${g}_$1$2.json mb3 40 $L > n_${g}_$1$2.out 2>&1; done; done
