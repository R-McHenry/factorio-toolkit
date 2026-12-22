-- the bench only (TRIPS of a planet's cargo file stand above this): the silo yard where the run has it (silo 230,276, port 219,284),
-- every trip in chests, endless rocket parts, and an empty platform "swallow" over it. All techs but those a planet's own ground gives.
local s, f = game.surfaces.nauvis, game.forces.player
f.research_all_technologies()
for _, n in pairs{"tungsten-carbide", "calcite-processing", "foundry", "big-mining-drill", "tungsten-steel", "metallurgic-science-pack", "recycling", "holmium-processing",
  "electromagnetic-plant", "electromagnetic-science-pack", "agriculture", "heating-tower", "jellynut", "yumako", "artificial-soil", "biochamber", "bioflux", "bacteria-cultivation",
  "bioflux-processing", "agricultural-science-pack", "physical-projectile-damage-6", "physical-projectile-damage-7"} do
  local t = f.technologies[n] if t then t.researched = false end
end
local function put(n, x, y, more) local t = {name = n, position = {x, y}, force = f, raise_built = false} for k, v in pairs(more or {}) do t[k] = v end return s.create_entity(t) end
s.request_to_generate_chunks({230, 276}, 4) s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities_filtered{area = {{205, 255}, {255, 300}}}) do if e.valid and e.type ~= "spider-vehicle" then e.destroy() end end
local t = {} for x = 205, 255 do for y = 255, 300 do t[#t + 1] = {name = "refined-concrete", position = {x, y}} end end s.set_tiles(t)
local e = put("electric-energy-interface", 212, 262) e.power_production = 1e9 e.electric_buffer_size = 1e9
put("substation", 216, 266) put("substation", 232, 268) put("substation", 216, 280) put("substation", 236, 284) put("substation", 226, 284)
local silo = put("rocket-silo", 230, 276, {recipe = "rocket-part"})
local port = put("roboport", 219, 284) port.insert{name = "logistic-robot", count = 50}
for i = 0, 3 do put("storage-chest", 212 + i, 290) end
local i = 0
local function chest() return s.find_entity("passive-provider-chest", {206.5 + i % 8, 270.5 + math.floor(i / 8)}) or put("passive-provider-chest", 206.5 + i % 8, 270.5 + math.floor(i / 8)) end
for name, trip in pairs(TRIPS) do
  if name == "vulcanus-own" then trip = {["firearm-magazine"] = 2000, ["repair-pack"] = 100} end
  for item, n in pairs(trip) do if not FROM[item] then
    n = 2 * n                     -- the ship fetches a trip once more while the last of it is being built
    while n > 0 do
      n = n - chest().insert{name = item, count = n}
      if n > 0 then i = i + 1 end
    end
  end end
  i = i + 1
end
silo.use_transitional_requests = true
for k, item in ipairs{"processing-unit", "low-density-structure", "rocket-fuel"} do
  put("infinity-chest", 227 + 2 * k, 282).set_infinity_container_filter(1, {name = item, count = 200, index = 1})
  put("bulk-inserter", 227 + 2 * k, 281, {direction = defines.direction.south})
end
for _, name in ipairs{"swallow", "martin"} do
  local p = f.create_space_platform{name = name, planet = "nauvis", starter_pack = "space-platform-starter-pack"}
  p.apply_starter_pack()
  rcon.print("silo at " .. silo.position.x .. "," .. silo.position.y .. ", platform " .. p.surface.name)
end
