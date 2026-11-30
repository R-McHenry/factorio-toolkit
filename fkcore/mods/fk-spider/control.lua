-- fk-spider, control stage: the unit's fixed equipment, its name, and the remote interface the fk
-- toolkit drives it with (`fk spider ...`, fkcore/spider.py). Every call takes one JSON string of
-- arguments and returns one JSON string: {ok = true, ...} or {ok = false, why = "..."}.
--
-- What it does, and nothing more:
--   * a spider built in any way gets its roboport and generator (the grid is locked);
--   * a spider is named (its entity label: spider-1, spider-2, ...) so commands can find it;
--   * hands: take from and put into an entity within REACH of the spider, moving real items;
--   * place an item from the trunk at a spot within REACH, as a hand places it (the game's
--     manual build check);
--   * walk: the spider's own autopilot, optionally along a path the game's pathfinder finds;
--   * a spider item that lands in a cargo pod on the ground steps out as the unit
--     (on_cargo_pod_delivered_cargo), and `deploy` does the same from a landing pad or a chest.
-- Nothing is created from nothing: a placed entity costs its item, a deployed spider costs its
-- item, and taken items leave the entity they came from.

local NAME = "fk-spider"
--: a character's reach in 2.1 (reach_distance and build_distance are 10)
local REACH = 10
local EQUIP = {
  {name = NAME .. "-roboport", position = {0, 0}},
  {name = NAME .. "-generator", position = {2, 0}},
}

local function J(t) return helpers.table_to_json(t) end
local function fail(why) return J{ok = false, why = why} end
local function xy(p) return {x = math.floor(p.x * 100 + 0.5) / 100, y = math.floor(p.y * 100 + 0.5) / 100} end

-- -- naming and equipment ------------------------------------------------------------------------
local function equip(e)
  local g = e.grid
  if not g then return 0 end
  local put = 0
  for _, q in ipairs(EQUIP) do
    if g.count(q.name) == 0 then
      if g.put{name = q.name, position = q.position} then put = put + 1 end
    end
  end
  return put
end

local function name_of(e)
  if not e.entity_label or e.entity_label == "" then
    storage.next_id = (storage.next_id or 0) + 1
    e.entity_label = "spider-" .. storage.next_id
  end
  return e.entity_label
end

local function adopt(e)
  if e and e.valid and e.name == NAME then
    equip(e)
    name_of(e)
  end
end

local function all_units()
  local out = {}
  for _, s in pairs(game.surfaces) do
    for _, e in pairs(s.find_entities_filtered{name = NAME}) do out[#out + 1] = e end
  end
  return out
end

local function unit(label)
  for _, e in ipairs(all_units()) do
    if name_of(e) == label then return e end
  end
end

local function scan()
  for _, e in ipairs(all_units()) do adopt(e) end
end

script.on_init(scan)
script.on_configuration_changed(scan)

local built = function(ev) adopt(ev.entity) end
local filt = {{filter = "name", name = NAME}}
script.on_event(defines.events.on_built_entity, built, filt)
script.on_event(defines.events.on_robot_built_entity, built, filt)
script.on_event(defines.events.script_raised_built, built, filt)
script.on_event(defines.events.script_raised_revive, built, filt)
script.on_event(defines.events.on_space_platform_built_entity, built, filt)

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

local function gap(e, t)
  -- the distance from the spider's centre to the nearest point of t's box
  local p, b = e.position, t.bounding_box
  local dx = math.max(b.left_top.x - p.x, 0, p.x - b.right_bottom.x)
  local dy = math.max(b.left_top.y - p.y, 0, p.y - b.right_bottom.y)
  return math.sqrt(dx * dx + dy * dy)
end

local function dist(a, b)
  local dx, dy = a.x - b.x, a.y - b.y
  return math.sqrt(dx * dx + dy * dy)
end

local function state(e)
  local cell = e.logistic_cell
  local net = cell and cell.logistic_network
  local g = e.grid
  local port
  for _, q in pairs(g and g.equipment or {}) do
    if q.name == NAME .. "-roboport" then port = q end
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
  return {
    name = name_of(e), surface = e.surface.name, position = xy(e.position), force = e.force.name,
    health = math.floor(e.health), speed = e.speed, moving = #dests > 0, destinations = dests,
    cargo = contents(e.get_inventory(defines.inventory.spider_trunk)),
    trash = contents(e.get_inventory(defines.inventory.spider_trash)),
    free_slots = e.get_inventory(defines.inventory.spider_trunk).count_empty_stacks(),
    requests = requests, logistics = e.force.vehicle_logistics,
    robots = net and {
      available = net.available_construction_robots, all = net.all_construction_robots,
      radius = cell.construction_radius, charging = cell.charging_robot_count,
      to_charge = cell.to_charge_robot_count} or nil,
    power = port and {roboport_mj = math.floor(port.energy / 1e4) / 100,
                      roboport_max_mj = math.floor(port.max_energy / 1e4) / 100,
                      generator_kw = g and math.floor(g.get_generator_energy() * 60 / 1000) or 0} or nil,
    reach = REACH,
  }
end

-- -- finding what a hand reaches -------------------------------------------------------------------
--: what a hand never reaches into: a rocket in flight or on its pad, a pod in the air, a ghost
local UNREACHED = {["entity-ghost"] = true, ["rocket-silo-rocket"] = true, ["cargo-pod"] = true,
                   ["item-request-proxy"] = true}

local function target_at(e, a)
  local s = e.surface
  for _, r in ipairs{0, 1} do
    local found = s.find_entities_filtered{position = {a.x, a.y}, radius = (r > 0) and r or nil,
                                           name = a.entity}
    for _, t in pairs(found) do
      if t.valid and t ~= e and not UNREACHED[t.type] and t.get_max_inventory_index() > 0 then
        return t
      end
    end
  end
end

local function inventories(t)
  local out = {}
  for i = 1, t.get_max_inventory_index() do
    local inv = t.get_inventory(i)
    if inv and #inv > 0 then out[#out + 1] = {index = i, inv = inv} end
  end
  return out
end

-- move up to n of item (quality q) from the inventories src to dst, keeping each stack's data
local function move(srcs, dst, item, q, n)
  local moved = 0
  for _, s in ipairs(srcs) do
    for i = 1, #s do
      if moved >= n then return moved end
      local st = s[i]
      if st.valid_for_read and st.name == item and (st.quality.name == q) then
        local want = math.min(st.count, n - moved)
        local got
        if want == st.count then
          got = dst.insert(st)
        else
          got = dst.insert{name = item, count = want, quality = q}
        end
        if got > 0 then
          if got >= st.count then st.clear() else st.count = st.count - got end
          moved = moved + got
        end
        if got < want then return moved end    -- dst is full
      end
    end
  end
  return moved
end

local function where(t) return t.name .. " at " .. t.position.x .. "," .. t.position.y end

-- -- the interface ---------------------------------------------------------------------------------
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

function I.go(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  e.autopilot_destination = nil
  if a.path then
    local goal = a.points[#a.points]
    local id = e.surface.request_path{
      bounding_box = {{-0.4, -0.4}, {0.4, 0.4}},
      collision_mask = {layers = {water_tile = true}},
      start = e.position, goal = {goal[1], goal[2]}, force = e.force, radius = 2,
      pathfind_flags = {cache = false, low_priority = false}, path_resolution_modifier = 0}
    storage.paths = storage.paths or {}
    storage.paths[id] = {unit = e.unit_number, label = name_of(e), goal = goal}
    return J{ok = true, asked = "path", goal = goal, from = xy(e.position)}
  end
  for _, p in ipairs(a.points) do e.add_autopilot_destination{p[1], p[2]} end
  return J{ok = true, asked = "straight", points = a.points, from = xy(e.position),
           metres = dist(e.position, {x = a.points[1][1], y = a.points[1][2]})}
end

script.on_event(defines.events.on_script_path_request_finished, function(ev)
  local job = storage.paths and storage.paths[ev.id]
  if not job then return end
  storage.paths[ev.id] = nil
  local e = unit(job.label)
  if not e then return end
  storage.path_result = storage.path_result or {}
  if not ev.path then
    storage.path_result[job.label] = {ok = false, tick = game.tick,
                                      why = ev.try_again_later and "pathfinder busy" or
                                        "no path (the pathfinder plans over generated ground only: to explore, walk straight, and the ground generates round the spider as it goes)"}
    return
  end
  -- every 6th waypoint and the last: the legs step over the small stuff between them
  local n = #ev.path
  for i = 1, n do
    if i % 6 == 0 or i == n then
      e.add_autopilot_destination(ev.path[i].position)
    end
  end
  storage.path_result[job.label] = {ok = true, tick = game.tick, waypoints = n}
end)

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

local function hands(a, dir)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local t = target_at(e, a)
  if not t then return fail("nothing with an inventory at " .. a.x .. "," .. a.y) end
  local d = gap(e, t)
  if d > REACH then
    return fail(where(t) .. " is " .. string.format("%.1f", d) .. " tiles off; the spider's reach is " .. REACH)
  end
  local trunk = e.get_inventory(defines.inventory.spider_trunk)
  local q = a.quality or "normal"
  local moved
  if dir == "take" then
    local srcs = {}
    for _, s in ipairs(inventories(t)) do srcs[#srcs + 1] = s.inv end
    moved = move(srcs, trunk, a.item, q, a.count)
  else
    local srcs = {trunk}
    if a.trash then srcs[#srcs + 1] = e.get_inventory(defines.inventory.spider_trash) end
    -- the inventory the item goes in: the one named, else the first that takes it
    local dst
    local only = a.inventory and defines.inventory[a.inventory]
    if a.inventory and not only then return fail("no inventory " .. a.inventory .. " (a defines.inventory name)") end
    for _, s in ipairs(inventories(t)) do
      if (not only or s.index == only) and s.inv.can_insert{name = a.item, quality = q} then
        dst = s.inv break
      end
    end
    if not dst then return fail(where(t) .. " takes no " .. a.item) end
    moved = move(srcs, dst, a.item, q, a.count)
  end
  return J{ok = true, moved = moved, item = a.item, target = where(t), gap = d, unit = state(e)}
end

function I.take(a) return hands(a, "take") end
function I.put(a) return hands(a, "put") end

function I.place(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local proto = prototypes.item[a.item]
  if not proto then return fail("no item " .. a.item) end
  local res = proto.place_result
  if not res then return fail(a.item .. " places no entity") end
  local trunk = e.get_inventory(defines.inventory.spider_trunk)
  local stack = trunk.find_item_stack{name = a.item, quality = "normal"}
  if not stack then return fail("no " .. a.item .. " in the spider's trunk") end
  local pos = {x = a.x, y = a.y}
  local d = dist(e.position, pos)
  if d > REACH then
    return fail(string.format("%.1f", d) .. " tiles off; the spider's reach is " .. REACH)
  end
  local spec = {name = res.name, position = pos, direction = a.direction or defines.direction.north,
                force = e.force, build_check_type = defines.build_check_type.manual}
  if not e.surface.can_place_entity(spec) then
    return fail("the game will not place " .. res.name .. " at " .. a.x .. "," .. a.y ..
                " (something stands there, or the ground won't take it)")
  end
  local made = e.surface.create_entity{name = res.name, position = pos, direction = spec.direction,
                                       force = e.force, raise_built = true, item = stack,
                                       quality = stack.quality.name}
  if not made then return fail("create_entity refused " .. res.name) end
  stack.count = stack.count - 1
  return J{ok = true, placed = made.name, at = xy(made.position), unit_number = made.unit_number}
end

function I.clear(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local c = {x = a.x or e.position.x, y = a.y or e.position.y}
  local r = a.radius or REACH
  local cell = e.logistic_cell
  local reach = cell and cell.construction_radius or 0
  if dist(e.position, c) + r > reach + 0.01 then
    return fail("the area reaches past the spider's robots (construction radius " .. reach .. ")")
  end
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

-- the spider steps out of inventory `inv` (a landed pod's container, a landing pad, a chest)
local function step_out(holder, inv, label)
  local stack = inv.find_item_stack(NAME)
  if not stack then return nil, "no " .. NAME .. " item in " .. where(holder) end
  local s = holder.surface
  local pos = s.find_non_colliding_position(NAME, holder.position, 12, 0.5)
  if not pos then return nil, "no free ground beside " .. where(holder) end
  local e = s.create_entity{name = NAME, position = pos, force = holder.force, item = stack,
                            raise_built = true, quality = stack.quality.name}
  if not e then return nil, "create_entity refused " .. NAME end
  stack.clear()
  if label and label ~= "" then e.entity_label = label end
  adopt(e)
  return e
end

script.on_event(defines.events.on_cargo_pod_delivered_cargo, function(ev)
  local c = ev.spawned_container
  if not (c and c.valid) then return end
  for _, s in ipairs(inventories(c)) do
    while s.inv.get_item_count(NAME) > 0 do
      local e = step_out(c, s.inv)
      if not e then break end
      storage.landed = storage.landed or {}
      storage.landed[#storage.landed + 1] = {name = name_of(e), surface = e.surface.name,
                                             position = xy(e.position), tick = game.tick}
    end
  end
end)

function I.deploy(a)
  local s = game.surfaces[a.surface]
  if not s then return fail("no surface " .. tostring(a.surface)) end
  local holders = s.find_entities_filtered{position = {a.x, a.y}, radius = a.radius or 4}
  for _, h in pairs(holders) do
    if h.valid and h.get_max_inventory_index() > 0 then
      for _, sl in ipairs(inventories(h)) do
        if sl.inv.get_item_count(NAME) > 0 then
          local e, why = step_out(h, sl.inv, a.label)
          if not e then return fail(why) end
          return J{ok = true, unit = state(e), from = where(h)}
        end
      end
    end
  end
  return fail("no " .. NAME .. " item within " .. (a.radius or 4) .. " of " .. a.x .. "," .. a.y .. " on " .. a.surface)
end

-- the spider folds itself into a rocket silo's rocket in reach, with its trunk and trash
function I.board(a)
  local e = unit(a.unit)
  if not e then return fail("no spider " .. tostring(a.unit)) end
  local silo = e.surface.find_entities_filtered{position = {a.x, a.y}, radius = 1, type = "rocket-silo"}[1]
  if not silo then return fail("no rocket silo at " .. a.x .. "," .. a.y) end
  local d = gap(e, silo)
  if d > REACH then return fail(where(silo) .. " is " .. string.format("%.1f", d) .. " tiles off; reach " .. REACH) end
  -- 2.1: a ready rocket's cargo is its attached cargo unit (10 slots); the rocket inventory is
  -- the one before the rocket stands, and has no slots once it does
  local inv = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
  if not inv or #inv == 0 then inv = silo.get_inventory(defines.inventory.rocket_silo_rocket) end
  if not inv or #inv == 0 then return fail("the silo has no rocket ready") end
  local trunk = e.get_inventory(defines.inventory.spider_trunk)
  local trash = e.get_inventory(defines.inventory.spider_trash)
  local need = 1 + (#trunk - trunk.count_empty_stacks()) + (#trash - trash.count_empty_stacks())
  if need > inv.count_empty_stacks() then
    return fail("the rocket has " .. inv.count_empty_stacks() .. " free slots; the spider and its load need " .. need)
  end
  local label = name_of(e)
  for _, src in ipairs{trunk, trash} do
    for i = 1, #src do
      local st = src[i]
      if st.valid_for_read then
        local got = inv.insert(st)
        if got < st.count then return fail("the rocket took only part of " .. st.name .. " (weight?)") end
        st.clear()
      end
    end
  end
  local ok = e.mine{inventory = inv, force = true, raise_destroyed = true}
  if not ok then return fail("the spider would not fold into the rocket") end
  return J{ok = true, boarded = label, rocket = contents(inv)}
end

-- the silo's launch button, to the hub of a platform overhead. 2.1 (measured 2026-11-29): a
-- platform with a hub is a `station` destination; `space_platform` is only for a platform waiting
-- for its starter pack (a silo refuses it for a built one), and launch_rocket() with no
-- destination sends the cargo to orbit, where it is lost. No platform named: refused
function I.launch(a)
  local s = game.surfaces[a.surface or "nauvis"]
  if not s then return fail("no surface " .. tostring(a.surface)) end
  local silo = s.find_entities_filtered{position = {a.x, a.y}, radius = 1, type = "rocket-silo"}[1]
  if not silo then return fail("no rocket silo at " .. a.x .. "," .. a.y) end
  if not a.platform then return fail("name the platform overhead (a launch to orbit loses the cargo)") end
  local dest, to
  do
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
    dest = {type = defines.cargo_destination.station, station = plat.hub}
    to = plat.name
  end
  local cargo = {}
  local inv = silo.get_inventory(defines.inventory.rocket_silo_attached_cargo_unit)
  if inv then cargo = contents(inv) end
  if not silo.launch_rocket(dest) then return fail("the silo is not ready to launch") end
  return J{ok = true, to = to, cargo = cargo}
end

-- a cargo pod from a platform's hub, with a spider item (and what `with` names) for the ground of
-- the planet it orbits: the ground start ruled fair (2026-11-28)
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
  local pod = hub.create_cargo_pod()
  if not pod then return fail("the hub can't send a pod now") end
  local pinv = pod.get_inventory(defines.inventory.cargo_unit)
  local sent = {}
  local want = {{item = NAME, count = a.spiders or 1}}
  for _, w in ipairs(a.with or {}) do want[#want + 1] = w end
  for _, w in ipairs(want) do
    local m = move({hinv}, pinv, w.item, w.quality or "normal", w.count)
    if m > 0 then sent[w.item] = m end
  end
  if not sent[NAME] then
    pod.destroy()
    return fail("no " .. NAME .. " item in the hub")
  end
  pod.cargo_pod_destination = {type = defines.cargo_destination.surface, surface = s,
                               position = {a.x, a.y}, land_at_exact_position = true}
  return J{ok = true, sent = sent, to = s.name, at = {a.x, a.y}, pod = pod.unit_number}
end

-- the starter kit's free unit, built directly (a kickoff step, like the kit's roboport)
function I.grant(a)
  local s = game.surfaces[a.surface or 1]
  if not s then return fail("no surface " .. tostring(a.surface)) end
  local pos = s.find_non_colliding_position(NAME, {a.x, a.y}, 16, 0.5)
  if not pos then return fail("no free ground near " .. a.x .. "," .. a.y) end
  local e = s.create_entity{name = NAME, position = pos, force = a.force or "player", raise_built = true}
  if not e then return fail("create_entity refused " .. NAME) end
  if a.label and a.label ~= "" then e.entity_label = a.label end
  adopt(e)
  return J{ok = true, unit = state(e)}
end

function I.landed(_)
  return J{ok = true, landed = storage.landed or {}, paths = storage.path_result or {}}
end

-- The research keeper. An infinite technology leaves the queue when a level completes, so a queue of
-- them drains and the labs stand idle. When the queue is shorter than fk-research-min, the keeper
-- adds the technologies named in fk-research-keep (comma-separated) to its back, the one the queue
-- holds least first. Off while fk-research-keep is blank.
local function keep_names()
  local s = settings.global["fk-research-keep"].value
  local out = {}
  for w in string.gmatch(s or "", "[^,%s]+") do out[#out + 1] = w end
  return out
end

-- "mining-productivity" -> its infinite stage ("mining-productivity-3"): the name itself if a
-- technology has it, else the highest NAME-K there is
local function tech_of(force, name)
  if force.technologies[name] then return force.technologies[name] end
  local best, bk = nil, -1
  for k = 1, 20 do
    local t = force.technologies[name .. "-" .. k]
    if t and k > bk then best, bk = t, k end
  end
  return best
end

local function queue_names(force)
  local out = {}
  for _, t in pairs(force.research_queue or {}) do out[#out + 1] = t.name end
  return out
end

local function keep(force)
  local names = keep_names()
  if #names == 0 then return {} end
  local want = settings.global["fk-research-min"].value
  local techs = {}
  for _, n in ipairs(names) do
    local t = tech_of(force, n)
    if t and t.enabled and not t.researched then techs[#techs + 1] = t end
  end
  local added = {}
  local stuck = {}
  while #force.research_queue < want do
    local held = {}
    for _, q in pairs(queue_names(force)) do held[q] = (held[q] or 0) + 1 end
    local pick, pn
    for _, t in ipairs(techs) do
      if not stuck[t.name] and (not pick or (held[t.name] or 0) < pn) then
        pick, pn = t, held[t.name] or 0
      end
    end
    if not pick then break end
    local before = #force.research_queue
    force.add_research(pick)
    if #force.research_queue > before then
      added[#added + 1] = pick.name
    else
      stuck[pick.name] = true
    end
  end
  return added
end

local function keep_all()
  for _, f in pairs(game.forces) do
    if #f.players > 0 or f.name == "player" then keep(f) end
  end
end

script.on_event(defines.events.on_research_finished, function(ev)
  keep(ev.research.force)
end)
script.on_event(defines.events.on_research_cancelled, function(ev) keep(ev.force) end)
script.on_event(defines.events.on_runtime_mod_setting_changed, function(ev)
  if ev.setting == "fk-research-keep" or ev.setting == "fk-research-min" then keep_all() end
end)
script.on_nth_tick(3600, keep_all)

-- fk spider GAME research [TECH,...] [--min N] [--off]: set the keeper and show the queue
function I.research(a)
  if a.off then
    settings.global["fk-research-keep"] = {value = ""}
  elseif a.techs then
    local f = game.forces[a.force or "player"]
    for _, n in ipairs(a.techs) do
      if not tech_of(f, n) then return fail("no technology " .. n) end
    end
    settings.global["fk-research-keep"] = {value = table.concat(a.techs, ",")}
  end
  if a.min then settings.global["fk-research-min"] = {value = a.min} end
  local f = game.forces[a.force or "player"]
  local added = keep(f)
  local cur = f.current_research
  return J{ok = true, keep = keep_names(), min = settings.global["fk-research-min"].value,
           queue = queue_names(f), added = added, current = cur and cur.name or nil,
           level = cur and cur.level or nil}
end

local iface = {}
for k, f in pairs(I) do
  iface[k] = function(args)
    local a = (args and args ~= "") and helpers.json_to_table(args) or {}
    local ok, res = pcall(f, a)
    if ok then return res end
    return fail("error: " .. tostring(res))
  end
end
remote.add_interface(NAME, iface)
