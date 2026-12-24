-- the bench only: does a railgun's shot hurt our own pieces? setup | read.  Case 1: a gun turret 8 cells ahead in line. Cases 2..: a railgun at spacing 3, 4, 5 beside the shooter, target at 30 degrees
local s, F = game.surfaces.nauvis, game.forces.player
if ARGS.words[1] == "setup" then
  local t = {} for x = -80, 80 do for y = -60, 40 do t[#t + 1] = {name = "concrete", position = {x, y}} end end s.set_tiles(t)
  for _, e in pairs(s.find_entities_filtered{area = {{-80, -60}, {80, 40}}}) do if e.valid and e.type ~= "character" then e.destroy() end end
  F.technologies["railgun"].researched = true
  local e = s.create_entity{name = "electric-energy-interface", position = {7, 24}, force = F} e.power_production = 1e7 e.electric_buffer_size = 1e9 e.energy = 1e9
  for x = -75, 75, 15 do s.create_entity{name = "substation", position = {x, 20}, force = F} end
  storage.fr = {}
  local function gun(x, y, ammo) local g = s.create_entity{name = "railgun-turret", position = {x, y}, direction = 0, force = F} if ammo then g.insert{name = "railgun-ammo", count = 10} end return g end
  local function foe(x, y) local f = s.create_entity{name = "gun-turret", position = {x, y}, force = "enemy"} return f end
  local a = gun(-60, 13, true) local b = s.create_entity{name = "gun-turret", position = {-60, 5}, force = F} storage.fr[1] = {"turret ahead", b, a, foe(-60, -20)}
  -- a target at 35.5 degrees; the neighbour is a railgun 3 beside, or a gun turret whose near edge touches the shooter, its top row `back` rows behind the shooter's top
  local x = -45 for _, back in ipairs{"rail", 0, 1, 2, 3} do local g = gun(x, 13, true) local n
    if back == "rail" then n = gun(x + 3, 13, false) else n = s.create_entity{name = "gun-turret", position = {x + 3, 12 + back}, force = F} end
    storage.fr[#storage.fr + 1] = {"35.5 deg, " .. back, n, g, foe(x + 20, -15.5)} x = x + 26 end
  rcon.print("set") return end
for _, r in ipairs(storage.fr) do rcon.print(r[1] .. ": neighbour " .. (r[2].valid and math.floor(r[2].health) .. "/" .. r[2].max_health or "GONE") .. " | shooter " .. (r[3].valid and "ammo " .. r[3].get_item_count("railgun-ammo") .. " energy " .. math.floor(r[3].energy / 1e6) or "GONE") .. " | foe " .. (r[4].valid and math.floor(r[4].health) or "dead")) end
