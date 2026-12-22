-- what is still to be built on a surface, and whether its robots can: ARGS SURFACE
local s = game.surfaces[ARGS.words[1]] local f = game.forces.player
local n, at = {}, {}
for _, g in pairs(s.find_entities_filtered{type = {"entity-ghost", "tile-ghost"}}) do n[g.ghost_name] = (n[g.ghost_name] or 0) + 1 at[g.ghost_name] = at[g.ghost_name] or g.position end
local net for _, p in pairs(s.find_entities_filtered{name = "roboport"}) do net = net or p.logistic_network rcon.print(string.format("roboport %d,%d energy %d robots %d", p.position.x, p.position.y, p.energy / 1e6, p.logistic_network and p.logistic_network.all_construction_robots or -1)) end
for k, v in pairs(n) do
  local p = prototypes.entity[k] or prototypes.tile[k]
  local item = p.items_to_place_this and p.items_to_place_this[1] and p.items_to_place_this[1].name or k
  rcon.print(string.format("%s %d, first at %d,%d, held %d, in reach %s", k, v, at[k].x, at[k].y, net and net.get_item_count(item) or -1, tostring(#s.find_logistic_networks_by_construction_area(at[k], f) > 0)))
end
for _, p in pairs(s.find_entities_filtered{name = "cargo-landing-pad"}) do local o = {} for _, i in pairs(p.get_inventory(defines.inventory.cargo_landing_pad_main).get_contents()) do o[#o + 1] = i.name .. " " .. i.count end rcon.print("pad: " .. table.concat(o, ", ")) end
for _, v in pairs(s.find_entities_filtered{type = "spider-vehicle"}) do rcon.print(string.format("spider at %d,%d", v.position.x, v.position.y)) end
