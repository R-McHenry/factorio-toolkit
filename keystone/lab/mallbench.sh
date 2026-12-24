#!/usr/bin/env bash
# FirstMall's own test on bare ground at X,Y, started in the background; read it with: mallbench.sh read X,Y
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
B=.game/mod-mall; G="--sim --folder $B"
if [ "$1" = read ]; then at=$2; x=${at%,*} y=${at#*,}
  python3.12 -m fk sim status --folder $B | head -1 | cut -c1-150
  python3.12 -m fk stock $G | grep -v "water\|robot\|coal\|uranium" | cut -c1-80; python3.12 -m fk game --file keystone/lua/ring.lua $x,$y,$((x + 40)),$((y + 6)) $G; python3.12 -m fk alerts $G | cut -c1-200; exit; fi
at=$1; [ -e $B/planner ] || python3.12 -m fk sim start --kickoff --folder $B > /dev/null
python3.12 -m fk sim stop --folder $B > /dev/null; python3.12 -m fk sim start --folder $B > /dev/null 2>&1; python3.12 -m fk sim load start --folder $B | tail -1
python3.12 -m fk game --file keystone/lua/mallbench.lua setup $at $G
python3.12 -m fk paste .game/mod/mall-n1.fkp @$at $G | tail -1 | cut -c1-200
python3.12 -m fk game --file keystone/lua/mallbench.lua feed $at $G
printf '[ at +29m\n  warn "measured"\n]\nend +30m\n' > $B/m.plan; python3.12 -m fk sim play $B/m.plan --fresh --background --folder $B | tail -1 | cut -c1-60
