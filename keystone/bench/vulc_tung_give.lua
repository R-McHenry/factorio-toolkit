-- written by vulc_tung_gen.py. GIVEN (third shipment, flown to the ship over Vulcanus): {'fast-transport-belt': 647, 'fast-underground-belt': 6, 'advanced-circuit': 140, 'electric-engine-unit': 140, 'electric-mining-drill': 14}
local hub for _, p in pairs(game.forces.player.platforms) do hub = p.hub end
local main = hub.get_inventory(defines.inventory.hub_main)
for n, k in pairs({["fast-transport-belt"] = 647, ["fast-underground-belt"] = 6, ["advanced-circuit"] = 140, ["electric-engine-unit"] = 140, ["electric-mining-drill"] = 14}) do local got = main.insert{name = n, count = k} if got < k then rcon.print("HUB SHORT " .. n .. " " .. (k - got)) end end
rcon.print("third shipment in the hub")
