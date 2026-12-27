-- the bench only, lightning power on Fulgora. ARGS: build | read | clear. Three separate grids, each an endless demand:
--  A 6 rods + 120 accumulators, B 6 rods + 360 accumulators, C 6 collectors + 360 accumulators, each over 36 x 36 tiles.
local s, F = game.planets.fulgora.surface, game.forces.player
local G = {{"A", 1030, -145, "lightning-rod", 120}, {"B", 1085, -145, "lightning-rod", 360}, {"C", 1030, -80, "lightning-collector", 360}}
local function ent(n, x, y) return assert(s.create_entity{name = n, position = {x, y}, force = F}, n .. x .. "," .. y) end
if ARGS.words[1] == "build" then
  for _, g in pairs(G) do
    local x0, y0 = g[2], g[3]
    for _, e in pairs(s.find_entities_filtered{area = {{x0 - 2, y0 - 2}, {x0 + 46, y0 + 46}}}) do e.destroy() end
    for i = 0, 1 do for j = 0, 1 do ent("substation", x0 + 9 + 18 * i + 1, y0 + 9 + 18 * j + 1) end end
    for i = 0, 2 do for j = 0, 1 do ent(g[4], x0 + 6 + 12 * i + (g[4] == "lightning-rod" and 0.5 or 1), y0 + 14 + 8 * j + (g[4] == "lightning-rod" and 0.5 or 1)) end end
    local n = 0
    for y = 1, 35, 2 do for x = 1, 35, 2 do
      if n < g[5] and s.can_place_entity{name = "accumulator", position = {x0 + x, y0 + y}, force = F} then ent("accumulator", x0 + x, y0 + y) n = n + 1 end end end
    local load = ent("electric-energy-interface", x0 + 37, y0 + 11)
    load.power_production = 0 load.electric_buffer_size = 1000e6 load.power_usage = 1000e6 / 60
    rcon.print(g[1] .. " accumulators " .. n)
  end
elseif ARGS.words[1] == "read" then
  local out = {"tick " .. game.tick}
  for _, g in pairs(G) do
    local x0, y0 = g[2], g[3]
    local p = s.find_entities_filtered{name = "substation", area = {{x0, y0}, {x0 + 40, y0 + 40}}}[1]
    local es = p.electric_network_statistics
    local n = #s.find_entities_filtered{name = "accumulator", area = {{x0, y0}, {x0 + 40, y0 + 40}}}
    local a = #s.find_entities_filtered{name = g[4], area = {{x0, y0}, {x0 + 40, y0 + 40}}}
    out[#out + 1] = g[1] .. " used_J=" .. (es.get_input_count("electric-energy-interface")) .. " acc=" .. n .. " att=" .. a
  end
  rcon.print(table.concat(out, " | ") .. " | daytime " .. s.daytime)
end
