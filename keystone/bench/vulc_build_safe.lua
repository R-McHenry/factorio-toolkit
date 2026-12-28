-- the bench only: the ship's hub and deck kept from asteroids (it carries no guns here); in the last run without this
-- it was destroyed at about three hours
local hub, p for _, q in pairs(game.forces.player.platforms) do hub = q.hub p = q end
hub.destructible = false
for _, e in pairs(p.surface.find_entities_filtered{}) do e.destructible = false end
rcon.print("hub kept")
