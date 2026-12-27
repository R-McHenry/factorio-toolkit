-- the bench only: what each machine and hand in the area is doing. ARGS: X,Y W H
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local w, h = tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local n = {}
for _, e in pairs(s.find_entities_filtered{area = {{x, y}, {x + w, y + h}}, type = {"assembling-machine", "inserter", "electric-pole"}}) do
  local k = e.type == "assembling-machine" and e.get_recipe().name or e.name
  local st = name[e.status] or "-"
  n[k .. " " .. st] = (n[k .. " " .. st] or 0) + 1
end
for k, v in pairs(n) do rcon.print(k .. " " .. v) end
local p = s.find_entities_filtered{area = {{x, y}, {x + w, y + h}}, type = "electric-pole"}[1]
if p then local st = p.electric_network_statistics local t = 0
  for nm in pairs(st.input_counts) do t = t + st.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  rcon.print("power drawn, last minute, W " .. math.floor(t * 60)) end
