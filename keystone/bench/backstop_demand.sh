#!/usr/bin/env bash
# Plates<8> at steady part demand and at jumping demand, in one game .game/bstop (fk sim start, load start first):
# C* the counting backstop (PlatesBackstop); plain, no backstop; L* splitter sensor with 150 tiles behind it; H* splitter
# sensor gating the upper ore belt only.
#   backstop_demand.sh setup | draws | stat | run   (run: the loss table, jumps on Cjump, the stop, and a loss the
#   counter does not see; some 80 minutes of game time)
. $HOME/e; export FK_HINDSIGHT=off; G="--sim --folder .game/bstop"; H=keystone/bench; M=.game/bstop/mod
# name variant y tail draw
BLOCKS="C30 back 40 18 3
C50 back 60 18 5
C60 back 80 18 6
C70 back 100 18 7
C80 back 120 18 8
C90 back 140 18 9
Cfull back 180 18 10
Cjump back 160 18 3
Plain plain 200 18 7
L70 split 220 150 7
L90 split 240 150 9
H70 split 260 18 7
H90 split 280 18 9"
case $1 in
setup)
  python3.12 $H/backstop_make.py plates 8; python3.12 $H/backstop_make.py plates 8 back; python3.12 $H/backstop_make.py plates 8 split
  while read name v y tail draw; do
    west=3 f=$M/plates-8-$v.fkp; [ $v = plain ] && west=0 f=$M/plates-8.fkp
    python3.12 -m fk game --file $H/ground.lua $((40 - tail)),$y $((80 + tail)) 13 $G < /dev/null
    python3.12 -m fk paste $f @60,$y $G < /dev/null | tail -1
    python3.12 -m fk game --file $H/backstop_rig.lua $name 60,$y plates $west $tail $G < /dev/null
    case $name in H*) python3.12 -m fk game --file $H/backstop_half.lua $name $G < /dev/null ;; esac
  done <<< "$BLOCKS"
  python3.12 -m fk game --file $H/backstop_peace.lua x $G < /dev/null ;;
draws) while read name v y tail draw; do python3.12 -m fk game --file $H/backstop_stat.lua draw $draw $name $G < /dev/null; done <<< "$BLOCKS" ;;
stat) python3.12 -m fk game --file $H/backstop_stat.lua x $G < /dev/null ;;
run) python3.12 $H/backstop_demand.py ;;
esac
