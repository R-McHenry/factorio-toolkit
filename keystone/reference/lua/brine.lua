-- the bench only: every brine well within 60 of 80,10 on Aquilo given floor, a pumpjack with two MODULE and N beacons of two MODULE; reads each one's speed. ARGS MODULE N
local s, F, m, N = game.surfaces.aquilo, game.forces.player, ARGS.words[1], tonumber(ARGS.words[2]) local tot = 0
for _, r in pairs(s.find_entities_filtered{name = "lithium-brine", position = {80, 10}, radius = 60}) do
  local x, y = r.position.x, r.position.y local t = {} for i = -7, 7 do for j = -7, 7 do if s.get_tile(x + i, y + j).collides_with("water_tile") then t[#t + 1] = {name = "ice-platform", position = {x + i, y + j}} end end end s.set_tiles(t)
  local p = s.find_entities_filtered{name = "pumpjack", position = r.position}[1] or s.create_entity{name = "pumpjack", position = r.position, force = F, direction = 0}
  p.get_module_inventory().clear() p.get_module_inventory().insert{name = m, count = 2} local k = 0
  for _, b in pairs(s.find_entities_filtered{name = "beacon", position = r.position, radius = 9}) do b.destroy() end
  for _, d in ipairs{{-4, -4}, {4, 4}, {-4, 4}, {4, -4}, {-4, 0}, {4, 0}, {0, 5}, {0, -5}} do if k < N then local b = s.create_entity{name = "beacon", position = {x + d[1], y + d[2]}, force = F} if b then b.get_module_inventory().insert{name = m, count = 2} k = k + 1 end end end
  local v = r.amount / 198418 * (1 + p.speed_bonus) tot = tot + v rcon.print(math.floor(x) .. "," .. math.floor(y) .. " amount " .. r.amount .. " beacons " .. k .. " speed bonus " .. math.floor(p.speed_bonus * 100) .. "% -> brine/s " .. string.format("%.2f", v)) end
rcon.print(m .. ", " .. N .. " beacons: " .. string.format("%.2f", tot) .. " brine a second in all")
