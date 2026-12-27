-- reading only: what of the first piece stands, and what its row makes, appended to script-output/armstat.txt
local s = game.surfaces.nauvis
local function status(name, area)
  local t, n = {}, {}
  for _, e in pairs(s.find_entities_filtered{name = name, area = area}) do
    for k, v in pairs(defines.entity_status) do if v == e.status then n[k] = (n[k] or 0) + 1 end end
  end
  local r = {} for k, v in pairs(n) do r[#r + 1] = k .. "=" .. v end
  return table.concat(r, ",")
end
local made, fur = 0, 0
for _, e in pairs(s.find_entities_filtered{name = "steel-furnace", area = {{450, -100}, {515, -75}}}) do made = made + e.products_finished fur = fur + 1 end
local ghosts, gc = s.find_entities_filtered{name = "entity-ghost", area = {{150, -260}, {600, 0}}}, {}
for _, e in pairs(ghosts) do gc[e.ghost_name] = (gc[e.ghost_name] or 0) + 1 end
local g = {} for k, v in pairs(gc) do g[#g + 1] = k .. "=" .. v end
local turr, ammo = 0, 0
for _, e in pairs(s.find_entities_filtered{name = "gun-turret"}) do turr = turr + 1 ammo = ammo + e.get_inventory(1).get_item_count() end
local chest = 0
for _, e in pairs(s.find_entities_filtered{name = "iron-chest", area = {{420, -95}, {460, -85}}}) do chest = chest + e.get_inventory(1).get_item_count("iron-plate") end
local nests = {}
for _, e in pairs(s.find_entities_filtered{force = "enemy", area = {{150, -300}, {600, 30}}, type = {"unit-spawner", "turret"}}) do nests[#nests + 1] = e.name:sub(1, 5) .. ":" .. math.floor(e.position.x) .. "," .. math.floor(e.position.y) end
local power = ""
for _, p in pairs(s.find_entities_filtered{name = "small-electric-pole", area = {{200, -200}, {341, -170}}, limit = 1}) do
  local st = p.electric_network_statistics power = "main-made " .. math.floor(st.get_flow_count{name = "steam-engine", category = "output", precision_index = defines.flow_precision_index.one_minute, count = false} / 1000) .. "kW" end
helpers.write_file("armstat.txt", string.format("%.2f row_made %d furn %d chest %d turrets %d ammo %d evo %.3f | row %s | drills %s | pilot %s | main %s %s | %s | ghosts %d %s | nests %s\n",
  game.tick / 3600, made, fur, chest, turr, ammo, game.forces.enemy.get_evolution_factor(s),
  status("steel-furnace", {{450, -100}, {515, -75}}), status("electric-mining-drill", {{515, -100}, {580, -70}}),
  status("steam-engine", {{355, -190}, {370, -170}}), status("boiler", {{200, -200}, {341, -170}}), status("steam-engine", {{200, -200}, {341, -170}}),
  power, #ghosts, table.concat(g, " "), table.concat(nests, " ")), true)
