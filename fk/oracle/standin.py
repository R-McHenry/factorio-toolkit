"""The Lua of the oracle and the geometry of its stand-ins (O2, O3).

Everything the oracle sends to its game is in this module; a script never supplies any (O3). The
Lua is carried from the prototype: the free power (an energy interface beside one pole of each
pole network, a substation beside the rest), the service of every supplied and sunk connection at
a chunk boundary (top-up, meter, drain, cap, intermittent), the paste and its revive, the module
requests, and the fluid store a pipe port gets. Cells become the game's positions here and in
``fk.oracle.oracle``, through ``fk.geom.boundary`` (G7) and nowhere else.

A *stand-in* is what the oracle puts where the design meets the world:

- at a belt end: a steel chest and a loader (the loader's belt half next to the belt, its
  container half on the chest), so the chest can be counted, topped up and drained;
- at a belt end that takes one lane: a belt on the outside cell and a steel chest straight
  behind it, in line; the scenario's lane feed (its ``on_tick``) moves the chest's items onto
  that lane as a loader would. It needs no cell beside the port, so ports one cell apart each
  get one; a pair port's two lanes share the belt, the left lane's chest one cell out, the
  right's two;
- at a pipe end: a pipe and a storage tank joined to it, the fluid segment being the store.
"""
from __future__ import annotations

import re
from typing import NamedTuple

from ..geom import boundary
from ..geom.cells import N, E, S, W, side_step

__all__ = ["SURFACE", "FORCE", "POWER", "TOP_STACKS", "DEFINES", "DIR_NAMED", "STEP", "LEFT",
           "Unit", "assert_safe", "game_pos", "lua_q", "lua_area", "lua_items", "ref",
           "lua_units", "lua_modules", "lua_power", "lua_recipe", "lua_generate", "lua_paste",
           "lua_revive", "lua_stand_chest_loader", "lua_stand_lane", "LUA_SERVICE", "pos", "origin_on",
           "LUA_FLUID_STAND", "anchor", "end_plan", "FLUID_FLOOR", "LUA_STOCK",
           "LUA_STARVED"]

SURFACE = FORCE = "oracle"
#: J a tick from each energy interface (6 GW)
POWER = 100_000_000
#: what a topped-up chest is filled back to, in stacks of its item
TOP_STACKS = 20
#: the least amount of fluid the oracle adds to a segment: the game refuses an amount that is not
#: positive, and a meter's float residue (1e-8 units) is no fluid (O2)
FLUID_FLOOR = 1e-3
#: the game's direction names by this project's direction numbers
DEFINES = {N: "north", E: "east", S: "south", W: "west"}
DIR_NAMED = {v: k for k, v in DEFINES.items()}
#: the step along each direction
STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
#: the step to the left of each step, looking along it
LEFT = {(0, -1): (-1, 0), (1, 0): (0, -1), (0, 1): (1, 0), (-1, 0): (0, 1)}

_FORBIDDEN = re.compile(r"\b(script\s*\.\s*on_\w+|commands\s*\.\s*add_command|remote\s*\.\s*add_interface"
                        r"|script\s*\.\s*register_\w+)")


class Unit(NamedTuple):
    """What the oracle finds in the game by name and place: a prototype, its origin cell and its
    direction."""
    name: str
    cell: tuple
    d: int | None = None


def assert_safe(lua: str) -> str:
    """Refuse Lua that would register a handler, a command or an interface in the save."""
    from ..game.link import LinkError
    m = _FORBIDDEN.search(lua)
    if m:
        raise LinkError(f"refusing to send Lua that registers something: {m.group(0)}")
    return lua


def game_pos(catalog, name, cell, d=None):
    """An entity of ``name`` at origin ``cell`` facing ``d`` -> its game position (G7)."""
    size = catalog.size(name)
    return boundary.to_game(tuple(cell), size, None if size == (1, 1) else d)


def lua_q(s) -> str:
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


def lua_items(items) -> str:
    return "{" + ", ".join(lua_q(i) for i in items) + "}"


def lua_area(box) -> str:
    """A box of cells (first and last) -> the game's area as a Lua table: the corners of the
    tiles it holds, the far one just past its last cell."""
    x0, y0 = boundary.tile_of((box[0], box[1]))
    x1, y1 = boundary.tile_of((box[2] + 1, box[3] + 1))
    return f"{{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}"


def anchor(extent) -> tuple:
    """Where a blueprint is built so every entity lands on its own cell: the game centres a
    blueprint on the cursor, as an entity as big as the box of its cells (``extent``, first and
    last cells)."""
    w, h = extent[2] - extent[0] + 1, extent[3] - extent[1] + 1
    return boundary.to_game((extent[0] + (w // 2), extent[1] + (h // 2)), (w, h))


def ref(cat, u) -> str:
    """A Unit -> a Lua table {name, x, y}: its name and game position."""
    x, y = game_pos(cat, u.name, u.cell, u.d)
    return "{" + f"{lua_q(u.name)}, {x}, {y}" + "}"


def lua_units(cat, units):
    rows = ", ".join(ref(cat, u) for u in units)
    return f"""
local s = game.get_surface('{SURFACE}')
local out = {{}}
for i, t in ipairs({{{rows}}}) do
  local e = s.find_entity(t[1], {{t[2], t[3]}})
  out[i] = e and e.unit_number or 0
end
rcon.print(helpers.table_to_json(out))
"""


def lua_modules(area):
    """Put a paste's module requests (item-request proxies) straight in (standin.lua_supply's)."""
    return f"""
local s = game.get_surface('{SURFACE}')
local n = 0
for _, p in pairs(s.find_entities_filtered{{area = {lua_area(area)}, name = 'item-request-proxy'}}) do
  local t = p.proxy_target
  if t and t.valid then
    for _, plan in pairs(p.insert_plan or {{}}) do
      for _, at in pairs((plan.items and plan.items.in_inventory) or {{}}) do
        local inv = t.get_inventory(at.inventory)
        local slot = inv and inv[at.stack + 1]
        if slot and slot.set_stack{{name = plan.id.name, count = at.count or 1,
                                   quality = plan.id.quality or 'normal'}} then n = n + 1 end
      end
    end
    p.destroy()
  end
end
rcon.print(n)
"""


def lua_power(box, reserved):
    """Free power over ``box`` (first and last cells): an energy interface on each pole network
    of the layout that has none, then a substation + energy interface (a 4 x 2 spot off the
    ``reserved`` cells) near each powered entity still unconnected. -> JSON {eei, subs, dark,
    darks}; ``darks`` names up to five dark entities with the tile each stands on."""
    res = ", ".join(f"['{x},{y}'] = true" for x, y in reserved)
    return f"""
local s, f = game.get_surface('{SURFACE}'), '{FORCE}'
local area = {lua_area(box)}
local reserved = {{{res}}}
local out = {{eei = 0, subs = 0, dark = 0, darks = {{}}}}
local function eei(pos)
  local e = s.create_entity{{name = 'electric-energy-interface', position = pos, force = f}}
  e.power_production = {POWER}
  e.electric_buffer_size = {POWER}
  return e
end
local fed = {{}}
for _, e in pairs(s.find_entities_filtered{{area = area, name = 'electric-energy-interface'}}) do
  if e.electric_network_id then fed[e.electric_network_id] = true end
end
for _, p in pairs(s.find_entities_filtered{{area = area, type = 'electric-pole'}}) do
  local id = p.electric_network_id
  if id and not fed[id] then
    for r = 0, 3 do for dy = -r, r do for dx = -r, r do
      if not fed[id] and math.max(math.abs(dx), math.abs(dy)) == r then
        local pos = {{math.floor(p.position.x) + dx + 1, math.floor(p.position.y) + dy + 1}}
        local ok = true
        for i = -1, 0 do for j = -1, 0 do
          if reserved[(pos[1] + i) .. ',' .. (pos[2] + j)] then ok = false end
        end end
        if ok and s.can_place_entity{{name = 'electric-energy-interface', position = pos, force = f}} then
          local e = eei(pos)
          if e.electric_network_id == id then fed[id] = true out.eei = out.eei + 1 else e.destroy() end
        end
      end
    end end end
  end
end
local function unpowered()
  local list = {{}}
  for _, e in pairs(s.find_entities_filtered{{area = area, force = f}}) do
    local pr = e.prototype
    if pr.electric_energy_source_prototype and e.type ~= 'electric-energy-interface'
        and not (e.is_connected_to_electric_network() and fed[e.electric_network_id or -1]) then
      list[#list + 1] = e
    end
  end
  return list
end
local function free(x, y)
  for i = 0, 3 do for j = 0, 1 do if reserved[(x + i) .. ',' .. (y + j)] then return false end end end
  return s.can_place_entity{{name = 'substation', position = {{x + 1, y + 1}}, force = f}}
     and s.can_place_entity{{name = 'electric-energy-interface', position = {{x + 3, y + 1}}, force = f}}
end
for _ = 1, 400 do
  local dark = unpowered()
  if #dark == 0 then break end
  local e = dark[1]
  local cx, cy = math.floor(e.position.x), math.floor(e.position.y)
  local done = false
  for r = 1, 9 do
    for dy = -r, r do for dx = -r, r do
      if not done and math.max(math.abs(dx), math.abs(dy)) == r and free(cx + dx - 2, cy + dy - 1) then
        local x, y = cx + dx - 2, cy + dy - 1
        local sub = s.create_entity{{name = 'substation', position = {{x + 1, y + 1}}, force = f}}
        local ei = eei({{x + 3, y + 1}})
        if ei.electric_network_id then fed[ei.electric_network_id] = true end
        out.subs = out.subs + 1
        done = true
      end
    end end
    if done then break end
  end
  if not done then break end
end
for _, e in pairs(unpowered()) do
  out.dark = out.dark + 1
  if #out.darks < 5 then out.darks[#out.darks + 1] = e.name .. '@' .. math.floor(e.position.x) .. ',' .. math.floor(e.position.y) end
end
rcon.print(helpers.table_to_json(out))
"""


#: one boundary's service: ops {'t', unit, item, n}: n < 0 tops the chest up to __TOP__ stacks,
#: else inserts n; {'d', unit, n}: n < 0 drains, else removes up to n; {'k', unit, mode}: a
#: machine's products_finished and recipe, its ingredients topped up (machine-in) or its output
#: emptied (machine-out). Each -> {have, put | took, free, half | pf, recipe, gave}; ``gave``:
#: what the service inserted into the machine freely, by item (the oracle's report, O2).
#: a lab's research never ends in the oracle: it is set back before it would finish, and started
#: again if it did (``lua_research_for`` names it in storage)
LUA_KEEP_RESEARCH = """
if storage.fk_research then
  local f = game.forces['oracle']
  local t = f.technologies[storage.fk_research]
  if t then
    if t.researched then t.researched = false end
    if not f.current_research then f.add_research(t.name) end
    if f.current_research and f.current_research.name == t.name and f.research_progress > 0.5 then
      f.research_progress = 0.1
    end
  end
end
"""

LUA_SERVICE = LUA_KEEP_RESEARCH + """
local out = {}
local function contents(inv) local c = {} for _, x in pairs(inv.get_contents()) do
  c[x.name] = (c[x.name] or 0) + x.count end return c end
for i, op in ipairs({__OPS__}) do
  local e = game.get_surface('oracle').find_entity(op[2][1], {op[2][2], op[2][3]})
  if not e then out[i] = false
  elseif op[1] == 'k' and e.type == 'lab' then
    out[i] = {lab = true, pf = 0, recipe = ''}
  elseif op[1] == 'k' then
    local okr, r = pcall(function() return e.get_recipe() end)
    if not okr then r = nil end
    if not r and e.type == 'furnace' and e.previous_recipe then r = e.previous_recipe end
    local rn = nil
    if r then
      if type(r.name) == 'string' then rn = r.name elseif r.name then rn = r.name.name end
    end
    local gave = {}
    if op[3] == 'machine-in' and r then
      local rp = prototypes.recipe[rn]
      for _, ing in pairs(rp.ingredients) do
        if ing.type == 'item' then
          local want = math.max(ing.amount * 20, prototypes.item[ing.name].stack_size)
          local have = e.get_item_count(ing.name)
          if have < want then
            local n = e.insert{name = ing.name, count = want - have}
            if n > 0 then gave[ing.name] = (gave[ing.name] or 0) + n end
          end
        end
      end
    elseif op[3] == 'machine-out' then
      local inv = e.get_output_inventory()
      if inv then inv.clear() end
      -- op[4]: the items its routes bring; every other item ingredient is topped up
      if op[4] and r then
        local routed = {}
        for _, n in pairs(op[4]) do routed[n] = true end
        for _, ing in pairs(prototypes.recipe[rn].ingredients) do
          if ing.type == 'item' and not routed[ing.name] then
            local want = math.max(ing.amount * 20, prototypes.item[ing.name].stack_size)
            local have = e.get_item_count(ing.name)
            if have < want then
              local n = e.insert{name = ing.name, count = want - have}
              if n > 0 then gave[ing.name] = (gave[ing.name] or 0) + n end
            end
          end
        end
      end
    end
    local okp, pf = pcall(function() return e.products_finished end)
    -- what stands in its input slots: a sushi net's consumer is read as an item arriving
    local oki, ii = pcall(function() return e.get_inventory(defines.inventory.crafter_input) end)
    out[i] = {pf = okp and pf or 0, recipe = rn or '', bp = e.bonus_progress or 0,
              prod = e.productivity_bonus or 0, inp = (oki and ii) and contents(ii) or {},
              gave = gave}
  elseif op[1] == 'f' then
    -- a fluid end: op = {'f', ref, fluid, mode, allowance, pad, reset}
    local f = e.get_fluid_segment_fluid(1)
    local a = f and f.amount or 0
    local nm = (f and f.name) or op[3]
    local cap = e.get_fluid_segment_capacity(1)
    local mode = op[4]
    local put, took, room = 0, 0, nil
    -- the game refuses an amount that is not positive, and a float residue is no fluid:
    -- nothing under __FLOOR__ units is added (O2)
    local function set(x) e.clear_fluid_segment_fluid(1)
      if x >= __FLOOR__ then e.add_fluid_segment_fluid(1, {name = op[3], amount = x}) end end
    if mode == 'top' then
      if cap - a >= __FLOOR__ then put = e.add_fluid_segment_fluid(1, {name = op[3], amount = cap - a}) end
    elseif mode == 'meter' then
      -- op[6] > 0: the stand-in holds at most that much above what the design's own pipes in
      -- its segment hold (its tank is no store the design may draw down later, O2)
      local x = op[5]
      if op[6] > 0 then
        local tank = prototypes.entity['storage-tank'].fluid_capacity or 0
        x = math.min(x, math.max(0, cap - tank + op[6] - a))
      end
      if op[5] >= __FLOOR__ and x >= __FLOOR__ then put = e.add_fluid_segment_fluid(1, {name = op[3], amount = x}) end
    elseif mode == 'drain' then
      took = a
      if a > 0 then e.clear_fluid_segment_fluid(1) end
    elseif mode == 'cap' then
      took = math.max(0, math.min(op[5], a - op[6]))
      if took > 0 then set(a - took) end
    elseif mode == 'intermittent' and op[7] == 1 then
      room = math.max(0, cap - 1)
      set(room)
    end
    local have = {}
    if a > 0 then have[nm] = a end
    local tk = {}
    if took > 0 then tk[nm] = took end
    out[i] = {have = have, put = put, took = tk, reset = room ~= nil, room = room, half = false}
  elseif op[1] == 'p' then
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local room = nil
    if op[4] == 1 then
      inv.clear()
      room = prototypes.item[op[3]].stack_size - 1
      if room > 0 then inv.insert{name = op[3], count = room} end
    end
    out[i] = {have = have, reset = op[4] == 1, room = room}
  elseif op[1] == 't' then
    -- op = {'t', ref, {items}, n}: n < 0 tops each item up to its share of __TOP__ stacks; else
    -- n items in all, shared out in order (the first ones get the remainder)
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local k = #op[3]
    local put = {}
    for j, it in ipairs(op[3]) do
      local n = op[4]
      if type(n) == 'table' then
        n = n[j]
      elseif n < 0 then
        n = math.max(1, math.floor(__TOP__ / k)) * prototypes.item[it].stack_size - (have[it] or 0)
      else
        n = math.floor(op[4] / k) + ((j <= op[4] % k) and 1 or 0)
      end
      put[it] = 0
      if n > 0 then put[it] = inv.insert{name = it, count = n} end
    end
    out[i] = {have = have, put = put}
  else
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local free = inv.count_empty_stacks()
    local half = free * 2 < #inv
    local took = {}
    if op[3] < 0 then
      for n, c in pairs(have) do took[n] = c end
      inv.clear()
    else
      local left = op[3]
      local names = {}
      for n, _ in pairs(have) do names[#names + 1] = n end
      table.sort(names)
      for _, n in ipairs(names) do
        local spare = have[n] - ((n == op[4]) and op[5] or 0)
        if left > 0 and spare > 0 then
          local k = inv.remove{name = n, count = math.min(left, spare)}
          took[n] = k
          left = left - k
        end
      end
    end
    out[i] = {have = have, took = took, free = free, half = half}
  end
end
rcon.print(helpers.table_to_json(out))
""".replace("__FLOOR__", repr(FLUID_FLOOR))


#: the items the layout itself holds in the area __AREA__ (O4: a factory still filling or
#: draining is not steady): on its belts' lanes, in its inserters' hands, in its machines and labs;
#: the entities whose position falls in a tile of __SKIP__ ({x, y} tile corners: the stand-ins'
#: tiles, the machines the oracle tops up or empties itself) and every chest, loader and tank (the
#: oracle's own counted stores) are left out; a machine's modules are no stock -> JSON
#: {item: count}
LUA_STOCK = """
local s = game.get_surface('oracle')
local skip = {}
for _, t in ipairs(__SKIP__) do skip[t[1] .. ',' .. t[2]] = true end
local n = {}
local function add(k, c) n[k] = (n[k] or 0) + c end
local slots = {defines.inventory.fuel, defines.inventory.burnt_result,
  defines.inventory.crafter_input, defines.inventory.crafter_output, defines.inventory.lab_input}
for _, e in pairs(s.find_entities_filtered{area = __AREA__, type = {'transport-belt',
    'underground-belt', 'splitter', 'inserter', 'assembling-machine', 'furnace', 'lab'}}) do
  local t = e.type
  if skip[math.floor(e.position.x) .. ',' .. math.floor(e.position.y)] then
  elseif t == 'transport-belt' or t == 'underground-belt' or t == 'splitter' then
    for i = 1, e.get_max_transport_line_index() do
      for _, x in pairs(e.get_transport_line(i).get_contents()) do add(x.name, x.count) end
    end
  elseif t == 'inserter' then
    if e.held_stack and e.held_stack.valid_for_read then add(e.held_stack.name, e.held_stack.count) end
  else
    local seen = {}
    for _, idx in pairs(slots) do
      local ok, inv = pcall(function() return e.get_inventory(idx) end)
      if ok and inv and not seen[idx] then
        seen[idx] = true
        for _, x in pairs(inv.get_contents()) do add(x.name, x.count) end
      end
    end
  end
end
n['?'] = 0
rcon.print(helpers.table_to_json(n))
"""


#: the crafting machines of the area __AREA__ that stand idle for want of an input, by the item
#: they want, among the items __ITEMS__ (the design's drivers' items, O4): a burner with no fuel
#: wants each of those items that is a fuel (the game 2.1 names no item's fuel category to a script); a machine short of ingredients wants each
#: ingredient it holds less of than its recipe takes -> JSON {item: machines}
LUA_STARVED = """
local s = game.get_surface('oracle')
local items = {}
for _, n in pairs(__ITEMS__) do items[n] = true end
local want = {['?'] = 0}
local st = defines.entity_status
for _, e in pairs(s.find_entities_filtered{area = __AREA__, type = {'assembling-machine', 'furnace'}}) do
  local k = e.status
  if k == st.no_fuel then
    for n, _ in pairs(items) do
      local p = prototypes.item[n]
      local ok, v = pcall(function() return p.fuel_value end)
      if p and ok and v and v > 0 then want[n] = (want[n] or 0) + 1 end
    end
  elseif k == st.item_ingredient_shortage or k == st.no_ingredients then
    local ok, r = pcall(function() return e.get_recipe() end)
    if not ok then r = nil end
    if not r and e.type == 'furnace' then r = e.previous_recipe end
    local rn = r and (type(r.name) == 'string' and r.name or (r.name and r.name.name))
    local rp = rn and prototypes.recipe[rn]
    if rp then
      for _, ing in pairs(rp.ingredients) do
        if ing.type == 'item' and items[ing.name] and e.get_item_count(ing.name) < ing.amount then
          want[ing.name] = (want[ing.name] or 0) + 1
        end
      end
    end
  end
end
rcon.print(helpers.table_to_json(want))
"""


#: a pipe at __X__, __Y__ and a storage tank at the first of __SPOTS__ (either facing) that joins
#: the pipe's fluid segment and merges no other -> "ok x,y" | why
LUA_FLUID_STAND = """
local s, f = game.get_surface('oracle'), 'oracle'
local pipe = s.create_entity{name = 'pipe', position = {__X__, __Y__}, force = f}
if not pipe then rcon.print('no room for the pipe') return end
local function segs()
  local ids = {}
  for _, x in pairs(s.find_entities_filtered{position = {__X__, __Y__}, radius = 8}) do
    local ok, id = pcall(function() return x.has_fluid_segment(1) and x.get_fluid_segment_id(1) end)
    if ok and id then ids[id] = true end
  end
  local n = 0 for _ in pairs(ids) do n = n + 1 end
  return n
end
local before = segs()
for _, c in ipairs({__SPOTS__}) do
  for _, d in ipairs({defines.direction.north, defines.direction.east}) do
    if s.can_place_entity{name = 'storage-tank', position = c, force = f, direction = d} then
      local t = s.create_entity{name = 'storage-tank', position = c, force = f, direction = d}
      if t.get_fluid_segment_id(1) == pipe.get_fluid_segment_id(1) and segs() == before then
        rcon.print('ok ' .. t.position.x .. ',' .. t.position.y) return
      end
      t.destroy()
    end
  end
end
pipe.destroy()
rcon.print('no spot joins the pipe alone')
"""


def lua_global_power(box):
    """The surface's global electric network with one energy interface far off, so every
    powered entity no pole reaches has power. -> JSON {dark, darks} still dark in ``box``."""
    return f"""
local s, f = game.get_surface('{SURFACE}'), '{FORCE}'
if not s.has_global_electric_network then s.create_global_electric_network() end
if #s.find_entities_filtered{{name = 'electric-energy-interface', position = {{-200.5, -200.5}}}} == 0 then
  s.request_to_generate_chunks({{-200, -200}}, 1)
  s.force_generate_chunk_requests()
  local e = s.create_entity{{name = 'electric-energy-interface', position = {{-200.5, -200.5}}, force = f}}
  e.power_production = {POWER} * 100
  e.electric_buffer_size = {POWER} * 100
end
local out = {{dark = 0, darks = {{}}}}
for _, e in pairs(s.find_entities_filtered{{area = {lua_area(box)}, force = f}}) do
  if e.prototype.electric_energy_source_prototype and e.type ~= 'electric-energy-interface'
      and not e.is_connected_to_electric_network() then
    out.dark = out.dark + 1
    if #out.darks < 5 then out.darks[#out.darks + 1] = e.name .. '@' .. math.floor(e.position.x) .. ',' .. math.floor(e.position.y) end
  end
end
rcon.print(helpers.table_to_json(out))
"""


def lua_recipe(name):
    return f"""
local r = prototypes.recipe[{lua_q(name)}]
local out = {{ingredients = {{}}, products = {{}}}}
for _, x in pairs(r.ingredients) do out.ingredients[#out.ingredients + 1] = {{x.name, x.amount}} end
for _, x in pairs(r.products) do
  local a = x.amount or ((x.amount_min + x.amount_max) / 2)
  out.products[#out.products + 1] = {{x.name, a * (x.probability or 1)}}
end
rcon.print(helpers.table_to_json(out))
"""


# -- the paste ------------------------------------------------------------------------------------
def lua_generate(box) -> str:
    """Generate (and chart for the force) exactly the chunks under ``box`` (first and last cells)
    and no others, so a paste in a lab region generates nothing outside it; prints how many of
    them are generated. The oracle's paste is always a forced one (X10), by decision: its world
    is its own lab surface with no ground until asked, and nothing of a player's stands there."""
    cx0, cy0, cx1, cy1 = box[0] // 32, box[1] // 32, box[2] // 32, box[3] // 32
    return f"""
local s = game.get_surface({lua_q(SURFACE)})
local n = 0
for cx = {cx0}, {cx1} do
  for cy = {cy0}, {cy1} do
    if not s.is_chunk_generated({{cx, cy}}) then s.request_to_generate_chunks({{cx * 32 + 16, cy * 32 + 16}}, 0) end
  end
end
s.force_generate_chunk_requests()
game.forces[{lua_q(FORCE)}].chart(s, {lua_area(box)})
for cx = {cx0}, {cx1} do
  for cy = {cy0}, {cy1} do
    if s.is_chunk_generated({{cx, cy}}) then n = n + 1 end
  end
end
rcon.print(n)
"""


#: the amount of each stand-in resource cell under a drill: far more than any test mines
STANDIN_AMOUNT = 10_000_000


def lua_ground(rows) -> str:
    """Paste resources: ``rows`` are ``(name, x, y, amount)``, one resource entity on each cell's
    centre; any resource already on a cell is replaced. Prints ``<pasted> <refused>``; a name the
    game has no resource of is refused."""
    flat = ",".join(f"{{{lua_q(n)},{int(x)},{int(y)},{int(a)}}}" for n, x, y, a in rows)
    return f"""
local s = game.get_surface({lua_q(SURFACE)})
local n, bad = 0, 0
for _, r in ipairs({{{flat}}}) do
  local p = prototypes.entity[r[1]]
  if p and p.type == 'resource' then
    local pos = {{r[2] + 0.5, r[3] + 0.5}}
    for _, old in pairs(s.find_entities_filtered{{type = 'resource', position = pos}}) do old.destroy() end
    if s.create_entity{{name = r[1], position = pos, amount = math.max(1, r[4])}} then n = n + 1 else bad = bad + 1 end
  else
    bad = bad + 1
  end
end
rcon.print(n .. ' ' .. bad)
"""


def lua_research_named(names) -> str:
    """Research each named technology with its prerequisites; ``fk_unknown`` lists names the
    game has no technology of (a local the setup's reply reads)."""
    return f"""
fk_unknown = {{}}
local function done(t)
  for _, p in pairs(t.prerequisites) do if not p.researched then done(p) end end
  t.researched = true
end
for _, n in pairs({lua_items(names)}) do
  local t = f.technologies[n]
  if t then done(t) else fk_unknown[#fk_unknown + 1] = n end
end
"""


def lua_research_for(packs) -> str:
    """Start the research whose unit takes exactly ``packs`` (else the one taking the fewest
    others besides them), the shortest unit among those (labs then consume fastest: the lab's
    ceiling), its prerequisites marked done; prints its name, or ``-``."""
    return f"""
local f = game.forces[{lua_q(FORCE)}]
local want = {{}}
for _, p in pairs({lua_items(packs)}) do want[p] = true end
local best, extra = nil, nil
for name, t in pairs(f.technologies) do
  if not t.researched and t.enabled and t.research_unit_ingredients then
    local has, n, more = 0, 0, 0
    for _, x in pairs(t.research_unit_ingredients) do
      n = n + 1
      if want[x.name] then has = has + 1 else more = more + 1 end
    end
    local all = 0
    for _ in pairs(want) do all = all + 1 end
    local e = t.research_unit_energy
    if has == all and n > 0 and (extra == nil or more < extra or (more == extra and
        (e < best.research_unit_energy or (e == best.research_unit_energy and name < best.name)))) then
      best, extra = t, more
    end
  end
end
if not best then rcon.print('-') return end
local function done(t)
  for _, p in pairs(t.prerequisites) do if not p.researched then done(p) p.researched = true end end
end
done(best)
f.cancel_current_research()
f.add_research(best.name)
storage.fk_research = best.name
rcon.print(best.name)
"""


def lua_consumed(items) -> str:
    """{item: count} the oracle force has consumed of each item (production statistics)."""
    return f"""
local st = game.forces[{lua_q(FORCE)}].get_item_production_statistics({lua_q(SURFACE)})
local out = {{}}
for _, n in pairs({lua_items(items)}) do out[n] = st.get_output_count(n) end
rcon.print(helpers.table_to_json(out))
"""


def lua_paste(bp: str, at) -> str:
    """Build the blueprint string ``bp`` as ghosts, its centre at game position ``at``; prints how
    many ghosts."""
    return f"""
local s = game.get_surface({lua_q(SURFACE)})
local inv = game.create_inventory(1)
inv.insert{{name = 'blueprint'}}
local stack = inv[1]
local r = stack.import_stack({lua_q(bp)})
if r ~= 0 then inv.destroy() rcon.print('import failed ' .. r) return end
local built = stack.build_blueprint{{surface = s, force = {lua_q(FORCE)}, position = {{{at[0]},{at[1]}}},
  build_mode = defines.build_mode.superforced, skip_fog_of_war = false}}
inv.destroy()
rcon.print(#built)
"""


def lua_revive(box) -> str:
    """Revive every ghost in ``box``; prints ``<revived> <failed>``."""
    return f"""
local s = game.get_surface({lua_q(SURFACE)})
local n, failed = 0, 0
for _, g in pairs(s.find_entities_filtered{{area = {lua_area(box)}, type = 'entity-ghost'}}) do
  if g.valid then
    local _, e = g.revive()
    if e then n = n + 1 else failed = failed + 1 end
  end
end
rcon.print(n .. ' ' .. failed)
"""


# -- the stand-ins at a belt end --------------------------------------------------------------------
_TOP = """local function top(names) for _, n in ipairs(names) do if prototypes.entity[n] then return n end end end
local bn = top{'turbo-transport-belt', 'express-transport-belt', 'fast-transport-belt', 'transport-belt'}
local ln = top{'turbo-loader', 'express-loader', 'fast-loader', 'loader'}"""


def lua_revive_trains() -> str:
    """Build the ghosts of trains with the fuel they ask for, and let them drive -> the ghosts left."""
    return f"""local s, t = game.get_surface({lua_q(SURFACE)}), nil
for _, g in pairs(s.find_entities_filtered{{type = 'entity-ghost', ghost_type = {{'locomotive', 'cargo-wagon', 'fluid-wagon'}}}}) do
  local plan = g.insert_plan
  local _, e, proxy = g.revive{{return_item_request_proxy = true}}
  if e then
    for _, p in pairs(plan or {{}}) do for _, at in pairs(p.items.in_inventory or {{}}) do
      e.insert{{name = type(p.id.name) == 'string' and p.id.name or p.id.name.name, count = at.count or 1}} end end
    if proxy and proxy.valid then proxy.destroy() end
    t = e.train
  end
end
if t then t.manual_mode = false end
rcon.print(s.count_entities_filtered{{type = 'entity-ghost', ghost_type = {{'locomotive', 'cargo-wagon', 'fluid-wagon'}}}})"""


def lua_stand_chest_loader(catalog, chest: Unit, loader: Unit, ltype: str) -> str:
    """A steel chest and a loader of ``ltype`` (``input`` or ``output``) on it, the fastest
    loader the game has; prints ``<chest unit> <loader name> <the loader's container unit or 0>``."""
    return f"""
local s, f = game.get_surface({lua_q(SURFACE)}), {lua_q(FORCE)}
{_TOP}
local c = s.create_entity{{name = 'steel-chest', position = {pos(catalog, chest)}, force = f}}
if not c then rcon.print('no chest') return end
local l = s.create_entity{{name = ln, position = {pos(catalog, loader)}, force = f,
                          direction = defines.direction.{DEFINES[loader.d]}, type = '{ltype}'}}
if not l then c.destroy() rcon.print('no loader') return end
l.update_connections()
rcon.print(c.unit_number .. ' ' .. l.name .. ' ' .. (l.loader_container == c and c.unit_number or 0))
"""


def lua_stand_lane(catalog, belt: Unit, chest: Unit, line: int, items) -> str:
    """A lane's feed: the port's belt (made once, the fastest the game has), a steel chest in
    line behind it, and the feed registered for the scenario's ``on_tick`` (``storage.fk_lanes``):
    the chest's ``items`` go onto transport line ``line`` (1 the left lane looking downstream, 2
    the right) as fast as it has room. Prints ``ok`` or why not."""
    # TEST: O2 two lane-fed ports one cell apart each stand their feed, and each lane gets only its items
    return f"""
local s, f = game.get_surface({lua_q(SURFACE)}), {lua_q(FORCE)}
{_TOP}
local b = s.find_entities_filtered{{position = {pos(catalog, belt)}, type = 'transport-belt'}}[1]
if not b then
  b = s.create_entity{{name = bn, position = {pos(catalog, belt)}, force = f,
                      direction = defines.direction.{DEFINES[belt.d]}}}
end
if not b then rcon.print('no room for the belt') return end
local c = s.create_entity{{name = 'steel-chest', position = {pos(catalog, chest)}, force = f}}
if not c then rcon.print('no room for the chest') return end
storage.fk_lanes = storage.fk_lanes or {{}}
table.insert(storage.fk_lanes, {{belt = b, line = {int(line)}, chest = c, items = {lua_items(items)}, k = 0}})
rcon.print('ok')
"""


def pos(catalog, u: Unit) -> str:
    """A Unit -> its game position as a Lua table ``{x, y}``."""
    x, y = game_pos(catalog, u.name, u.cell, u.d)
    return f"{{{x}, {y}}}"


def origin_on(catalog, name, d, occupied):
    """The origin cell at which ``name`` facing ``d`` occupies exactly the cells ``occupied``."""
    occupied = set(occupied)
    for c in sorted(occupied):
        if catalog.cells(name, c, d) == occupied:
            return c
    raise ValueError(f"a {name} facing {d} does not occupy {sorted(occupied)}")


def _add(c, s, k=1):
    return (c[0] + s[0] * k, c[1] + s[1] * k)


def _dir_of(step):
    return next(d for d, s in STEP.items() if s == step)


def end_plan(catalog, cell, side, role, lane=None, belt="transport-belt") -> dict:
    """The stand-in at the edge (``cell``, ``side``) of a layout, the side facing out (G13).

    ``role``: ``driver`` (items come in over the edge) or ``consumer`` (items go out over it).
    ``lane`` ``L`` or ``R`` (a driver only): the items go on that lane alone: a belt on the
    outside cell and a chest in line behind it (the left lane's one cell further out, the
    right's two), fed by the scenario's lane feed. -> {``tiles``: every cell the stand-in occupies,
    ``chest``: its Unit, ``loader``: its Unit or None, ``ltype``, ``belt``: a Unit or None,
    ``line``: the transport line a lane feed fills, ``d``: the flow's direction}. Every cell the
    stand-in needs lies straight out from the port: the outside cell and the two after it."""
    # TEST: O2 end_plan's tiles lie on the port's own axis for every role and lane
    out = side_step(side)
    a = _add(cell, out)
    if role == "consumer" or lane is None:
        d = _dir_of(out) if role == "consumer" else _dir_of((-out[0], -out[1]))
        b, c = _add(a, out), _add(a, out, 2)
        loader = Unit("loader", origin_on(catalog, "loader", d, (a, b)), d)
        return {"tiles": (a, b, c), "chest": Unit("steel-chest", c), "loader": loader,
                "ltype": "input" if role == "consumer" else "output", "belt": None, "d": d}
    if lane not in ("L", "R"):
        raise ValueError(f"lane {lane!r}: L or R")
    d = _dir_of((-out[0], -out[1]))
    chest = _add(a, out, 1 if lane == "L" else 2)
    return {"tiles": (a, chest), "chest": Unit("steel-chest", chest), "loader": None,
            "ltype": None, "belt": Unit(belt, a, d), "line": 1 if lane == "L" else 2, "d": d}
