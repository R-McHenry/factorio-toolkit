-- the bench only, for blocks/nest.fk. ARGS: WHAT [X,Y ...]. A copy's block has its 0,0 at X,Y.
--   ground          flat grass and no enemies over the copies' field; research; evolution 0.8
--   site X,Y        given free: a wild biter nest where the block's 5 x 5 is, a power source joined to its pole, robots
--                   in its roboport, and a provider chest each of bioflux (none yet), coal, rounds, capture rockets and
--                   a storage chest of spare pieces (the ship's and the base's stand-in)
--   ship N AGE X,Y  N bioflux, AGE (0..1) spoiled, into the bioflux provider
--   cut X,Y         the bioflux provider and the block's flux chest are emptied (no ship, and the last is gone)
--   off|on X,Y      the power source
--   want N X,Y      signal W of the constant combinator
--   take X,Y        the stand-in user: takes the eggs out of the egg chest
--   stat X,Y ...    one line a copy
local s, F = game.surfaces.nauvis, game.forces.player
local what = ARGS.words[1]
local function ent(t) t.force = t.force or F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function xy(w) local a, b = w:match("(-?%d+),(-?%d+)") return tonumber(a), tonumber(b) end
local function find(X, Y, name, dx, dy) return s.find_entities_filtered{name = name, position = {X + dx + 0.5, Y + dy + 0.5}}[1] end
local function inside(X, Y) return {{X - 12, Y - 12}, {X + 31, Y + 40}} end
if what == "ground" then
  s.request_to_generate_chunks({1200, 1100}, 14) s.force_generate_chunk_requests()
  local area = {{900, 900}, {1500, 1300}}
  for _, e in pairs(s.find_entities_filtered{area = {{700, 700}, {1700, 1500}}, force = "enemy"}) do e.destroy() end
  for _, e in pairs(s.find_entities_filtered{area = area}) do e.destroy() end
  s.destroy_decoratives{area = area}
  local t = {} for x = 900, 1499 do for y = 900, 1299 do t[#t + 1] = {name = "grass-1", position = {x, y}} end end s.set_tiles(t)
  for _, n in pairs{"rocket-turret", "captivity", "heating-tower", "biter-egg-handling", "construction-robotics", "logistic-robotics", "logistic-system", "military-3"} do F.technologies[n].researched = true end
  for i = 1, 5 do F.technologies["physical-projectile-damage-" .. i].researched = true end
  for i = 1, 4 do F.technologies["weapon-shooting-speed-" .. i].researched = true end
  game.forces.enemy.set_evolution_factor(0.8, s)
  game.map_settings.enemy_expansion.enabled = false
  storage.n = {}
  rcon.print("ground ready")
elseif what == "site" then
  local X, Y = xy(ARGS.words[2])
  ent{name = "biter-spawner", position = {X + 8.5, Y + 8.5}, force = "enemy"}
  local eei = ent{name = "electric-energy-interface", position = {X - 4, Y + 12}}
  ent{name = "medium-electric-pole", position = {X - 1.5, Y + 12.5}}
  local function box(name, dx, dy, list) local c = ent{name = name, position = {X + dx + 0.5, Y + dy + 0.5}} for _, it in pairs(list) do assert(c.insert{name = it[1], count = it[2]} == it[2], it[1]) end return c end
  box("passive-provider-chest", 8, -5, {}) -- bioflux
  box("passive-provider-chest", 10, -5, {{"coal", 500}})
  box("passive-provider-chest", 12, -5, {{"piercing-rounds-magazine", 1000}})
  box("passive-provider-chest", 14, -5, {{"capture-robot-rocket", 40}})
  box("storage-chest", 6, -5, {{"inserter", 10}, {"burner-inserter", 10}, {"long-handed-inserter", 4}, {"gun-turret", 8}, {"rocket-turret", 2}, {"requester-chest", 6}, {"passive-provider-chest", 3}, {"medium-electric-pole", 10}, {"heating-tower", 2}, {"roboport", 1}, {"constant-combinator", 4}, {"decider-combinator", 4}, {"repair-pack", 50}})
  storage.n[ARGS.words[2]] = {shipped = 0, made = 0, taken = 0, turned = {}, losses = 0, was = "wild"}
  rcon.print("site " .. ARGS.words[2])
elseif what == "robots" then
  local X, Y = xy(ARGS.words[2])
  local r = find(X, Y, "roboport", 9, 2) or s.find_entities_filtered{name = "roboport", area = inside(X, Y)}[1]
  r.insert{name = "logistic-robot", count = 10} r.insert{name = "construction-robot", count = 10}
  r.insert{name = "repair-pack", count = 20}
  rcon.print("robots " .. ARGS.words[2])
elseif what == "link" then
  -- the plan's part: the base's grid is wired to the block's west pole (a paste gives a pole only the wires its file lists)
  local X, Y = xy(ARGS.words[2])
  local a, b = find(X, Y, "medium-electric-pole", 3, 11), s.find_entities_filtered{name = "medium-electric-pole", position = {X - 1.5, Y + 12.5}}[1]
  a.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(b.get_wire_connector(defines.wire_connector_id.pole_copper, true), false, defines.wire_origin.player)
  rcon.print("linked")
elseif what == "ship" then
  local n, age = tonumber(ARGS.words[2]), tonumber(ARGS.words[3])
  for i = 4, #ARGS.words do local X, Y = xy(ARGS.words[i])
    local c = find(X, Y, "passive-provider-chest", 8, -5)
    assert(c.insert{name = "bioflux", count = n, spoil_percent = age} == n)
    storage.n[ARGS.words[i]].shipped = storage.n[ARGS.words[i]].shipped + n
  end
  rcon.print("shipped " .. n)
elseif what == "cut" then
  local X, Y = xy(ARGS.words[2])
  find(X, Y, "passive-provider-chest", 8, -5).get_inventory(defines.inventory.chest).clear()
  local c = find(X, Y, "requester-chest", 12, 8) if c then c.get_inventory(defines.inventory.chest).clear() end
  for _, rp in pairs(s.find_entities_filtered{name = "roboport", area = inside(X, Y)}) do
    local n = rp.logistic_cell and rp.logistic_cell.logistic_network
    if n then for _, b in pairs(n.logistic_robots) do local i = b.get_inventory(defines.inventory.robot_cargo) if i and i.get_item_count("bioflux") > 0 then i.clear() end end end
  end
  rcon.print("cut " .. ARGS.words[2])
elseif what == "off" or what == "on" then
  local X, Y = xy(ARGS.words[2])
  local e = s.find_entities_filtered{name = "electric-energy-interface", position = {X - 4, Y + 12}}[1]
  if what == "off" then e.destroy() else ent{name = "electric-energy-interface", position = {X - 4, Y + 12}} end
  rcon.print(what)
elseif what == "want" then
  local n = tonumber(ARGS.words[2])
  local X, Y = xy(ARGS.words[3])
  local c = find(X, Y, "constant-combinator", 12, 4)
  local sec = c.get_control_behavior().sections[1] if n > 0 then sec.set_slot(1, {value = {type = "virtual", name = "signal-W", quality = "normal"}, min = n}) else sec.clear_slot(1) end
  rcon.print("want " .. n)
elseif what == "break" then
  local X, Y = xy(ARGS.words[2])
  for _, p in pairs{{"burner-inserter", 11, 8}, {"inserter", 11, 7}, {"gun-turret", 17, 1}, {"requester-chest", 17, 4}, {"medium-electric-pole", 12, 12}} do
    local e = find(X, Y, p[1], p[2], p[3]) assert(e, p[1]) e.die("enemy")
  end
  rcon.print("broke 5")
elseif what == "evo" then
  game.forces.enemy.set_evolution_factor(tonumber(ARGS.words[2]), s)
  local d = tonumber(ARGS.words[3])
  for i = 1, 5 do F.technologies["physical-projectile-damage-" .. i].researched = (i <= d) end
  for i = 1, 4 do F.technologies["weapon-shooting-speed-" .. i].researched = (i <= d) end
  rcon.print("evo " .. ARGS.words[2] .. " damage " .. d)
elseif what == "unkeep" then
  local X, Y = xy(ARGS.words[2])
  local rt = find(X, Y, "rocket-turret", 8, 25) rt.get_inventory(defines.inventory.turret_ammo).clear()
  find(X, Y, "passive-provider-chest", 14, -5).get_inventory(defines.inventory.chest).clear()
  find(X, Y, "requester-chest", 11, 25).get_inventory(defines.inventory.chest).clear()
  local i = find(X, Y, "inserter", 10, 25) if i.held_stack.valid_for_read then i.held_stack.clear() end
  rcon.print("no keeper")
elseif what == "take" then
  local X, Y = xy(ARGS.words[2])
  local c = find(X, Y, "passive-provider-chest", 12, 7)
  local inv = c.get_inventory(defines.inventory.chest)
  local n = inv.get_item_count("biter-egg") if n > 0 then inv.remove{name = "biter-egg", count = n} end
  storage.n[ARGS.words[2]].taken = storage.n[ARGS.words[2]].taken + n
  rcon.print("took " .. n)
elseif what == "stat" then
  local out = {"t " .. math.floor(game.tick / 3600) .. "m"}
  for i = 2, #ARGS.words do
    local X, Y = xy(ARGS.words[i]) local S = storage.n[ARGS.words[i]]
    local o = {ARGS.words[i]}
    local nest = s.find_entities_filtered{position = {X + 8.5, Y + 8.5}, radius = 2, type = {"unit-spawner", "assembling-machine"}}[1]
    if nest and nest.type == "assembling-machine" then
      local fi = nest.get_fuel_inventory()
      o[#o + 1] = "CAPTIVE hp " .. math.floor(nest.health) .. " crafts " .. nest.products_finished .. " fuel " .. fi.get_item_count("bioflux") .. " out " .. nest.get_output_inventory().get_item_count()
    else o[#o + 1] = nest and ("WILD hp " .. math.floor(nest.health)) or "NONE" end
    local function count(name, dx, dy, item) local c = find(X, Y, name, dx, dy) return c and c.get_inventory(defines.inventory.chest).get_item_count(item) or -1 end
    o[#o + 1] = "flux " .. count("requester-chest", 12, 8, "bioflux") .. "+" .. count("passive-provider-chest", 8, -5, "bioflux") .. " rot " .. count("requester-chest", 12, 8, "spoilage")
    local eggs = find(X, Y, "passive-provider-chest", 12, 7)
    local n, age = 0, 0
    if eggs then local inv = eggs.get_inventory(defines.inventory.chest) for k = 1, #inv do local st = inv[k] if st.valid_for_read then n = n + st.count age = math.max(age, st.spoil_percent) end end end
    o[#o + 1] = "eggs " .. n .. " age " .. math.floor(age * 30) .. "m taken " .. S.taken
    local tower = find(X, Y, "heating-tower", 15, 8)
    o[#o + 1] = "tower " .. (tower and tower.get_fuel_inventory().get_item_count() or -1)
    local rt = find(X, Y, "rocket-turret", 8, 25)
    local stock = count("passive-provider-chest", 14, -5, "capture-robot-rocket")
    local held = (rt and rt.get_item_count("capture-robot-rocket") or 0) + math.max(0, count("requester-chest", 11, 25, "capture-robot-rocket"))
    o[#o + 1] = "rockets_used " .. (43 - stock - held)
    local mine, ghosts, hurt, dmg = 0, 0, 0, 0
    local hand = find(X, Y, "inserter", 11, 7)
    o[#o + 1] = "power " .. (hand and hand.energy > 0 and "on" or "OFF")
    for _, e in pairs(s.find_entities_filtered{force = F, area = inside(X, Y)}) do
      if e.type == "entity-ghost" then ghosts = ghosts + 1 else mine = mine + 1 end
      if e.health and e.max_health and e.health < e.max_health and e.type ~= "assembling-machine" then hurt = hurt + 1 end
    end
    local kills, mags, guns = 0, 0, 0
    for _, e in pairs(s.find_entities_filtered{name = "gun-turret", area = inside(X, Y)}) do guns = guns + 1 kills = kills + e.kills mags = mags + e.get_item_count("piercing-rounds-magazine") end
    o[#o + 1] = "pieces " .. mine .. " ghosts " .. ghosts .. " hurt " .. hurt .. " guns " .. guns .. " mags " .. mags .. " kills " .. kills
    local u = {} for _, e in pairs(s.find_entities_filtered{force = "enemy", type = "unit", position = {X + 9, Y + 9}, radius = 45}) do u[e.name] = (u[e.name] or 0) + 1 end
    local ul = {} for k, v in pairs(u) do ul[#ul + 1] = k:match("^%a+") .. "=" .. v end
    o[#o + 1] = "units " .. (#ul > 0 and table.concat(ul, ",") or "0")
    out[#out + 1] = table.concat(o, " | ")
  end
  rcon.print(table.concat(out, "\n"))
end
