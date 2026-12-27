-- the bench only: a block of gun turrets beside the tungsten worm's ground, and what the fight does.
-- ARGS: put X,Y cols=N rows=N rounds=N ppd=N wss=N [ammo=NAME] | look
local s, F = game.planets.vulcanus.surface, game.forces.player
local T = s.get_territory_for_chunk({-9, -1})
local u = T and T.get_segmented_units()[1]
local function count() local t, r = s.find_entities_filtered{name = "gun-turret", force = F}, 0 for _, e in pairs(t) do r = r + e.get_inventory(defines.inventory.turret_ammo).get_item_count() end return #t, r end
local function others() return s.count_entities_filtered{force = F} - s.count_entities_filtered{force = F, name = {"gun-turret", "land-mine", "construction-robot", "logistic-robot", "character"}} end
local function ghosts() return s.count_entities_filtered{force = F, type = "entity-ghost"} end
if ARGS.words[1] == "put" then
  local kv = ARGS.kv
  for i = 1, 6 do F.technologies["physical-projectile-damage-" .. i].researched = i <= tonumber(kv.ppd) F.technologies["weapon-shooting-speed-" .. i].researched = i <= tonumber(kv.wss) end
  local x, y = ARGS.words[2]:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  local n, bad = 0, 0
  for j = 0, kv.rows - 1 do for i = 0, kv.cols - 1 do
    local p = {x + 2 * i + 1, y + 2 * j + 1}
    for _, o in pairs(s.find_entities_filtered{area = {{p[1] - 0.9, p[2] - 0.9}, {p[1] + 0.9, p[2] + 0.9}}, type = {"simple-entity", "tree"}}) do o.destroy() end
    if s.get_territory_for_chunk({math.floor(p[1] / 32), math.floor(p[2] / 32)}) then bad = bad + 1 end
    local e = s.create_entity{name = "gun-turret", position = p, force = F}
    if e then n = n + 1 e.insert{name = kv.ammo or "firearm-magazine", count = tonumber(kv.rounds)} end
  end end
  if kv.mines then                       -- mines=X,Y,COLS,ROWS: a field of them, one every 2 cells
    for i = 2, 6 do F.technologies["stronger-explosives-" .. i].researched = i <= tonumber(kv.se or 0) end
    local a, b, c, d = kv.mines:match("(-?%d+):(-?%d+):(%d+):(%d+)") local m = 0
    for j = 0, d - 1 do for i = 0, c - 1 do
      local p = {tonumber(a) + 2 * i + 1, tonumber(b) + 2 * j + 1}
      if not s.get_territory_for_chunk({math.floor(p[1] / 32), math.floor(p[2] / 32)}) and s.create_entity{name = "land-mine", position = p, force = F} then m = m + 1 end
    end end
    rcon.print("mines " .. m .. " landmine +" .. F.get_ammo_damage_modifier("landmine"))
  end
  rcon.print(string.format("put %d turrets (%d on a worm's ground); bullet +%.1f turret +%.1f speed +%.1f; other things of ours %d", n, bad, F.get_ammo_damage_modifier("bullet"), F.get_turret_attack_modifier("gun-turret"), F.get_gun_speed_modifier("bullet"), others()))
  return
end
local n, r = count()
if not u then rcon.print(string.format("t=%d DEAD turrets %d mags %d others %d ghosts %d mines %d", game.tick, n, r, others(), ghosts(), s.count_entities_filtered{name = "land-mine", force = F})) return end
local b = u.get_body_nodes()[1]
rcon.print(string.format("t=%d head %d,%d hp %d turrets %d mags %d others %d ghosts %d mines %d", game.tick, b.x, b.y, u.health, n, r, others(), ghosts(), s.count_entities_filtered{name = "land-mine", force = F}))
