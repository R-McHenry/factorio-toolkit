#!/usr/bin/env bash
# The smelter rows on bare ground, all in one game: smelter_bench.sh setup|count|... FOLDER (under .game/)
#   setup F    compile and lay P3 P8 S1 S3 S8, feed them       count F   one line a block
. $HOME/e; export FK_HINDSIGHT=off FK_CHECKPOINT_HOURS=1
cmd=$1 B=.game/$2; G="--sim --folder $B"; H=keystone/bench
# name kind n x y height
BLOCKS="P3 plates 3 40 40 13
P8 plates 8 40 70 13
S1 steel 1 40 100 21
S3 steel 3 40 140 21
S8 steel 8 40 180 21"
width() { [ $1 = plates ] && echo $((6 + 6 * $2)) || echo $((7 + 6 * $2)); }
case $cmd in
setup)
  [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
  python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
  while read name kind n x y h; do
    python3.12 $H/smelter_make.py $kind $n | grep -E "complete|ERR|Verdict"
    python3.12 -m fk game --file $H/ground.lua $x,$y $(width $kind $n) $h $G < /dev/null
    python3.12 -m fk paste .game/mod/smelter-$kind-$n.fkp @$x,$y $G < /dev/null | tail -2 | cut -c1-200
    if [ $kind = plates ]; then ports="in:iron-ore@4 out:6 in:coal@8"; else ports="in:iron-ore@4 in:coal@8 out:11"; fi
    python3.12 -m fk game --file $H/smelter_feed.lua $x,$y $ports $G < /dev/null | tr '\n' ' '; echo
  done <<< "$BLOCKS" ;;
count)
  while read name kind n x y h; do
    python3.12 -m fk game --file $H/smelter_count.lua $name $x,$y $((6 + 6 * 9)) $h $G < /dev/null
  done <<< "$BLOCKS" ;;
esac
