-- ARGS RECIPE... [surface=nauvis]: every machine on that recipe, where, how it fares, its speed and what it holds
local n = {} for k, v in pairs(defines.entity_status) do n[v] = k end
local s = game.surfaces[ARGS.kv.surface or "nauvis"]
for _, want in ipairs(ARGS.words) do
  local all = {}
  for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace", "rocket-silo"}}) do
    local r = e.get_recipe()
    if r and r.name == want then
      local o = {}
      for _, x in pairs(e.get_inventory(2) and e.get_inventory(2).get_contents() or {}) do o[#o + 1] = x.name .. "=" .. x.count end
      for f, c in pairs(e.get_fluid_contents()) do o[#o + 1] = f .. "=" .. math.floor(c) end
      all[n[e.status]] = (all[n[e.status]] or 0) + 1
      if not ARGS.kv.brief then rcon.print(string.format("%s %d,%d %s x%.2f fin %d %s", want, e.position.x, e.position.y, n[e.status], e.crafting_speed, e.products_finished, table.concat(o, " "))) end
    end
  end
  rcon.print(want .. ": " .. serpent.line(all))
end
