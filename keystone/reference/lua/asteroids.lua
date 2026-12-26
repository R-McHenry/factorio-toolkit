-- what an asteroid withstands and what a round does to it, from the prototypes: shots to kill with no damage research
for _, z in ipairs{"small", "medium", "big", "huge"} do
  local a = prototypes.entity[z .. "-metallic-asteroid"] local r = a.resistances or {}
  local o = {}
  for k, v in pairs(r) do o[#o + 1] = k .. " -" .. v.decrease .. " " .. math.floor(v.percent * 100 + 0.5) .. "%" end
  rcon.print(z .. " health " .. a.get_max_health() .. " | " .. table.concat(o, ", "))
end
for _, n in ipairs{"firearm-magazine", "piercing-rounds-magazine", "uranium-rounds-magazine", "rocket", "explosive-rocket", "railgun-ammo"} do
  local t = prototypes.item[n].get_ammo_type("turret") or prototypes.item[n].get_ammo_type("default") rcon.print(n .. " x" .. (prototypes.item[n].magazine_size or 1) .. " " .. serpent.line(t and t.action, {comment = false}):sub(1, 420))
end
