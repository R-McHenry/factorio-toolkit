-- fk game --file lab/rib.lua X0,Y0,X1,Y1 [SURFACE]: the machines of a box by recipe and status, and what those that wait are out of.
local box, surface = ARGS.words[1], ARGS.words[2]
local x0, y0, x1, y1 = box:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local s = game.surfaces[surface or "nauvis"]
local names = {} for k, v in pairs(defines.entity_status) do names[v] = k end
local rows = {}
for _, e in pairs(s.find_entities_filtered{area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1) + 1, tonumber(y1) + 1}}, type = {"assembling-machine", "furnace"}}) do
  local r = e.get_recipe() if type(r) == "table" then r = r[1] or r end
  local k = (r and r.name or "-") .. " in " .. e.name .. ": " .. (names[e.status] or e.status)
  local row = rows[k] or {n = 0, lacks = {}} rows[k] = row row.n = row.n + 1
  if r and e.status == defines.entity_status.item_ingredient_shortage or r and e.status == defines.entity_status.fluid_ingredient_shortage then
    for _, i in pairs(r.ingredients) do
      local have = i.type == "fluid" and e.get_fluid_count(i.name) or e.get_item_count(i.name)
      if have < i.amount then row.lacks[i.name] = (row.lacks[i.name] or 0) + 1 end
    end
  end
end
for k, r in pairs(rows) do rcon.print(k .. " " .. r.n .. (next(r.lacks) and " lacks " .. serpent.line(r.lacks) or "")) end
