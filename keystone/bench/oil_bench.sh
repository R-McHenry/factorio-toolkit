#!/usr/bin/env bash
# The oil and plastic supplies on bare ground, all in one game: oil_bench.sh setup|count FOLDER (under .game/)
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1
cmd=$1 B=.game/$2; G="--sim --folder $B"; H=keystone/bench
# name kind n x y width height
BLOCKS="R1 refinery 1 40 40 37 21
R2 refinery 2 40 80 71 21
P1 plastic 1 40 130 7 13
P3 plastic 3 40 160 13 13
JR refinery 2 40 200 71 21
JP plastic 3 40 236 13 13"
case $cmd in
setup)
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
  python3.12 -m fk game --file $H/oil_tech.lua $G < /dev/null
  while read name kind n x y w h; do
    python3.12 $H/oil_make.py $kind $n | grep -E "complete|ERR|Verdict"
    python3.12 -m fk game --file $H/ground.lua $x,$y $w $h $G < /dev/null
    python3.12 -m fk paste .game/mod/oil-$kind-$n.fkp @$x,$y $G < /dev/null | tail -4 | cut -c1-300
    case $name in
      R?) ports="fluid:water@0,18 fluid:crude-oil@0,20 drain:0,7 drain:0,9 drain:0,11" ;;
      JR) ports="fluid:water@0,18 fluid:crude-oil@0,20" ;;
      P?) ports="fluid:petroleum-gas@0,0 coal:6 out:5" ;;
      JP) ports="coal:6 out:5" ;;
    esac
    python3.12 -m fk game --file $H/oil_feed.lua $x,$y $ports $G < /dev/null
  done <<< "$BLOCKS"
  # the join: the gas of JR to JP, west of both
  python3.12 -m fk game --file $H/oil_join.lua 40,207 40,236 $G < /dev/null ;;
count)
  while read name kind n x y w h; do
    [ -n "$3" ] && ! [[ " ${@:3} " == *" $name "* ]] && continue
    python3.12 -m fk game --file $H/oil_count.lua $name $x,$y $w $h $G < /dev/null
  done <<< "$BLOCKS" ;;
esac
