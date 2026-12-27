-- TEST ONLY: empties the two ends of the block's output belts, counting what it takes, and reads the machines
local s = game.surfaces.nauvis
local st_ = game.forces.player.get_item_production_statistics(s)
local red = 0 for _, e in pairs(s.find_entities_filtered{name = "assembling-machine-1", area = {{68, 2}, {101, 10}}}) do red = red + e.products_finished end
local ghosts = #s.find_entities_filtered{name = "entity-ghost", area = {{-20, -52}, {110, 40}}}
local st = {} for _, e in pairs(s.find_entities_filtered{name = {"oil-refinery", "chemical-plant", "assembling-machine-1"}, area = {{66, -20}, {101, 10}}}) do
  local n = "?" for k, v in pairs(defines.entity_status) do if v == e.status then n = k end end local key = (e.get_recipe() and e.get_recipe().name or e.name) .. ":" .. n st[key] = (st[key] or 0) + 1 end
local t = {} for k, v in pairs(st) do t[#t + 1] = k .. "=" .. v end table.sort(t)
helpers.write_file("oil.txt", string.format("%.1f red made %d (machines %d) sulfur %d plastic %d | ghosts %d | %s\n", game.tick / 3600, st_.get_input_count("advanced-circuit"), red, st_.get_input_count("sulfur"), st_.get_input_count("plastic-bar"), ghosts, table.concat(t, " ")), true)
