#!/usr/bin/env bash
# Plays stages one after another in one folder, each until its own save: stages.sh FOLDER PLAN:SAVE ...    e.g. stages.sh .game/run l1:l1b r1:r1 m2:m2 m3:m3b      (says how each ended; about 8 minutes for these four)
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=0; F=$1; shift
for s in "$@"; do p=${s%:*} want=${s#*:}
  python3.12 -m fk sim stop --folder $F > /dev/null 2>&1; python3.12 -m fk sim play keystone/$p.plan --fresh --background --folder $F > $F/$p.start 2>&1 || { cat $F/$p.start; exit 1; }
  sleep 5; for i in $(seq 1 400); do grep -q " save $want\$" $F/plays/$p.log && break; python3.12 -m fk sim status --folder $F 2>/dev/null | grep -q "running .* s" || { echo "$p ended without $want"; tail -3 $F/plays/$p.log; exit 1; }; sleep 2; done
  sleep 2; echo "$p: $(grep " save $want\$" $F/plays/$p.log)"; python3.12 -m fk alerts --sim --folder $F | cut -c1-150 | grep "lost\|material\|reach"
done
