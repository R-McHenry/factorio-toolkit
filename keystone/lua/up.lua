-- reading: upstream from a belt: every tenth belt piece, the splitters on the way, and what lies on them. ARGS X,Y [n=400]
local s = game.surfaces.nauvis local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") local b = s.find_entities_filtered{position = {x + .5, y + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
local seen, k = {}, 0
local function on(e) local r = {} for i = 1, e.get_max_transport_line_index() do for _, c in pairs(e.get_transport_line(i).get_contents()) do r[#r + 1] = "L" .. i .. " " .. c.name .. " " .. c.count end end return table.concat(r, ", ") end
while b and not seen[b.unit_number] and k < tonumber(ARGS.kv.n or 400) do seen[b.unit_number] = true
  local up = b.belt_neighbours.inputs
  if k % 10 == 0 or b.type == "splitter" or #up > 1 then rcon.print(k .. " " .. b.name .. " " .. math.floor(b.position.x) .. "," .. math.floor(b.position.y) .. " dir " .. b.direction .. " in " .. #up .. ": " .. on(b)) end
  local nx = up[1] if b.type == "underground-belt" and b.belt_to_ground_type == "output" then nx = b.underground_belt_neighbour or b.linked_belt_neighbour end
  if #up > 1 then for _, u in pairs(up) do if #on(u) > 0 then nx = u end end end
  b, k = nx, k + 1 end
rcon.print("ends after " .. k)
