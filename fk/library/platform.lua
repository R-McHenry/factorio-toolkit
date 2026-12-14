-- Space platforms driven by plan lines. Run with `game --file platform.lua WORD ...` (X14): the
-- words after the file arrive as ARGS (ARGS.words in order, ARGS.kv for KEY=VALUE words). One
-- call per line; nothing is registered and nothing kept in storage (X15). It prints one JSON line:
-- {ok = true, ...} or {ok = false, why}.
--
--   list                                every platform of the force: name, surface, where, hub
--   state name=P
--   create name=P [planet=nauvis] [pack=space-platform-starter-pack]
--                                       a platform made at once over the planet, its starter pack
--                                       applied (hub and its foundation): the planner's free way
--                                       (K13); in a real game a platform starts by launching a
--                                       starter pack from a rocket silo
--   go name=P to=PLANET [wait=yes]      its schedule: one stop, the planet; it leaves now
--   stop name=P                         its schedule cleared: it stays where it is
--
-- A platform's surface is where pastes go: `paste F @X,Y ghosts on SURFACE` (the `surface` this
-- prints). Its hub builds from what the hub holds, on foundation it lays from what the hub holds.
local A = ARGS or {words = {}, kv = {}}
local words, kv = A.words or {}, A.kv or {}
local cmd = words[1] or "list"
local force = game.forces[kv.force or "player"]
local function J(t) return helpers.table_to_json(t) end
local function fail(why) rcon.print(J{ok = false, why = why}) end

local function find(name)
  for _, p in pairs(force.platforms) do
    if p.valid and (p.name == name or tostring(p.index) == tostring(name)) then return p end
  end
end

local function state(p)
  local hub = p.hub
  local stock = {}
  if hub and hub.valid then
    for _, it in pairs(hub.get_inventory(defines.inventory.hub_main).get_contents()) do
      local k = it.name
      if it.quality and it.quality ~= "normal" then k = k .. ":" .. it.quality end
      stock[k] = (stock[k] or 0) + it.count
    end
  end
  local stops = {}
  for _, r in pairs((p.schedule and p.schedule.records) or {}) do stops[#stops + 1] = r.station end
  return {name = p.name, index = p.index, surface = p.surface and p.surface.name,
          at = p.space_location and p.space_location.name,
          last = p.last_visited_space_location and p.last_visited_space_location.name,
          speed = p.speed, paused = p.paused, schedule = stops,
          hub = hub and hub.valid and {x = hub.position.x, y = hub.position.y} or nil,
          hub_stock = stock, weight = p.weight}
end

if cmd == "list" then
  local out = {}
  for _, p in pairs(force.platforms) do if p.valid then out[#out + 1] = state(p) end end
  rcon.print(J{ok = true, platforms = out})
elseif cmd == "state" then
  local p = find(kv.name)
  if not p then return fail("no platform " .. tostring(kv.name)) end
  rcon.print(J{ok = true, platform = state(p)})
elseif cmd == "create" then
  if not kv.name then return fail("create: name=NAME") end
  if find(kv.name) then return fail("a platform " .. kv.name .. " is already there") end
  local planet = kv.planet or "nauvis"
  if not game.planets[planet] then return fail("no planet " .. planet) end
  local ok, p = pcall(force.create_space_platform, {name = kv.name, planet = planet,
                                                    starter_pack = kv.pack or "space-platform-starter-pack"})
  if not ok or not p then return fail("the game would not make the platform: " .. tostring(p)) end
  local ok2, err = pcall(function() p.apply_starter_pack() end)
  if not ok2 then return fail("the starter pack was not applied: " .. tostring(err)) end
  rcon.print(J{ok = true, platform = state(p)})
elseif cmd == "go" then
  local p = find(kv.name)
  if not p then return fail("no platform " .. tostring(kv.name)) end
  if not kv.to or not game.planets[kv.to] then return fail("go: to=PLANET, a planet the game has") end
  p.schedule = {current = 1, records = {{station = kv.to}}}
  p.paused = false
  rcon.print(J{ok = true, platform = state(p)})
elseif cmd == "stop" then
  local p = find(kv.name)
  if not p then return fail("no platform " .. tostring(kv.name)) end
  p.schedule = nil
  rcon.print(J{ok = true, platform = state(p)})
else
  fail("platform: no command " .. tostring(cmd) .. " (list state create go stop)")
end
