-- the bench only: whatever grows or lies where a ghost of SURFACE waits, or is ordered out, taken away for free (a stand-in for robots)
local s, n, k = game.surfaces[ARGS.words[1]], 0, {}
for _, e in pairs(s.find_entities_filtered{to_be_deconstructed = true}) do e.destroy() n = n + 1 end
for _, g in pairs(s.find_entities_filtered{type = {"entity-ghost", "tile-ghost"}}) do
  for _, e in pairs(s.find_entities_filtered{area = g.bounding_box, force = "neutral"}) do if e.valid then k[e.name] = (k[e.name] or 0) + 1 e.destroy() n = n + 1 end end end
rcon.print(n .. " taken away " .. serpent.line(k))
