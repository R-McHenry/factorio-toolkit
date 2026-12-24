#!/bin/bash
# lspl.sh END: keeps the last play's record, then plays on from the newest checkpoint that fits
export PYTHONPATH='C:\fk'; cd /c/fk/tern
bash killp.sh; t=$(date +%H%M); cp /c/fk/.game/tern/plays/ts.jsonl /c/fk/.game/tern/plays/old_$t.jsonl; cp ts.txt ts_$t.txt
cp ts.plan /c/fk/.game/tern/plays/old_$t.plan; python make_plan.py || exit 1
nohup bash s.sh ${1:-150m} > snaps.txt 2>&1 &
