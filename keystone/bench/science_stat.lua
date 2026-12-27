-- the bench only: made and used so far, what every machine and hand is doing, each segment's packs, power. ARGS: X,Y N
local s, F = game.surfaces.nauvis, game.forces.player
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local n = tonumber(ARGS.words[2])
local area = {{x, y}, {x + 7 + 28 * n, y + 36}}
local ps = F.get_item_production_statistics(s)
local t = {"T tick " .. game.tick}
for _, i in ipairs({"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}) do t[#t + 1] = i:match("^%a+") .. " " .. ps.get_input_count(i) end
for _, i in ipairs({"iron-plate", "copper-plate", "electronic-circuit", "advanced-circuit", "steel-plate", "sulfur"}) do t[#t + 1] = i .. " " .. ps.get_output_count(i) end
rcon.print(table.concat(t, " "))
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local c, seg = {}, {}
for _, e in pairs(s.find_entities_filtered{area = area, type = {"assembling-machine", "inserter"}}) do
  local k
  if e.type == "assembling-machine" then k = e.get_recipe().name
  else
    local tg = e.drop_target if tg and tg.type == "assembling-machine" then k = "hand>" .. tg.get_recipe().name
    else local p = e.pickup_target k = "hand<" .. (p and p.type == "assembling-machine" and p.get_recipe().name or "?") end
  end
  local key = k .. ":" .. (name[e.status] or "-")
  c[key] = (c[key] or 0) + 1
  if e.type == "assembling-machine" and k:find("science") then
    local row = e.position.y - y
    local kind, w = "red", 15
    if row > 20 then kind, w = "blue", 28 elseif row > 9 then kind, w = "green", 24 end
    local i = kind .. math.floor((e.position.x - x - 7) / w) + 1
    seg[i] = (seg[i] or 0) + e.products_finished * (kind == "blue" and 2 or 1)
  end
end
local u = {} for k, v in pairs(c) do u[#u + 1] = k .. " " .. v end table.sort(u) rcon.print("S " .. table.concat(u, "; "))
local u = {} for k, v in pairs(seg) do u[#u + 1] = k .. " " .. v end table.sort(u) rcon.print("G " .. table.concat(u, " "))
local lanes = {}
for _, row in ipairs({1, 34}) do
  for l = 1, 2 do local d = {}
    for dx = 0, 6 do local bl = s.find_entities_filtered{position = {x + dx + 0.5, y + row + 0.5}, type = "transport-belt"}[1]
      for _, it in pairs(bl.get_transport_line(l).get_contents()) do d[it.name] = (d[it.name] or 0) + it.count end end
    local t = {} for k, v in pairs(d) do t[#t + 1] = k .. "=" .. v end
    lanes[#lanes + 1] = "row" .. row .. (l == 1 and "L " or "R ") .. table.concat(t, ",") end
end
rcon.print("L " .. table.concat(lanes, " | "))
local p = s.find_entities_filtered{area = area, type = "electric-pole"}[1]
if p then local st = p.electric_network_statistics local w = 0
  for nm in pairs(st.input_counts) do w = w + st.get_flow_count{name = nm, category = "input", precision_index = defines.flow_precision_index.one_minute, count = false} end
  rcon.print(string.format("P MW %.2f", w * 60 / 1e6)) end
