-- TEST ONLY (it only reads): what of the bill lies in chests, and why machines of the works stand
BILL = {["assembling-machine-1"] = 11, ["boiler"] = 43, ["burner-inserter"] = 43, ["chemical-plant"] = 2, ["electric-mining-drill"] = 120, ["fast-inserter"] = 77, ["fast-splitter"] = 5, ["fast-transport-belt"] = 307, ["fast-underground-belt"] = 2, ["firearm-magazine"] = 1000, ["gun-turret"] = 100, ["inserter"] = 48, ["iron-chest"] = 14, ["long-handed-inserter"] = 19, ["medium-electric-pole"] = 120, ["offshore-pump"] = 4, ["oil-refinery"] = 2, ["pipe"] = 83, ["pipe-to-ground"] = 46, ["pumpjack"] = 3, ["small-electric-pole"] = 45, ["splitter"] = 14, ["steam-engine"] = 86, ["steel-furnace"] = 48, ["transport-belt"] = 923, ["underground-belt"] = 50}
local s = game.surfaces.nauvis
local have = {}
for _, c in pairs(s.find_entities_filtered{type = {"container", "logistic-container"}, force = "player"}) do
  if c.name ~= "requester-chest" then
    local inv = c.get_inventory(defines.inventory.chest)
    if inv then for _, it in pairs(inv.get_contents()) do have[it.name] = (have[it.name] or 0) + it.count end end
  end
end
local miss, done, n = {}, 0, 0
for k, v in pairs(BILL) do n = n + 1 local h = have[k] or 0 if h >= v then done = done + 1 else miss[#miss + 1] = k .. " " .. h .. "/" .. v end end
table.sort(miss)
local out = {}
for _, e in pairs(s.find_entities_filtered{type = "assembling-machine", area = {{78, 18}, {460, 200}}}) do
  local r = e.get_recipe()
  if r and e.status == defines.entity_status.item_ingredient_shortage then
    local inv, m = e.get_inventory(defines.inventory.crafter_input), {}
    for _, i in pairs(r.ingredients) do if i.type == "item" and inv.get_item_count(i.name) < i.amount then m[#m + 1] = i.name end end
    out[#out + 1] = r.name .. " lacks " .. table.concat(m, "+")
  elseif r and e.status ~= defines.entity_status.working then
    local nm = "?" for k, v in pairs(defines.entity_status) do if v == e.status then nm = k end end
    out[#out + 1] = r.name .. " " .. nm
  end
end
table.sort(out)
local P = game.forces.player.get_item_production_statistics(s)
helpers.write_file("w.txt", string.format("%.0f done %d/%d iron %d gear %d | missing %s\n", game.tick / 3600, done, n, P.get_input_count("iron-plate"), P.get_input_count("iron-gear-wheel"), table.concat(miss, "; ")), true)
helpers.write_file("wy.txt", string.format("%.0f %s\n", game.tick / 3600, table.concat(out, "; ")), true)
