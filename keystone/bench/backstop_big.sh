#!/usr/bin/env bash
# RedCircuits<2> and Science<2>, plain and with their backstops, in one game .game/bstop (fk sim start --kickoff, or load
# start, first).  backstop_big.sh setup | draw PCT | stat | run [steady] [jump] [shut]  (the tables; all three: some 4 hours of game time)
. $HOME/e; export FK_HINDSIGHT=off; G="--sim --folder .game/bstop"; H=keystone/bench; M=.game/bstop/mod
# name kind variant y
BLOCKS="RedPlain red plain 40
RedBack red back 70
SciPlain science plain 100
SciBack science back 150"
case $1 in
setup)
  for k in red science; do python3.12 $H/backstop_blocks_make.py $k 2; python3.12 $H/backstop_blocks_make.py $k 2 back; done
  while read name kind v y; do
    west=0 f=$M/$kind-2.fkp; [ $v = back ] && west=3 f=$M/$kind-2-back.fkp
    h=19; [ $kind = science ] && h=37
    python3.12 -m fk game --file $H/ground.lua 66,$y 140 $h $G < /dev/null
    python3.12 -m fk paste $f @100,$y $G < /dev/null | tail -1
    python3.12 -m fk game --file $H/backstop_big_rig.lua $name 100,$y $kind $west $G < /dev/null
  done <<< "$BLOCKS"
  python3.12 -m fk game --file $H/backstop_peace.lua x $G < /dev/null ;;
draw) python3.12 -m fk game --file $H/backstop_big_stat.lua draw $2 $G < /dev/null ;;
stat) python3.12 -m fk game --file $H/backstop_big_stat.lua stat $G < /dev/null ;;
run) shift; python3.12 $H/backstop_big.py "$@" ;;
esac
