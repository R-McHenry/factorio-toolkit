#!/usr/bin/env bash
# What a layer really delivers: its save played on in a bench of its own, with drains at the ends of its belts.
# drained.sh FROM_BENCH SAVE MINUTES ITEMS X,Y ...   -> plates made a minute, on bench drain-SAVE
set -e; cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio}
from=$1 save=$2 min=$3 items=$4; shift 4; B=.game/drain-$save
[ -e $B ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
cp .game/$from/planner/write/saves/$save.* $B/planner/write/saves/
python3.12 -m fk sim load $save --folder $B | tail -1
python3.12 -m fk game --file keystone/lua/drain.lua "$@" --sim --folder $B
printf 'at +%sm\n' "$min" > $B/drain.plan; printf '[ at +%sm\n]\nend +%sm\n' "$min" "$min" > $B/drain.plan
python3.12 -m fk sim play $B/drain.plan --fresh --folder $B > $B/drain.out 2>&1 || tail -3 $B/drain.out
python3.12 -m fk sim table $B/plays/drain.jsonl --items $items | grep "^0h\|^  *time\|^time" | cut -c1-140 | tail -8
python3.12 -m fk alerts --sim --folder $B | cut -c1-200
