#!/usr/bin/env bash
# The joined plan from the kit: each layer is compiled against what the last one really left, then played from its save.
#   chain.sh BENCH [LAYER ...]      the layers in LAYERS from the first named (default: all). Log: .game/BENCH/chain.log
# A layer is PLAN:MAKE:SAVE. It stops at the first compile that is not clean or play that does not finish.
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
LAYERS="opening:make_opening:f1 shelf:make_shelf:f2 mall:make_mall:f3 shelf2:make_shelf2:f4a science:make_science:f4 steel:make_steel:f5 blue:make_f6:f6"
B=.game/$1; from=$2; L=$B/chain.log; fk="python3.12 -m fk"
[ -e $B ] || $fk sim start --kickoff --folder $B > /dev/null
: > $L
for l in $LAYERS; do
  IFS=: read p m s <<< "$l"
  if [ -n "$from" ] && [ "$p" != "$from" ]; then continue; fi; from=
  t=$(date +%s); python3.12 keystone/$m.py > $B/$m.out 2>&1 || { echo "$p: does not compile: $(tail -1 $B/$m.out | cut -c1-200)" >> $L; break; }
  if grep -q "OVERLAP\|OUTSIDE\|findings\|NO PART" $B/$m.out; then echo "$p: compile: $(grep 'OVERLAP\|OUTSIDE\|findings\|NO PART' $B/$m.out | head -2 | tr '\n' ' ' | cut -c1-250)" >> $L; break; fi
  $fk sim play keystone/$p.plan --fresh --folder $B > $B/$p.out 2>&1; r=$?
  echo "$p: exit $r, $(($(date +%s) - t)) s | $(grep "save $s" $B/$p.out | tail -1 | cut -c1-60) $(grep 'never done' $B/$p.out | head -1 | cut -c1-260)" >> $L
  [ $r = 0 ] || break
  $fk sim load $s --folder $B > /dev/null; $fk read --sim --folder $B -o keystone/$s.json > /dev/null
done
echo end >> $L
