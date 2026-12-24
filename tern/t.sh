#!/bin/bash
# t.sh PLAN ITEMS [play args]: play, then the table and the alerts
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
p=$1; it=$2; shift 2
[ "$p" = tern ] && python make_plan.py
python -u play.py $p.plan "$@" | grep -vE "it never started|^undone|cut @|out/p_|out/f_|wire @|spider.lua"
python -m fk sim table $p --folder "$G" --items $it,power | grep -E "^time|^[0-9]+h[0-9]+m[0-9]+s +[-0-9]" | grep -vE "carry|paste" > last.txt
python - <<'P'
# the table with narrow columns
L=[l.rstrip('\n') for l in open('last.txt')]
import re
rows=[re.split(r'\s{2,}',l.strip()) for l in L]
w=[min(14,max(len(r[i][-14:] if j==0 else r[i]) if i<len(r) else 0 for j,r in enumerate(rows))) for i in range(len(rows[0]))]
for j,r in enumerate(rows): print(' '.join((c[-14:] if j==0 else c[:14]).rjust(w[i]) for i,c in enumerate(r)))
P
python -m fk alerts --sim --folder "$G" | cut -c1-300
