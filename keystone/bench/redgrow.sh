#!/usr/bin/env bash
# Growing a running row: redgrow.sh FOLDER  -> paste n=1, run; paste n=2 over it, run; paste n=5 over that, run.
# Each time: every entity that stood is still there with the same number, and the output a minute.
. $HOME/e; export FK_HINDSIGHT=off
B=.game/$1 G="--sim --folder .game/$1"
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/bench/ground.lua 40,40 228 22 $G
p() { python3.12 -m fk paste .game/mod/red-$1-fast-transport-belt.fkp @40,40 $G | tail -3 | cut -c1-200; }
stamp() { python3.12 -m fk game --file keystone/bench/stamp.lua 40,40 228 18 $G | grep . | sort > $B/$1; }
made() { python3.12 -m fk game --file keystone/bench/redstat.lua 40,40 228 18 $G | head -1 | awk '{print $2, $4}'; }
rate() { python3.12 -m fk sim run $1m --folder $B > /dev/null; read t0 r0 <<< "$(made)"; python3.12 -m fk sim run 5m --folder $B > /dev/null; read t1 r1 <<< "$(made)"
  echo "n=$2: red a minute $(( (r1 - r0) * 3600 / (t1 - t0) ))"; }
p 1
python3.12 -m fk game --file keystone/bench/redfeed.lua 40,40 fast-loader in:copper-plate@0,0 in:electronic-circuit@0,9 in:plastic-bar@0,10 out:0,2 $G | grep -v " ok"
rate 2 1; stamp s1
p 2; stamp s1b; echo "of $(wc -l < $B/s1) standing things, gone or changed after pasting n=2: $(comm -23 $B/s1 $B/s1b | wc -l); now $(wc -l < $B/s1b)"
rate 2 2; stamp s2
p 5; stamp s2b; echo "of $(wc -l < $B/s2) standing things, gone or changed after pasting n=5: $(comm -23 $B/s2 $B/s2b | wc -l); now $(wc -l < $B/s2b)"
rate 3 5
python3.12 -m fk sim stop --folder $B | tail -1
