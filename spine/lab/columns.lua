-- game --file lab/columns.lua x: every smelter column's furnaces by what they do, the far fields' drills, and what lies on the heads' ore belts
local s, st = game.surfaces.nauvis, {} for k, v in pairs(defines.entity_status) do st[v] = k end
local n = {}
for _, e in pairs(s.find_entities_filtered{type = "furnace", area = {{50, 40}, {155, 100}}}) do
  local x = e.position.x
  local c = x < 69 and "fe4" or x < 81 and "fe3" or x < 93 and "fe2" or x < 111 and "fe1" or x < 123 and "cu1" or x < 137 and "cu2" or e.get_recipe() and e.get_recipe().name or "steel or brick"
  local k = c .. " " .. st[e.status] n[k] = (n[k] or 0) + 1
end
for _, e in pairs(s.find_entities_filtered{type = "mining-drill"}) do
  local k = "drills " .. (e.position.x > 500 and "far copper" or e.position.x > 250 and "far iron" or e.position.x < -36 and "copper" or e.position.x < 5 and "iron" or "other") .. " " .. st[e.status] n[k] = (n[k] or 0) + 1 end
local o = {} for k, v in pairs(n) do o[#o + 1] = k .. " " .. v end table.sort(o) rcon.print(table.concat(o, "\n"))
