-- Rounds ordered into every turret of a box, ghosts and standing ones, as a blueprint with its ammunition in it does:
-- ARGS surface=S X0,Y0,X1,Y1 ITEM=N [below=M] [better=ITEM]     (better=: that round instead, wherever a standing turret is due and three hundred of it lie in stock; the few old ones go home. standing turrets: only empty ones, or with below= those that hold fewer than M, up to N)
local kv, s = ARGS.kv, game.surfaces[ARGS.kv.surface or "nauvis"]
local x0, y0, x1, y1 = ARGS.words[1]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
local area = {{tonumber(x0), tonumber(y0)}, {tonumber(x1) + 1, tonumber(y1) + 1}}
local item, count for k, v in pairs(kv) do if prototypes.item[k] then item, count = k, tonumber(v) end end
local function plan(inv) return {{id = {name = item}, items = {in_inventory = {{inventory = inv, stack = 0, count = count}}}}} end
local g, t, up = 0, 0, 0
local better = kv.better and 0 if better then for _, n in pairs(game.forces.player.logistic_networks[s.name] or {}) do better = math.max(better, n.get_item_count(kv.better)) end end
local front = 0 if better then for _, c in pairs(s.find_entities_filtered{name = "buffer-chest"}) do front = front + c.get_item_count(kv.better) end end      -- what lies ready at the far ports is for the strikes there
for _, e in pairs(s.find_entities_filtered{area = area, name = "entity-ghost", ghost_type = {"ammo-turret"}}) do
  e.insert_plan = plan(defines.inventory.turret_ammo) g = g + 1
end
for _, e in pairs(s.find_entities_filtered{area = area, type = "ammo-turret", force = game.forces.player}) do
  local ammo = e.get_inventory(defines.inventory.turret_ammo) local now = ammo[1].valid_for_read and ammo[1].name
  local held = e.get_inventory(defines.inventory.turret_ammo).get_item_count()
  if held < tonumber(kv.below or 1) and held < count and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then
    local old, item = nil, item
    if better and better >= 300 and now ~= kv.better then if now then old = {{id = {name = now}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = held}}}}} end item, held, up, better = kv.better, 0, up + 1, better - count elseif now == kv.better then item = kv.better elseif now then item = now end
    s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = {{id = {name = item}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = count - held}}}}}, removal_plan = old} t = t + 1
  end
end
-- With two thousand of the better round lying in stock, twenty-five turrets that still hold the old one change over at each call, those with the most kills first: at hour 16 three thousand lay at their limit and nine turrets in ten shot plain ones.
if better and better - front >= 2000 then local L = {} for _, e in pairs(s.find_entities_filtered{area = area, type = "ammo-turret", force = game.forces.player}) do local st = e.get_inventory(defines.inventory.turret_ammo)[1]
    if st.valid_for_read and st.name ~= kv.better and prototypes.item[kv.better].ammo_category.name == st.prototype.ammo_category.name and not s.find_entities_filtered{name = "item-request-proxy", position = e.position}[1] then L[#L + 1] = e end end
  local calm = {} for _, e in pairs(L) do if s.count_entities_filtered{force = "enemy", type = "unit", position = e.position, radius = 60, limit = 1} == 0 then calm[#calm + 1] = e end end L = calm      -- never in a fight: the first way of it emptied turrets that were shooting and cost 140 robots in half an hour
  table.sort(L, function(a, b) return a.kills > b.kills end)
  for i = 1, math.min(25, #L) do local e = L[i] local st = e.get_inventory(defines.inventory.turret_ammo)[1] local at = function(n, c) return {{id = {name = n}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = c}}}}} end
    s.create_entity{name = "item-request-proxy", position = e.position, force = e.force, target = e, modules = at(kv.better, count), removal_plan = at(st.name, st.count)} up = up + 1 t = t + 1 end end
rcon.print(count .. " " .. item .. " ordered into " .. g .. " ghosts and " .. t .. " turrets" .. (up > 0 and (", " .. up .. " of them " .. kv.better) or ""))
