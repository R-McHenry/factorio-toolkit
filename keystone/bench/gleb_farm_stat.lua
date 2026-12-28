-- ARGS: none. One report: the fruit at the chain's door and how old it is, fruit on the farm's belts, the towers, the
-- packs in the drain chest (emptied), spores and how far they reach, nests, pentapods, what is damaged.
local s, F = game.planets.gleba.surface, game.forces.player
local sn = {} for k, v in pairs(defines.entity_status) do sn[v] = k end
local o = {"min " .. math.floor(game.tick / 3600)}
local door = {yumako = {0, 0}, jellynut = {0, 0}} local all = {yumako = 0, jellynut = 0, spoilage = 0}
for _, e in pairs(s.find_entities_filtered{force = F, type = {"transport-belt", "underground-belt", "splitter"}}) do
  local x, y = e.position.x, e.position.y
  local inchain = x >= 8 and x < 84 and y >= -12 and y < 34
  local isdoor = (x > 8 and x < 14 and y > -12 and y < -8)
  for i = 1, e.get_max_transport_line_index() do
    for _, d in pairs(e.get_transport_line(i).get_detailed_contents()) do
      local n = d.stack.name
      if door[n] and isdoor then door[n][1] = door[n][1] + d.stack.count door[n][2] = door[n][2] + d.stack.count * d.stack.spoil_percent end
      if not inchain and all[n] then all[n] = all[n] + d.stack.count end
    end
  end
end
for n, v in pairs(door) do o[#o + 1] = n .. "_age=" .. (v[1] > 0 and string.format("%.1f", 60 * v[2] / v[1]) or "-") end
o[#o + 1] = "onbelts=" .. all.yumako .. "y/" .. all.jellynut .. "j/" .. all.spoilage .. "rot"
local c = s.find_entities_filtered{name = "steel-chest", position = {7.5, 4.5}}[1].get_inventory(defines.inventory.chest)
local packs, fresh = 0, 0 for i = 1, #c do local st = c[i] if st.valid_for_read then packs = packs + st.count fresh = fresh + st.count * (1 - st.spoil_percent) end end c.clear()
o[#o + 1] = "packs=" .. packs o[#o + 1] = "fresh=" .. (packs > 0 and math.floor(100 * fresh / packs) or 0)
local towers = {}
for _, t in pairs(s.find_entities_filtered{name = "agricultural-tower", force = F}) do
  local p = #s.find_entities_filtered{type = "plant", area = {{t.position.x - 11, t.position.y - 11}, {t.position.x + 11, t.position.y + 11}}}
  towers[#towers + 1] = math.floor(t.position.x) .. "," .. math.floor(t.position.y) .. ":" .. (sn[t.status] or "?"):sub(1, 8) .. "/plants" .. p .. "/seeds" .. t.get_inventory(2).get_item_count()
end
o[#o + 1] = "towers " .. table.concat(towers, " ")
local tot, reach = 0, {0, 0, 0} local at = {{-19, 221}, {23, -210}, {46, 10}}
for ch in s.get_chunks() do local p = {ch.x * 32 + 16, ch.y * 32 + 16} local v = s.get_pollution(p)
  if v > 0.5 then tot = tot + v
    local best, k = 1e9, 1 for i, a in ipairs(at) do local d = math.sqrt((p[1] - a[1]) ^ 2 + (p[2] - a[2]) ^ 2) if d < best then best, k = d, i end end
    if best > reach[k] then reach[k] = best end
  end end
o[#o + 1] = string.format("spores=%.0f reach y/j/base=%.0f/%.0f/%.0f", tot, reach[1], reach[2], reach[3])
local nests = {}
for _, n in pairs(s.find_entities_filtered{type = "unit-spawner"}) do local d = math.min(math.sqrt((n.position.x + 19) ^ 2 + (n.position.y - 221) ^ 2), math.sqrt((n.position.x - 23) ^ 2 + (n.position.y + 210) ^ 2), math.sqrt((n.position.x - 46) ^ 2 + (n.position.y - 10) ^ 2))
  if d < 300 then local v = s.get_pollution(n.position) if v > 0 then nests[#nests + 1] = math.floor(n.position.x) .. "," .. math.floor(n.position.y) .. "=" .. string.format("%.0f", v) end end end
o[#o + 1] = "nests_in_spores " .. (#nests > 0 and table.concat(nests, " ") or "none")
local near = 0 for _, e in pairs(s.find_entities_filtered{force = "enemy", type = {"unit", "spider-unit"}}) do
  if s.count_entities_filtered{force = F, position = e.position, radius = 30, limit = 1} > 0 then near = near + 1 end end
local mine = s.find_entities_filtered{force = F} local hurt = 0 for _, e in pairs(mine) do if e.health and e.max_health and e.health < e.max_health then hurt = hurt + 1 end end
o[#o + 1] = "pentapods_at_us=" .. near .. " pieces=" .. #mine .. " hurt=" .. hurt .. " evolution=" .. string.format("%.2f", game.forces.enemy.get_evolution_factor(s))
rcon.print(table.concat(o, " | "))
