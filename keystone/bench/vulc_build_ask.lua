-- what a hand sets on the platform once a silo stands (the mix of the coordinator's replay)
local hub for _, q in pairs(game.forces.player.platforms) do hub = q.hub end
local sec = hub.get_requester_point().add_section()
for i, w in ipairs{{"calcite", 500}, {"metallurgic-science-pack", 4000}, {"foundry", 20}, {"big-mining-drill", 20}} do
  sec.set_slot(i, {value = {type = "item", name = w[1], quality = "normal", comparator = "="}, min = w[2], import_from = "vulcanus"}) end
rcon.print("the ship asks")
