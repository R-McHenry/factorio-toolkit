-- the bench only: ghosts of a block of loaded gun turrets for the spider's robots. ARGS: X Y COLUMNS ROWS AMMO
local s, f = game.surfaces.vulcanus, game.forces.player
local X, Y, w, h, ammo = tonumber(ARGS.words[1]), tonumber(ARGS.words[2]), tonumber(ARGS.words[3]), tonumber(ARGS.words[4]), ARGS.words[5]
local sp = s.find_entities_filtered{type = "spider-vehicle"}[1]
sp.insert{name = "gun-turret", count = 100} sp.insert{name = ammo, count = 1000}
for i = 0, w - 1 do for j = 0, h - 1 do
  local g = s.create_entity{name = "entity-ghost", inner_name = "gun-turret", position = {X + 2 * i, Y + 2 * j}, force = f}
  if g then g.insert_plan = {{id = {name = ammo}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = 10}}}}} end
end end
rcon.print("ghosts " .. s.count_entities_filtered{name = "entity-ghost"})
