"""``fk inspect``: what stands in an area, one line per entity, as the game has it now.

exp10 (12-05): the run wrote some 25 read-only Lua files to see this (``area.lua``, ``belts.lua``,
``ac.lua``, ``plastic.lua``, ``req.lua``, ``storage.lua``, ``cellghosts.lua``, ``chk*.lua`` ...).
``fk look`` judges an area against the design and ``fk walk`` follows one machine's belts; this
says plainly what each entity of the force is doing: a crafter's recipe, state, input, output and
how many it made; a belt's lanes; a fluid connection with nothing on it (``unconnected``); a hand's held item, pickup and drop; a chest's contents, a
requester's requests, a storage chest's filter; a pole's network; a drill's ore; fluids; a ghost
(``ghost NAME``) with what its insert plan asks for; an order to take it up (``DECON``); items
robots are bringing (``coming``). ``--count`` folds the lines into a census (name, recipe or ore,
state: how many), ``--ghosts`` counts the ghosts by name against the network's stock. Reads only.

An area is a box of cells, its first and last cells; the game gets it as its area
(``link.game_area``). The read's rows hold the game's positions; the lines say cells: an
entity's origin cell (``scene.cell_of_thing``), and the cell under a point (a hand's pickup and
drop, an open fluid connection, a tap).
"""

import json
import os

from . import cells
from . import scene

#: never listed: the ground, the air, and what has no state of its own
SKIP_TYPES = ("resource", "tree", "simple-entity", "cliff", "fish", "corpse", "character-corpse",
              "item-request-proxy", "construction-robot", "logistic-robot", "combat-robot",
              "highlight-box", "speech-bubble", "explosion", "smoke-with-trigger", "particle-source",
              "projectile", "beam", "stream", "sticker", "fire", "deconstructible-tile-proxy",
              "tile-ghost", "character", "rail-remnants", "lightning", "plant", "spider-leg")

CRAFTERS = ("assembling-machine", "furnace", "rocket-silo")
BELTS = ("transport-belt", "underground-belt", "splitter", "loader", "loader-1x1", "linked-belt")


def _q(text):
    return json.dumps(str(text))


def _lua_list(values):
    return "{" + ", ".join(_q(v) for v in values) + "}"


def lua_read(surface, force, area, tag, names=(), types=(), light=False, taps=False):
    """Lua that reads the force's entities in ``area`` (a box of cells; None: the whole surface)
    into ``fk5/<tag>.json`` as ``{tick, rows, stock}`` and replies with the row count. ``light``
    leaves contents out (the census). ``names`` / ``types`` keep those only (a ghost by what it
    will be); each word matches a name or a type, since the run asked ``--type oil-refinery,
    chemical-plant`` and got nothing (both are assembling-machines). ``stock``: the network's count of every item a listed ghost needs."""
    from .link import game_area
    ga = None if area is None else game_area(area)
    where = "" if ga is None else (
        f"area = {{{{{ga[0]}, {ga[1]}}}, {{{ga[2]}, {ga[3]}}}}}, ")
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local LIGHT = {"true" if light else "false"}
local TAPS = {"true" if taps else "false"}
local function free(p, name)
  local a = {{{{p[1] - 0.45, p[2] - 0.45}}, {{p[1] + 0.45, p[2] + 0.45}}}}
  if s.count_entities_filtered{{area = a, type = 'entity-ghost'}} > 0 then return false end
  return s.can_place_entity{{name = name, position = p, force = f}}
end
local skip, want_n, want_t = {{}}, {{}}, {{}}
for _, t in pairs({_lua_list(SKIP_TYPES)}) do skip[t] = true end
for _, t in pairs({_lua_list(names)}) do want_n[t] = true end
for _, t in pairs({_lua_list(types)}) do want_t[t] = true end
local any_n, any_t = next(want_n) ~= nil, next(want_t) ~= nil
local st = {{}}
for k, v in pairs(defines.entity_status) do st[v] = k end
local I = defines.inventory
local function add(c, inv)
  if not inv then return c end
  for _, x in pairs(inv.get_contents()) do c = c or {{}} c[x.name] = (c[x.name] or 0) + x.count end
  return c
end
local CRAFT = {{['assembling-machine'] = true, furnace = true, ['rocket-silo'] = true}}
local BELT = {{['transport-belt'] = true, ['underground-belt'] = true, splitter = true, loader = true, ['loader-1x1'] = true, ['linked-belt'] = true}}
local rows, need = {{}}, {{}}
for _, e in pairs(s.find_entities_filtered{{{where}force = f}}) do
  local t = e.type
  local ghost = t == 'entity-ghost'
  local n = ghost and e.ghost_name or e.name
  local tt = ghost and e.ghost_type or t
  if not skip[t] and (not any_n or want_n[n] or want_n[tt]) and (not any_t or want_t[tt] or want_t[n]) then
    local row = {{n = n, t = tt, x = e.position.x, y = e.position.y, d = e.direction}}
    if ghost then row.g = true end
    if e.to_be_deconstructed() then row.dec = true end
    local ok, v = pcall(function() return e.status end)
    if ok and v and not ghost then row.st = st[v] end
    if CRAFT[tt] then
      local okr, r = pcall(function() return e.get_recipe() end)
      if okr and r then row.rc = r.name
      elseif not ghost and tt == 'furnace' and e.previous_recipe then
        local pr = e.previous_recipe.name
        row.rc = type(pr) == 'string' and pr or (pr and pr.name)
      end
    elseif tt == 'mining-drill' and not ghost and e.mining_target then row.rc = e.mining_target.name end
    if ghost then
      local ip = e.ghost_prototype.items_to_place_this
      if ip and ip[1] then need[ip[1].name] = true end
      local okp, plan = pcall(function() return e.insert_plan end)
      if okp and plan then
        for _, p in pairs(plan) do
          local c = 0
          for _, sp in pairs((p.items or {{}}).in_inventory or {{}}) do c = c + (sp.count or 1) end
          row.ip = row.ip or {{}}
          row.ip[p.id.name] = (row.ip[p.id.name] or 0) + c
        end
      end
    elseif not LIGHT then
      if e.burner then row.fu = add(nil, e.get_fuel_inventory()) or false end
      if CRAFT[tt] then
        row.done = e.products_finished
        row.inp = add(nil, e.get_inventory(I.crafter_input or I.assembling_machine_input))
        row.out = add(nil, e.get_inventory(I.crafter_output or I.assembling_machine_output))
        row.mod = add(nil, e.get_inventory(I.crafter_modules or I.assembling_machine_modules))
      elseif BELT[tt] then
        local ln = {{}}
        for i = 1, e.get_max_transport_line_index() do ln[i] = add(nil, e.get_transport_line(i)) or {{}} end
        row.ln = ln
        if tt == 'underground-belt' then row.ug = e.belt_to_ground_type end
      elseif tt == 'inserter' then
        if e.held_stack and e.held_stack.valid_for_read then row.hs = e.held_stack.name end
        row.pk = {{e.pickup_position.x, e.pickup_position.y}}
        row.dp = {{e.drop_position.x, e.drop_position.y}}
        if e.use_filters then
          local fl = {{}}
          for i = 1, e.filter_slot_count do local x = e.get_filter(i) if x then fl[#fl + 1] = x.name or tostring(x) end end
          row.flt = fl
        end
      elseif tt == 'electric-pole' then
        row.net = e.electric_network_id
      else
        local c
        for i = 1, (e.get_max_inventory_index() or 0) do
          local okI, inv = pcall(function() return e.get_inventory(i) end)
          if okI then c = add(c, inv) end
        end
        row.it = c
      end
      if tt == 'logistic-container' then
        local mode = e.prototype.logistic_mode
        row.lm = mode
        if mode == 'requester' or mode == 'buffer' then
          local okS, secs = pcall(function() return e.get_logistic_sections().sections end)
          if okS then
            for _, sec in pairs(secs) do
              if sec.active ~= false then
                for i = 1, sec.filters_count do
                  local fl = sec.get_slot(i)
                  if fl and fl.value and fl.value.name then
                    row.req = row.req or {{}}
                    row.req[fl.value.name] = (row.req[fl.value.name] or 0) + (fl.min or 0)
                  end
                end
              end
            end
          end
        elseif mode == 'storage' then
          local okF, sf = pcall(function() return e.storage_filter end)
          if okF and sf then row.sf = sf.name and (type(sf.name) == 'string' and sf.name or sf.name.name) or tostring(sf) end
        end
      end
      local nbox, conns, fl = 0, nil, nil
      local okc, fc = pcall(function() return e.get_fluid_contents() end)
      local new = pcall(function() return e.get_fluid_box_pipe_connections end)
      if okc and fc and new then
        if next(fc) then fl = fc end
        nbox = e.fluids_count or 0
        conns = function(i) return e.get_fluid_box_pipe_connections(i) end
      else
        local okf, fb = pcall(function() return e.fluidbox end)
        if okf and fb and #fb > 0 then
          for i = 1, #fb do local b = fb[i] if b then fl = fl or {{}} fl[b.name] = (fl[b.name] or 0) + b.amount end end
          nbox = #fb
          conns = function(i) return fb.get_pipe_connections(i) end
        end
      end
      row.fl = fl
      if conns and tt ~= 'pipe' then
        for i = 1, nbox do
          local okp, cs = pcall(conns, i)
          if okp and cs then
            for _, pc in pairs(cs) do
              if pc.connection_type == 'normal' and not pc.target and pc.target_position then
                row.open = row.open or {{}}
                row.open[#row.open + 1] = {{i, pc.flow_direction, pc.target_position.x, pc.target_position.y}}
              end
            end
          end
        end
      end
      local okq, px = pcall(function() return e.item_request_proxy end)
      if okq and px then
        for _, p in pairs(px.insert_plan or {{}}) do
          local c = 0
          for _, sp in pairs((p.items or {{}}).in_inventory or {{}}) do c = c + (sp.count or 1) end
          row.rq = row.rq or {{}}
          row.rq[p.id.name] = (row.rq[p.id.name] or 0) + c
        end
      end
    end
    if TAPS and not ghost and (CRAFT[tt] or BELT[tt] or tt == 'container' or tt == 'logistic-container'
        or tt == 'mining-drill' or tt == 'lab' or tt == 'reactor' or tt == 'boiler') then
      local bb = e.bounding_box
      local l, tp = math.floor(bb.left_top.x + 0.01), math.floor(bb.left_top.y + 0.01)
      local r, b = math.ceil(bb.right_bottom.x - 0.01), math.ceil(bb.right_bottom.y - 0.01)
      local d = e.direction
      local sides = {{}}
      if not BELT[tt] or d == 0 or d == 8 then
        for y = tp, b - 1 do
          sides[#sides + 1] = {{'W', {{l - 0.5, y + 0.5}}, {{l - 1.5, y + 0.5}}}}
          sides[#sides + 1] = {{'E', {{r + 0.5, y + 0.5}}, {{r + 1.5, y + 0.5}}}}
        end
      end
      if not BELT[tt] or d == 4 or d == 12 then
        for x = l, r - 1 do
          sides[#sides + 1] = {{'N', {{x + 0.5, tp - 0.5}}, {{x + 0.5, tp - 1.5}}}}
          sides[#sides + 1] = {{'S', {{x + 0.5, b + 0.5}}, {{x + 0.5, b + 1.5}}}}
        end
      end
      for _, sd in pairs(sides) do
        if free(sd[2], 'inserter') and free(sd[3], 'iron-chest') then
          row.taps = row.taps or {{}}
          if #row.taps < 8 then row.taps[#row.taps + 1] = {{sd[1], sd[2][1], sd[2][2], sd[3][1], sd[3][2]}} end
        end
      end
    end
    rows[#rows + 1] = row
  end
end
local stock = {{}}
for item in pairs(need) do
  local c = 0
  for _, net in pairs((f.logistic_networks or {{}})[s.name] or {{}}) do c = c + net.get_item_count(item) end
  stock[item] = c
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, rows = rows, stock = stock}}), false)
rcon.print(#rows)
"""


def read(r, surface, force, area, names=(), types=(), light=False, tag="inspect", taps=False):
    """-> the read (one game call, file through script-output)."""
    from . import link
    tag = f"{tag}-{os.getpid()}"
    return link.read_output(r, lua_read(surface, force, area, tag, names, types, light, taps),
                            tag, "inspect read", keep=False)


def lua_room(surface, force, area, w, h, step, tag):
    """Lua for ``--room WxH``: every ``step`` tiles in ``area`` (a box of cells), a WxH rectangle
    with nothing on it (ore is no obstacle; trees, rocks, cliffs, water and ghosts are), whether
    a powered roboport's construction area holds all of it, and the nearest pole of the force.
    -> file ``{tick, rooms: [[x0, y0, reach, px, py, dist, pole]]}`` (the room's first cell, the
    pole's game position and name), distinct rooms (none overlapping one listed before), nearest
    the area's middle first."""
    from .link import game_area
    x0, y0, x1, y1 = game_area(area)
    return f"""
local s, f = game.get_surface({_q(surface)}), game.forces[{_q(force)}]
if not s or not f then rcon.print('no surface or force') return end
local W, H, STEP = {int(w)}, {int(h)}, {int(step)}
local mx, my = ({x0} + {x1}) / 2, ({y0} + {y1}) / 2
local ports = {{}}
for _, r in pairs(s.find_entities_filtered{{type = 'roboport', force = f, area = {{{{{x0} - 60, {y0} - 60}}, {{{x1} + 60, {y1} + 60}}}}}}) do
  local c = r.logistic_cell
  if c and c.transmitting then ports[#ports + 1] = {{r.position.x, r.position.y, c.construction_radius}} end
end
local cand = {{}}
for x = math.floor({x0}), math.floor({x1}) - W, STEP do
  for y = math.floor({y0}), math.floor({y1}) - H, STEP do
    local a = {{{{x, y}}, {{x + W, y + H}}}}
    if s.count_entities_filtered{{area = a, type = 'resource', invert = true}} == 0
        and s.count_tiles_filtered{{area = a, collision_mask = 'water_tile'}} == 0 then
      local reach = false
      for _, p in pairs(ports) do
        if x >= p[1] - p[3] and x + W <= p[1] + p[3] and y >= p[2] - p[3] and y + H <= p[2] + p[3] then reach = true break end
      end
      local cx, cy = x + W / 2, y + H / 2
      cand[#cand + 1] = {{x, y, reach, (cx - mx) ^ 2 + (cy - my) ^ 2}}
    end
  end
end
table.sort(cand, function(p, q) if p[3] ~= q[3] then return p[3] end return p[4] < q[4] end)
local rooms = {{}}
for _, c in pairs(cand) do
  local clash = false
  for _, o in pairs(rooms) do
    if c[1] < o[1] + W and o[1] < c[1] + W and c[2] < o[2] + H and o[2] < c[2] + H then clash = true break end
  end
  if not clash then
    local cx, cy = c[1] + W / 2, c[2] + H / 2
    local pole = s.find_entities_filtered{{type = 'electric-pole', force = f, position = {{cx, cy}}, radius = W + H + 12, limit = 30}}
    local best, bd = nil, 1e9
    for _, p in pairs(pole) do local dd = math.abs(p.position.x - cx) + math.abs(p.position.y - cy) if dd < bd then best, bd = p, dd end end
    rooms[#rooms + 1] = {{c[1], c[2], c[3], best and best.position.x or false, best and best.position.y or false, best and bd or false, best and best.name or false}}
    if #rooms >= 40 then break end
  end
end
helpers.write_file('fk5/{tag}.json', helpers.table_to_json({{tick = game.tick, rooms = rooms}}), false)
rcon.print(#rooms)
"""


def room(r, surface, force, area, w, h, step=2, tag="room"):
    from . import link
    tag = f"{tag}-{os.getpid()}"
    return link.read_output(r, lua_room(surface, force, area, w, h, step, tag), tag, "room read",
                            keep=False)


def room_lines(dump, area, w, h, limit=12, *, cat):
    """``--room``'s lines: each room by its first and last cells, the nearest pole by its
    origin cell and its distance from the room's middle."""
    rooms = _list(dump.get("rooms"))
    head = (f"room {w}x{h} in {_xy(area[0], area[1])} to {_xy(area[2], area[3])}: "
            f"{len(rooms)} distinct{' (first 40)' if len(rooms) >= 40 else ''}")
    out = [head]
    for rm in rooms[:limit]:
        x, y, reach, px, py, d, pole = _list(rm)
        x, y = cells.cell_of(x, y)
        where = (f"  pole {_xy(*scene.cell_of_thing(cat, pole, px, py, None))} ({_n(d)} tiles)"
                 if px is not False else "  no pole near")
        out.append(f"  {_xy(x, y)} to {_xy(x + w - 1, y + h - 1)}  "
                   + ("roboport reaches it" if reach else "NO roboport reaches all of it")
                   + where)
    if not rooms:
        out.append("  none: nothing that size is free there (ore is no obstacle; trees, rocks, "
                   "water, cliffs and ghosts are)")
    return out


#: 2.0's 16 directions; belts and hands use the four
DIRS = {0: "north", 4: "east", 8: "south", 12: "west", 2: "northeast", 6: "southeast",
        10: "southwest", 14: "northwest"}


def _n(v):
    """A count or a distance as printed."""
    return f"{round(v, 2):g}" if isinstance(v, (int, float)) else str(v)    # scan: not a position


def _xy(x, y):
    """A cell as printed: two whole numbers."""
    return f"{int(x)},{int(y)}"


def _at(row, cat):
    """A read row's cell: the entity's origin cell (the game boundary)."""
    return scene.cell_of_thing(cat, row["n"], row["x"], row["y"], row.get("d"))


def _pt(p):
    """The cell under a game point [x, y] (a hand's pickup or drop, a connection, a tap)."""
    return _xy(*cells.cell_of(*p))


def _items(d):
    if not d or not isinstance(d, dict):
        return ""
    return " ".join(f"{k}={_n(round(v, 1) if isinstance(v, float) else v)}"      # scan: an amount
                    for k, v in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))


def _list(v):
    """Lua's empty table comes back as {} and an array as a list or a dict keyed 1..n."""
    if isinstance(v, dict):
        return [v[k] for k in sorted(v, key=lambda k: int(k))] if v else []
    return list(v or [])


def line(row, cat):
    """One entity as a line: ``NAME @X,Y [recipe] state | parts``, X,Y its origin cell."""
    head = ("ghost " if row.get("g") else "") + f"{row['n']} @{_xy(*_at(row, cat))}"
    if row.get("rc"):
        head += f" [{row['rc']}]"
    if row.get("st"):
        head += f" {row['st']}"
    if row.get("dec") and row.get("st") != "marked_for_deconstruction":
        head += " DECON"
    parts = []
    if row.get("ip"):
        parts.append(f"asks {_items(row['ip'])}")
    if row.get("inp"):
        parts.append(f"in {_items(row['inp'])}")
    if row.get("out"):
        parts.append(f"out {_items(row['out'])}")
    if "fu" in row:
        parts.append(f"fuel {_items(row['fu']) or 'none'}")
    if row.get("done") is not None and row["t"] in CRAFTERS:
        parts.append(f"made {row['done']}")
    if row.get("mod"):
        parts.append(f"modules {_items(row['mod'])}")
    if "ln" in row:
        lanes = _list(row["ln"])
        lt = " ".join(f"L{i + 1} {_items(c) or '-'}" for i, c in enumerate(lanes))
        parts.append(f"{DIRS.get(row.get('d'), row.get('d'))}" + (f" {row['ug']}" if row.get("ug") else "")
                     + (f" {lt}" if any(lanes) else " empty"))
    if row["t"] == "inserter" and "pk" in row:
        pk, dp = _list(row["pk"]), _list(row["dp"])
        parts.append((f"holds {row['hs']} " if row.get("hs") else "")
                     + f"{_pt(pk)} -> {_pt(dp)}")
        if row.get("flt"):
            parts.append("filters " + ",".join(_list(row["flt"])))
    if row.get("net") is not None:
        parts.append(f"network {row['net']}")
    if row.get("req"):
        parts.append(f"requests {_items(row['req'])}")
    if row.get("sf"):
        parts.append(f"filter {row['sf']}")
    if row.get("it"):
        parts.append(f"holds {_items(row['it'])}")
    elif row["t"] in ("container", "logistic-container") and not row.get("g"):
        parts.append("empty")
    if row.get("fl"):
        parts.append(f"fluid {_items(row['fl'])}")
    if row.get("open"):
        parts.append("unconnected " + " ".join(
            f"box{_list(o)[0]} {_list(o)[1]} to {_pt(_list(o)[2:4])}"
            for o in _list(row["open"])))
    if row.get("rq"):
        parts.append(f"coming {_items(row['rq'])}")
    if row.get("taps"):
        parts.append("taps " + " ".join(
            f"{_list(t)[0]} hand {_pt(_list(t)[1:3])} chest {_pt(_list(t)[3:5])}"
            for t in _list(row["taps"])))
    return head + (" | " + " | ".join(parts) if parts else "")


def census(rows, cat):
    """``--count``: rows folded by name and recipe (or ore) -> one line each, most first, with
    the group's middle cell (the mean of its origin cells, floored) and its states (exp10: the
    player wrote makers.lua for this view)."""
    c = {}
    for row in rows:
        k = ("ghost " if row.get("g") else "") + row["n"] + (f" [{row['rc']}]" if row.get("rc") else "")
        g = c.setdefault(k, {"n": 0, "x": 0, "y": 0, "st": {}})
        x, y = _at(row, cat)
        g["n"] += 1
        g["x"] += x
        g["y"] += y
        if row.get("st"):
            g["st"][row["st"]] = g["st"].get(row["st"], 0) + 1
    out = []
    for k, g in sorted(c.items(), key=lambda kv: (-kv[1]["n"], kv[0])):
        st = ", ".join(f"{s} {v}" for s, v in sorted(g["st"].items(), key=lambda sv: (-sv[1], sv[0])))
        out.append(f"{g['n']:6d}  {k}  around {g['x'] // g['n']},{g['y'] // g['n']}"
                   + (f"  {st}" if st else ""))
    return out


def ghosts(rows, stock):
    """``--ghosts``: the ghosts by name, with the network's stock of each."""
    c = {}
    for row in rows:
        if row.get("g"):
            c[row["n"]] = c.get(row["n"], 0) + 1
    out = []
    for n, k in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])):
        have = (stock or {}).get(n)
        mark = "" if have is None else (f"  the network holds {have}"
                                        + ("  SHORT" if have < k else ""))
        out.append(f"{k:6d}  {n}{mark}")
    return out or ["no ghosts"]


def carrying(rows, items):
    """Belts whose lanes hold any of ``items``."""
    want = set(items)
    return [r for r in rows if "ln" in r and any(want & set(c or {}) for c in _list(r["ln"]))]


def far_hint(area, offset=1000, far=500):
    """5.5.3 (exp11): an empty area far out may be a design's cells, not the map's: a planned
    run's world is pasted @-1000,-1000, so world.fk's 1002,1033 is the map's 2,33. -> a line, or
    None when the area is not far out."""
    if max(abs(v) for v in area) < far:
        return None
    moved = [v - offset if v >= far else v + offset if v <= -far else v for v in area]
    if max(abs(v) for v in moved) >= far:
        return None
    return (f"  nothing there: these are the map's cells. A design's own are offset by where it "
            f"was pasted (a planned run's world @-1000,-1000: its 1002,1033 is the map's 2,33); "
            f"did you mean {','.join(str(int(v)) for v in moved)}?")


def lines(dump, area, count=False, only_ghosts=False, limit=150, carry=(), *, cat):
    """``fk inspect``'s lines of a read of ``area`` (a box of cells, or None)."""
    rows = _list(dump.get("rows"))
    if carry:
        rows = carrying(rows, carry)
    where = "the whole surface" if area is None else f"{_xy(area[0], area[1])} to {_xy(area[2], area[3])}"
    nghost = sum(1 for r in rows if r.get("g"))
    head = f"inspect: {len(rows)} entities in {where} at tick {dump.get('tick')}" + (
        f" ({nghost} ghosts)" if nghost else "")
    if not rows and area is not None:
        hint = far_hint(area)
        if hint:
            head += "\n" + hint
    if only_ghosts:
        return [head] + ghosts(rows, dump.get("stock"))
    if count:
        return [head] + census(rows, cat)
    rows.sort(key=lambda r: _at(r, cat)[::-1])
    body = [line(r, cat) for r in rows[:limit]]
    if len(rows) > limit:
        body.append(f"... {len(rows) - limit} more (--limit N, or --count for a census)")
    return [head] + body
