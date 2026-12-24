# the far ship on the bench: a platform stocked as a launch campaign would leave it, floor, ship, its hub wired
# bash lab/albatross.sh
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'
B="--sim --folder $L"
[ -n "$1" ] && P=$1 || P=$(python -m fk game --file lab/orbit.lua name=albatross planet=nauvis utility=1 space-platform-foundation=2200 $B | grep -o "platform-[0-9]*" | head -1)
echo "$P"; echo "$P" > "$TMP/ship"
python -m fk game --file out/albatross_floor.lua surface=$P $B
python -m fk sim run 6m --folder $L | tail -1 | cut -c1-120
for f in albatross albatross_rail; do python -m fk paste out/$f.fkp @0,0 on $P $B | tail -2 | cut -c1-300; done
python -m fk game --file lab/mouths.lua $P $B
python -m fk game "local s=game.surfaces['$P'] local p=s.find_entity('medium-electric-pole',{-1.5,-4.5}) local w=p.get_wire_connector(defines.wire_connector_id.circuit_red,true) rcon.print('hub wire '..tostring(s.platform.hub.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(w)))" $B
python -m fk game --file lab/stock.lua name=albatross uranium-fuel-cell=20 explosives=2600 steel-plate=300 copper-cable=400 iron-plate=5000 speed-module=4 fast-transport-belt=30 fast-inserter=5 inserter=5 medium-electric-pole=5 gun-turret=4 rocket-turret=2 space-platform-foundation=100 repair-pack=50 iron-ore=200 carbon=250 ice=300 firearm-magazine=200 rocket=600 $B
python -m fk sim run 2m --folder $L | tail -1 | cut -c1-120
python -m fk game --file lab/flight.lua $P $B
