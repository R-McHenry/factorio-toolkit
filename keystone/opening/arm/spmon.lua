local u=game.surfaces.nauvis.find_entities_filtered{name="spidertron"}[1]
local out
if not u then out="DEAD "..math.floor(game.tick/60).."s" else
local s=game.surfaces.nauvis
local n={} for _,e in pairs(s.find_entities_filtered{position=u.position,radius=40,force="enemy"}) do n[e.name]=(n[e.name] or 0)+1 end
local t="" for k,v in pairs(n) do t=t..k.."="..v.." " end
local i=u.get_inventory(defines.inventory.spider_trunk)
out=math.floor(game.tick/60).."s "..math.floor(u.position.x)..","..math.floor(u.position.y).." hp "..math.floor(u.health).." tur "..i.get_item_count("gun-turret").." mag "..i.get_item_count("firearm-magazine").." bots "..i.get_item_count("construction-robot").."/"..(u.logistic_network and u.logistic_network.all_construction_robots or 0).." tot "..i.get_item_count("fast-transport-belt").."/"..i.get_item_count("fast-inserter").."/"..i.get_item_count("steel-furnace").."/"..i.get_item_count("medium-electric-pole").."/"..i.get_item_count("transport-belt").." "..t
end
helpers.write_file("spmon.txt", out.."\n", true)
