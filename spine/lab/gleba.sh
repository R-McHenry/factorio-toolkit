# bash lab/gleba.sh MINUTES: Gleba's yard, line and works anew on the bench, its nests cleared; seeds at once, spoilage
# when the first fruit runs, eggs two minutes later, then MINUTES more with a look every two
cd /c/fk/spine; export PYTHONPATH=C:/fk; L='C:\fk\.game\spine-lab'
look() { python -m fk game --file lab/outpost.lua gleba --sim --folder $L | grep -v "turbine\|pump\|silo\|networks" | cut -c1-110; python -m fk game --file lab/belt.lua gleba -79 -294 -58 -288 --sim --folder $L; }
python -m fk game 'local s=game.surfaces.gleba for _,e in pairs(s.find_entities_filtered{force={"player","enemy"}}) do if e.valid then e.destroy() end end for _,e in pairs(s.find_entities_filtered{type="entity-ghost"}) do e.destroy() end for _,e in pairs(s.find_entities_filtered{name="item-on-ground"}) do e.destroy() end rcon.print("clear")' --sim --folder $L
for f in gleba_yard gleba_jelly gleba_yumako gleba; do python -m fk paste out/$f.fkp @0,0 on gleba --sim --folder $L | tail -2 | cut -c1-300; done
python -m fk game --file lab/gleba_start.lua --sim --folder $L
python -m fk game "local s=game.surfaces.gleba for _,p in pairs(s.find_entities_filtered{type='roboport'}) do p.get_inventory(defines.inventory.roboport_robot).insert{name='logistic-robot',count=20} end" --sim --folder $L > /dev/null
python -m fk sim run 7m --folder $L >/dev/null
python -m fk game --file lab/gleba_next.lua spoilage --sim --folder $L >/dev/null
python -m fk sim run 2m --folder $L >/dev/null; look
python -m fk game --file lab/gleba_next.lua eggs --sim --folder $L >/dev/null
for i in $(seq 2 2 $1); do python -m fk sim run 2m --folder $L >/dev/null; look; done
