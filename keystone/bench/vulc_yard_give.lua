-- the bench of step 3. GIVEN: in the hub of the ship over Vulcanus 500 logistic robots, 2,000 red circuits, 2,000
-- electric engines, 200 electric drills; the hub asks Vulcanus for calcite, packs, foundries and drills (what a hand sets on the platform);
-- the hub and the deck made indestructible (no asteroid guns on this bench platform)
local F = game.forces.player
local hub, p for _, q in pairs(F.platforms) do hub = q.hub p = q end
hub.destructible = false
for _, e in pairs(p.surface.find_entities_filtered{}) do e.destructible = false end
local got = {}
for n, k in pairs({["logistic-robot"] = 500, ["advanced-circuit"] = 2000, ["electric-engine-unit"] = 2000, ["electric-mining-drill"] = 200}) do
  got[#got + 1] = n .. " " .. hub.get_inventory(defines.inventory.hub_main).insert{name = n, count = k} end
local sec = hub.get_requester_point().add_section()
-- the silos serve a hub's requests in the game's item order, and packs come last: so the hub asks for what it can get
-- in half an hour (drained by vulc_yard_drain.lua), or calcite would leave no rocket for packs
for i, w in ipairs{{"calcite", 1000}, {"metallurgic-science-pack", 2000}, {"foundry", 10}, {"big-mining-drill", 20}} do
  sec.set_slot(i, {value = {type = "item", name = w[1], quality = "normal", comparator = "="}, min = w[2], import_from = "vulcanus"}) end
rcon.print("in the hub: " .. table.concat(got, ", ") .. "; requests set")
