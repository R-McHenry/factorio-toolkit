-- written by fulg_start_gen.py. THE ONLY THINGS GIVEN: home's studies and Vulcanus's (none of Fulgora's), a ship over Fulgora
-- whose hub holds the shipment (it was flown there; its hub is not to be broken by asteroids), and the spider with its grid
-- filled at home. Then what a hand at the screen does: the first goods laid into the hub's trash slots, which drop to the planet.
local F = game.forces.player
for _, t in pairs({"advanced-circuit", "advanced-material-processing", "advanced-material-processing-2", "advanced-oil-processing", "agricultural-science-pack", "agriculture", "artificial-soil", "automation", "automation-2", "automation-science-pack", "bacteria-cultivation", "battery", "big-mining-drill", "biochamber", "bioflux", "bioflux-processing", "bulk-inserter", "calcite-processing", "carbon-fiber", "chemical-science-pack", "circuit-network", "concrete", "construction-robotics", "electric-energy-accumulators", "electric-energy-distribution-1", "electric-energy-distribution-2", "electric-engine", "electric-mining-drill", "electronics", "engine", "exoskeleton-equipment", "explosives", "fast-inserter", "fission-reactor-equipment", "flammables", "fluid-handling", "foundry", "heavy-armor", "jellynut", "landfill", "logistic-robotics", "logistic-science-pack", "logistic-system", "logistics", "logistics-2", "low-density-structure", "lubricant", "metallurgic-science-pack", "military", "military-2", "military-3", "military-4", "military-science-pack", "modular-armor", "modules", "nuclear-power", "oil-gathering", "oil-processing", "personal-roboport-equipment", "planet-discovery-fulgora", "planet-discovery-gleba", "planet-discovery-vulcanus", "plastics", "power-armor", "processing-unit", "production-science-pack", "productivity-module", "radar", "railway", "robotics", "rocket-fuel", "rocket-silo", "rocket-turret", "rocketry", "solar-energy", "solar-panel-equipment", "space-platform", "space-platform-thruster", "space-science-pack", "spidertron", "steam-power", "steel-processing", "stone-wall", "stronger-explosives-1", "stronger-explosives-2", "sulfur-processing", "tungsten-carbide", "tungsten-steel", "uranium-mining", "uranium-processing", "utility-science-pack", "yumako"}) do F.technologies[t].researched = true end
local s = game.planets.fulgora.surface or game.planets.fulgora.create_surface()
for _, c in pairs({{-260, 0}, {-380, 0}, {-200, -100}, {-380, 80}, {-200, 100}, {0, 0}, {-50, -100}}) do s.request_to_generate_chunks(c, 5) end s.force_generate_chunk_requests()
local p = F.create_space_platform{name = "fulg", planet = "fulgora", starter_pack = "space-platform-starter-pack"}
p.apply_starter_pack()
local hub = p.hub
hub.destructible = false
-- cargo bays, so that the whole shipment lies in one hold (a real run brings it in several loads)
local ps = p.surface
local t = {} for x = -30, 30 do for y = -14, 14 do t[#t + 1] = {name = "space-platform-foundation", position = {x, y}} end end ps.set_tiles(t)
local bays = 0
for _, at in pairs({{-6, 0}, {6, 0}, {0, -6}, {-10, 0}, {10, 0}, {0, -10}, {-14, 0}, {14, 0}, {-18, 0}, {18, 0}, {-22, 0}, {22, 0}, {-26, 0}, {26, 0}}) do
  if ps.create_entity{name = "cargo-bay", position = {hub.position.x + at[1], hub.position.y + at[2]}, force = F} then bays = bays + 1 end end
rcon.print("cargo bays " .. bays .. ", hold " .. #hub.get_inventory(defines.inventory.hub_main) .. " stacks")
-- what the player asks of the ship to take home: its requests, a button. Nothing that the pad asks of it in the shipment
-- (a ship keeps what it asks for itself: processing units asked for here never came down)
local sec = hub.get_requester_point().add_section()
for i, q in ipairs{{"electromagnetic-science-pack", 2000}, {"low-density-structure", 400}} do
  sec.set_slot(i, {value = {type = "item", name = q[1], quality = "normal", comparator = "="}, min = q[2], max = q[2], import_from = "fulgora"}) end
local main, trash = hub.get_inventory(defines.inventory.hub_main), hub.get_inventory(defines.inventory.hub_trash)
for n, k in pairs({["accumulator"] = 258, ["assembling-machine-2"] = 20, ["big-electric-pole"] = 50, ["big-mining-drill"] = 22, ["bulk-inserter"] = 109, ["chemical-plant"] = 12, ["concrete"] = 740, ["construction-robot"] = 270, ["decider-combinator"] = 4, ["electric-furnace"] = 1, ["fast-inserter"] = 59, ["fast-splitter"] = 64, ["fast-transport-belt"] = 2050, ["fast-underground-belt"] = 286, ["foundry"] = 3, ["iron-gear-wheel"] = 1480, ["lightning-rod"] = 314, ["logistic-robot"] = 410, ["long-handed-inserter"] = 65, ["medium-electric-pole"] = 146, ["offshore-pump"] = 3, ["passive-provider-chest"] = 34, ["pipe"] = 212, ["pipe-to-ground"] = 80, ["processing-unit"] = 222, ["refined-concrete"] = 750, ["requester-chest"] = 13, ["roboport"] = 22, ["rocket-silo"] = 2, ["small-electric-pole"] = 3, ["splitter"] = 17, ["steel-plate"] = 740, ["storage-chest"] = 20, ["substation"] = 24, ["transport-belt"] = 479, ["underground-belt"] = 424}) do local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
local e = s.create_entity{name = "spidertron", position = {0, 0}, force = F}
for _, n in pairs({"fission-reactor-equipment", "personal-roboport-equipment", "personal-roboport-equipment"}) do e.grid.put{name = n} end
e.mine{inventory = trash, force = true}
for n, k in pairs({["cargo-landing-pad"] = 1, ["construction-robot"] = 50, ["fast-inserter"] = 16, ["lightning-rod"] = 50, ["logistic-robot"] = 40, ["medium-electric-pole"] = 50, ["roboport"] = 1, ["solar-panel"] = 24, ["storage-chest"] = 15}) do local got = trash.insert{name = n, count = k} if got < k then rcon.print("TRASH SHORT " .. n .. " " .. (k - got)) end end
rcon.print("shipment in the hub; " .. #trash.get_contents() .. " kinds in the trash slots")
