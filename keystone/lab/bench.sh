#!/usr/bin/env bash
# Any module's own test on bare ground, in the background: bench.sh FILE X,Y W H MINUTES OUT_DX,DY "TECHS" FEED...
#   ON=space in front: on a platform instead of on nauvis.  FILE is .game/mod/FILE.fkp from modcheck.py; FEED is ITEM@DX,DY,HANDS[f] (anybench.lua).   Its table: bench.sh read FILE ITEMS
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
if [ "$1" = read ]; then B=.game/b-$2; python3.12 -m fk sim table $B/plays/m.jsonl --items $3 > $B/t.txt; grep "^[0-9]h" $B/t.txt | cut -c1-140 | tail -7; python3.12 -m fk alerts --sim --folder $B > $B/a.txt; cut -c1-200 $B/a.txt; exit; fi
f=$1 at=$2 w=$3 h=$4 min=$5 out=$6 tech=$7; shift 7; B=.game/b-$f; G="--sim --folder $B"; x=${at%,*} y=${at#*,}
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/lua/anybench.lua setup $at $w $h $tech ${ON:+on=$ON} $G > $B/g.txt; cat $B/g.txt; S=$(grep -o "platform-[0-9]*" $B/g.txt)
python3.12 -m fk paste .game/mod/$f.fkp @$at ${S:+on $S} $G > $B/p.txt; tail -1 $B/p.txt
python3.12 -m fk game --file keystone/lua/anybench.lua feed $at "$@" $G > $B/f.txt; cat $B/f.txt; grep -q "one power" $B/f.txt || exit 1
python3.12 -m fk game --file keystone/lua/drain.lua $((x + ${out%,*})),$((y + ${out#*,})) $G
[ -n "$ONLY" ] && python3.12 -m fk game --file keystone/lua/drain_only.lua $((x + ${out%,*})),$((y + ${out#*,})) $ONLY $G
printf "[ at +$((min - 1))m\n  warn \"measured\"\n]\nend +${min}m\n" > $B/m.plan; python3.12 -m fk sim play $B/m.plan --fresh --background --folder $B > $B/m.out; tail -1 $B/m.out | cut -c1-60
