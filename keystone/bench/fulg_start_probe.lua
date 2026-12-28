-- reading only: one line of where the start stands
local s, F = game.planets.fulgora.surface, game.forces.player
if not s then rcon.print("-") return end
local ist = F.get_item_production_statistics(s)
local function made(n) return ist.get_input_count(n) end
local gh, gn = {}, 0 for _, e in pairs(s.find_entities_filtered{name = "entity-ghost"}) do gn = gn + 1 gh[e.ghost_name] = (gh[e.ghost_name] or 0) + 1 end
local top = {} for k, v in pairs(gh) do top[#top + 1] = {v, k} end table.sort(top, function(a, b) return a[1] > b[1] end)
local t = {} for i = 1, math.min(4, #top) do t[#t + 1] = top[i][2] .. " " .. top[i][1] end
local ports = s.find_entities_filtered{name = "roboport", force = F}
local c, ci, l, li, nets, pwr = 0, 0, 0, 0, {}, 0
for _, p in pairs(ports) do local n = p.logistic_network if n and not nets[n.network_id] then nets[n.network_id] = true
  c, ci, l, li = c + n.all_construction_robots, ci + n.available_construction_robots, l + n.all_logistic_robots, li + n.available_logistic_robots end
  if p.energy > 0 then pwr = pwr + 1 end end
local acc, e = 0, 0 for _, a in pairs(s.find_entities_filtered{name = "accumulator", force = F}) do acc = acc + 1 e = e + a.energy end
local sp = s.find_entities_filtered{name = "spidertron"}[1]
local st = {} for _, n in pairs({"iron-gear-wheel", "transport-belt", "holmium-ore", "holmium-plate", "recycler", "electromagnetic-plant", "electromagnetic-science-pack", "accumulator", "lightning-rod"}) do st[#st + 1] = n:sub(1, 6) .. "=" .. made(n) end
rcon.print(string.format("t=%.1f ports=%d/%d nets=%d bots c=%d/%d l=%d/%d ghosts=%d [%s] acc=%d %dMJ %s sp=%s", game.tick / 3600, pwr, #ports, table_size(nets), ci, c, li, l, gn, table.concat(t, ", "), acc, math.floor(e / 1e6), table.concat(st, " "), sp and (math.floor(sp.position.x) .. "," .. math.floor(sp.position.y)) or "-"))
