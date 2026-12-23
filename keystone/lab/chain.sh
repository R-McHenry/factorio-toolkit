#!/usr/bin/env bash
# The layers one after another from the kit, each from the save the last one left: chain.sh BENCH [PLAN ...]
# Stops at the first plan that does not finish. Log: .game/BENCH/chain.log
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio}
B=.game/$1; shift; [ $# -gt 0 ] || set -- opening shelf mall
[ -e $B ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
: > $B/chain.log
for p in "$@"; do
  t=$(date +%s); python3.12 -m fk sim play keystone/$p.plan --fresh --folder $B > $B/$p.out 2>&1; r=$?
  echo "$p: exit $r, $(($(date +%s) - t)) s | $(grep -o '\[ *[0-9]*\] .*save .*' $B/$p.out | tail -1 | cut -c1-90) | $(grep 'never done' $B/$p.out | head -2 | cut -c1-220 | tr '\n' ' ')" >> $B/chain.log
  [ $r = 0 ] || break
done
echo end >> $B/chain.log
