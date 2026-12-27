-- the bench only: each machine's state and what it holds. ARGS: X,Y
local s = game.surfaces.nauvis
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
local name = {} for k, v in pairs(defines.entity_status) do name[v] = k end
local list = s.find_entities_filtered{area = {{x, y}, {x + 201, y + 53}}, type = "assembling-machine"}
table.sort(list, function(a, b) if a.position.x ~= b.position.x then return a.position.x < b.position.x end return a.position.y < b.position.y end)
for _, e in ipairs(list) do
  local inv = {} for _, c in pairs(e.get_inventory(defines.inventory.crafter_input).get_contents()) do inv[#inv + 1] = c.name .. " " .. c.count end
  rcon.print(string.format("%d,%d %s %s made %d [%s]", math.floor(e.position.x) - x, math.floor(e.position.y) - y, e.get_recipe().name, name[e.status], e.products_finished, table.concat(inv, ", ")))
end
