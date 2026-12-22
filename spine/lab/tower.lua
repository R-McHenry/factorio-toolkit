-- bench: a tower with an endless supply, seeds, and soil: ARGS x y ; soil on plot centres of a 7x7 grid where it can stand
local s = game.surfaces.gleba
local x, y = tonumber(ARGS.words[1]), tonumber(ARGS.words[2])
for _, e in pairs(s.find_entities_filtered{force = "player"}) do e.destroy() end
local set = {}
for i = -1, 2 do for j = -1, 1 do set[#set + 1] = {name = "landfill", position = {x + i, y + j}} end end
s.set_tiles(set)
local t = s.create_entity{name = "agricultural-tower", position = {x + 0.5, y + 0.5}, force = "player"}
s.create_entity{name = "electric-energy-interface", position = {x + 3, y + 0.5}, force = "player"}
s.create_entity{name = "medium-electric-pole", position = {x + 2.5, y + 1.5}, force = "player"}
local n, k = 0, {}
for i = -3, 3 do for j = -3, 3 do if i ~= 0 or j ~= 0 then
  local c = s.get_tile(x + 3 * i, y + 3 * j)
  k[c.name] = (k[c.name] or 0) + 1
  if c.name == "wetland-yumako" then s.set_tiles{{name = "artificial-yumako-soil", position = c.position}} n = n + 1 end
end end end
if t then t.get_inventory(defines.inventory.agricultural_tower_input).insert{name = "yumako-seed", count = 30} end
rcon.print("tower " .. tostring(t ~= nil) .. " soil " .. n .. " " .. serpent.line(k))
