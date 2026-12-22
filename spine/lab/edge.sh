# the far ship on the bench from nothing to the edge: filled as launches would fill it, then off; its log in $TMP/voyage.txt
# bash lab/edge.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'; B="--sim --folder $L"
while python -m fk sim status --folder $L | grep -q "run .* running"; do sleep 2; done
bash lab/albatross.sh > $TMP/alb.txt 2>&1
have() { python -m fk game "for _,p in pairs(game.forces.player.platforms) do if p.name=='albatross' then rcon.print(p.hub.get_item_count('$1')) end end" $B | tail -1; }
python -m fk game --file lab/stock.lua name=albatross copper-cable=2300 steel-plate=1200 railgun-turret=3 $B >> $TMP/alb.txt
for i in $(seq 1 60); do
  python -m fk sim run 5m --folder $L > /dev/null
  echo "rockets $(have rocket) rail $(have railgun-ammo) explosives $(have explosives) plates $(have iron-plate)" >> $TMP/alb.txt
  [ "$(have explosives)" -lt 500 ] && python -m fk game --file lab/stock.lua name=albatross explosives=2000 iron-plate=1500 $B >> $TMP/alb.txt
  [ "$(have rocket)" -ge 2300 ] && [ "$(have railgun-ammo)" -ge 240 ] && break
done
python -m fk game --file lab/stock.lua name=albatross explosives=3000 iron-plate=1000 $B >> $TMP/alb.txt
python -m fk game --file lua/route.lua name=albatross "nauvis:ice>120,carbon>200,firearm-magazine>450" "fulgora:ice>200,carbon>200,firearm-magazine>400" "aquilo:ice>200,firearm-magazine>400" "solar-system-edge:quiet>60" $B >> $TMP/alb.txt 2>&1
bash lab/voyage.sh $1 > $TMP/voyage.txt 2>&1
