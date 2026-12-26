#!/usr/bin/env bash
# RedGreen's own test on bare ground: rgbench.sh X,Y MINUTES (in the background); its table: rgbench.sh read
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
B=.game/mod-rg; G="--sim --folder $B"
if [ "$1" = read ]; then python3.12 -m fk sim table $B/plays/m.jsonl --items automation-science-pack,logistic-science-pack,iron-gear-wheel,electronic-circuit,inserter,transport-belt > $B/t.txt; grep "^[0-9]h" $B/t.txt | cut -c1-140 | tail -7; python3.12 -m fk alerts $G > $B/a.txt; cut -c1-200 $B/a.txt; exit; fi
at=$1; x=${at%,*} y=${at#*,}; [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/lua/anybench.lua setup $at 44 25 automation-science-pack electronics steam-power automation electric-mining-drill logistics logistic-science-pack $G
python3.12 -m fk paste .game/mod/redgreen-n1.fkp @$at $G | tail -1
python3.12 -m fk game --file keystone/lua/anybench.lua feed $at iron-plate@0,6,2f copper-plate@0,18,2 $G
python3.12 -m fk game --file keystone/lua/drain.lua $((x + 43)),$((y + 10)) $G
printf "[ at +$(($2 - 1))m\n  warn \"measured\"\n]\nend +$2m\n" > $B/m.plan; python3.12 -m fk sim play $B/m.plan --fresh --background --folder $B > $B/m.out; tail -1 $B/m.out | cut -c1-60
