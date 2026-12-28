-- the bench only. ARGS: NAME. Empty a row of all it holds (furnaces, belts, hands), as a loss the counter does not see
local r = storage.rig[ARGS.words[1]]
for _, e in pairs(game.surfaces.nauvis.find_entities_filtered{area = {{r.x - 3, r.y}, {r.x + r.w, r.y + r.h}}}) do
  if e.type == "furnace" then e.get_output_inventory().clear() e.get_inventory(defines.inventory.crafter_input).clear() e.crafting_progress = 0
  elseif e.type == "transport-belt" or e.type == "underground-belt" or e.type == "splitter" then
    for i = 1, e.get_max_transport_line_index() do
      local l = e.get_transport_line(i)
      for _, c in pairs(l.get_contents()) do if c.name ~= "coal" then l.remove_item({name = c.name, count = c.count}) end end
    end
  end
end
rcon.print("wiped " .. ARGS.words[1])
