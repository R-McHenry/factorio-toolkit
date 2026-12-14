-- Space platforms driven by plan lines. Run with `game --file platform.lua WORD ...` (X14): the
-- words after the file arrive as ARGS (ARGS.words in order, ARGS.kv for KEY=VALUE words). One
-- call per line; nothing is registered and nothing kept in storage (X15). It prints one JSON line:
-- {ok = true, ...} or {ok = false, why}.
--
--   list                                every platform of the force: name, surface, where, hub
--   state name=P
--   create name=P [planet=nauvis] [pack=space-platform-starter-pack]
--                                       a new platform asked for over the planet, as the player's
--                                       platforms screen asks: nothing is made and nothing is
--                                       given. It waits for its starter pack, which a rocket
--                                       silo on the planet launches from what its logistic
--                                       network holds; the hub and its foundation stand once the
--                                       pack arrives (`state` says `hub`)
--   launch name=P x=X y=Y                the rocket of the silo at X,Y takes P its starter pack:
--                                       the rocket must stand ready and its cargo hold the pack
--                                       and nothing else. The pack leaves the cargo, the rocket
--                                       is launched (spent), and P is set up from the pack. This
--                                       is what the silo's create-platform button does for a
--                                       player, at the same cost; the game's own hand-over to a
--                                       waiting platform does not work by script in 2.1.27
--                                       (measured), so the hub stands as the rocket leaves
--                                       instead of when it arrives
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
  if not ok or not p then return fail("the game would not ask for the platform: " .. tostring(p)) end
  rcon.print(J{ok = true, platform = state(p), waiting = "its starter pack, launched by a rocket silo on " .. planet})
elseif cmd == "launch" then
  local p = find(kv.name)
  if not p then return fail("no platform " .. tostring(kv.name)) end
  if p.hub and p.hub.valid then return fail("platform " .. p.name .. " stands already") end
  local x, y = tonumber(kv.x), tonumber(kv.y)
  if not x or not y then return fail("launch: x=X y=Y, the silo's place") end
  local where = p.space_location and p.space_location.name
  local s = where and game.planets[where] and game.planets[where].surface
  if not s then return fail("platform " .. p.name .. " waits over " .. tostring(where) .. ", which has no surface") end
  local silo = s.find_entities_filtered{position = {x, y}, radius = 1, type = "rocket-silo"}[1]
  if not silo then return fail("no rocket silo at " .. x .. "," .. y .. " on " .. s.name) end
  if silo.rocket_silo_status ~= defines.rocket_silo_status.rocket_ready then
    return fail("the silo's rocket is not ready")
  end
  local pack = p.starter_pack
  local name = pack and (pack.name.name or pack.name) or "space-platform-starter-pack"
  local quality = pack and pack.quality and (pack.quality.name or pack.quality) or "normal"
  local cargo = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
  if not cargo or cargo.get_item_count({name = name, quality = quality}) < 1 then
    return fail("the rocket's cargo holds no " .. name .. " (" .. quality .. ")")
  end
  local other = 0
  for _, it in pairs(cargo.get_contents()) do
    if not (it.name == name and (it.quality or "normal") == quality) then other = other + it.count end
  end
  if other > 0 then return fail("the rocket's cargo holds more than the starter pack: the rest would be lost") end
  cargo.remove{name = name, quality = quality, count = 1}
  if not silo.launch_rocket() then
    cargo.insert{name = name, quality = quality, count = 1}
    return fail("the silo would not launch")
  end
  local ok, hub = pcall(function() return p.apply_starter_pack() end)
  if not ok or not hub then return fail("the starter pack did not set the platform up: " .. tostring(hub)) end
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
  fail("platform: no command " .. tostring(cmd) .. " (list state create launch go stop)")
end
