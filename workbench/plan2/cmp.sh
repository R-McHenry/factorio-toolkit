cd /home/user/work/plan2; PY=../timeplan/venv/bin/python
(for s in 1 2; do $PY search.py mb3 0.5 plain 270 $s r_mb3.json x_plain$s.json > x_plain$s.out 2>&1; done) & (for s in 1 2; do $PY search.py mb3 0.5 kinds 270 $s r_mb3.json x_kinds$s.json > x_kinds$s.out 2>&1; done) & wait
tail -qn 1 x_plain?.out x_kinds?.out
