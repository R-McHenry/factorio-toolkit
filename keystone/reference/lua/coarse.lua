-- reading: the ground of nauvis, one character for 8 by 8 cells: # ours, ~ water, C cliff, letters ore (i c u s l=coal), t trees thick, . free, ' ' not seen. ARGS X0,Y0,X1,Y1
local s = game.surfaces.nauvis local a, b, c, d = ARGS.words[1]:match("(-?%d+),(-?%d+),(-?%d+),(-?%d+)")
local L = {["iron-ore"] = "i", ["copper-ore"] = "c", ["uranium-ore"] = "u", stone = "s", coal = "l", ["crude-oil"] = "O"}
for y = b, d, 8 do local r = "" for x = a, c, 8 do local A = {{x, y}, {x + 8, y + 8}} local ch
  if not s.is_chunk_generated({math.floor(x / 32), math.floor(y / 32)}) then ch = " "
  elseif s.count_entities_filtered{area = A, force = "player"} > 0 then ch = "#"
  elseif s.count_entities_filtered{area = A, force = "enemy", type = {"unit-spawner", "turret"}} > 0 then ch = "N"
  elseif s.count_tiles_filtered{area = A, collision_mask = "water_tile"} > 8 then ch = "~"
  elseif s.count_entities_filtered{area = A, type = "cliff"} > 0 then ch = "C"
  else local e = s.find_entities_filtered{area = A, type = "resource"}[1] ch = e and (L[e.name] or "?") or (s.count_entities_filtered{area = A, type = "tree"} > 10 and "t" or ".") end r = r .. ch end rcon.print(string.format("%5d ", y) .. r) end
