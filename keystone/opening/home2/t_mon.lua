-- TEST ONLY (it only reads): what of the bill lies in chests, and what the machines of the second half are doing
local BILL = {["transport-belt"] = 591, ["fast-transport-belt"] = 307, ["rocket"] = 300, ["electric-mining-drill"] = 120, ["medium-electric-pole"] = 102,
  ["construction-robot"] = 100, ["gun-turret"] = 148, ["firearm-magazine"] = 960, ["steam-engine"] = 86, ["fast-inserter"] = 62, ["inserter"] = 48, ["steel-furnace"] = 48,
  ["boiler"] = 43, ["burner-inserter"] = 43, ["pipe"] = 37, ["iron-chest"] = 14, ["underground-belt"] = 10, ["roboport"] = 10,
  ["pipe-to-ground"] = 8, ["splitter"] = 6, ["fast-splitter"] = 5, ["offshore-pump"] = 3, ["fast-underground-belt"] = 2, ["small-electric-pole"] = 44}
local s = game.surfaces.nauvis
local have = {}
for _, c in pairs(s.find_entities_filtered{type = {"container", "logistic-container"}, force = "player"}) do
  local inv = c.get_inventory(defines.inventory.chest)
  if inv then for _, it in pairs(inv.get_contents()) do have[it.name] = (have[it.name] or 0) + it.count end end
end
local miss, done = {}, 0
for k, n in pairs(BILL) do local h = have[k] or 0 if h >= n then done = done + 1 else miss[#miss + 1] = k .. " " .. h .. "/" .. n end end
table.sort(miss)
local st = {}
for _, e in pairs(s.find_entities_filtered{type = {"assembling-machine", "furnace"}, area = {{62, -22}, {140, 110}}}) do
  local n = "?" for k, v in pairs(defines.entity_status) do if v == e.status then n = k end end
  local r = e.get_recipe() and e.get_recipe().name or "none"
  st[r] = st[r] or {} st[r][n] = (st[r][n] or 0) + 1
end
local parts = {}
for r, v in pairs(st) do local q = {} for k, c in pairs(v) do q[#q + 1] = k .. (c > 1 and ("x" .. c) or "") end parts[#parts + 1] = r .. ":" .. table.concat(q, ",") end
table.sort(parts)
local P = game.forces.player.get_item_production_statistics(s)
local made = {} for _, i in pairs{"iron-plate", "steel-plate", "electronic-circuit", "iron-gear-wheel", "pipe", "firearm-magazine", "automation-science-pack", "logistic-science-pack", "iron-stick"} do made[#made + 1] = i .. "=" .. P.get_input_count(i) end
local onbelt = 0 for _, e in pairs(s.find_entities_filtered{type = {"transport-belt", "underground-belt", "splitter"}, force = "player"}) do
  for i = 1, e.get_max_transport_line_index() do onbelt = onbelt + e.get_transport_line(i).get_item_count("iron-plate") end end
local inchest = 0 for _, c in pairs(s.find_entities_filtered{type = {"container", "logistic-container"}, force = "player"}) do local inv = c.get_inventory(defines.inventory.chest) if inv then inchest = inchest + inv.get_item_count("iron-plate") end end
local drills, dry = 0, 0 for _, d in pairs(s.find_entities_filtered{name = "electric-mining-drill", area = {{-40, 40}, {10, 100}}}) do drills = drills + 1 if d.status == defines.entity_status.no_minable_resources then dry = dry + 1 end end
local stc = 0 for _, c in pairs(s.find_entities_filtered{type = {"container", "logistic-container"}, force = "player"}) do local inv = c.get_inventory(defines.inventory.chest) if inv then stc = stc + inv.get_item_count("steel-plate") end end
local rq = 0 for _, c in pairs(s.find_entities_filtered{name = "requester-chest", area = {{62, 40}, {130, 110}}}) do rq = rq + c.get_inventory(1).get_item_count("steel-plate") end
made[#made + 1] = "steelchests=" .. stc made[#made + 1] = "req=" .. rq
made[#made + 1] = "used=" .. P.get_output_count("iron-plate") made[#made + 1] = "onbelt=" .. onbelt made[#made + 1] = "inchest=" .. inchest made[#made + 1] = "dry=" .. dry
helpers.write_file("h2.txt", string.format("%.0f done %d/23 | missing %s\n", game.tick / 3600, done, table.concat(miss, "; ")), true)
helpers.write_file("h2m.txt", string.format("%.0f %s\n", game.tick / 3600, table.concat(made, " ")), true)
helpers.write_file("h2s.txt", string.format("%.0f %s\n", game.tick / 3600, table.concat(parts, " ")), true)

do
  local out = {}
  for _, e in pairs(s.find_entities_filtered{type = "assembling-machine", area = {{62, -22}, {140, 110}}}) do
    local r = e.get_recipe()
    local st = e.status
    if r and st == defines.entity_status.item_ingredient_shortage then
      local inv = e.get_inventory(defines.inventory.crafter_input)
      local m = {}
      for _, i in pairs(r.ingredients) do if i.type == "item" and inv.get_item_count(i.name) < i.amount then m[#m + 1] = i.name end end
      out[#out + 1] = r.name .. "@" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) .. " lacks " .. table.concat(m, "+")
    end
  end
  helpers.write_file("h2w.txt", string.format("%.0f ", game.tick / 3600) .. table.concat(out, "; ") .. " || turret bench " .. #s.find_entities_filtered{type = "assembling-machine", area = {{62, -22}, {140, 110}}} .. "\n", true)
end
-- where biters are: those within 220 of the middle of home, by side, and the nests near that pollution reaches
do
  local side, n = {}, 0
  for _, e in pairs(s.find_entities_filtered{force = "enemy", type = "unit", position = {30, 30}, radius = 220}) do
    local dx, dy = e.position.x - 30, e.position.y - 30
    local k = (math.abs(dy) > math.abs(dx) and (dy < 0 and "north" or "south") or (dx < 0 and "west" or "east"))
    side[k] = side[k] or {0, 0, 0} side[k][1] = side[k][1] + 1 side[k][2] = side[k][2] + e.position.x side[k][3] = side[k][3] + e.position.y n = n + 1
  end
  local o = {} for k, v in pairs(side) do o[#o + 1] = string.format("%s %d at %.0f,%.0f", k, v[1], v[2] / v[1], v[3] / v[1]) end
  local ns = {}
  for _, e in pairs(s.find_entities_filtered{force = "enemy", type = "unit-spawner", position = {30, 30}, radius = 480}) do
    local p = s.get_pollution(e.position) if p > 0.5 then ns[#ns + 1] = string.format("%.0f,%.0f=%.0f", e.position.x, e.position.y, p) end
  end
  local died = {} for _, e in pairs(s.find_entities_filtered{name = "entity-ghost", area = {{-80, -90}, {160, 130}}}) do died[#died + 1] = math.floor(e.position.x / 20) * 20 .. ":" .. math.floor(e.position.y / 20) * 20 end
  local c = {} for _, k in pairs(died) do c[k] = (c[k] or 0) + 1 end local cs = {} for k, v in pairs(c) do cs[#cs + 1] = k .. "x" .. v end
  helpers.write_file("h2e.txt", string.format("%.0f units %d | %s | nests polluted %s | ghosts %s\n", game.tick / 3600, n, table.concat(o, "; "), table.concat(ns, " "), table.concat(cs, " ")), true)
end
