#!/bin/bash
# p.sh END ITEMS [args]: write the plan, play it from the start (or --from SAVE), show table, stock, alerts
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
e=$1; it=$2; shift 2; python make_plan.py || exit 1
python -u play.py tern.plan --end +$e "$@" > r1.txt 2>&1
grep -vE "it never started|^undone|cut @|out/p_|out/f_|wire @|spider.lua|never fired|record:" r1.txt | cut -c1-250 | tail -${N:-14}
python -m fk sim table tern --folder "$G" --items $it,power > last.txt
python - <<'P'
import re
L=[l.rstrip('\n') for l in open('last.txt') if re.match(r'^(time|\d+h\d+m\d+s) +',l) and not re.search('carry|paste|turn @|wire|cut @|game --file|research auto',l)]
rows=[re.split(r'\s{2,}',l.strip()) for l in L]
ab=lambda c:{'power made':'made','power used':'used'}.get(c,''.join(p[:4] for p in c.split('-')))
rows[0]=[ab(c) for c in rows[0]]
w=[max(len(r[i][:12]) if i<len(r) else 0 for r in rows) for i in range(len(rows[0]))]
for r in rows: print(' '.join(c[:12].rjust(w[i]) for i,c in enumerate(r[:len(w)])))
P
python -m fk stock --sim --folder "$G" > stock.txt; head -${S:-24} stock.txt | awk 'NR>1{printf "%s; ",$0} END{print ""}' | tr -s ' '
python -m fk alerts --sim --folder "$G" | cut -c1-300
