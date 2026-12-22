# the far ship on the bench: a platform stocked as a launch campaign would leave it, floor, ship, its hub wired
# bash lab/albatross.sh
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'
B="--sim --folder $L"
P=$(python -m fk game --file lab/orbit.lua name=albatross planet=nauvis space-platform-foundation=1400 uranium-fuel-cell=20 explosives=400 steel-plate=300 copper-cable=600 iron-plate=300 iron-ore=300 carbon=300 ice=200 firearm-magazine=200 rocket=200 $B | grep -o "platform-[0-9]*" | head -1)
echo "$P"; echo "$P" > "$TMP/ship"
python -m fk game --file out/albatross_floor.lua surface=$P $B
python -m fk sim run 6m --folder $L | tail -1 | cut -c1-120
python -m fk paste out/albatross.fkp @0,0 on $P $B | tail -3 | cut -c1-300
python -m fk game --file lab/mouths.lua $P $B
python -m fk game "local s=game.surfaces['$P'] local p=s.find_entity('medium-electric-pole',{-1.5,-4.5}) local w=p.get_wire_connector(defines.wire_connector_id.circuit_red,true) rcon.print('hub wire '..tostring(s.platform.hub.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(w)))" $B
python -m fk sim run 2m --folder $L | tail -1 | cut -c1-120
python -m fk game --file lab/flight.lua $P $B
