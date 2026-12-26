-- the bench only: a planet's surface made and its ground round X0,Y0,X1,Y1 generated, its demolishers and nests taken away, everything researched (without the endless productivity). ARGS PLANET X0,Y0,X1,Y1 [clear | read ITEM ...]
local w = ARGS.words local P = game.planets[w[1]] local s, F = P.surface or P.create_surface(), game.forces.player
local a, b, c, d = w[2]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") a, b, c, d = tonumber(a), tonumber(b), tonumber(c), tonumber(d)
if w[3] == "read" then
  local q, f = F.get_item_production_statistics(s), F.get_fluid_production_statistics(s) local o = {} for i = 4, #w do o[#o + 1] = w[i] .. " +" .. (prototypes.item[w[i]] and q.get_input_count(w[i]) or math.floor(f.get_input_count(w[i]))) end
  local st, z = {}, {} for k, v in pairs(defines.entity_status) do st[v] = k end for _, e in pairs(s.find_entities_filtered{force = F, type = {"assembling-machine", "furnace", "mining-drill", "lab", "generator", "rocket-silo", "agricultural-tower"}}) do
    local r = e.type ~= "mining-drill" and e.type ~= "generator" and e.type ~= "lab" and e.type ~= "agricultural-tower" and e.get_recipe and e.get_recipe() local k = e.name .. (r and " [" .. (type(r) == "table" and r.name or r.name) .. "]" or "") .. " " .. (st[e.status] or "?") z[k] = (z[k] or 0) + 1 end
  rcon.print("tick " .. game.tick .. " " .. table.concat(o, ", ")) for k, v in pairs(z) do rcon.print("  " .. v .. " " .. k) end return end
s.request_to_generate_chunks({(a + c) / 2, (b + d) / 2}, math.ceil(math.max(c - a, d - b) / 64) + 2) s.force_generate_chunk_requests()
F.research_all_technologies() for n, t in pairs(F.technologies) do if n:find("%-productivity") then t.researched = false end end F.reset_technology_effects()
local n = 0 for _, e in pairs(s.find_entities_filtered{type = {"segmented-unit", "unit-spawner", "turret", "unit"}, force = "enemy"}) do if e.valid then e.destroy() n = n + 1 end end
for _, u in pairs(s.get_segmented_units and s.get_segmented_units() or {}) do u.destroy() n = n + 1 end rcon.print(s.name .. " ready, " .. n .. " of its enemies gone")
