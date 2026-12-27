#!/usr/bin/env bash
# A second row below a full one: redrows.sh FOLDER -> five cells running, then one cell pasted 18 rows down with belts of
# its own. Nothing of the first row changes, and the two together make 1,080 a minute.
. $HOME/e; export FK_HINDSIGHT=off
B=.game/$1 G="--sim --folder .game/$1"
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/bench/ground.lua 40,40 228 40 $G
p() { python3.12 -m fk paste .game/mod/red-$1-fast-transport-belt.fkp @$2 $G | tail -3 | cut -c1-200; }
feed() { python3.12 -m fk game --file keystone/bench/redfeed.lua $1 fast-loader in:copper-plate@0,0 in:electronic-circuit@0,9 in:plastic-bar@0,10 out:0,2 $G | grep -v " ok"; }
stamp() { python3.12 -m fk game --file keystone/bench/stamp.lua 40,40 228 18 $G | grep . | sort > $B/$1; }
made() { python3.12 -m fk game --file keystone/bench/redstat.lua 40,40 228 36 $G | head -1 | awk '{print $2, $4}'; }
rate() { python3.12 -m fk sim run 3m --folder $B > /dev/null; read t0 r0 <<< "$(made)"; python3.12 -m fk sim run 5m --folder $B > /dev/null; read t1 r1 <<< "$(made)"
  echo "$1: red a minute $(( (r1 - r0) * 3600 / (t1 - t0) ))"; }
p 5 40,40; feed 40,40; rate "one row of five"; stamp s1
p 1 40,58; feed 40,58; rate "with one cell below"; stamp s2
echo "of $(wc -l < $B/s1) standing things in the first row, gone or changed: $(comm -23 $B/s1 $B/s2 | wc -l)"
python3.12 -m fk sim stop --folder $B | tail -1
