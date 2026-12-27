#!/bin/bash
# The bench fight (step 1): turrets put there by script, everything else as the start plan left it.
#   vulc_worm_fight.sh PUT_AT_MIN COLS ROWS MAGS DAMAGE SPEED END_MIN [ammo=piercing-rounds-magazine] [mines=X:Y:COLS:ROWS se=3]
# needs the save vend in .game/worm3 (vulc_tung_start.plan's `save vend`, copied over). The block is at -128,-32.
. $HOME/e; export FK_HINDSIGHT=off
printf 'from vend\non look repeat 1s when time >= %sm do game --file vulc_worm_fight.lua look\n[\n  when time >= %sm\n  game --file vulc_worm_fight.lua put -128,-32 cols=%s rows=%s rounds=%s ppd=%s wss=%s %s %s\n]\nend +%sm\n' $1 $1 $2 $3 $4 $5 $6 "$8" "$9" $7 > keystone/bench/vulc_worm_run.plan
timeout 570 python3.12 -m fk sim play keystone/bench/vulc_worm_run.plan --fresh --folder .game/worm3 > /dev/null 2>&1
python3.12 keystone/bench/vulc_worm_sum.py .game/worm3/plays/vulc_worm_run.jsonl
