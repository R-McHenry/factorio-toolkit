#!/bin/bash
# zsync.sh: brings the EliteDesk play's checkpoints, saves, record and lines home every twenty seconds, where my reading tools look for them
export PYTHONPATH='C:\fk' Z=C:/Users/Admin/zybo/factorio-design/elitedesk/zfk.py; cd /c/fk/tern
while :; do
 python $Z pull tern > zsync.txt 2>&1
 [ -f /c/fk/.game/tern/plays/zach/ts.jsonl ] && cp /c/fk/.game/tern/plays/zach/ts.jsonl /c/fk/.game/tern/plays/ts.part && mv /c/fk/.game/tern/plays/ts.part /c/fk/.game/tern/plays/ts.jsonl
 python $Z log tern 20000 > ts.part 2>/dev/null && mv ts.part ts.txt
 sleep 15
done
