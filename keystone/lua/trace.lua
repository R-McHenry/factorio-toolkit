-- reading: follows a belt downstream from X,Y; prints a line whenever what its two lanes hold changes, at splitters and ends. ARGS X,Y [STEPS]
local x, y = ARGS.words[1]:match("(-?%d+),(-?%d+)") local s = game.surfaces.nauvis local b = s.find_entities_filtered{position = {tonumber(x) + .5, tonumber(y) + .5}, type = {"transport-belt", "underground-belt", "splitter"}}[1]
local function lane(e, i) local o = {} local ok, l = pcall(e.get_transport_line, i) if not ok then return "" end for _, c in pairs(l.get_contents()) do o[#o + 1] = c.name .. " " .. c.count end return table.concat(o, "+") end
local q, last, n, done = {b}, {}, 0, {} local out = 0
while #q > 0 and n < tonumber(ARGS.words[2] or 400) and out < 90 do local e = table.remove(q, 1) n = n + 1 if e and not done[e.unit_number] then done[e.unit_number] = true
  local a, c = lane(e, 1):gsub(" %d+", ""), lane(e, 2):gsub(" %d+", "") local k = a .. " | " .. c local nx = e.belt_neighbours.outputs if e.type == "underground-belt" and e.belt_to_ground_type == "input" and e.neighbours then nx = {e.neighbours} end
  if k ~= (last[1] or "") or e.type == "splitter" or #nx == 0 then rcon.print(e.name:sub(1, 11) .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " [" .. lane(e, 1) .. " | " .. lane(e, 2) .. "]" .. (e.type == "splitter" and " prio " .. tostring(e.splitter_input_priority) .. "/" .. tostring(e.splitter_output_priority) .. " -> " .. #nx or "") .. (#nx == 0 and " END" or "")) out = out + 1 end last[1] = k
  for _, m in pairs(nx) do table.insert(q, 1, m) end end end
