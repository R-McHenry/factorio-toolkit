-- each worm's round on Vulcanus and what of ours stands within 12 of it
local s = game.surfaces.vulcanus
for i, t in pairs(s.get_territories()) do
  local path, near, o = t.get_patrol_path(), {}, {}
  for k, p in pairs(path) do local x, y = p.x or p[1], p.y or p[2]
    o[#o + 1] = math.floor(x) .. "," .. math.floor(y)
    local q = path[k % #path + 1] local qx, qy = q.x or q[1], q.y or q[2]
    for f = 0, 3 do
      local n = s.count_entities_filtered{force = {"player"}, position = {x + (qx - x) * f / 4, y + (qy - y) * f / 4}, radius = 12} + s.count_entities_filtered{type = "entity-ghost", position = {x + (qx - x) * f / 4, y + (qy - y) * f / 4}, radius = 12}
      if n > 0 then near[#near + 1] = k .. "@" .. math.floor(x) .. "," .. math.floor(y) .. ":" .. n break end
    end
  end
  local u = t.get_segmented_units()[1] local b = u and u.get_body_nodes()[1]
  rcon.print(i .. (u and (" worm at " .. math.floor(b.x or b[1]) .. "," .. math.floor(b.y or b[2])) or " no worm") .. " round of " .. #path .. " | ours near " .. table.concat(near, " "))
  if ARGS.words[1] == "path" then rcon.print("  " .. table.concat(o, " ")) end
end
