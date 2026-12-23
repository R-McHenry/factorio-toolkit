-- dry.lua SURFACE: pipes that hold nothing, by the run they belong to, and the machines on them. On a base that has run for hours a dry run is one that joins nothing.
local s, seen = game.surfaces[ARGS.words[1] or "nauvis"], {}
for _, e in pairs(s.find_entities_filtered{type = {"pipe", "pipe-to-ground", "storage-tank"}}) do
  local ok, c = pcall(function() return e.get_fluid_contents() end)
  if ok and not next(c) and not seen[e.unit_number] then
    local todo, n, at = {e}, 0, e.position
    seen[e.unit_number] = true
    while #todo > 0 do
      local p = table.remove(todo) n = n + 1
      for _, q in pairs(s.find_entities_filtered{type = {"pipe", "pipe-to-ground", "storage-tank"}, area = {{p.position.x - 1.2, p.position.y - 1.2}, {p.position.x + 1.2, p.position.y + 1.2}}}) do
        local k, d = pcall(function() return q.get_fluid_contents() end)
        if k and not next(d) and not seen[q.unit_number] then seen[q.unit_number] = true todo[#todo + 1] = q end
      end
    end
    rcon.print(n .. " dry pipes from " .. math.floor(at.x) .. "," .. math.floor(at.y))
  end
end
