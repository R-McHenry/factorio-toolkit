-- one reading. ARGS: hold (chests keep what comes) | count (what they kept, then drain again) | look (no change)
local mode = ARGS and ARGS.words[1] or "look"
local s = game.surfaces.nauvis
local out = {"tick " .. game.tick}
local heads = {72, 73, 74, 75, 78, 79, 90, 114}
for _, x in ipairs(heads) do
  local c = s.find_entities_filtered{name = "infinity-chest", position = {x + 0.5, -251.5}}[1]
  if mode == "hold" then
    c.get_inventory(defines.inventory.chest).clear() c.remove_unfiltered_items = false
  else
    local n = 0
    for _, i in pairs(c.get_inventory(defines.inventory.chest).get_contents()) do n = n + i.count end
    out[#out + 1] = x .. "=" .. n
    if mode == "count" then c.remove_unfiltered_items = true end
  end
end
-- items lying on each side of the last 30 tiles above each head
local side = {}
for _, x in ipairs(heads) do
  local l, r = 0, 0
  for _, e in pairs(s.find_entities_filtered{area = {{x + 0.2, -285}, {x + 0.8, -255.2}}, type = {"transport-belt"}}) do
    if e.direction == defines.direction.south then
      l = l + e.get_transport_line(1).get_item_count() r = r + e.get_transport_line(2).get_item_count()
    end
  end
  side[#side + 1] = x .. ":" .. l .. "/" .. r
end
out[#out + 1] = "sides " .. table.concat(side, " ")
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
for _, a in ipairs({{"iron", {{440, -106}, {580, -36}}}, {"copper", {{440, -190}, {580, -119}}}, {"coalmine", {{380, -168}, {416, -126}}}}) do
  local t = {}
  for _, e in pairs(s.find_entities_filtered{area = a[2], type = {"mining-drill", "furnace"}}) do
    local k = e.type:sub(1, 1) .. ":" .. (sn[e.status] or "?") t[k] = (t[k] or 0) + 1
  end
  local p = {} for k, v in pairs(t) do p[#p + 1] = k .. " " .. v end table.sort(p)
  out[#out + 1] = a[1] .. "[" .. table.concat(p, ", ") .. "]"
end
local st = game.forces.player.get_item_production_statistics(s)
for _, n in pairs({"iron-ore", "iron-plate", "steel-plate", "copper-ore", "copper-plate", "coal"}) do out[#out + 1] = n .. "=" .. st.get_input_count(n) end
rcon.print(table.concat(out, " "))
