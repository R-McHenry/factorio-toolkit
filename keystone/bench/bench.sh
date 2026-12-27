#!/usr/bin/env bash
# The circuit supply on bare ground: bench.sh N BELT [MINUTES]  -> .game/cN, table and statuses. BELT: fast|express
. $HOME/e; export FK_HINDSIGHT=off
n=$1 belt=$2 min=${3:-8} B=.game/c$1 G="--sim --folder .game/c$1" w=$((18 * $1)) l=$2-loader
python3.12 keystone/bench/make.py $n $belt-transport-belt | grep -v Budget
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/bench/ground.lua 40,40 $w 22 $G
python3.12 -m fk paste .game/mod/circuits-$n-$belt-transport-belt.fkp @40,40 $G | tail -3 | cut -c1-200
python3.12 -m fk game --file keystone/bench/feed.lua 40,40 $l in:copper-plate@0,0 in:copper-plate@0,21 in:iron-plate@0,10 out:0,11 $G
printf '[ at +%sm\n  warn "measured"\n]\nend +%sm\n' $((min - 1)) $min > $B/m.plan
python3.12 -m fk sim play $B/m.plan --fresh --background --folder $B > $B/m.out; tail -2 $B/m.out | cut -c1-200
