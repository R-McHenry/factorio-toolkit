#!/bin/bash
# lspz.sh END: lspl.sh on the EliteDesk: keeps the last play's record, remakes the plan, sends the checkpoint it resumes from and plays on there
export PYTHONPATH='C:\fk' Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py; cd /c/fk/tern
python make_plan.py || exit 1
python -c "from fk.planner import plan as P; P.parse(open('tern.plan',encoding='utf-8').read())" || exit 1
# (the play goes on where the new plan would start from nothing: `lspz.sh END anyway` stops it all the same)
if [ "$2" != anyway ]; then m=$(tail -3 ts.txt | grep -oE '[0-9]+h[0-9]+m' | tail -1 | awk -Fh '{print $1*60+$2+0}'); cp ts.plan run.plan; sed "s/^end +.*/end +${1:-215m}/" tern.plan > ts.plan
 python whynot.py run.plan ${m:-0} || { cp run.plan ts.plan; echo "the play goes on: lspz.sh ${1:-215m} anyway"; exit 1; }; cp run.plan ts.plan; fi
python $Z end tern; python $Z pull tern | tail -1
t=$(date +%H%M); P=/c/fk/.game/tern/plays; cp $P/zach/ts.jsonl $P/old_$t.jsonl; cp ts.txt ts_$t.txt; cp ts.plan $P/old_$t.plan
sed "s/^end +.*/end +${1:-215m}/" tern.plan > ts.plan
python $Z bring ts.plan tern || exit 1
python $Z bg tern py play.py ts.plan; echo > ts.txt
