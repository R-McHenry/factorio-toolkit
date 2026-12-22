-- the bench only (TRIPS of every planet's cargo file and FIRST, the block's first planet, stand above this): the silo yard where the run has it
-- (silo 230,276, port 219,284), every trip in chests, endless rocket parts, and an empty platform "swallow" over it. All techs but those a
-- planet's own ground gives. A planet before FIRST gets the same yard at its silo, with what is fetched there, and the last of them the spider.
local f = game.forces.player
local PLANETS = {"vulcanus", "fulgora", "gleba", "aquilo"}
local SILO = {vulcanus = {0, -42}, fulgora = {6, -10}, gleba = {-65, -279}}
local OWN = {vulcanus = {"tungsten-carbide", "calcite-processing", "foundry", "big-mining-drill", "tungsten-steel", "metallurgic-science-pack"},
  fulgora = {"recycling", "holmium-processing", "electromagnetic-plant", "electromagnetic-science-pack"},
  gleba = {"agriculture", "heating-tower", "jellynut", "yumako", "artificial-soil", "biochamber", "bioflux", "bacteria-cultivation", "bioflux-processing", "agricultural-science-pack"},
  aquilo = {}}
f.research_all_technologies()
for _, n in pairs{"physical-projectile-damage-6", "physical-projectile-damage-7"} do local t = f.technologies[n] if t then t.researched = false end end
local before, later = {}, false
for _, p in ipairs(PLANETS) do
  if p == FIRST then later = true end
  if later then for _, n in pairs(OWN[p]) do local t = f.technologies[n] if t then t.researched = false end end else before[#before + 1] = p end
end
local function yard(s, X, Y, mine)          -- mine(name): how many of an item one trip asks of this yard
  local function put(n, x, y, more) local t = {name = n, position = {X + x, Y + y}, force = f, raise_built = false} for k, v in pairs(more or {}) do t[k] = v end return s.create_entity(t) end
  s.request_to_generate_chunks({X, Y}, 4) s.force_generate_chunk_requests()
  for _, e in pairs(s.find_entities_filtered{area = {{X - 25, Y - 21}, {X + 25, Y + 24}}}) do if e.valid and e.type ~= "spider-vehicle" then e.destroy() end end
  local t = {} for x = X - 25, X + 25 do for y = Y - 21, Y + 24 do t[#t + 1] = {name = "refined-concrete", position = {x, y}} end end s.set_tiles(t)
  local e = put("electric-energy-interface", -18, -14) e.power_production = 1e9 e.electric_buffer_size = 1e9
  put("substation", -14, -10) put("substation", 2, -8) put("substation", -14, 4) put("substation", 6, 8) put("substation", -4, 8)
  local silo = put("rocket-silo", 0, 0, {recipe = "rocket-part"})
  put("roboport", -11, 8).insert{name = "logistic-robot", count = 50}
  for i = 0, 3 do put("storage-chest", -18 + i, 14) end
  if s.name == "fulgora" then for _, c in pairs{{12, -14}, {13, 4}, {-6, -14}, {14, 18}, {-8, 16}, {-20, 4}} do put("lightning-collector", c[1], c[2]) end end
  local i = 0
  local function chest() local x, y = -23.5 + i % 8, -5.5 + math.floor(i / 8) return s.find_entity("passive-provider-chest", {X + x, Y + y}) or put("passive-provider-chest", x, y) end
  for name, trip in pairs(TRIPS) do
    if name:find("%-own$") then trip = name == FIRST .. "-own" and {["firearm-magazine"] = 6000, ["iron-plate"] = 9000, ["repair-pack"] = 100} or {} end
    local any = false
    for item, n in pairs(trip) do if FROM[item] == mine then
      n, any = 2 * n, true                     -- the ship fetches a trip once more while the last of it is being built
      while n > 0 do
        n = n - chest().insert{name = item, count = n}
        if n > 0 then i = i + 1 end
      end
    end end
    if any then i = i + 1 end
  end
  silo.use_transitional_requests = true
  for k, item in ipairs{"processing-unit", "low-density-structure", "rocket-fuel"} do
    put("infinity-chest", -3 + 2 * k, 6).set_infinity_container_filter(1, {name = item, count = 200, index = 1})
    put("bulk-inserter", -3 + 2 * k, 5, {direction = defines.direction.south})
  end
  rcon.print("silo on " .. s.name .. " at " .. silo.position.x .. "," .. silo.position.y .. ", " .. i .. " chests")
end
yard(game.surfaces.nauvis, 230, 276, nil)
local nauvis = game.surfaces.nauvis       -- what the spider is armed with there
nauvis.find_entities_filtered{name = "roboport", position = {219, 284}, radius = 3}[1].insert{name = "construction-robot", count = 10}
nauvis.find_entities_filtered{name = "storage-chest", position = {214, 290}, radius = 5}[1].insert{name = "rocket", count = 400}
for _, p in ipairs(before) do
  local s = game.planets[p].surface or game.planets[p].create_surface()
  f.unlock_space_location(p)
  yard(s, SILO[p][1], SILO[p][2], p)
end
if #before > 0 then
  local e = game.surfaces.nauvis.find_entities_filtered{type = "spider-vehicle"}[1]
  local p = before[#before]
  e.get_inventory(defines.inventory.spider_ammo).insert{name = "rocket", count = 400}
  rcon.print("spider to " .. p .. " " .. tostring(e.teleport({SILO[p][1], SILO[p][2] + 12}, game.planets[p].surface)))
end
for _, name in ipairs{"swallow", "martin"} do
  local p = f.create_space_platform{name = name, planet = "nauvis", starter_pack = "space-platform-starter-pack"}
  p.apply_starter_pack()
  rcon.print("platform " .. p.surface.name)
end
