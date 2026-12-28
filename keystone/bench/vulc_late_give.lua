-- the later state of step 3. GIVEN: 500 logistic robots in the hub; the hub kept from asteroids. The ship asks only for
-- what a freighter takes a trip: 4,500 calcite and 1,000 packs. The works are shut off as a user would: the limit on
-- their two chests set to one stack, after which they fill and stop by themselves.
local hub, p for _, q in pairs(game.forces.player.platforms) do hub = q.hub p = q end
hub.destructible = false
for _, e in pairs(p.surface.find_entities_filtered{}) do e.destructible = false end
local n = hub.get_inventory(defines.inventory.hub_main).insert{name = "logistic-robot", count = 500}
local sec = hub.get_requester_point().add_section()
for i, w in ipairs{{"calcite", 4500}, {"metallurgic-science-pack", 1000}} do
  sec.set_slot(i, {value = {type = "item", name = w[1], quality = "normal", comparator = "="}, min = w[2], import_from = "vulcanus"}) end
rcon.print("robots " .. n .. "; the ship asks")
