-- A player's look and click, once per call: ghosts of gun turrets where the nests are NOW, from ground a roboport holds. Nothing is made: robots bring turrets and rounds from stock.
--   go port=X,Y [reach=52] [blocks=3] [gap=15] [rounds=20] [round=firearm-magazine]   blocks of twelve side by side, their middle GAP cells from the nearest worm or nest within REACH+25 of the port; nothing where there is none
--   both take surface=PLANET (Nauvis if nothing is said)
--   back port=X,Y keep=X0,Y0,X1,Y1[;...] [reach=60]         every gun turret round the port ordered out again, but for those in the boxes KEEP; far=N: only those with no nest or worm within N, for the next step
local kv, F = ARGS.kv, game.forces.player local s = game.surfaces[kv.surface or "nauvis"]
local px, py = kv.port:match("(-?%d+),(-?%d+)") px, py = tonumber(px), tonumber(py) local R = tonumber(kv.reach or 52)
if ARGS.words[1] == "back" then
  local n, own = 0, storage.creep or {} R = tonumber(kv.reach or 60)      -- only what GO itself ordered: the ring's and the plan's stands are no business of this
  local function stays(p) for a, b, c, d in kv.keep:gmatch("(-?%d+),(-?%d+),(-?%d+),(-?%d+)") do if p.x >= tonumber(a) and p.x <= c + 1 and p.y >= tonumber(b) and p.y <= d + 1 then return true end end end
  local far, foes = tonumber(kv.far or 0), kv.far and s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{px - R - 40, py - R - 40}, {px + R + 40, py + R + 40}}} or {}
  local function kept(p) for _, f in pairs(foes) do if (f.position.x - p.x) ^ 2 + (f.position.y - p.y) ^ 2 < far * far then return true end end return stays(p) end
  for _, e in pairs(s.find_entities_filtered{name = {"gun-turret", "entity-ghost"}, ghost_name = nil, area = {{px - R, py - R}, {px + R, py + R}}, force = F}) do
    if e.name == "gun-turret" or e.ghost_name == "gun-turret" then local at = s.name .. e.position.x .. "," .. e.position.y if own[at] and not kept(e.position) then e.order_deconstruction(F) own[at] = nil n = n + 1 end end end
  rcon.print(n .. " turrets ordered back") return
end
local gap, rounds = tonumber(kv.gap or 15), tonumber(kv.rounds or 20)
local foes = s.find_entities_filtered{type = {"turret", "unit-spawner"}, force = "enemy", area = {{px - R - 25, py - R - 25}, {px + R + 25, py + R + 25}}}
if #foes == 0 then rcon.print("clear round " .. px .. "," .. py) return end
local function near(x, y) local m = 1e9 for _, f in pairs(foes) do local d = (f.position.x - x) ^ 2 + (f.position.y - y) ^ 2 if d < m then m = d end end return m ^ 0.5 end
local taken, placed = {}, 0
local function fits(x, y)      -- the block's corner cell; four by three turrets, two cells each
  for _, t in pairs(taken) do if math.abs(t[1] - x) < 9 and math.abs(t[2] - y) < 7 then return false end end
  for i = 0, 3 do for j = 0, 2 do if not s.can_place_entity{name = "gun-turret", position = {x + 2 * i + 1, y + 2 * j + 1}, force = F, build_check_type = defines.build_check_type.manual_ghost, forced = kv.surface ~= nil} then return false end end end return true
end
for k = 1, tonumber(kv.blocks or 3) do local best, bx, by
  for x = px - R, px + R - 8, 2 do for y = py - R, py + R - 6, 2 do local d = near(x + 4, y + 3)
    if d >= gap and d <= gap + 5 then local way = ((x + 4 - px) ^ 2 + (y + 3 - py) ^ 2) ^ 0.5 + 3 * (d - gap) + (taken[1] and 2 * ((x - taken[1][1]) ^ 2 + (y - taken[1][2]) ^ 2) ^ 0.5 or 0) if (not best or way < best) and fits(x, y) then best, bx, by = way, x, y end end end end
  if best then taken[#taken + 1] = {bx, by}
    if kv.surface then for _, e in pairs(s.find_entities_filtered{area = {{bx, by}, {bx + 8, by + 6}}, force = "neutral"}) do e.order_deconstruction(F) end end      -- built with shift held: what grows there is ordered out
    for i = 0, 3 do for j = 0, 2 do local g = s.create_entity{name = "entity-ghost", inner_name = "gun-turret", position = {bx + 2 * i + 1, by + 2 * j + 1}, force = F, expires = false}
      if g then storage.creep = storage.creep or {} storage.creep[s.name .. g.position.x .. "," .. g.position.y] = true g.insert_plan = {{id = {name = kv.round or "firearm-magazine"}, items = {in_inventory = {{inventory = defines.inventory.turret_ammo, stack = 0, count = rounds}}}}} placed = placed + 1 end end end end end
local o = {} for _, t in pairs(taken) do o[#o + 1] = t[1] .. "," .. t[2] end rcon.print(#foes .. " worms and nests near; " .. placed .. " turrets ordered at " .. table.concat(o, "  "))
