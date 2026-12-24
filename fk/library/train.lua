-- Trains driven by plan lines. Run with `game --file train.lua WORD ...` (X14): the words after the
-- file arrive as ARGS (ARGS.words in order, ARGS.kv for KEY=VALUE words). One call per line;
-- nothing is registered and nothing kept in storage (X15). It prints one JSON line:
-- {ok = true, ...} or {ok = false, why}.
--
--   list                                every train: its number, carriages, where it is and what it
--                                       does, its orders, fuel and cargo
--   put at=STOP to=ORDERS [cars=LCL] [fuel=coal:20]
--                                       a train asked for behind a free stop of that name, front at
--                                       the stop. It is pasted as ghosts with its orders and its
--                                       fuel, as a blueprint of a train is: robots build it from
--                                       what storage holds, and it leaves when it stands whole.
--                                       `warning` says when its stops have no room to spare
--   orders train=N to=ORDERS            new orders for train N; it follows them at once
--   go train=N | stop train=N           by its orders | stands where it is (manual)
--   remove train=N                      robots take it back to storage, with what it holds
--
-- cars: one letter a carriage, front to back: L locomotive, C cargo wagon, F fluid wagon. The last
-- L of several faces back, so that LCL leaves a dead end the way it came; LC needs a loop.
-- ORDERS: STOP:WHEN,STOP:WHEN ... , gone round for good. WHEN is full, empty or a time (30s, 2m):
-- it leaves when that is so. Several with + leave at the first: full+60s. A name of a stop in a
-- plan line has no spaces.
--
--   game --file train.lua put at=Mine to=Mine:full,Steel:empty fuel=coal:40
local A = ARGS or {words = {}, kv = {}}
local words, kv = A.words or {}, A.kv or {}
local cmd = words[1] or "list"
local force = game.forces[kv.force or "player"]
local function say(t) t.ok = true rcon.print(helpers.table_to_json(t)) end
local function fail(why) rcon.print(helpers.table_to_json{ok = false, why = why}) end

local CARS = {L = "locomotive", C = "cargo-wagon", F = "fluid-wagon"}
local LETTER = {}
for k, v in pairs(CARS) do LETTER[v] = k end
--: tiles from the front of a stopped train to the middle of its first carriage, and from one to the next
local NOSE, STEP = 4, 7
--: a direction of a stop (0 4 8 12) -> the way back along the train, and to the track from the stop
local BACK = {[0] = {0, 1}, [4] = {-1, 0}, [8] = {0, -1}, [12] = {1, 0}}
local BESIDE = {[0] = {-2, -1}, [4] = {1, -2}, [8] = {2, 1}, [12] = {-1, 2}}
local STATE = {}
for k, v in pairs(defines.train_state) do STATE[v] = k:gsub("_", " ") end

local function orders(text)
  if not text or text == "" then return nil, "to=STOP:WHEN,STOP:WHEN says where it goes" end
  local out = {}
  for part in text:gmatch("[^,]+") do
    local stop, when = part:match("^(.-):([^:]+)$")
    if not stop then return nil, "to: " .. part .. " is not STOP:WHEN (full, empty, 30s, full+60s)" end
    local cond = {}
    for w in when:gmatch("[^+]+") do
      local n, unit = w:match("^(%d+)([sm])$")
      if w == "full" or w == "empty" then
        cond[#cond + 1] = {type = w, compare_type = "or"}
      elseif n then
        cond[#cond + 1] = {type = "time", ticks = tonumber(n) * (unit == "m" and 3600 or 60), compare_type = "or"}
      else
        return nil, "to: " .. w .. " is no WHEN: full, empty or a time such as 30s"
      end
    end
    out[#out + 1] = {station = stop, wait_conditions = cond}
  end
  return out
end

-- the stops a list of orders names that do not stand
local function missing(list)
  local out, seen = {}, {}
  for _, r in ipairs(list) do
    if not seen[r.station] then
      seen[r.station] = true
      if #game.train_manager.get_train_stops{station_name = r.station, force = force} == 0 then out[#out + 1] = r.station end
    end
  end
  return out
end

local function trains()
  return game.train_manager.get_trains{force = force}
end

-- a train more on these orders: why none of them could move, or nil. Each stands at a stop and leaves only when the next has room,
-- so one place must be free
local function crowded(list)
  local on, room, n = {}, 0, 0
  for _, r in ipairs(list) do on[r.station] = true end
  for name in pairs(on) do
    for _, s in ipairs(game.train_manager.get_train_stops{station_name = name, force = force}) do
      if s.trains_limit > 1000 then return nil end
      room = room + s.trains_limit
    end
  end
  for _, t in pairs(trains()) do
    local all, any = true, false
    for _, r in ipairs((t.schedule and t.schedule.records) or {}) do any = true if not on[r.station] then all = false end end
    if any and all then n = n + 1 end
  end
  if n + 1 >= room then
    return (n + 1) .. " trains go between stops with room for " .. room .. ": none could leave before another does. Another bay of one of the names, or fewer trains"
  end
end

local function counts(list)
  local out = {}
  for _, it in pairs(list) do out[it.name] = (out[it.name] or 0) + (it.count or it.amount or 0) end
  return out
end

local function state(t)
  local cars, fuel = "", 0
  for _, c in ipairs(t.carriages) do
    cars = cars .. (LETTER[c.name] or "?")
    local inv = c.get_fuel_inventory()
    if inv then fuel = fuel + inv.get_item_count() end
  end
  local to = {}
  for i, r in ipairs((t.schedule and t.schedule.records) or {}) do
    to[i] = r.station or "?"
  end
  local cargo = counts(t.get_contents())
  for k, v in pairs(t.get_fluid_contents()) do cargo[k] = math.floor(v) end
  local p = t.carriages[1].position
  return {train = t.id, cars = cars, x = math.floor(p.x), y = math.floor(p.y), surface = t.carriages[1].surface.name,
          state = STATE[t.state], at = t.station and t.station.backer_name or nil,
          next = t.schedule and to[t.schedule.current] or nil, orders = to, fuel = fuel, cargo = cargo}
end

local function find(id)
  for _, t in pairs(trains()) do
    if tostring(t.id) == tostring(id) then return t end
  end
end

local function put()
  if not kv.at then return fail("put: at=STOP says which stop it is built at") end
  local list, why = orders(kv.to)
  if not list then return fail("put: " .. why) end
  local gone = missing(list)
  if #gone > 0 then return fail("put: no stop is named " .. table.concat(gone, ", ")) end
  local cars = kv.cars or "LCL"
  if not cars:match("^[LCF]+$") or not cars:find("L") then
    return fail("put: cars=" .. cars .. ": L locomotive, C cargo wagon, F fluid wagon, front to back, as LCL")
  end
  local fuel, many = (kv.fuel or "coal:20"):match("^(.-):(%d+)$")
  local item = fuel and prototypes.item[fuel]
  if not item or item.fuel_value <= 0 then return fail("put: fuel=" .. tostring(kv.fuel) .. " is no ITEM:COUNT that burns") end
  local stops = game.train_manager.get_train_stops{station_name = kv.at, force = force}
  if #stops == 0 then return fail("put: no stop is named " .. kv.at) end
  local n, taken, short = #cars, 0, nil
  for _, s in ipairs(stops) do
    local d, b, q = s.direction, BACK[s.direction], BESIDE[s.direction]
    local fx, fy = s.position.x + q[1], s.position.y + q[2]
    local at, clear = {}, true
    for i = 1, n do
      local o = NOSE + STEP * (i - 1)
      at[i] = {x = fx + o * b[1], y = fy + o * b[2]}
      if s.surface.count_entities_filtered{type = {"locomotive", "cargo-wagon", "fluid-wagon"}, position = at[i], radius = 4} > 0
        or s.surface.count_entities_filtered{ghost_type = {"locomotive", "cargo-wagon", "fluid-wagon"}, position = at[i], radius = 4} > 0 then
        clear = false
      end
    end
    if not clear then
      taken = taken + 1
    else
      local ents, links, locos = {}, {}, {}
      for i = 1, n do
        local c = cars:sub(i, i)
        local turned = c == "L" and i == n and n > 1 and cars:sub(1, n - 1):find("L") ~= nil
        local e = {entity_number = i, name = CARS[c], position = at[i], orientation = ((d / 16) + (turned and 0.5 or 0)) % 1}
        if c == "L" then
          locos[#locos + 1] = i
          local left, stacks = tonumber(many), {}
          for k = 0, 2 do
            local m = math.min(left, item.stack_size)
            if m > 0 then stacks[#stacks + 1] = {inventory = defines.inventory.fuel, stack = k, count = m} left = left - m end
          end
          e.items = {{id = {name = fuel}, items = {in_inventory = stacks}}}
        end
        ents[i] = e
        local ahead, behind = i > 1 and i - 1 or nil, i < n and i + 1 or nil
        links[i] = {stock = i, front = turned and behind or not turned and ahead or nil, back = turned and ahead or not turned and behind or nil}
      end
      local text = "0" .. helpers.encode_string(helpers.table_to_json{blueprint = {item = "blueprint", entities = ents,
        stock_connections = links, schedules = {{locomotives = locos, schedule = {records = list}}}}})
      local inv = game.create_inventory(1)
      inv[1].import_stack(text)
      local p = {x = (at[1].x + at[n].x) / 2, y = (at[1].y + at[n].y) / 2}
      local ghosts = {}
      for _ = 1, 3 do                      -- a blueprint stands by its middle: once to see where, then in place
        ghosts = inv[1].build_blueprint{surface = s.surface, force = force, position = p, build_mode = defines.build_mode.normal}
        local first
        for _, g in ipairs(ghosts) do
          if not first or (g.position.x - at[1].x) * b[1] + (g.position.y - at[1].y) * b[2] < (first.position.x - at[1].x) * b[1] + (first.position.y - at[1].y) * b[2] then first = g end
        end
        if first and math.abs(first.position.x - at[1].x) + math.abs(first.position.y - at[1].y) < 0.6 and #ghosts == n then break end
        if first then p = {x = p.x + at[1].x - first.position.x, y = p.y + at[1].y - first.position.y} end
        for _, g in ipairs(ghosts) do g.destroy() end
        ghosts = {}
      end
      inv.destroy()
      if #ghosts == n then
        return say{asked = cars, at = s.backer_name, x = s.position.x, y = s.position.y, ghosts = n, warning = crowded(list)}
      end
      short = s
    end
  end
  if short then
    return fail("put: a train " .. cars .. " of " .. STEP * n .. " tiles does not fit behind " .. kv.at .. " at " .. short.position.x .. "," ..
                short.position.y .. ": it is built on straight track")
  end
  return fail("put: every stop named " .. kv.at .. " has a train at it (" .. taken .. ")")
end

if cmd == "list" then
  local out = {}
  for _, t in pairs(trains()) do out[#out + 1] = state(t) end
  say{trains = out}
elseif cmd == "put" then
  put()
elseif cmd == "orders" or cmd == "go" or cmd == "stop" or cmd == "remove" then
  local t = find(kv.train)
  if not t then return fail(cmd .. ": no train " .. tostring(kv.train) .. "; `list` gives their numbers") end
  if cmd == "orders" then
    local list, why = orders(kv.to)
    if not list then return fail("orders: " .. why) end
    local gone = missing(list)
    if #gone > 0 then return fail("orders: no stop is named " .. table.concat(gone, ", ")) end
    t.schedule = {current = 1, records = list}
    t.manual_mode = false
  elseif cmd == "remove" then
    local left = 0
    for _, c in ipairs(t.carriages) do if not c.order_deconstruction(force) then left = left + 1 end end
    if left > 0 then return fail("remove: " .. left .. " of its carriages could not be ordered out") end
    return say{removed = t.id}
  else
    t.manual_mode = cmd == "stop"
  end
  say{train = state(t)}
else
  fail("train.lua: no command " .. tostring(cmd) .. " (list put orders go stop remove)")
end
