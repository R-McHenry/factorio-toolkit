#!/usr/bin/env bash
# The smelter rows of 8, plain and with the backstop (second sensor splitter preferring the side tile, or the main path),
# in one game .game/bstop (start it first: fk sim start --kickoff --folder .game/bstop):
#   backstop_bench.sh setup | stat | draw N NAME...   (N tenths of the fast belt drawn; 10 all, 0 shut; a steel row makes 6 of 15 a lane)
# Time passes with: fk sim run 10m --folder .game/bstop
. $HOME/e; export FK_HINDSIGHT=off; G="--sim --folder .game/bstop"; H=keystone/bench; M=.game/bstop/mod
# name kind variant y height
BLOCKS="P8plain plates plain 40 13
P8side plates back 60 13
P8main plates main 80 13
S8plain steel plain 100 21
S8side steel back 130 21
S8main steel main 160 21
P8far plates back 190 13 60
P8vfar plates back 210 13 150
P8hold plates back 230 13
P8expr plates back 250 13
P8pulse plates back 270 13"
case $1 in
setup)
  python3.12 $H/backstop_make.py plates 8; python3.12 $H/backstop_make.py plates 8 split
  python3.12 $H/backstop_make.py steel 8; python3.12 $H/backstop_make.py steel 8 back
  cp $M/plates-8-split.fkp $M/plates-8-back.fkp    # the comparisons here are all of the splitter sensor
  for k in plates steel; do sed 's/input_priority=right/input_priority=left/' $M/$k-8-back.fkp > $M/$k-8-main.fkp; done
  while read name kind v y h tail; do
    west=0; f=$M/$kind-8.fkp
    [ $v = back ] && west=3 && f=$M/$kind-8-back.fkp
    [ $v = main ] && west=3 && f=$M/$kind-8-main.fkp
    python3.12 -m fk game --file $H/ground.lua $((40 - ${tail:-0})),$y $((80 + ${tail:-0})) $h $G < /dev/null
    python3.12 -m fk paste $f @60,$y $G < /dev/null | tail -2 | cut -c1-200
    python3.12 -m fk game --file $H/backstop_rig.lua $name 60,$y $kind $west $tail $G < /dev/null
  done <<< "$BLOCKS"
  # the two other sensors, on the same row, for comparison
  for t in "P8hold hold" "P8expr express" "P8pulse pulse"; do python3.12 -m fk game --file $H/backstop_other.lua $t $G < /dev/null; done
  python3.12 -m fk game --file $H/backstop_peace.lua x $G < /dev/null ;;
stat) python3.12 -m fk game --file $H/backstop_stat.lua $G < /dev/null ;;
draw) shift; python3.12 -m fk game --file $H/backstop_stat.lua draw "$@" $G < /dev/null ;;
esac
