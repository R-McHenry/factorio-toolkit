# the far ship on the bench to the edge, its hold filled at once with what it would make over Nauvis; its log in $TMP/voyage.txt
# bash lab/edge.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'; B="--sim --folder $L"
while python -m fk sim status --folder $L | grep -q "running .*s (pid"; do sleep 2; done
python -m fk game "for _,p in pairs(game.forces.player.platforms) do p.destroy(1) end" $B
sleep 1; python -m fk sim run 10s --folder $L > /dev/null
bash lab/albatross.sh > $TMP/alb.txt 2>&1
python -m fk game "for _,g in pairs(game.surfaces['$(cat $TMP/ship)'].find_entities_filtered{type='entity-ghost'}) do g.revive() end" $B      # what its floor came too late for
python -m fk game --file lab/stock.lua name=albatross railgun-turret=7 $B >> $TMP/alb.txt
python -m fk sim run 10m --folder $L > /dev/null
python -m fk game "for _,p in pairs(game.forces.player.platforms) do for _,i in pairs{'explosives','iron-plate','steel-plate','copper-cable'} do p.hub.get_inventory(1).remove{name=i,count=9999} end end" $B
python -m fk game --file lab/stock.lua name=albatross rocket=10000 firearm-magazine=5000 railgun-ammo=600 steel-plate=50 iron-plate=1500 explosives=800 $B >> $TMP/alb.txt
python -m fk game --file lua/route.lua name=albatross "nauvis:carbon>200" "fulgora:ice>110,carbon>200,thruster-fuel>10000" "aquilo:ice>110,thruster-fuel>15000" "solar-system-edge:quiet>60" $B >> $TMP/alb.txt 2>&1
python -m fk paste out/albatross_full.fkp @0,0 on $(cat $TMP/ship) $B >> $TMP/alb.txt 2>&1
python -m fk game --file lab/levels.lua explosives=8 $B >> $TMP/alb.txt
bash lab/voyage.sh $1 > $TMP/voyage.txt 2>&1
