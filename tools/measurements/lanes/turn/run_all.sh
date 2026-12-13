#!/bin/sh
# One game at a time: the three arms, then the hourglass cases.
cd /c/Users/Admin/AppData/Local/Temp/claude/s/304656805346/scratchpad/turn31 || exit 1
D=/c/fk/tools/measurements/lanes/turn
for a in fast-inserter inserter burner-inserter; do
  python $D/plain.py $a $D/plain_$a > $D/plain_$a.out 2>&1
done
python $D/hg.py $D/hg_a.fkp $D/hg_a.log
python $D/hg.py $D/hg_b.fkp $D/hg_b.log
python $D/hg.py $D/hg_a.fkp $D/hg_a_free.log 10
python $D/hg.py $D/hg_b.fkp $D/hg_b_free.log 10
