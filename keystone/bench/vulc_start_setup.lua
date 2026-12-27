-- written by vulc_start_gen.py. THE ONLY THINGS GIVEN: home's studies (none of Vulcanus), a ship over Vulcanus whose hub
-- holds the shipment (it was flown there), and the spider with its grid filled at home. Then what a hand at the screen does:
-- the first pod's goods laid into the hub's trash slots, which drop to the planet.
local F = game.forces.player
for _, t in pairs({"advanced-circuit", "advanced-material-processing", "advanced-material-processing-2", "advanced-oil-processing", "automation", "automation-2", "automation-science-pack", "battery", "chemical-science-pack", "concrete", "construction-robotics", "electric-energy-accumulators", "electric-energy-distribution-1", "electric-engine", "electric-mining-drill", "electronics", "engine", "fast-inserter", "flammables", "fluid-handling", "logistic-robotics", "logistic-science-pack", "logistic-system", "logistics", "logistics-2", "low-density-structure", "lubricant", "nuclear-power", "oil-gathering", "oil-processing", "planet-discovery-vulcanus", "plastics", "processing-unit", "robotics", "rocket-fuel", "rocket-silo", "solar-energy", "space-platform", "space-platform-thruster", "space-science-pack", "steam-power", "steel-processing", "sulfur-processing", "uranium-mining", "uranium-processing"}) do F.technologies[t].researched = true end
local s = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
s.request_to_generate_chunks({0, 0}, 8) s.force_generate_chunk_requests()
local p = F.create_space_platform{name = "vulc", planet = "vulcanus", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
local hub = p.hub
-- cargo bays, so that the whole shipment lies in one hold (a real run brings it in several loads)
local ps = p.surface
local t = {} for x = -14, 14 do for y = -14, 14 do t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end ps.set_tiles(t)
local bays = 0
for _, at in pairs({{-6, 0}, {6, 0}, {0, -6}, {-10, 0}, {10, 0}, {0, -10}}) do
  if ps.create_entity{name = "cargo-bay", position = {hub.position.x + at[1], hub.position.y + at[2]}, force = F} then bays = bays + 1 end end
rcon.print("cargo bays " .. bays .. ", hold " .. #hub.get_inventory(defines.inventory.hub_main) .. " stacks")

local main, trash = hub.get_inventory(defines.inventory.hub_main), hub.get_inventory(defines.inventory.hub_trash)
for n, k in pairs({["accumulator"] = 84, ["advanced-circuit"] = 60, ["assembling-machine-2"] = 8, ["big-electric-pole"] = 27, ["cargo-landing-pad"] = 1, ["chemical-plant"] = 6, ["construction-robot"] = 150, ["electric-engine-unit"] = 60, ["electric-mining-drill"] = 14, ["electronic-circuit"] = 330, ["fast-inserter"] = 61, ["fast-splitter"] = 6, ["fast-transport-belt"] = 1031, ["fast-underground-belt"] = 16, ["logistic-robot"] = 30, ["long-handed-inserter"] = 10, ["lubricant-barrel"] = 5, ["medium-electric-pole"] = 214, ["offshore-pump"] = 1, ["passive-provider-chest"] = 18, ["pipe"] = 365, ["pipe-to-ground"] = 158, ["pumpjack"] = 6, ["refined-concrete"] = 220, ["requester-chest"] = 9, ["roboport"] = 13, ["solar-panel"] = 126, ["steam-turbine"] = 8, ["steel-plate"] = 550, ["storage-chest"] = 56}) do local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
local e = s.create_entity{name = "spidertron", position = {60, 60}, force = F}
for _, n in pairs({"fission-reactor-equipment", "personal-roboport-equipment", "personal-roboport-equipment"}) do e.grid.put{name = n} end
e.mine{inventory = trash, force = true}
for n, k in pairs({["accumulator"] = 18, ["big-electric-pole"] = 22, ["cargo-landing-pad"] = 1, ["construction-robot"] = 50, ["logistic-robot"] = 10, ["medium-electric-pole"] = 20, ["roboport"] = 9, ["solar-panel"] = 24, ["storage-chest"] = 6}) do trash.insert{name = n, count = k} end
rcon.print("shipment in the hub; " .. #trash.get_contents() .. " kinds in the trash slots")
