#!/usr/bin/env bash
# Shelf's own test, away from the run's sites: modbench.sh N X,Y ORE PLATE    -> plates a minute out of the port
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
n=$1 at=$2 ore=$3 plate=$4; B=.game/mod-$n; G="--sim --folder $B"; x=${at%,*} y=${at#*,}
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/lua/shelfbench.lua setup $at $n $ore $G
python3.12 -m fk paste .game/mod/shelf-n$n.fkp @$at $G | tail -2 | cut -c1-200
python3.12 -m fk game --file keystone/lua/shelfbench.lua feed $at $n $ore $G
python3.12 -m fk game --file keystone/lua/drain.lua $((x + 3 * n)),$((y + 6)) $G
printf '[ at +9m\n  warn "measured"\n]\nend +10m\n' > $B/m.plan; python3.12 -m fk sim play $B/m.plan --fresh --folder $B > $B/m.out 2>&1 || tail -2 $B/m.out
python3.12 -m fk sim table $B/plays/m.jsonl --items $plate,coal | grep "^[0-9]h" | cut -c1-80 | tail -5
python3.12 -m fk inspect $x,$((y+3)),$((x+3*n)),$((y+4)) $G | grep furnace | sed 's/.*furnace N \([a-z_]*\).*/\1/' | sort | uniq -c; python3.12 -m fk sim stop --folder $B > /dev/null
