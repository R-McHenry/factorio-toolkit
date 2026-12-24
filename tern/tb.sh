#!/bin/bash
# tb.sh RECORD ITEMS: the compact table of a play, its stock and alerts
export PYTHONPATH='C:\fk' G='C:\fk\.game\tern'
python -m fk sim table $1 --folder "$G" --items $2,power > last.txt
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
