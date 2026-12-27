-- the bench of step 2. GIVEN: in the hub of the ship over Vulcanus (flown there) 6,000 red circuits, 4,000 electric engines,
-- 400 electric drills and 200 logistic robots. Rocks and chimneys on the works' cells are taken away by script (robots would).
local F = game.forces.player
local hub for _, p in pairs(F.platforms) do hub = p.hub end
local main = hub.get_inventory(defines.inventory.hub_main)
for n, k in pairs({["advanced-circuit"] = 6000, ["electric-engine-unit"] = 4000, ["electric-mining-drill"] = 400, ["logistic-robot"] = 200}) do
  local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
rcon.print("works shipment in the hub")
