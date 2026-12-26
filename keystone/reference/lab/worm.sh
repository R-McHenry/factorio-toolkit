#!/usr/bin/env bash
# One fight with the first worm of Vulcanus on the bench .game/run, from the save m6s: worm.sh X,Y COLS ROWS AMMO ROUNDS PPD WSS      prints a line each time something changed
cd "$(dirname "$0")/../.."; export FK_CHECKPOINT_HOURS=0; F=${F:-.game/run}
printf '%s\n' "# bench: one fight with the first worm of Vulcanus (written by lab/worm.sh)" "from m6s" "game --file lua/worm.lua put $1 cols=$2 rows=$3 ammo=$4 rounds=$5 ppd=$6 wss=$7${SKIP:+ skip=1}${BAIT:+ bait=$BAIT}" "on look repeat ${EVERY:-5s} when time > 0 do game --file lua/worm.lua look" "end +${8:-6m}" > keystone/worm_bench.plan
python3.12 -m fk sim stop --folder $F > /dev/null 2>&1; timeout 280 python3.12 -m fk sim play keystone/worm_bench.plan --fresh --folder $F > /dev/null 2>&1
F=$F python3.12 - <<'P'
import json
last = t0 = None
for l in open(__import__("os").environ["F"] + "/plays/worm_bench.jsonl"):
    if "turrets " not in l: continue
    d = json.loads(l); c = d["changed"]; t0 = t0 or c["tick"]; s = " | ".join(c["lines"]).replace("\n", " | ")
    if s != last: print(f'{(c["tick"] - t0) / 60:5.0f} s  {s[:200]}')
    last = s
P
