-- the bench only: each maker's state and what it holds, and the trunk's fill at a few columns. ARGS: X,Y W
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
for _, e in ipairs(s.find_entities_filtered{area = {{x, y + 26}, {x + tonumber(ARGS.words[2]), y + 37}}, type = "assembling-machine"}) do
  local inv = {} for _, c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do inv[#inv + 1] = c.name .. " " .. c.count end
  rcon.print(string.format("%d,%d %s %s made %d [%s]", math.floor(e.position.x) - x, math.floor(e.position.y) - y, e.get_recipe().name, name[e.status], e.products_finished, table.concat(inv, ", ")))
end
for r = 0, 24, 3 do
  local t = {}
  for _, cx in ipairs({5, 18, 34, 50, 66, 82, 92, 112, 152, 192, 232}) do
    local b = s.find_entities_filtered{position = {x + cx + 0.5, y + r + 0.5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
    t[#t + 1] = b and b.type ~= "splitter" and string.format("%d:%d+%d", cx, #b.get_transport_line(1), #b.get_transport_line(2)) or (cx .. ":-")
  end
  rcon.print("row " .. r .. "  " .. table.concat(t, " "))
end
