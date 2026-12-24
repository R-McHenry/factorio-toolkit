-- the bench only: power for a cold start. ARGS SURFACE on MW | off: a source beside the first big or medium pole that has room, or all such sources taken away
local w = ARGS.words local s, F = game.surfaces[w[1]], game.forces.player
if w[2] == "off" then local n = 0 for _, e in pairs(s.find_entities_filtered{name = "electric-energy-interface"}) do e.destroy() n = n + 1 end rcon.print(n .. " source gone") return end
for _, p in pairs(s.find_entities_filtered{name = "medium-electric-pole"}) do for dx = -3, 3 do for dy = -3, 3 do local q = {p.position.x + dx + 0.5, p.position.y + dy + 0.5}
  if s.can_place_entity{name = "electric-energy-interface", position = q, force = F} then local e = s.create_entity{name = "electric-energy-interface", position = q, force = F}
    if e and e.is_connected_to_electric_network() then e.power_production = tonumber(w[3]) * 1e6 / 60 e.electric_buffer_size = tonumber(w[3]) * 1e6 e.power_usage = 0 rcon.print(w[3] .. " MW at " .. e.position.x .. "," .. e.position.y) return elseif e then e.destroy() end end end end end rcon.print("no room")
