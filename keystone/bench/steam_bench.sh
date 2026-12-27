#!/usr/bin/env bash
# The steam block, alone on its own grid: steam_bench.sh setup|count FOLDER (under .game/) NAME N PUMPS MW [NAME N PUMPS MW ...]
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1
cmd=$1 B=.game/$2; G="--sim --folder $B"; H=keystone/bench; shift 2
if [ $cmd = setup ]; then
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
  python3.12 -m fk game --file $H/mine_peace.lua $G < /dev/null
fi
y=40
while [ $# -ge 4 ]; do
  name=$1 n=$2 p=$3 mw=$4; shift 4
  if [ $cmd = setup ]; then
    python3.12 $H/steam_make.py $n $p | grep -E "complete|ERR"
    python3.12 -m fk game --file $H/ground.lua 40,$y $((35*n+1)) 14 $G < /dev/null
    python3.12 -m fk game --file $H/steam_feed.lua 40,$y shore $G < /dev/null
    python3.12 -m fk paste .game/mod/steam-$n-$p.fkp @40,$y $G < /dev/null | tail -2 | cut -c1-200
    python3.12 -m fk game --file $H/steam_feed.lua 40,$y $mw $G < /dev/null
  else
    python3.12 -m fk game --file $H/steam_stat.lua $name 40,$y $((35*n+1)) $G < /dev/null
  fi
  y=$((y+60))
done
