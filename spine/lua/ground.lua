-- a map of the ground of a surface: '.' buildable, '~' water or lava, '#' cliff, letters ores. ARGS: surface X0 Y0 X1 Y1 STEP
local w = ARGS.words
local s = game.surfaces[w[1]]
local x0, y0, x1, y1, d = tonumber(w[2]), tonumber(w[3]), tonumber(w[4]), tonumber(w[5]), tonumber(w[6] or "4")
local head = "" for x = x0, x1, d do head = head .. ((math.floor((x - x0) / d) % 10 == 0) and "|" or " ") end
rcon.print("       " .. head .. " from x " .. x0 .. " step " .. d)
for y = y0, y1, d do
  local l = ""
  for x = x0, x1, d do
    local a = {{x, y}, {x + d, y + d}}
    local c = "."
    local ore = s.find_entities_filtered{type = "resource", area = a, limit = 1}[1]
    if s.count_tiles_filtered{area = a, collision_mask = "water_tile"} > 0 or s.count_tiles_filtered{area = a, collision_mask = "lava_tile"} > 0 then c = "~"
    elseif s.count_entities_filtered{type = "cliff", area = a} > 0 then c = "#"
    elseif ore then c = ore.name:sub(1, 1):upper()
    elseif s.count_entities_filtered{type = {"simple-entity", "tree"}, area = a} > 0 then c = "," end
    l = l .. c
  end
  rcon.print(string.format("%6d ", y) .. l)
end
