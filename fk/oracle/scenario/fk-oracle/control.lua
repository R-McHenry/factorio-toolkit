-- fk-oracle: the oracle's bare world (SPEC O1-O5; fk/oracle/oracle.py).
--
-- No freeplay, no player, no handler beyond on_init, the lane feeds' on_tick and the count of the
-- trains a test has put down (storage.fk_trains, fk/oracle/trains.py). At game creation it makes:
--   * the surface "oracle": lab tiles everywhere, nothing autoplaced (no ore, trees, water,
--     cliffs or enemies), a fixed seed, always day, peaceful;
--   * the force "oracle": every recipe enabled, no technology researched (fk.oracle may
--     research them all through RCON when a test asks for it);
--   * pollution, evolution and expansion off, so nauvis (kept small and enemy-free by the
--     oracle's map-gen settings) does nothing that could reach a measurement.
-- The script is saved into the map like any scenario's; nothing is registered through RCON.
--
-- The lane feeds (fk/oracle/standin.py, lua_stand_lane): a driver port that takes its items on
-- one lane stands as a belt on its outside cell and a steel chest straight behind it, in line;
-- every tick this script moves one item from the chest onto that lane's back end when the lane
-- has room, as a loader would (a loader's belt stack is 1). It needs no room beside the port, so
-- ports one cell apart each get theirs. The oracle registers a feed in storage.fk_lanes:
-- {belt = LuaEntity, line = 1 (left lane looking downstream) | 2, chest = LuaEntity,
--  items = {names}, k = the last item fed (several items on a lane are fed in turn)}.
local SURFACE, FORCE = "oracle", "oracle"

local function feed_lanes()
  local feeds = storage.fk_lanes
  if not feeds then return end
  for _, f in pairs(feeds) do
    if f.belt.valid and f.chest.valid then
      local line = f.belt.get_transport_line(f.line)
      if line.can_insert_at_back() then
        local inv = f.chest.get_inventory(defines.inventory.chest)
        local n = #f.items
        for j = 0, n - 1 do
          local k = (f.k + j) % n + 1
          local it = f.items[k]
          if inv.get_item_count(it) > 0 and line.insert_at_back({name = it, count = 1}) then
            inv.remove{name = it, count = 1}
            f.k = k
            break
          end
        end
      end
    end
  end
end

-- The trains of a test (O9). Each is sent to a stop with room for it, one of them at random; when it has stood there its
-- time it is sent on. A stop is taken from when a train is sent to it until the whole train is out of the block of rails its
-- stop is in, as the game counts it (RL17). A stop it has no way to is noted and not tried again from there. How long it is
-- in each state is counted at the tick it changes, and so is each arrival.
local function out_of(r)
  local rail = r.left.stop.valid and r.left.stop.connected_rail
  if not rail then return true end
  for _, e in pairs(r.train.get_rails()) do
    if e.is_rail_in_same_rail_block_as(rail) then return false end
  end
  return true
end

local function send_trains()
  local d = storage.fk_trains
  if not d then return end
  local now = game.tick
  local room
  for _, r in pairs(d.trains) do
    if r.due and now >= r.due and r.train.valid then room = {} end
  end
  if not room then return end
  for _, s in ipairs(d.stops) do room[s.backer_name] = (room[s.backer_name] or 0) + s.trains_limit end
  for _, r in pairs(d.trains) do
    if r.train.valid then
      if r.left and out_of(r) then r.left = nil end
      room[r.to] = room[r.to] - 1
      if r.left then room[r.left.name] = room[r.left.name] - 1 end
    end
  end
  for _, r in pairs(d.trains) do
    if r.due and now >= r.due and r.train.valid then
      local names = {}
      for n, k in pairs(room) do
        if n ~= r.at and k > 0 and not d.no_way[r.at .. "\n" .. n] then names[#names + 1] = n end
      end
      table.sort(names)
      if #names == 0 then
        r.none = r.none or now
        r.due = now + 30
      else
        r.to = names[d.dice(#names)]
        room[r.to] = room[r.to] - 1
        r.left = {name = r.at, stop = r.stood}
        if r.none then r.idle = r.idle + now - math.max(r.none, d.from); r.none = nil end
        r.due = nil
        r.train.schedule = {current = 1, records = {{station = r.to, wait_conditions = {{type = "time", ticks = 4000000, compare_type = "and"}}}}}
        r.train.manual_mode = false
      end
    end
  end
end

script.on_event(defines.events.on_tick, function()
  feed_lanes()
  send_trains()
end)

script.on_event(defines.events.on_train_changed_state, function(e)
  local d = storage.fk_trains
  local r = d and d.trains[e.train.id]
  if not r then return end
  r.spent[r.state] = (r.spent[r.state] or 0) + e.tick - math.max(r.since, d.from)
  r.state, r.since = e.train.state, e.tick
  if r.state == defines.train_state.wait_station and e.train.station then
    r.at, r.stood = e.train.station.backer_name, e.train.station
    r.due = e.tick + d.wait
    d.arrivals[#d.arrivals + 1] = {i = r.i, tick = e.tick, stop = r.at}
  elseif r.state == defines.train_state.no_path and r.to ~= r.at then
    d.no_way[r.at .. "\n" .. r.to] = true
    r.due = e.tick + 1
  end
end)

-- The waves of a test (O10, fk/oracle/waves.py). On a surface that has a record in storage.fk_waves, by its index, every death
-- is written down at its tick: an enemy's by its name, anything else's by its name and place.
script.on_event(defines.events.on_entity_died, function(e)
  local w = storage.fk_waves and storage.fk_waves[e.entity.surface_index]
  if not w then return end
  local n, p = e.entity.name, e.entity.position
  if e.entity.force.name == "enemy" then
    w.killed[n] = (w.killed[n] or 0) + 1
    w.last = e.tick
  else
    w.lost[#w.lost + 1] = {n, p.x, p.y, e.tick - w.from, e.cause and e.cause.valid and e.cause.name or ""}
  end
end)

script.on_init(function()
  local ms = game.map_settings
  ms.pollution.enabled = false
  ms.enemy_evolution.enabled = false
  ms.enemy_expansion.enabled = false
  local s = game.create_surface(SURFACE, {
    seed = 1,
    width = 0,
    height = 0,
    peaceful_mode = true,
    no_enemies_mode = true,
    starting_area = "none",
    default_enable_all_autoplace_controls = false,
    autoplace_settings = {
      entity = {treat_missing_as_default = false, settings = {}},
      decorative = {treat_missing_as_default = false, settings = {}},
    },
    cliff_settings = {richness = 0},
  })
  s.generate_with_lab_tiles = true
  s.always_day = true
  local f = game.create_force(FORCE)
  f.enable_all_recipes()
end)
