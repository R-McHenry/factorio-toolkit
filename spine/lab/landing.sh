# A planet's block of spine.plan on the survey bench, from nothing: the silo yard with every trip in chests, the real swallow over it.
# AGAIN=1 goes on from the newest checkpoint the changed block still has.
# Any planet may come first: the ones before it get a bench yard (lab/dock.lua).
# bash lab/landing.sh PLANET[,PLANET] END [LINES] [BENCH]      BENCH: the game folder, C:\fk\.game\spine-BENCH (survey); END: the plan's end, 1h12m35s (the game's clock) or 5h (from the start)
export PYTHONPATH=C:/fk; cd /c/fk/spine; N=spine-${4:-survey}; D="C:\\fk\\.game\\$N"; B="--sim --folder $D"
python lab/block.py $1 ${2:-5h}; P=${1%%,*}
if [ -z "$AGAIN" ]; then
python -m fk sim stop --folder $D > /dev/null; python -m fk sim stop --folder $D > /dev/null; rm -f /c/fk/.game/$N/checkpoints/play-*.json      # the first stop ends a play, the second the game; those of another dock, and the one the stop left
python -m fk sim start $([ -f /c/fk/.game/$N/planner/world.json ] || echo --kickoff) --folder $D | tail -1 | cut -c1-100
python lab/freight.py $P > lab/.dock-$P.lua; cat lab/dock.lua >> lab/.dock-$P.lua
python -m fk game --file lab/.dock-$P.lua $B
for S in platform-1:swallow platform-2:martin; do
python -m fk game --file lab/stock.lua name=${S#*:} space-platform-foundation=1000 firearm-magazine=350 iron-plate=400 ice=100 carbon=100 $B
python -m fk game --file out/swallow_floor.lua surface=${S%:*} $B; done
python -m fk sim run 4m --folder $D > /dev/null
for S in platform-1 platform-2; do
python -m fk paste out/swallow.fkp @0,0 on $S $B | tail -1 | cut -c1-200
python -m fk game --file lab/mouths.lua $S $B
python -m fk wire @0,0 space-platform-hub @-2,-5 medium-electric-pole red on $S $B | tail -1 | cut -c1-200; done
[ $P = gleba ] || [ $P = aquilo ] && python -m fk game --file out/cargo_gleba.lua hub=martin trip=own as=own $B
[ $P = vulcanus ] || python -m fk game --file out/cargo_vulcanus.lua hub=swallow trip=own as=own $B      # its rounds, asked for in Vulcanus's block
printf '[ save dock ]\n' > lab/.save.plan; python -m fk sim play lab/.save.plan --folder $D | tail -1 | cut -c1-200
fi
python -m fk sim play lab/.$P.plan --folder $D | tail -${3:-3} | cut -c1-300
