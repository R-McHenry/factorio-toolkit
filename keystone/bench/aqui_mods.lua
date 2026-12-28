-- the bench only: the modules in the machines of the box ARGS X0 Y0 X1 Y1, and each one's speed, productivity and drain of power
local s = game.planets.aquilo.surface
local a = {} for i, w in ipairs(ARGS.words) do a[i] = tonumber(w) end
local o = {}
for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[3], a[4]}}, type = {"assembling-machine", "furnace"}}) do
  local inv = e.get_module_inventory()
  if inv and inv.get_item_count() > 0 then o[#o + 1] = e.name .. " modules=" .. inv.get_item_count() .. " speed=" .. string.format("%.2f", e.crafting_speed) .. " prod=" .. string.format("%.2f", e.productivity_bonus) .. " consumption=" .. string.format("%.2f", e.consumption_bonus or 0) end
end
rcon.print(table.concat(o, "\n"))
