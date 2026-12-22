local s = game.surfaces.fulgora
local a, e = 0, 0 for _, q in pairs(s.find_entities_filtered{name = "accumulator"}) do a = a + 1 e = e + q.energy end
local r, h = 0, 0 for _, q in pairs(s.find_entities_filtered{type = "lightning-attractor"}) do r = r + 1 h = h + q.energy end
local p = s.find_entities_filtered{type = "electric-pole"}[1]
local st, i = p.electric_network_statistics, {}
for k, v in pairs(st.output_counts) do i[#i + 1] = k .. " " .. math.floor(v / 1e6) .. "MJ" end
rcon.print(string.format("%.1f min day %.2f dark %.2f stored %.0f of %d MJ rods %d hold %.0f MJ | %s", game.tick / 3600, s.daytime, s.darkness, e / 1e6, a * 5, r, h / 1e6, table.concat(i, ", ")))
