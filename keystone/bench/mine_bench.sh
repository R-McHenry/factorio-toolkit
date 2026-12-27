#!/usr/bin/env bash
# The mine into its smelter on a real patch: mine_bench.sh setup|count FOLDER (under .game/)
#   P555  Plates 8, ore strips 5+5+5 (60 drills), coal 1        P666  the same with 6+6+6 (72 drills)
#   S555  Steel 8, strips 5+5+5, coal 2                         Prun  P555 on a thin patch, thinnest at the open (east) end
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1
cmd=$1 B=.game/$2; G="--sim --folder $B"; H=keystone/bench
BLOCKS="P555 plates 5,5,5 1 100 40 2000 2000
P666 plates 6,6,6 1 100 120 2000 2000
S555 steel 5,5,5 2 100 200 2000 2000
Prun plates 5,5,5 1 100 280 32 8"
case $cmd in
setup)
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null; python3.12 -m fk game --file $H/mine_peace.lua $G < /dev/null
  while read name kind strips coal x y a b; do
    python3.12 $H/mine_make.py $kind $strips $coal | grep -E "complete|ERR|Verdict|poles|cover"
    python3.12 -m fk game --file $H/ground.lua $((x-68)),$y 130 42 $G < /dev/null
    python3.12 -m fk game --file $H/mine_ore.lua iron-ore $((x-21-7*${strips%%,*})),$((y+19)) $((2+7*${strips%%,*})) 23 $a $b $G < /dev/null
    python3.12 -m fk game --file $H/mine_ore.lua coal $((x-16)),$((y+19)) $((2+7*coal)) 9 2000 $G < /dev/null
    python3.12 -m fk paste .game/mod/mine-$kind.fkp @$x,$y $G < /dev/null | tail -3 | cut -c1-200
    if [ $kind = plates ]; then ports=out:6; else ports=out:11; fi
    python3.12 -m fk game --file $H/smelter_feed.lua $x,$y $ports $G < /dev/null
  done <<< "$BLOCKS" ;;
count)
  while read name kind strips coal x y a b; do
    python3.12 -m fk game --file $H/mine_stat.lua $name $x,$y $G < /dev/null
  done <<< "$BLOCKS" ;;
esac
