#!/usr/bin/env bash
# The second fight, on a save with the worms of Vulcanus awake: worm2.sh X,Y COLS ROWS BAITX,Y ROUNDS PPD WSS [MINUTES]     (folder F, save SAVE)
cd "$(dirname "$0")/../.."; export FK_CHECKPOINT_HOURS=0; F=${F:-.game/worm}
printf '%s\n' "# bench: the second worm (written by lab/worm2.sh)" "from ${SAVE:-awake}" "game --file lua/worm2.lua $1 $2 $3 $4 rounds=$5 ppd=$6 wss=$7" "on look repeat 5s when time > 0 do game --file lua/vlook.lua" "end +${8:-12}m" > keystone/worm2_bench.plan
python3.12 -m fk sim stop --folder $F > /dev/null 2>&1; timeout 280 python3.12 -m fk sim play keystone/worm2_bench.plan --fresh --folder $F > /dev/null 2>&1
python3.12 keystone/lab/looks.py $F worm2_bench
