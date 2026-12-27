-- the bench only: what lies in the block itself: on its belts, in its machines and hands. ARGS: X,Y
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local belts, inside = {}, {}
local area = {{x, y}, {x + 201, y + 53}}
for _, e in pairs(s.find_entities_filtered{area = area, type = {"transport-belt", "underground-belt", "splitter"}}) do
  for i = 1, e.get_max_transport_line_index() do
    for _, c in pairs(e.get_transport_line(i).get_contents()) do belts[c.name] = (belts[c.name] or 0) + c.count end end end
for _, e in pairs(s.find_entities_filtered{area = area, type = "assembling-machine"}) do
  for _, c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do inside[c.name] = (inside[c.name] or 0) + c.count end end
local function show(t) local o = {} for k, v in pairs(t) do o[#o + 1] = k .. "=" .. v end table.sort(o) return table.concat(o, " ") end
rcon.print("on belts: " .. show(belts))
rcon.print("in machines: " .. show(inside))
