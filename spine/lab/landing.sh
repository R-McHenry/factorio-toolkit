# A planet's block of spine.plan on the survey bench, from nothing: the silo yard with every trip in chests, the real swallow over it.
# bash lab/landing.sh PLANET END [LINES]      END: the plan's end, 1h12m35s (the game's clock) or 5h (from the start)
export PYTHONPATH=C:/fk; cd /c/fk/spine; D='C:\fk\.game\spine-survey'; B="--sim --folder $D"
python lab/block.py $1 ${2:-5h}
python -m fk sim stop --folder $D > /dev/null; python -m fk sim start --folder $D | tail -1 | cut -c1-100
(sed '/^-- One list/,$d' out/cargo_$1.lua; cat lab/dock.lua) > lab/.dock.lua
python -m fk game --file lab/.dock.lua $B
S=platform-1
python -m fk game --file lab/stock.lua name=swallow space-platform-foundation=900 firearm-magazine=350 iron-plate=400 ice=100 carbon=100 $B
python -m fk game --file out/swallow_floor.lua surface=$S $B
python -m fk sim run 4m --folder $D > /dev/null
python -m fk paste out/swallow.fkp @0,0 on $S $B | tail -1 | cut -c1-200
python -m fk game --file lab/mouths.lua $S $B
python -m fk wire @0,0 space-platform-hub @-2,-5 medium-electric-pole red on $S $B | tail -1 | cut -c1-200
python -m fk sim play lab/.$1.plan --fresh --folder $D | tail -${3:-3} | cut -c1-300
