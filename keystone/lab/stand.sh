#!/usr/bin/env bash
# One of keystone/ship's drawings stood over a planet, stocked, and looked at after MIN minutes: stand.sh BENCH SHIP PLANET MIN KEY=VALUE ...
cd "$(dirname "$0")/../.."; export FK_FACTORIO=${FK_FACTORIO:-$HOME/factorio-2.1.28/factorio/bin/x64/factorio} FK_CHECKPOINT_HOURS=${FK_CHECKPOINT_HOURS:-0}
B=.game/rig-$1; G="--sim --folder $B"; ship=$2 from=$3 min=$4; shift 4
P=$(python3.12 -m fk game --file keystone/lua/ship_bench.lua make name=$ship from=$from $G); python3.12 -m fk game --file keystone/ship/out/${ship}_floor.lua surface=$P $G
python3.12 -m fk paste keystone/ship/out/$ship.fkp @0,0 on $P $G > $B/p.txt; tail -1 $B/p.txt; python3.12 -m fk game --file keystone/lua/ship_bench.lua finish "$@" $G
python3.12 -m fk sim run ${min}m --folder $B > /dev/null; python3.12 -m fk game --file keystone/lua/feed.lua x $G | cut -c1-200
