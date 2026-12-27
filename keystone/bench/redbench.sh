#!/usr/bin/env bash
# The red circuit supply on bare ground: redbench.sh N FOLDER [MINUTES] [COPPER GREEN PLASTIC]  -> .game/FOLDER
# Each of the last three: full (default), half (15 a second), N or S (one lane only, side-loaded from that side).
# A layout already in .game/mod is used as it is: delete it after changing red.fk.
. $HOME/e; export FK_HINDSIGHT=off
n=$1 B=.game/$2 min=${3:-7} belt=fast G="--sim --folder .game/$2" w=$((45 * $1 + 3))
m() { [ "$1" = full ] || [ -z "$1" ] || echo ":$1"; }
[ -e .game/mod/red-$n-fast-transport-belt.fkp ] || python3.12 keystone/bench/redmake.py $n fast-transport-belt | grep -v Budget
[ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B > /dev/null
python3.12 -m fk game --file keystone/bench/ground.lua 40,40 $w 22 $G
python3.12 -m fk paste .game/mod/red-$n-fast-transport-belt.fkp @40,40 $G | tail -3 | cut -c1-200
python3.12 -m fk game --file keystone/bench/redfeed.lua 40,40 fast-loader in:copper-plate@0,0$(m $4) in:electronic-circuit@0,9$(m $5) in:plastic-bar@0,10$(m $6) out:0,2 $G
st() { python3.12 -m fk game --file keystone/bench/redstat.lua 40,40 $w 18 $G; }
cl() { python3.12 -m fk game --file keystone/bench/redcells.lua 40,40 $n $G; }
measure() { # warm-up minutes, steady minutes
  python3.12 -m fk sim run $1m --folder $B > /dev/null; st > $B/s0; cl > $B/c0
  python3.12 -m fk sim run $2m --folder $B > /dev/null; st > $B/s1; cl > $B/c1
  python3 - $B <<'PY'
import sys, re
r = lambda f: open(sys.argv[1] + f).read()
a, b = r("/s0"), r("/s1")
nums = lambda t: [int(v) for v in re.findall(r"\d+", t)]
x, y = nums(a.splitlines()[0]), nums(b.splitlines()[0]); m = (y[0] - x[0]) / 3600
print(f"{m:.2f} min, per minute: red {(y[1]-x[1])/m:.0f} cable {(y[2]-x[2])/m:.0f} used copper {(y[3]-x[3])/m:.0f} green {(y[4]-x[4])/m:.0f} plastic {(y[5]-x[5])/m:.0f}")
print(b.split("\n", 1)[1].strip())
c, d = r("/c0").splitlines(), r("/c1").splitlines()
print("red a minute by cell:", [round((nums(q)[1] - nums(p)[1]) / m) for p, q in zip(c, d)])
print("belt lanes at cell west edges (row:left+right):", " | ".join(l.split("edge ")[1] for l in d if "edge " in l))
PY
}
measure ${WARM:-3} $min
if [[ "$4 $5 $6" == *half* ]]; then
  echo "-- the short input made full again:"
  python3.12 -m fk game --file keystone/bench/redfix.lua 40,40 $G; measure 3 5
fi
python3.12 -m fk sim stop --folder $B > /dev/null
