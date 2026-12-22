-- game --file lab/short.lua SURFACE [RECIPE]: what the machines that wait are short of: recipe, how many, the ingredients below one craft
local w, s, by = ARGS.words, game.surfaces[ARGS.words[1] or "nauvis"], {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "rocket-silo"}, force = "player"}) do
  local r = e.get_recipe()
  if r and (not w[2] or r.name == w[2]) and (e.status == defines.entity_status.item_ingredient_shortage or e.status == defines.entity_status.fluid_ingredient_shortage) then
    local o = {}
    for _, i in pairs(r.ingredients) do
      local n = i.type == "fluid" and math.floor(e.get_fluid_count(i.name)) or e.get_item_count(i.name)
      if n < i.amount then o[#o + 1] = i.name .. " " .. n .. "/" .. i.amount end
    end
    local k = r.name .. ": " .. table.concat(o, ", ")
    by[k] = by[k] or {0, e.position}
    by[k][1] = by[k][1] + 1
  end
end
local o = {}
for k, v in pairs(by) do o[#o + 1] = v[1] .. "x " .. k .. " @" .. v[2].x .. "," .. v[2].y end
table.sort(o)
rcon.print(table.concat(o, "\n"))
