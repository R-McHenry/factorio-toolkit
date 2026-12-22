-- what a planet's machines, chests and robots are at: ARGS SURFACE X,Y (a place inside its network)
local w = ARGS.words local s, f = game.surfaces[w[1]], game.forces.player
local x, y = w[2]:match("^(-?%d+),(-?%d+)$")
local n = {} for k, v in pairs(defines.entity_status) do n[v] = k end
local function has(inv) local h = {} if inv then for _, c in pairs(inv.get_contents()) do h[#h + 1] = c.name .. " " .. c.count end end return table.concat(h, ", ") end
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "rocket-silo"}, force = f}) do
  local r = e.get_recipe() local fl = {}
  for k, v in pairs(e.get_fluid_contents()) do fl[#fl + 1] = k .. " " .. math.floor(v) end
  rcon.print(e.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. (r and r.name or "-") .. " " .. tostring(n[e.status]) .. " done " .. e.products_finished .. " | " .. has(e.get_inventory(2)) .. " | " .. table.concat(fl, ", "))
end
for _, e in pairs(s.find_entities_filtered{type = "logistic-container", force = f}) do
  local r = {} for _, sec in pairs(e.get_logistic_sections() and e.get_logistic_sections().sections or {}) do for _, q in pairs(sec.filters) do if q.value then r[#r + 1] = q.value.name .. " " .. q.min end end end
  rcon.print(e.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " " .. has(e.get_inventory(1)) .. (#r > 0 and " | asks " .. table.concat(r, ", ") or ""))
end
local net = s.find_logistic_network_by_position({tonumber(x), tonumber(y)}, f)
if net then local h = {} for _, c in pairs(net.get_contents()) do h[#h + 1] = c.name .. " " .. c.count end
  rcon.print("network " .. table.concat(h, ", ") .. " | carriers " .. net.available_logistic_robots .. "/" .. net.all_logistic_robots .. " builders " .. net.available_construction_robots .. "/" .. net.all_construction_robots) end
rcon.print("made " .. serpent.line(f.get_item_production_statistics(s).input_counts))
rcon.print("used " .. serpent.line(f.get_item_production_statistics(s).output_counts))
local g = {} for _, e in pairs(s.find_entities_filtered{type = {"entity-ghost", "tile-ghost"}}) do g[e.ghost_name] = (g[e.ghost_name] or 0) + 1 end
local c = {} for _, e in pairs(s.find_entities_filtered{type = "cliff"}) do if e.to_be_deconstructed() then c[#c + 1] = math.floor(e.position.x) .. "," .. math.floor(e.position.y) end end
if #c > 0 then rcon.print("CLIFFS in the way at " .. table.concat(c, " ")) end
rcon.print("ghosts " .. serpent.line(g)) rcon.print(string.format("t %.2f h", game.tick / 216000))
