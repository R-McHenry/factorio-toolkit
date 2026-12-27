-- the bench only: one line for a block. ARGS: NAME X,Y W H -> tick, cycles finished by recipe, fluid held in the block,
-- machine statuses, power drawn in the last minute.
local s = game.surfaces.nauvis
local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h = tonumber(ARGS.words[3]), tonumber(ARGS.words[4])
local area = {{x, y}, {x + w, y + h}}
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local made, st, held = {}, {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = "assembling-machine"}) do
  local r = e.get_recipe().name
  made[r] = (made[r] or 0) + e.products_finished
  local k = r .. ":" .. (sn[e.status] or "?") st[k] = (st[k] or 0) + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, force = "player"}) do
  if e.type ~= "infinity-pipe" then for n, c in pairs(e.get_fluid_contents()) do held[n] = (held[n] or 0) + c end end
end
local out = {ARGS.words[1], "tick=" .. game.tick}
for k, v in pairs(made) do out[#out + 1] = "made." .. k .. "=" .. v end
for k, v in pairs(held) do out[#out + 1] = "held." .. k .. "=" .. math.floor(v) end
for k, v in pairs(st) do out[#out + 1] = "st." .. k .. "=" .. v end
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
if p then local es, t = p.electric_network_statistics, 0
  for nm in pairs(es.input_counts) do t = t + es.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  out[#out + 1] = "kW=" .. math.floor(t * 60 / 1000) end
rcon.print(table.concat(out, " "))
