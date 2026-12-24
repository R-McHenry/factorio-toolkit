-- ARGS X0,Y0,X1,Y1 [surface=nauvis]: which fluid boxes of the machines in a box hang on one length of pipe, by the game's own count: a letter a segment, its fluid and how much is in it
local x0, y0, x1, y1 = ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local s, ids, n = game.surfaces[ARGS.kv.surface or "nauvis"], {}, 0
for _, e in pairs(s.find_entities_filtered{area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1) + 1, tonumber(y1) + 1}}, type = {"assembling-machine", "storage-tank", "boiler", "pump"}}) do
  local o = {}
  for i = 1, e.fluids_count do
    local id = e.has_fluid_segment(i) and e.get_fluid_segment_id(i)
    if id then
      if not ids[id] then n = n + 1; ids[id] = n end
      local c = e.get_fluid(i)
      o[#o + 1] = i .. "=" .. ids[id] .. (c and ":" .. c.name .. ":" .. math.floor(c.amount) or "")
    else o[#o + 1] = i .. "=alone" end
  end
  rcon.print(e.name .. " " .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. "  " .. table.concat(o, "  "))
end
