-- the bench only: a silo with parts for every rocket, robots and a full chest round it, and a second platform over it
local s, f = game.surfaces.nauvis, game.forces.player
local function put(n, x, y, more) local t = {name = n, position = {x, y}, force = f, raise_built = false} for k, v in pairs(more or {}) do t[k] = v end return s.create_entity(t) end
for _, e in pairs(s.find_entities_filtered{area = {{-60, 60}, {-20, 100}}}) do if e.valid and e.type ~= "character" then e.destroy() end end
local t = {} for x = -60, -20 do for y = 60, 100 do t[#t + 1] = {name = "refined-concrete", position = {x, y}} end end s.set_tiles(t)
local e = put("electric-energy-interface", -50, 70) e.power_production = 1e9 e.electric_buffer_size = 1e9
put("substation", -46, 74) put("substation", -34, 74)
local silo = put("rocket-silo", -40, 82)
local port = put("roboport", -46, 78) port.insert{name = "logistic-robot", count = 50}
for i = 0, 3 do put("passive-provider-chest", -48 - i, 82) end
local items = {["space-platform-foundation"] = 1000, crusher = 10, ["asteroid-collector"] = 10, ["solar-panel"] = 50, inserter = 100, ["medium-electric-pole"] = 50, ["assembling-machine-2"] = 10, ["electric-furnace"] = 10}
local i = 0
for n, c in pairs(items) do local ch = s.find_entity("passive-provider-chest", {-48 - (i % 4), 82}) or s.find_entities_filtered{name = "passive-provider-chest"}[1 + i % 4] ch.insert{name = n, count = c} i = i + 1 end
silo.use_transitional_requests = true
silo.rocket_parts = 50
rcon.print("silo at " .. silo.position.x .. "," .. silo.position.y .. " parts " .. silo.rocket_parts)
local p = f.create_space_platform{name = "lantern", planet = "nauvis", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
rcon.print(p.surface.name .. " asks for what it lacks: " .. tostring(p.hub.request_missing_construction_materials))
