"""paste_probe: the P0 measurements of PLAN-PASTE (68-paste), on a laptop server.

    python tools/paste_probe.py              build_blueprint, fast_replace, control behaviours,
                                             rotate, module proxies, the lab after a paste
    python tools/paste_probe.py cursor       the same cases through LuaPlayer.build_from_cursor,
                                             with a game client joined to the server

Each case stands on its own patch of the lab surface (force lab). "Foreign" is an entity made by
``create_entity`` (no ``own`` record would hold it). The answers go to ``docs/notes-68-paste.md``.

The probe's Lua is written in the game's positions. A blueprint row here is an origin cell and a
direction; its game position is worked out where the blueprint is made (``bp``, ``cat.centre_of``),
and a box handed to the link is its first and last cells.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fkcore import cells, codec, link  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from tools.laptop_server import EXE, LaptopServer  # noqa: E402

CAT = Catalog.load()

S, F = "lab", "lab"
N, E, SO, W = 0, 4, 8, 12

#: Lua prelude: ``at(x, y)`` -> what stands on that position, each thing as a table
PRE = r"""
local s = game.get_surface('lab')
local function get(fn) local ok, v = pcall(fn) if ok then return v end end
local function one(e)
  local g = e.type == 'entity-ghost'
  local r = {n = g and ('ghost:' .. e.ghost_name) or e.name, x = e.position.x, y = e.position.y,
             d = e.direction, dc = e.to_be_deconstructed(), up = e.to_be_upgraded(),
             unit = e.unit_number, user = e.last_user and e.last_user.name or nil}
  r.upto = get(function() local t = e.get_upgrade_target() return t and t.name end)
  r.ug = get(function() return e.belt_to_ground_type end)
  local rc = get(function() return e.get_recipe() end)
  r.recipe = rc and rc.name
  if g then r.recipe = get(function() return e.get_recipe().name end) end
  local cb = get(function() return e.get_control_behavior() end)
  if cb then
    r.en = get(function() return cb.circuit_enable_disable end)
    local c = get(function() return cb.circuit_condition end)
    if c and c.first_signal then r.cond = c.first_signal.name .. c.comparator .. tostring(c.constant) end
    r.readres = get(function() return cb.resource_read_mode end)
    r.readrt = get(function() return cb.read_resources end)
  end
  local items = get(function() return e.get_item_count() end)
  if items and items > 0 then r.items = items end
  local tl = get(function()
    local k = 0 for i = 1, e.get_max_transport_line_index() do k = k + #e.get_transport_line(i) end return k end)
  if tl and tl > 0 then r.belt = tl end
  local w = {}
  for _, id in ipairs({1, 2, 5}) do
    local c = get(function() return e.get_wire_connector(id, false) end)
    if c and c.connection_count > 0 then w[#w + 1] = id .. 'x' .. c.connection_count end
  end
  if #w > 0 then r.wires = table.concat(w, ',') end
  if e.type == 'item-request-proxy' then
    local function plan(p)
      local o = {}
      for _, q in pairs(p or {}) do
        local k = 0
        for _, at in pairs((q.items or {}).in_inventory or {}) do k = k + (at.count or 1) end
        o[#o + 1] = (type(q.id) == 'table' and q.id.name or tostring(q.id)) .. ':' .. k
      end
      return table.concat(o, ',')
    end
    r.insert = plan(e.insert_plan)
    r.remove = plan(get(function() return e.removal_plan end))
    r.target = e.proxy_target and e.proxy_target.name
  end
  return r
end
local function at(x, y, rad)
  local o = {}
  for _, e in pairs(s.find_entities_filtered{position = {x, y}, radius = rad or 0.6}) do
    if e.type ~= 'character' and e.type ~= 'resource' then o[#o + 1] = one(e) end
  end
  return o
end
local function area(x0, y0, x1, y1)
  local o = {}
  for _, e in pairs(s.find_entities_filtered{area = {{x0, y0}, {x1, y1}}}) do
    if e.type ~= 'character' and e.type ~= 'resource' then o[#o + 1] = one(e) end
  end
  return o
end
local function mk(name, x, y, d, extra)
  local t = {name = name, position = {x, y}, direction = d, force = 'lab', raise_built = false}
  for k, v in pairs(extra or {}) do t[k] = v end
  return s.create_entity(t)
end
"""


def lua(r, body):
    """Run PRE + body; body ends by setting ``OUT``; -> the decoded OUT."""
    got = r.lua(PRE + body + "\nrcon.print(helpers.table_to_json(OUT))").strip()
    try:
        return json.loads(got)
    except ValueError:
        return {"error": got[:500]}


def codec_rows(rows):
    """Rows (name, origin cell, direction, attrs) as codec rows: each at its game position."""
    out = []
    for i, (name, cell, d, attrs) in enumerate(rows):
        x, y = CAT.centre_of(name, cell, d)
        out.append({"src": f"p/{i}", "name": name, "x": x, "y": y, "direction": d,
                    "attrs": dict(attrs or {})})
    return out


def bp(rows):
    return codec.blueprint(codec_rows(rows))


def paste(r, rows, at, mode="superforced"):
    """build_blueprint at ``at`` (the blueprint's own centre must be ``at``)."""
    body = link.lua_paste(S, F, bp(rows), at)
    if mode != "superforced":
        body = body.replace("defines.build_mode.superforced", f"defines.build_mode.{mode}")
    return r.lua(body).strip()


def centre(rows):
    """Where a blueprint of ``rows`` is pasted so each lands on its own place (apply._anchor):
    a game position."""
    from fkcore import apply as applymod
    return applymod._anchor(codec_rows(rows), CAT)


def game_area(box):
    """A box of cells as the probe Lua's ``area(x0, y0, x1, y1)`` takes it (``link.game_area``)."""
    return ", ".join(str(v) for v in link.game_area(box))


#: (label, setup Lua, blueprint rows, read area: a box of cells); each case at its own place
def cases():
    out = []

    def case(label, ox, setup, rows, pad=2):
        rows = [(n, (cell[0] + ox, cell[1]), d, a) for n, cell, d, a in rows]
        box = None
        for n, cell, d, _a in rows:
            b = CAT.box(n, cell, d)
            box = b if box is None else cells.union(box, b)
        out.append((label, setup.replace("OX", str(ox)), rows,
                    (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)))

    # 1. splitter over two belts; underground over a belt
    case("splitter over 2 belts", 0,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)"
         " mk('transport-belt', OX+1.5, 0.5, defines.direction.north)",
         [("splitter", (1, 0), N, None)])
    case("underground over a belt", 10,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)",
         [("underground-belt", (0, 0), N, {"ug": "in"})])
    # T1 under T2 (foreign) and the same group for a belt
    case("asm-2 over foreign asm-1", 20,
         "local a = mk('assembling-machine-1', OX+1.5, 1.5) a.set_recipe('iron-gear-wheel')"
         " a.insert{name='iron-plate', count=20}",
         [("assembling-machine-2", (1, 1), None, {"recipe": "iron-gear-wheel"})])
    case("fast belt over belt", 30,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)",
         [("fast-transport-belt", (0, 0), N, None)])
    case("identical belt", 40,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)",
         [("transport-belt", (0, 0), N, None)])
    # turned
    case("belt quarter turn", 50,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)",
         [("transport-belt", (0, 0), E, None)])
    case("belt half turn", 60,
         "mk('transport-belt', OX+0.5, 0.5, defines.direction.north)",
         [("transport-belt", (0, 0), SO, None)])
    case("inserter half turn", 70,
         "mk('inserter', OX+0.5, 0.5, defines.direction.north)",
         [("inserter", (0, 0), SO, None)])
    case("splitter half turn", 80,
         "mk('splitter', OX+1.0, 0.5, defines.direction.north)",
         [("splitter", (0, 0), SO, None)])            # facing south: its cells 0,0 and 1,0
    case("underground other end", 90,
         "mk('underground-belt', OX+0.5, 0.5, defines.direction.north, {type='input'})",
         [("underground-belt", (0, 0), N, {"ug": "out"})])
    # settings
    cond = json.dumps({"circuit_enabled": True, "circuit_condition": {
        "first_signal": {"name": "iron-plate"}, "comparator": "<", "constant": 5}})
    case("drill new condition", 100,
         "mk('electric-mining-drill', OX+1.5, 1.5, defines.direction.north)",
         [("electric-mining-drill", (1, 1), N, {"config": json.dumps(
             {"control_behavior": json.loads(cond)})})])
    case("inserter new condition", 110,
         "mk('inserter', OX+0.5, 0.5, defines.direction.north)",
         [("inserter", (0, 0), N, {"config": json.dumps(
             {"control_behavior": json.loads(cond)})})])
    case("asm new recipe", 120,
         "local a = mk('assembling-machine-2', OX+1.5, 1.5) a.set_recipe('iron-gear-wheel')"
         " a.insert{name='iron-plate', count=20}",
         [("assembling-machine-2", (1, 1), None, {"recipe": "copper-cable"})])
    # ghost over ghost
    case("ghost new recipe", 130,
         "mk('entity-ghost', OX+1.5, 1.5, nil, {inner_name='assembling-machine-2'}).set_recipe('iron-gear-wheel')",
         [("assembling-machine-2", (1, 1), None, {"recipe": "copper-cable"})])
    # module change
    mods = json.dumps({"items": [{"id": {"name": "productivity-module"}, "items": {
        "in_inventory": [{"inventory": 4, "stack": 0}, {"inventory": 4, "stack": 1}]}}]})
    case("module change", 140,
         "local a = mk('assembling-machine-2', OX+1.5, 1.5) a.set_recipe('iron-gear-wheel')"
         " a.get_module_inventory().insert{name='speed-module', count=2}",
         [("assembling-machine-2", (1, 1), None, {"recipe": "iron-gear-wheel",
                                                     "config": mods})])
    return out


def run_paste_cases(r, label_prefix, paster):
    res = {}
    for label, setup, rows, a in cases():
        lua(r, setup + "\nOUT = {}")
        before = lua(r, f"OUT = area({game_area(a)})")
        got = paster(r, rows, centre(rows))
        after = lua(r, f"OUT = area({game_area(a)})")
        res[label] = {"before": before, "reply": got, "after": after}
        print(f"\n== {label_prefix} {label}: reply {got}")
        print("  before:", json.dumps(before, sort_keys=True))
        print("  after: ", json.dumps(after, sort_keys=True))
    return res


def lab_followups(r):
    """What the free path then does (revive, unmark, fulfil) over all the cases; what is left."""
    a = (-5, -5, 159, 7)
    rev = r.lua(link.lua_revive(S, a)).strip()
    un = r.lua(link.lua_unmark(S, a)).strip()
    fu = r.lua(link.lua_fulfil(S, a)).strip()
    print(f"\n== lab follow-ups: revive {rev}, unmark {un}, fulfil {fu}")
    for label, _setup, rows, b in cases():
        print(f"  {label}:", json.dumps(lua(r, f"OUT = area({game_area(b)})"), sort_keys=True))


FAST = r"""
OUT = {}
local function try(label, old, ox, setup, new, x, y, d, extra)
  local o = setup(ox)
  local before = area(ox - 2, -2, ox + 4, 4)
  local t = {name = new, position = {ox + x, y}, direction = d, force = 'lab',
             fast_replace = true, spill = false}
  for k, v in pairs(extra or {}) do t[k] = v end
  local ok, e = pcall(function() return s.create_entity(t) end)
  OUT[label] = {before = before, ok = ok, made = ok and e and e.name or tostring(e),
                after = area(ox - 2, -2, ox + 4, 4)}
end
local pole
try('asm-1 -> asm-2', 'assembling-machine-1', 200, function(ox)
  local a = mk('assembling-machine-1', ox + 1.5, 1.5) a.set_recipe('iron-gear-wheel')
  a.insert{name = 'iron-plate', count = 20}
  a.get_output_inventory().insert{name = 'iron-gear-wheel', count = 3}
  pole = mk('small-electric-pole', ox + 3.5, 0.5)
  a.get_wire_connector(1, true).connect_to(pole.get_wire_connector(1, true))
  local cb = a.get_or_create_control_behavior()
  cb.circuit_enable_disable = true
  cb.circuit_condition = {first_signal = {type = 'item', name = 'iron-plate'}, comparator = '<', constant = 7}
end, 'assembling-machine-2', 1.5, 1.5, nil)
try('belt -> splitter', 'transport-belt', 210, function(ox)
  local b1 = mk('transport-belt', ox + 0.5, 0.5, defines.direction.north)
  local b2 = mk('transport-belt', ox + 1.5, 0.5, defines.direction.north)
  b1.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1})
end, 'splitter', 1.0, 0.5, defines.direction.north)
try('belt -> splitter (one belt)', 'transport-belt', 220, function(ox)
  local b1 = mk('transport-belt', ox + 0.5, 0.5, defines.direction.north)
  b1.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1})
end, 'splitter', 1.0, 0.5, defines.direction.north)
try('belt -> underground', 'transport-belt', 230, function(ox)
  local b1 = mk('transport-belt', ox + 0.5, 0.5, defines.direction.north)
  b1.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1})
end, 'underground-belt', 0.5, 0.5, defines.direction.north, {type = 'input'})
try('inserter -> fast', 'inserter', 240, function(ox)
  local i = mk('inserter', ox + 0.5, 0.5, defines.direction.north)
  local cb = i.get_or_create_control_behavior()
  cb.circuit_enable_disable = true
  cb.circuit_condition = {first_signal = {type = 'item', name = 'iron-plate'}, comparator = '<', constant = 7}
end, 'fast-inserter', 0.5, 0.5, defines.direction.north)
try('belt -> fast belt', 'transport-belt', 250, function(ox)
  local b1 = mk('transport-belt', ox + 0.5, 0.5, defines.direction.north)
  b1.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1})
end, 'fast-transport-belt', 0.5, 0.5, defines.direction.north)
try('chest -> iron chest', 'wooden-chest', 260, function(ox)
  local c = mk('wooden-chest', ox + 0.5, 0.5)
  c.insert{name = 'iron-plate', count = 30}
end, 'iron-chest', 0.5, 0.5, nil)
try('belt -> fast belt, turned', 'transport-belt', 270, function(ox)
  mk('transport-belt', ox + 0.5, 0.5, defines.direction.north)
end, 'fast-transport-belt', 0.5, 0.5, defines.direction.east)
"""

CB = r"""
OUT = {}
-- water for the offshore pump, crude oil for the pumpjack, iron ore for the drill
local tiles = {}
for x = 300, 309 do for y = -5, 5 do tiles[#tiles + 1] = {name = 'water', position = {x, y}} end end
s.set_tiles(tiles)
for x = 280, 284 do for y = -2, 3 do s.create_entity{name = 'iron-ore', position = {x + 0.5, y + 0.5}, amount = 1000} end end
s.create_entity{name = 'crude-oil', position = {290.5, 0.5}, amount = 300000}
local made = {}
made.drill = mk('electric-mining-drill', 281.5, 0.5, defines.direction.north)
made.pumpjack = mk('pumpjack', 290.5, 0.5, defines.direction.north)
for _, p in ipairs({{299.5, 0.5, defines.direction.west}, {299.5, 0.5, defines.direction.east},
                    {300.5, 0.5, defines.direction.east}, {300.5, 0.5, defines.direction.west}}) do
  if not made.offshore then
    local ok, e = pcall(function() return mk('offshore-pump', p[1], p[2], p[3]) end)
    if ok and e then made.offshore = e end
  end
end
for k, e in pairs(made) do
  local r = {made = e and e.valid}
  if e and e.valid then
    local ok, err = pcall(function()
      local cb = e.get_or_create_control_behavior()
      r.cb_type = cb.type
      cb.circuit_enable_disable = true
      cb.circuit_condition = {first_signal = {type = 'item', name = 'iron-plate'}, comparator = '<', constant = 5}
      if k ~= 'offshore' then
        local ok2 = pcall(function() cb.circuit_read_resources = true end)
        r.read_set = ok2
      end
    end)
    r.write_ok = ok
    r.err = (not ok) and tostring(err) or nil
    local cb = e.get_control_behavior()
    if cb then
      r.en = get(function() return cb.circuit_enable_disable end)
      local c = get(function() return cb.circuit_condition end)
      r.cond = c and c.first_signal and (c.first_signal.name .. c.comparator .. c.constant)
      r.read = get(function() return cb.circuit_read_resources end)
      r.mode = get(function() return cb.resource_read_mode end)
    end
    r.at = {e.position.x, e.position.y, e.direction}
  end
  OUT[k] = r
end
"""

ROTATE = r"""
OUT = {}
local function case(label, make)
  local e = make()
  local u = e.unit_number
  local r = {d0 = e.direction, ug0 = get(function() return e.belt_to_ground_type end)}
  local ok, err = pcall(function() e.direction = defines.direction.east end)
  r.dir_ok = ok
  r.dir_err = (not ok) and tostring(err) or nil
  r.d1 = e.valid and e.direction
  local ok2, res = pcall(function() return e.rotate{reverse = false} end)
  r.rot_ok = ok2
  r.rot_res = ok2 and tostring(res) or tostring(res)
  r.d2 = e.valid and e.direction
  r.ug2 = e.valid and get(function() return e.belt_to_ground_type end)
  r.same_unit = e.valid and e.unit_number == u
  r.items = e.valid and get(function() local k = 0 for i = 1, e.get_max_transport_line_index() do k = k + #e.get_transport_line(i) end return k end)
  if e.type == 'underground-belt' then
    local ok3 = pcall(function() e.rotate() end)
    r.ug3 = e.valid and e.belt_to_ground_type
    r.d3 = e.valid and e.direction
  end
  OUT[label] = r
end
case('belt', function()
  local b = mk('transport-belt', 400.5, 0.5, defines.direction.north)
  b.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1}) return b end)
case('inserter', function() return mk('inserter', 402.5, 0.5, defines.direction.north) end)
case('splitter', function() return mk('splitter', 405, 0.5, defines.direction.north) end)
case('underground', function() return mk('underground-belt', 408.5, 0.5, defines.direction.north, {type = 'input'}) end)
case('underground pair', function()
  mk('underground-belt', 410.5, -2.5, defines.direction.north, {type = 'output'})
  return mk('underground-belt', 410.5, 0.5, defines.direction.north, {type = 'input'}) end)
"""


def run_base(r):
    r.lua(link.lua_generate_area(S, F, (-64, -64, 479, 63)))
    res = {"paste": run_paste_cases(r, "build_blueprint", paste)}
    lab_followups(r)
    print("\n== create_entity{fast_replace=true, spill=false}")
    res["fast"] = lua(r, FAST)
    for k, v in res["fast"].items():
        print(f"  {k}: ok={v.get('ok')} made={v.get('made')}")
        print("    before:", json.dumps(v.get("before"), sort_keys=True))
        print("    after: ", json.dumps(v.get("after"), sort_keys=True))
    print("\n== control behaviour writes")
    res["cb"] = lua(r, CB)
    print(json.dumps(res["cb"], indent=1, sort_keys=True))
    print("\n== direction and rotate()")
    res["rotate"] = lua(r, ROTATE)
    print(json.dumps(res["rotate"], indent=1, sort_keys=True))
    return res


MORE = r"""
OUT = {}
-- (a) a ghost the superforced paste laid over belts it marked: revive it alone, step by step
local b1 = mk('transport-belt', 500.5, 0.5, defines.direction.north)
local b2 = mk('transport-belt', 501.5, 0.5, defines.direction.north)
OUT.a0 = area(498, -2, 504, 3)
"""

MORE_A = r"""
OUT = {}
local g = s.find_entities_filtered{area = {{498, -2}, {504, 3}}, type = 'entity-ghost'}[1]
OUT.a1 = area(498, -2, 504, 3)
local ok, c, e = pcall(function() return g.revive() end)
OUT.revive = {ok = ok, collided = type(c) == 'table' and table_size(c) or tostring(c),
              entity = e and e.valid and e.name or tostring(e)}
OUT.a2 = area(498, -2, 504, 3)
-- (b) half turns written as direction: a splitter and an underground
local sp = mk('splitter', 511, 0.5, defines.direction.north)
local ok1 = pcall(function() sp.direction = defines.direction.south end)
OUT.split = {ok = ok1, d = sp.direction}
local u = mk('underground-belt', 514.5, 0.5, defines.direction.north, {type = 'input'})
local ok2 = pcall(function() u.direction = defines.direction.south end)
OUT.ug_dir = {ok = ok2, d = u.direction, ug = u.belt_to_ground_type}
-- the other end, as the design wants it (output facing north): rotate, then a half turn
local u2 = mk('underground-belt', 517.5, 0.5, defines.direction.north, {type = 'input'})
u2.rotate()
local mid = {d = u2.direction, ug = u2.belt_to_ground_type}
local ok3 = pcall(function() u2.direction = defines.direction.north end)
OUT.ug_other = {mid = mid, ok = ok3, d = u2.direction, ug = u2.belt_to_ground_type}
-- (c) a recipe change by set_recipe: what it returns, and the contents
local a = mk('assembling-machine-2', 521.5, 1.5) a.set_recipe('iron-gear-wheel')
a.insert{name = 'iron-plate', count = 20}
local back = a.set_recipe('copper-cable')
local got = {}
for _, v in pairs(back or {}) do got[#got + 1] = (v.name or '?') .. ':' .. (v.count or 0) end
OUT.recipe = {returned = table.concat(got, ','), items = a.get_item_count(),
              ground = s.count_entities_filtered{area = {{517, -3}, {526, 6}}, type = 'item-entity'}}
-- (d) belt -> splitter with spill = true: where the plate goes
local b3 = mk('transport-belt', 530.5, 0.5, defines.direction.north)
b3.get_transport_line(1).insert_at_back({name = 'iron-plate', count = 1})
local sp2 = s.create_entity{name = 'splitter', position = {531, 0.5}, direction = defines.direction.north,
  force = 'lab', fast_replace = true, spill = true}
OUT.spill = {made = sp2 and sp2.name, ground = s.count_entities_filtered{area = {{527, -3}, {535, 4}}, type = 'item-entity'},
  on_splitter = get(function() local k = 0 for i = 1, sp2.get_max_transport_line_index() do k = k + #sp2.get_transport_line(i) end return k end)}
-- (e) the lab's replace: a ghost laid by the paste, then create_entity{fast_replace} of its name there
"""

MORE_E = r"""
OUT = {}
local g = s.find_entities_filtered{area = {{538, -2}, {544, 3}}, type = 'entity-ghost'}[1]
local name, pos, d = g.ghost_name, g.position, g.direction
g.destroy()
local ok, e = pcall(function() return s.create_entity{name = name, position = pos, direction = d,
  force = 'lab', fast_replace = true, spill = false} end)
OUT.e = {ok = ok, made = ok and e and e.name or tostring(e), after = area(538, -2, 544, 3)}
-- (f) a T1 marked for upgrade by the paste, then create_entity{fast_replace} of its target
local t1 = s.find_entity('assembling-machine-1', {551.5, 1.5})
local to = t1.get_upgrade_target()
OUT.f0 = area(549, -1, 555, 5)
local ok2, e2 = pcall(function() return s.create_entity{name = to.name, position = t1.position,
  direction = t1.direction, force = 'lab', fast_replace = true, spill = false} end)
OUT.f = {ok = ok2, made = ok2 and e2 and e2.name or tostring(e2), after = area(549, -1, 555, 5)}
"""


def run_more(r):
    r.lua(link.lua_generate_area(S, F, (480, -64, 599, 63)))
    out = {"a0": lua(r, MORE)}
    one = [("splitter", (501, 0), N, None)]
    out["paste_a"] = paste(r, one, centre(one))
    out.update(lua(r, MORE_A))
    lua(r, "mk('transport-belt', 540.5, 0.5, defines.direction.north) "
           "mk('transport-belt', 541.5, 0.5, defines.direction.north) "
           "local a = mk('assembling-machine-1', 551.5, 1.5) a.set_recipe('iron-gear-wheel') "
           "a.insert{name='iron-plate', count=20} OUT = {}")
    one = [("splitter", (541, 0), N, None)]
    out["paste_e"] = paste(r, one, centre(one))
    one = [("assembling-machine-2", (551, 1), None, {"recipe": "iron-gear-wheel"})]
    out["paste_f"] = paste(r, one, centre(one))
    out.update(lua(r, MORE_E))
    print(json.dumps(out, indent=1, sort_keys=True))
    return out


# ----------------------------------------------------------------------------- the player's paste

CURSOR = r"""
local p = game.get_player(__PLAYER__)
if not p then OUT = {error = 'no player'} return end
local stack = p.cursor_stack
if not stack then OUT = {error = 'no cursor stack', controller = p.controller_type} return end
stack.clear()
stack.set_stack{name = 'blueprint'}
local r = stack.import_stack(__BP__)
if r ~= 0 then OUT = {error = 'import ' .. r} return end
local can = p.can_build_from_cursor{position = {__X__, __Y__}, build_mode = defines.build_mode.__MODE__}
local ok, err = pcall(function()
  p.build_from_cursor{position = {__X__, __Y__}, build_mode = defines.build_mode.__MODE__}
end)
stack.clear()
OUT = {can = can, ok = ok, err = (not ok) and tostring(err) or nil, controller = p.controller_type,
       surface = p.surface.name, force = p.force.name, pos = {p.position.x, p.position.y}}
"""


def cursor_paster(player, mode="superforced"):
    def go(r, rows, at):
        body = (CURSOR.replace("__PLAYER__", json.dumps(player))
                .replace("__BP__", link._q(bp(rows)))
                .replace("__X__", str(at[0])).replace("__Y__", str(at[1]))
                .replace("__MODE__", mode))
        return json.dumps(lua(r, body))
    return go


def start_client(srv, name="fkclient"):
    """A second copy of the laptop's Factorio as a client of ``srv``, with its own write-data.
    -> the Popen."""
    d = os.path.join(srv.dir, "client")
    w = os.path.join(d, "write")
    os.makedirs(os.path.join(w, "config"), exist_ok=True)
    with open(os.path.join(d, "config.ini"), "w", encoding="utf-8") as fh:
        fh.write("[path]\nread-data=__PATH__executable__/../../data\n"
                 f"write-data={w.replace(os.sep, '/')}\n"
                 "[graphics]\nfull-screen=false\n[sound]\nmaster-volume=0\n")
    with open(os.path.join(w, "player-data.json"), "w", encoding="utf-8") as fh:
        json.dump({"service-username": name, "latest-multiplayer-connections": []}, fh)
    log = open(os.path.join(d, "client.log"), "w", encoding="utf-8")
    proc = subprocess.Popen([EXE, "--config", os.path.join(d, "config.ini"),
                             "--mp-connect", f"127.0.0.1:{srv.port}", "--disable-audio",
                             "--low-vram", "--graphics-quality", "very-low"],
                            stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    return proc, log


def run_cursor(r, srv, wait_s=120):
    proc, log = start_client(srv)
    try:
        t0 = time.time()
        who = ""
        while time.time() - t0 < wait_s:
            if proc.poll() is not None:
                print(f"the client exited ({proc.returncode}): see {log.name}")
                return None
            who = r.lua("local o = {} for _, p in pairs(game.connected_players) do "
                        "o[#o + 1] = p.name end rcon.print(table.concat(o, ','))").strip()
            if who:
                break
            time.sleep(2)
        if not who:
            print(f"no player joined within {wait_s} s: see {log.name}")
            return None
        player = who.split(",")[0]
        print(f"joined: {player}")
        info = lua(r, f"local p = game.get_player({json.dumps(player)}) "
                      "OUT = {controller = p.controller_type, surface = p.surface.name, "
                      "character = p.character ~= nil, force = p.force.name}")
        print("player:", info)
        # put the player on the lab, on the lab force, as a spectator (what /lab does), far away
        lua(r, f"local p = game.get_player({json.dumps(player)}) "
               "p.set_controller{type = defines.controllers.spectator} "
               "p.teleport({0, -200}, 'lab') p.force = 'lab' OUT = {p.surface.name}")
        r.lua(link.lua_generate_area(S, F, (-64, -264, 479, 63)))
        res = {"player": info,
               "paste": run_paste_cases(r, "build_from_cursor", cursor_paster(player))}
        # reach and fog: a paste 2000 tiles off, on ground not generated
        chest = [("wooden-chest", (2000, 0), None, None)]
        cx, cy = centre(chest)
        far = lua(r, CURSOR.replace("__PLAYER__", json.dumps(player))
                  .replace("__BP__", link._q(bp(chest)))
                  .replace("__X__", str(cx)).replace("__Y__", str(cy))
                  .replace("__MODE__", "superforced"))
        far["standing"] = lua(r, f"OUT = at({cx}, {cy})")
        print("\n== far off, ungenerated:", json.dumps(far, sort_keys=True))
        res["far"] = far
        # another surface than the player's
        lua(r, f"game.get_player({json.dumps(player)}).teleport({{0, 0}}, 'nauvis') OUT = {{}}")
        chest = [("wooden-chest", (600, 0), None, None)]
        cx, cy = centre(chest)
        other = lua(r, CURSOR.replace("__PLAYER__", json.dumps(player))
                    .replace("__BP__", link._q(bp(chest)))
                    .replace("__X__", str(cx)).replace("__Y__", str(cy))
                    .replace("__MODE__", "superforced"))
        other["standing_lab"] = lua(r, f"OUT = at({cx}, {cy})")
        print("== from nauvis, aimed at lab coords:", json.dumps(other, sort_keys=True))
        res["other_surface"] = other
        return res
    finally:
        proc.kill()
        log.close()


def run_engine(r):
    """P1-P4 end to end through fkcore (apply.paste_at, own.take), on the lab surface: a block
    pasted twice under lab rules (free) then upgraded with plates in it; the same block pasted
    twice under robot rules; a T2 design over a foreign T1, held, then owned and upgraded."""
    from fkcore import apply as applymod, own as ownmod, scene
    cat = CAT

    def rows(machine, ox, src="blk"):
        """Codec rows (the game's side) of a machine at cell (ox + 1, 1) and a chest at
        (ox + 3, 0)."""
        out = codec_rows([(machine, (ox + 1, 1), None, {"recipe": "iron-gear-wheel"}),
                          ("iron-chest", (ox + 3, 0), None, {})])
        out[0]["src"], out[1]["src"] = f"{src}/m0", f"{src}/c0"
        return out

    def one(name, cell):
        x, y = cat.centre_of(name, cell)
        return lua(r, f"OUT = at({x}, {y})")

    def short(rep):
        return {"pasted": rep.pasted, "line": rep.plan.line() if rep.plan else None,
                "written": len(rep.written), "upgraded": rep.upgraded, "decon": rep.decon,
                "refused": len(rep.refused), "revived": rep.revived,
                "foreign": [ln for ln in rep.lines() if "foreign" in ln]}

    r.lua(link.lua_generate_area(S, F, (-32, -32, 95, 63)))
    res, own = {}, {}
    # A: lab rules
    area = (0, 0, 5, 3)
    rep, own = applymod.paste_at(r, S, "lab-blk", rows("assembling-machine-1", 0), cat, area,
                                 free=True, force=F, own=own)
    res["A1 first paste"] = short(rep)
    rep, own = applymod.paste_at(r, S, "lab-blk", rows("assembling-machine-1", 0), cat, area,
                                 free=True, force=F, own=own)
    res["A2 again"] = short(rep)
    mx, my = cat.centre_of("assembling-machine-1", (1, 1))
    r.lua(f"local e = game.get_surface('{S}').find_entity('assembling-machine-1', {{{mx}, {my}}}) "
          "rcon.print(e.insert({name = 'iron-plate', count = 10}))")
    res["A before upgrade"] = one("assembling-machine-1", (1, 1))
    rep, own = applymod.paste_at(r, S, "lab-blk", rows("assembling-machine-2", 0), cat, area,
                                 free=True, force=F, own=own)
    res["A3 asm-2"] = short(rep)
    res["A after upgrade"] = one("assembling-machine-2", (1, 1))
    # B: robot rules
    area = (20, 0, 25, 3)
    rep, own = applymod.paste_at(r, S, "bot-blk", rows("assembling-machine-1", 20), cat, area,
                                 force=F, own=own)
    res["B1 first paste"] = short(rep)
    rep, own = applymod.paste_at(r, S, "bot-blk", rows("assembling-machine-1", 20), cat, area,
                                 force=F, own=own)
    res["B2 again"] = short(rep)
    # C: a T2 over a foreign T1 (robot rules)
    area = (40, 0, 45, 3)
    fx, fy = cat.centre_of("assembling-machine-1", (41, 1))
    r.lua(f"game.get_surface('{S}').create_entity{{name = 'assembling-machine-1', "
          f"position = {{{fx}, {fy}}}, force = '{F}', recipe = 'iron-gear-wheel'}} rcon.print('ok')")
    rep, own = applymod.paste_at(r, S, "t2", rows("assembling-machine-2", 40), cat, area,
                                 force=F, own=own)
    res["C1 over foreign"] = short(rep)
    live = scene.from_capture(link.snapshot(r, S, area, "probe-own"), cat)
    own, added, had = ownmod.take(own, S, live["things"], area)
    res["C own"] = [a.key for a in added]
    rep, own = applymod.paste_at(r, S, "t2", rows("assembling-machine-2", 40), cat, area,
                                 force=F, own=own)
    res["C2 after fk own"] = short(rep)
    res["C after"] = one("assembling-machine-2", (41, 1))
    rep, own = applymod.paste_at(r, S, "t2", rows("assembling-machine-2", 40), cat, area,
                                 force=F, own=own)
    res["C3 again, robots not there yet"] = short(rep)
    for k, v in res.items():
        print(f"{k}: {json.dumps(v)}")
    return res


def main(argv):
    which = argv[1] if len(argv) > 1 else "base"
    with LaptopServer(f"paste68-{which}", scenario="fk-play") as srv:
        with srv.rcon() as r:
            if which == "engine":
                res = run_engine(r)
            elif which == "cursor":
                res = run_cursor(r, srv)
            elif which == "more":
                res = run_more(r)
            else:
                res = run_base(r)
    out = os.path.join(srv.dir, f"probe-{which}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    print(f"\nwritten {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
