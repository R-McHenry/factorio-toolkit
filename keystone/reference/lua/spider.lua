-- keystone's copy of fk/library/spider.lua, with a look first, as a player has it on the screen: `drop ... over=PLANET` does nothing while the platform hangs elsewhere,
-- `launch ... with=ITEM` nothing while the silo's rocket holds none of it, and anything with `ship=P aboard=ITEM:N,ITEM:N` nothing until platform P's hub holds all of that.
do local a = ARGS.kv
  if a.over then for _, p in pairs(game.forces.player.platforms) do if p.name == a.platform and not (p.space_location and p.space_location.name == a.over) then rcon.print(a.platform .. " is not over " .. a.over .. " yet") return end end end
  if a.with then local n = 0 for _, e in pairs(game.surfaces[a.surface or "nauvis"].find_entities_filtered{name = "rocket-silo", position = {tonumber(a.x), tonumber(a.y)}, radius = 6}) do for _, k in pairs{"rocket_silo_attached_cargo_unit", "rocket_silo_rocket"} do local i = e.get_inventory(defines.inventory[k]) n = n + (i and i.get_item_count(a.with) or 0) end end if n == 0 then rcon.print("no " .. a.with .. " in the rocket yet") return end end
  if a.aboard then local miss = "the ship" for _, p in pairs(game.forces.player.platforms) do if p.name == a.ship and p.hub then miss = nil for i, n in a.aboard:gmatch("([%w-]+):(%d+)") do if p.hub.get_item_count(i) < tonumber(n) then miss = (miss and miss .. ", " or "") .. i end end end end if miss then rcon.print("not aboard yet: " .. miss) return end end
end
-- The spider: a vanilla spidertron driven by plan lines, carried from v5's fkcore/spider.lua
-- (4.0.39). Run with `game --file spider.lua WORD ...` (X14): the words after the file arrive as
-- ARGS (ARGS.words in order, ARGS.kv for KEY=VALUE words). One call per line; nothing is registered
-- in the save and nothing kept in storage (X15). It prints one JSON line: {ok = true, ...} or
-- {ok = false, why}.
--
--   list | state                       every spider, or one (unit=NAME, default kit-spider);
--                                      `arrived` is true once it has no destination left
--   go X,Y [X,Y ...]                   walk through the points (its autopilot; water stops it)
--   stop
--   requests [clear] ITEM=MIN[:MAX] ITEM=drop ... [trash=yes|no]   its logistic requests
--   trash [ITEM ...] [unrequested=yes|no]   what it throws out: every one of each ITEM (a
--                                      request of none: `requests ITEM=drop` takes it back), and
--                                      with unrequested=yes whatever it has no request for
--   clear [x=X y=Y] [radius=R]         trees, rocks, cliffs and fish in its robots' area ordered out
--   empty [x=X y=Y] [radius=R]         landed cargo pods there ordered out, into its trunk
--   equip [EQUIPMENT ...]              its grid as equipment ghosts (default the kit's grid)
--   board x=X y=Y                      fold into the rocket of the silo there
--   launch x=X y=Y platform=P [surface=S]   the silo's rocket to the hub of platform P overhead
--   drop platform=P x=X y=Y [spiders=N] [ITEM=N ...]   a cargo pod from P's hub to the planet below
--   deploy surface=S x=X y=Y [radius=R] [label=L]      a spidertron item there placed, robots in its trunk
--   pods                               landed pods on every surface and what each holds
--
-- What moves items is the spider's robots, its requests and trash. Script moves items only where
-- nothing else can: board, launch and drop (the ride) and deploy (a spidertron item placed).
local NAME = "spidertron"
--: how near a silo must stand for the spider to fold into its rocket (a character's reach)
local REACH = 10
--: the kit's grid: power and robots
local EQUIP = {"fission-reactor-equipment", "personal-roboport-equipment", "personal-roboport-equipment"}
local POD = "cargo-pod-container"

local function J(t) return helpers.table_to_json(t) end
local function fail(why) return J{ok = false, why = why} end
local function xy(p) return {x = math.floor(p.x * 100 + 0.5) / 100, y = math.floor(p.y * 100 + 0.5) / 100} end
local function dist(a, b)
  local dx, dy = a.x - b.x, a.y - b.y
  return math.sqrt(dx * dx + dy * dy)
end
local function where(t) return t.name .. " at " .. t.position.x .. "," .. t.position.y .. " (" .. t.surface.name .. ")" end

-- -- naming ----------------------------------------------------------------------------------------
-- a spider's name is its entity label; one with none is named spider-<unit number> the first time
-- fk sees it
local function name_of(e)
  if not e.entity_label or e.entity_label == "" then e.entity_label = "spider-" .. e.unit_number end
  return e.entity_label
end

local function all_units(force)
  local out = {}
  for _, s in pairs(game.surfaces) do
    for _, e in pairs(s.find_entities_filtered{name = NAME, force = force}) do out[#out + 1] = e end
  end
  return out
end

local function unit(label)
  for _, e in ipairs(all_units()) do
    if name_of(e) == label then return e end
  end
end

-- -- reading ---------------------------------------------------------------------------------------
local function contents(inv)
  local out = {}
  if not inv then return out end
  for _, it in ipairs(inv.get_contents()) do
    local k = it.name
    if it.quality and it.quality ~= "normal" then k = k .. ":" .. it.quality end
    out[k] = (out[k] or 0) + it.count
  end
  return out
end

local function inventories(t)
  local out = {}
  for i = 1, t.get_max_inventory_index() do
    local inv = t.get_inventory(i)
    if inv and #inv > 0 then out[#out + 1] = inv end
  end
  return out
end

local function grid_of(g)
  local eq, ghosts = {}, {}
  for _, q in pairs(g and g.equipment or {}) do
    if q.type == "equipment-ghost" then
      ghosts[q.ghost_name] = (ghosts[q.ghost_name] or 0) + 1
    else
      eq[q.name] = (eq[q.name] or 0) + 1
    end
  end
  return eq, ghosts
end

local function state(e)
  local cell = e.logistic_cell
  local net = cell and cell.logistic_network
  local g = e.grid
  local eq, ghosts = grid_of(g)
  local port_mj, port_max = 0, 0
  for _, q in pairs(g and g.equipment or {}) do
    if q.type == "roboport-equipment" then
      port_mj = port_mj + q.energy port_max = port_max + q.max_energy
    end
  end
  local req = e.get_logistic_point(defines.logistic_member_index.spidertron_requester)
  local requests = {}
  if req then
    for _, sec in pairs(req.sections) do
      if sec.active then
        for _, f in pairs(sec.filters) do
          if f.value and f.value.name then
            requests[#requests + 1] = {item = f.value.name, min = f.min, max = f.max}
          end
        end
      end
    end
  end
  local dests = {}
  for _, d in ipairs(e.autopilot_destinations or {}) do dests[#dests + 1] = xy(d) end
  local trunk = e.get_inventory(defines.inventory.spider_trunk)
  return {
    name = name_of(e), surface = e.surface.name, position = xy(e.position), force = e.force.name,
    health = math.floor(e.health), speed = e.speed, moving = #dests > 0, destinations = dests,
    arrived = #dests == 0,
    cargo = contents(trunk), trash = contents(e.get_inventory(defines.inventory.spider_trash)),
    ammo = contents(e.get_inventory(defines.inventory.spider_ammo)),
    free_slots = trunk.count_empty_stacks(), requests = requests,
    trash_unrequested = req and req.trash_not_requested or false,
    logistics = e.force.vehicle_logistics,
    equipment = eq, equipment_ghosts = ghosts,
    robots = net and {
      available = net.available_construction_robots, all = net.all_construction_robots,
      radius = cell.construction_radius, charging = cell.charging_robot_count,
      to_charge = cell.to_charge_robot_count} or nil,
    power = g and {roboport_mj = math.floor(port_mj / 1e4) / 100, roboport_max_mj = math.floor(port_max / 1e4) / 100,
                   generator_kw = math.floor(g.get_generator_energy() * 60 / 1000)} or nil,
  }
end

-- -- the commands ----------------------------------------------------------------------------------
local I = {}

function I.list(_)
  local out = {}
  for _, e in ipairs(all_units()) do out[#out + 1] = state(e) end
  return J{ok = true, units = out}
end

function I.state(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  return J{ok = true, unit = state(e)}
end

-- walk: the spider's own autopilot, straight legs through the points given. No pathfinder: its
-- answer comes only as an event, and nothing here listens. Legs step over cliffs and buildings;
-- water (and lava) is what stops it, so a way round water is given as waypoints
function I.go(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  e.autopilot_destination = nil
  for _, p in ipairs(a.points) do e.add_autopilot_destination{p[1], p[2]} end
  return J{ok = true, points = a.points, from = xy(e.position),
           metres = dist(e.position, {x = a.points[1][1], y = a.points[1][2]})}
end

function I.stop(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  e.autopilot_destination = nil
  e.stop_spider()
  return J{ok = true, at = xy(e.position)}
end

function I.requests(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local p = e.get_logistic_point(defines.logistic_member_index.spidertron_requester)
  if not p then return fail("the spider has no requester point") end
  local sec
  for _, s in pairs(p.sections) do
    if s.is_manual and s.group == "" then sec = s break end
  end
  sec = sec or p.add_section()
  if a.clear then
    for i = sec.filters_count, 1, -1 do sec.clear_slot(i) end
  end
  local slots = {}
  for i = 1, sec.filters_count do
    local f = sec.get_slot(i)
    if f.value and f.value.name then slots[f.value.name] = i end
  end
  local n = sec.filters_count
  for _, r in ipairs(a.items or {}) do
    local i = slots[r.item]
    if not i then n = n + 1 i = n end
    if r.drop then
      sec.clear_slot(i)
    else
      sec.set_slot(i, {value = {type = "item", name = r.item, quality = "normal", comparator = "="},
                       min = r.min, max = r.max})
    end
  end
  if a.trash_unrequested ~= nil then p.trash_not_requested = a.trash_unrequested end
  return J{ok = true, unit = state(e), logistics = e.force.vehicle_logistics,
           trash_unrequested = p.trash_not_requested}
end

-- what the spider throws out. An item it trashes is a request of none (0 to 0): every one it
-- holds goes to its trash slots and its network's robots carry them off. unrequested: the same
-- for whatever it has no request for
function I.trash(a) return I.requests(a) end

local function in_reach_of_robots(e, c, r)
  local cell = e.logistic_cell
  local reach = cell and cell.construction_radius or 0
  if dist(e.position, c) + r > reach + 0.01 then
    return "the area reaches past the spider's robots (construction radius " .. reach .. ")"
  end
end

-- trees, rocks, fish and cliffs within its robots' area, ordered out: the wood, stone and fish
-- come back to its trunk
function I.clear(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local c = {x = a.x or e.position.x, y = a.y or e.position.y}
  local r = a.radius or 10
  local why = in_reach_of_robots(e, c, r)
  if why then return fail(why) end
  local by, n = {}, 0
  for _, t in pairs(e.surface.find_entities_filtered{position = c, radius = r,
                                                     type = {"tree", "simple-entity", "cliff", "fish"}}) do
    if t.valid and not t.to_be_deconstructed() and t.order_deconstruction(e.force) then
      by[t.type] = (by[t.type] or 0) + 1
      n = n + 1
    end
  end
  local trunk = e.get_inventory(defines.inventory.spider_trunk)
  return J{ok = true, ordered = n, by = by, cliff_explosives = trunk.get_item_count("cliff-explosives")}
end

-- landed pods within its robots' area, ordered out: its robots carry what each holds into its trunk
-- (measured: 10 poles, a roboport and 50 gears, 2026-11-29). Inside a base's network the base's
-- robots may take them first, into its storage
function I.empty(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local c = {x = a.x or e.position.x, y = a.y or e.position.y}
  local r = a.radius or 10
  local why = in_reach_of_robots(e, c, r)
  if why then return fail(why) end
  local pods, held = 0, {}
  for _, t in pairs(e.surface.find_entities_filtered{position = c, radius = r, name = POD}) do
    if t.valid and not t.to_be_deconstructed() and t.order_deconstruction(e.force) then
      pods = pods + 1
      for _, inv in ipairs(inventories(t)) do
        for k, v in pairs(contents(inv)) do held[k] = (held[k] or 0) + v end
      end
    end
  end
  if pods == 0 then return fail("no landed pod within " .. r .. " of " .. c.x .. "," .. c.y) end
  return J{ok = true, pods = pods, held = held,
           free_slots = e.get_inventory(defines.inventory.spider_trunk).count_empty_stacks()}
end

-- the kit's grid as equipment ghosts on a spider: robots bring the real equipment from the
-- network (a crafted spider's grid, filled the vanilla way)
function I.equip(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local g = e.grid
  local have, ghosts = grid_of(g)
  local want, placed, refused = {}, {}, {}
  for _, n in ipairs(a.equipment or EQUIP) do want[n] = (want[n] or 0) + 1 end
  for n, k in pairs(want) do
    for _ = 1 + (have[n] or 0) + (ghosts[n] or 0), k do
      if g.put{name = n, ghost = true} then
        placed[n] = (placed[n] or 0) + 1
      else
        refused[#refused + 1] = n
      end
    end
  end
  return J{ok = true, placed = placed, refused = refused, unit = state(e)}
end

-- the spider folds itself into a rocket silo's rocket beside it, with its trunk and trash
function I.board(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local silo = e.surface.find_entities_filtered{position = {a.x, a.y}, radius = 1, type = "rocket-silo"}[1]
  if not silo then return fail("no rocket silo at " .. a.x .. "," .. a.y) end
  local b = silo.bounding_box
  local dx = math.max(b.left_top.x - e.position.x, 0, e.position.x - b.right_bottom.x)
  local dy = math.max(b.left_top.y - e.position.y, 0, e.position.y - b.right_bottom.y)
  local d = math.sqrt(dx * dx + dy * dy)
  if d > REACH then return fail(where(silo) .. " is " .. string.format("%.1f", d) .. " tiles off; it boards from within " .. REACH) end
  -- 2.1: a ready rocket's cargo is its attached cargo unit (10 slots)
  local inv = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
  if not inv or #inv == 0 then inv = silo.get_inventory(defines.inventory.rocket_silo_rocket) end
  if not inv or #inv == 0 then return fail("the silo has no rocket ready") end
  -- a spidertron item weighs 1000 kg, a whole rocket: it rides alone, and its load goes up in
  -- other rockets (drop sends them down in one pod)
  for _, k in ipairs{"spider_trunk", "spider_trash", "spider_ammo"} do
    if not e.get_inventory(defines.inventory[k]).is_empty() then
      return fail("a spidertron is a whole rocket (1000 kg): its " .. k:gsub("spider_", "") ..
                  " must be empty first (trash it, or send the load up in other rockets)")
    end
  end
  if not inv.is_empty() then return fail("the rocket holds cargo already; a spidertron rides alone") end
  local label = name_of(e)
  if not e.mine{inventory = inv, force = true, raise_destroyed = true} then
    return fail("the spider would not fold into the rocket")
  end
  return J{ok = true, boarded = label, rocket = contents(inv)}
end

-- the silo's launch button, to the hub of the platform overhead (a `station` destination; with
-- none the cargo goes to orbit and is lost, so a platform must be named)
function I.launch(a)
  local s = game.surfaces[a.surface or "nauvis"]
  if not s then return fail("no surface " .. tostring(a.surface)) end
  local silo = s.find_entities_filtered{position = {a.x, a.y}, radius = 1, type = "rocket-silo"}[1]
  if not silo then return fail("no rocket silo at " .. a.x .. "," .. a.y) end
  if not a.platform then return fail("name the platform overhead (a launch to orbit loses the cargo)") end
  local plat
  for _, p in pairs(silo.force.platforms) do
    if p.name == a.platform or tostring(p.index) == tostring(a.platform) then plat = p end
  end
  if not plat then return fail("no platform " .. a.platform) end
  if not plat.hub then return fail("platform " .. plat.name .. " has no hub yet") end
  local here = plat.space_location and plat.space_location.name
  if here ~= s.name then
    return fail("platform " .. plat.name .. " is not over " .. s.name .. " (it is at " .. tostring(here) .. ")")
  end
  local inv = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
  local cargo = inv and contents(inv) or {}
  if not silo.launch_rocket({type = defines.cargo_destination.station, station = plat.hub}) then
    return fail("the silo is not ready to launch")
  end
  return J{ok = true, to = plat.name, cargo = cargo}
end

-- move up to n of item from the inventories srcs to dst, keeping each stack's data (a
-- spidertron item keeps its grid)
local function move(srcs, dst, item, q, n)
  local moved = 0
  for _, s in ipairs(srcs) do
    for i = 1, #s do
      if moved >= n then return moved end
      local st = s[i]
      if st.valid_for_read and st.name == item and st.quality.name == q then
        local want = math.min(st.count, n - moved)
        local got
        if want == st.count then got = dst.insert(st) else got = dst.insert{name = item, count = want, quality = q} end
        if got > 0 then
          if got >= st.count then st.clear() else st.count = st.count - got end
          moved = moved + got
        end
        if got < want then return moved end
      end
    end
  end
  return moved
end

-- a cargo pod from a platform's hub to the ground of the planet it orbits, with spidertron items
-- and what `with` names
function I.drop(a)
  local plat
  for _, p in pairs(game.forces[a.force or "player"].platforms) do
    if p.name == a.platform or tostring(p.index) == tostring(a.platform) then plat = p end
  end
  if not plat then return fail("no platform " .. tostring(a.platform)) end
  local hub = plat.hub
  if not hub then return fail("the platform has no hub") end
  local loc = plat.space_location
  if not loc then return fail("the platform is between planets") end
  local planet = game.planets[loc.name]
  local s = planet and planet.surface
  if not s then return fail(loc.name .. " has no surface yet") end
  local hinv = hub.get_inventory(defines.inventory.hub_main)
  local want = {}
  if (a.spiders or 1) > 0 then want[#want + 1] = {item = NAME, count = a.spiders or 1} end
  for _, w in ipairs(a.with or {}) do want[#want + 1] = w end
  if #want == 0 then return fail("nothing to send") end
  for _, w in ipairs(want) do
    if hinv.get_item_count(w.item) < 1 then return fail("no " .. w.item .. " in the hub") end
  end
  local pod = hub.create_cargo_pod()
  if not pod then return fail("the hub can't send a pod now") end
  local pinv = pod.get_inventory(defines.inventory.cargo_unit)
  local sent = {}
  for _, w in ipairs(want) do
    local m = move({hinv}, pinv, w.item, w.quality or "normal", w.count)
    if m > 0 then sent[w.item] = m end
  end
  pod.cargo_pod_destination = {type = defines.cargo_destination.surface, surface = s,
                               position = {a.x, a.y}, land_at_exact_position = true}
  return J{ok = true, sent = sent, to = s.name, at = {a.x, a.y}, pod = pod.unit_number}
end

-- a spidertron item in a landed pod (or a landing pad, or a chest) there is placed beside it,
-- with the construction robots in the same container moved into its trunk
function I.deploy(a)
  local s = game.surfaces[a.surface]
  if not s then return fail("no surface " .. tostring(a.surface)) end
  local r = a.radius or 4
  for _, h in pairs(s.find_entities_filtered{position = {a.x, a.y}, radius = r}) do
    if h.valid and h.get_max_inventory_index() > 0 and h.type ~= "spider-vehicle" then
      for _, inv in ipairs(inventories(h)) do
        local stack = inv.find_item_stack(NAME)
        if stack then
          local pos = s.find_non_colliding_position(NAME, h.position, 12, 0.5)
          if not pos then return fail("no free ground beside " .. where(h)) end
          local e = s.create_entity{name = NAME, position = pos, force = h.force, item = stack,
                                    raise_built = true, quality = stack.quality.name}
          if not e then return fail("create_entity refused " .. NAME) end
          stack.clear()
          if a.label and a.label ~= "" then e.entity_label = a.label end
          local trunk = e.get_inventory(defines.inventory.spider_trunk)
          local robots = 0
          for _, i2 in ipairs(inventories(h)) do
            robots = robots + move({i2}, trunk, "construction-robot", "normal", 1000)
          end
          return J{ok = true, unit = state(e), from = where(h), robots = robots}
        end
      end
    end
  end
  return fail("no " .. NAME .. " item within " .. r .. " of " .. a.x .. "," .. a.y .. " on " .. a.surface)
end

-- landed pods on every surface, and what each holds (a spidertron in one is waiting for deploy)
function I.pods(_)
  local out = {}
  for _, s in pairs(game.surfaces) do
    for _, t in pairs(s.find_entities_filtered{name = POD}) do
      local held = {}
      for _, inv in ipairs(inventories(t)) do
        for k, v in pairs(contents(inv)) do held[k] = (held[k] or 0) + v end
      end
      out[#out + 1] = {surface = s.name, position = xy(t.position), held = held,
                       ordered_out = t.to_be_deconstructed()}
    end
  end
  return J{ok = true, pods = out}
end

-- -- the words of the plan line ------------------------------------------------------------------
local RESERVED = {over = true, ship = true, aboard = true, with = true, unit = true, x = true, y = true, radius = true, surface = true, platform = true,
                  label = true, spiders = true, trash = true, force = true}
local A = ARGS or {words = {}, kv = {}}
local words, kv = A.words or {}, A.kv or {}
local cmd = words[1] or "list"
local a = {unit = kv.unit or "kit-spider"}
for k, v in pairs(kv) do
  if RESERVED[k] and k ~= "unit" then a[k] = tonumber(v) or v end
end
if cmd == "go" then
  a.points = {}
  for i = 2, #words do
    local x, y = words[i]:match("^(-?[%d.]+),(-?[%d.]+)$")
    if not x then rcon.print(fail("go: a point is X,Y, got " .. words[i])) return end
    a.points[#a.points + 1] = {tonumber(x), tonumber(y)}
  end
  if #a.points == 0 then rcon.print(fail("go: give at least one point X,Y")) return end
elseif cmd == "requests" then
  a.items = {}
  for i = 2, #words do if words[i] == "clear" then a.clear = true end end
  for k, v in pairs(kv) do
    if not RESERVED[k] then
      if v == "drop" then
        a.items[#a.items + 1] = {item = k, drop = true}
      else
        local lo, hi = v:match("^(%d+):?(%d*)$")
        if not lo then rcon.print(fail("requests: " .. k .. "=" .. v .. " is not MIN or MIN:MAX or drop")) return end
        a.items[#a.items + 1] = {item = k, min = tonumber(lo), max = tonumber(hi)}
      end
    end
  end
  if kv.trash then a.trash_unrequested = (kv.trash == "yes" or kv.trash == "true") end
elseif cmd == "trash" then
  local SAYS = "trash ITEM ... (every one of each item), unrequested=yes or unrequested=no " ..
               "(whatever it has no request for)"
  a.items = {}
  for i = 2, #words do
    if not prototypes.item[words[i]] then
      rcon.print(fail("trash: no item " .. words[i] .. "; " .. SAYS)) return
    end
    a.items[#a.items + 1] = {item = words[i], min = 0, max = 0}
  end
  for k, v in pairs(kv) do
    if k == "unrequested" then
      local on = ({yes = true, on = true, ["true"] = true, no = false, off = false, ["false"] = false})[v]
      if on == nil then rcon.print(fail("trash: unrequested=" .. v .. " is not yes or no")) return end
      a.trash_unrequested = on
    elseif k ~= "unit" then
      local keep = prototypes.item[k] and (" (to keep some of it is a request: requests " .. k .. "=MIN:MAX)") or ""
      rcon.print(fail("trash: " .. k .. "=" .. v .. " is no word of trash" .. keep .. "; " .. SAYS)) return
    end
  end
  if #a.items == 0 and a.trash_unrequested == nil then
    rcon.print(fail("trash: say what it throws out: " .. SAYS)) return
  end
elseif cmd == "equip" then
  if #words > 1 then
    a.equipment = {}
    for i = 2, #words do a.equipment[#a.equipment + 1] = words[i] end
  end
elseif cmd == "drop" then
  a.with = {}
  for k, v in pairs(kv) do
    if not RESERVED[k] then a.with[#a.with + 1] = {item = k, count = tonumber(v) or 1} end
  end
end
local f = I[cmd]
if not f or cmd == "grant" then
  rcon.print(fail("spider: no command " .. tostring(cmd) .. " (list state go stop requests trash clear empty equip board launch drop deploy pods)"))
  return
end
rcon.print(f(a))
