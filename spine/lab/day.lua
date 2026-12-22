-- game --file lab/day.lua SURFACE [X,Y of a pole]: the hour of its day, what each network's accumulators hold, and how many machines run
local s = game.surfaces[ARGS.words[1]] local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
local acc, m = {}, {}
for _, a in pairs(s.find_entities_filtered{type = "accumulator"}) do local id = a.electric_network_id or 0 local t = acc[id] or {0, 0} t[1] = t[1] + a.energy / 1e6 t[2] = t[2] + a.electric_buffer_size / 1e6 acc[id] = t end
for _, e in pairs(s.find_entities_filtered{force = "player", type = {"assembling-machine", "furnace", "mining-drill", "boiler"}}) do local k = st[e.status] m[k] = (m[k] or 0) + 1 end
local o = {} for id, t in pairs(acc) do o[#o + 1] = string.format("net %d %.0f/%.0f MJ", id, t[1], t[2]) end
local q = {} for k, v in pairs(m) do q[#q + 1] = k .. " " .. v end table.sort(q)
rcon.print(string.format("%.3f h day %.2f: ", game.tick / 216000, s.daytime) .. table.concat(o, ", ") .. " | " .. table.concat(q, ", "))
