local s=game.surfaces.nauvis
local out={ore={},hostiles={},cliffs={},wet={},labs={},tech={}}
for _,e in pairs(s.find_entities_filtered{area={{405,84},{467,132}},name="uranium-ore"}) do
 table.insert(out.ore,{math.floor(e.position.x),math.floor(e.position.y),e.amount})
end
for _,e in pairs(s.find_entities_filtered{area={{-280,-320},{500,310}},type={"unit-spawner","turret"},force="enemy"}) do
 table.insert(out.hostiles,{math.floor(e.position.x),math.floor(e.position.y),e.name})
end
for _,e in pairs(s.find_entities_filtered{area={{198,30},{480,255}},type="cliff"}) do
 table.insert(out.cliffs,{e.position.x,e.position.y})
end
for _,t in pairs(s.find_tiles_filtered{area={{198,30},{480,255}},collision_mask="water_tile"}) do
 table.insert(out.wet,{t.position.x,t.position.y})
end
for _,e in pairs(s.find_entities_filtered{force="player",type="lab"}) do
 table.insert(out.labs,{e.position.x,e.position.y,e.status,e.get_inventory(defines.inventory.lab_input).get_contents()})
end
for _,t in pairs(game.forces.player.research_queue or {}) do table.insert(out.tech,t.name) end
rcon.print(helpers.table_to_json(out))
