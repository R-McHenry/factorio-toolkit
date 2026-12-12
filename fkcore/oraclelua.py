"""fkcore.oraclelua: the oracle's Lua mode: a design run with its nets carried by script.

    from fkcore import oracle, oraclelua
    with oracle.Oracle(name="x") as o:
        m = oraclelua.run(o, flat, asks={"bay/out_a": 1.8})     # -> Result

The design's machines, chests, modules and beacons stand in the oracle with no belt, pipe or
inserter between them. Every ``EVERY`` ticks the script moves each net's items from its
sources to its destinations: whatever a source holds goes into the destinations, in turn, until
they take no more; what does not fit stays at the source. Nothing else limits a move: no rate,
no share. A destination's buffer is the backpressure (a machine whose output fills stops, one
whose input is full takes nothing), and it is small: a machine is filled to one craft of the
ingredient and what it crafts until the next move, at its speed in the game; a chest that items pass through holds ``CHEST``.
A machine's output is as small: one that holds more than two crafts of a product and what it
makes until the next move stands still (``disabled_by_script``) until a move has taken it down.
A deep buffer reaches the same state far later: chain-pmchain, its inputs filled to whole
stacks, was still filling after an hour of game time at 0.683/s of 0.75, and chain-rfchain's
gear makers, filling their output slots, kept iron from the pipe makers beside them (0.783/s
of 0.85). So the factory settles
at what its machines make with every route carrying all that is asked of it: the figure a routed
layout is measured against.

**Power.** The surface gets its global electric network and one energy interface, so every
machine has free power whether or not the design has a pole.

**Ends.** Nets joined by a port are one group for each item (a port passes on what reaches it).
So are the nets that end on one piece made only of belts (a balancer): it does not stand, and
what goes into it is moved straight to what its outputs feed.
A group's sources are the machines and chests that drive its nets, its destinations the ones
that consume. A source of the design (a chest or machine the netlist marks ``source``, an
in-port with a stated rate, a chest no net fills) supplies freely; a sink of the design (marked
``sink``, an out-port with a stated rate, a chest no net empties) takes what is left after the
destinations, at most its ask in ``asks``, by its name or its instance's, and nothing where
it has none (an intermittent connection); ``cap=False``: everything. Fuel goes into a burner's fuel inventory. A port with no rate that nothing feeds or follows (a
stack's chain end) is no end. An end the script cannot move for (a drill, a pump) is listed in
``Result.left_out``.

**Got.** A sink's row is what the script put into it over the counted ticks; a source's what it
gave; a machine's ``products_finished`` over the window times its recipe's products, summed per
recipe (``Result.made``), with how many machines ran it.

Nothing is registered in the game: the groups are a table in the scenario's ``storage`` and each
move is one call. All the Lua is in this module.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from . import expand, oracle

__all__ = ["run", "groups", "Result", "Group"]

#: what a free supply offers a destination in one move (a buffer takes what fits)
PLENTY = 1_000_000
#: ticks between moves. bay-purbay's packs (2.1.27) read 3.500/s at 120, 3.533 at 30 and 3.567
#: at 10, against 3.571 at full speed: a long gap lets a fast machine wait on its next move
EVERY = 10
#: what a lab holds of a pack, a burner of a fuel, and a machine whose recipe is not yet known
#: of an item
FEW = 5
#: what a chest items pass through holds (a net fills it, another empties it): chain-puchain's
#: makers ran at 2.79/s into theirs, left to take all, against the 2.25/s taken from it
CHEST = 50


@dataclass
class Group:
    """One item over the nets a port joins."""
    item: str
    fluid: bool
    nets: list
    src: list = field(default_factory=list)        # entity keys that give
    dst: list = field(default_factory=list)        # entity keys that take
    supply: list = field(default_factory=list)     # connection names that supply freely
    sink: list = field(default_factory=list)       # connection names that take the rest


@dataclass
class Result:
    rows: list                 # [oracle.Row] of the sinks and supplies
    made: dict                 # {recipe: {"machines": n, "ran": n, "products": {item: /s}}}
    left_out: list             # [(connection, why)]
    windows: int
    settled: bool | None
    ticks: int
    version: str
    groups: int

    def got(self):
        return {(r.connection, r.item): r.got for r in self.rows}


def groups(flat, cat, entities):
    """The Groups of ``flat`` over the entity keys ``entities``, and the ends left out."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def belt(key):
        """An end on a belt of a piece that is only belts (a balancer): items pass over it."""
        m = flat.machines.get(key)
        return m is not None and key not in flat.ports and cat.kind(m.prototype) in oracle.BELT_TYPES

    drives, driven = set(), set()
    for name, net in flat.nets.items():
        for key, item in net.drivers:
            drives.add(key)
        for key, item in net.consumers:
            driven.add(key)
    for name, net in flat.nets.items():
        for key, item in list(net.drivers) + list(net.consumers):
            if not item:
                continue
            find((name, item))
            if key in flat.ports:
                parent[find((name, item))] = find(("port", key, item))
            elif belt(key):
                parent[find((name, item))] = find(("belts", flat.machines[key].inst, item))

    def entity(key):
        if key in entities:
            return key
        own = [k for k in entities if k.startswith(key + "/")]
        return own[0] if len(own) == 1 else None

    out, left = {}, []
    for name, net in flat.nets.items():
        for role, ends in (("driver", net.drivers), ("consumer", net.consumers)):
            for key, item in ends:
                if not item or belt(key):
                    continue
                root = find((name, item))
                g = out.get(root)
                if g is None:
                    g = out[root] = Group(item, bool(cat.is_fluid(item)), [])
                if name not in g.nets:
                    g.nets.append(name)
                port = flat.ports.get(key)
                if port is not None:
                    rated = getattr(port, "rate", None) is not None
                    if role == "driver" and key not in driven and rated:
                        g.supply.append(key)
                    elif role == "consumer" and key not in drives and rated:
                        g.sink.append(key)
                    continue
                m = flat.machines.get(key)
                chest = m is not None and cat.kind(m.prototype) in oracle.CHEST_TYPES
                # a chest a net fills and another empties (a buffer) is a place items pass through
                if m is not None and role == "driver" and key not in driven and (
                        m.source or chest):
                    g.supply.append(key)
                    continue
                if m is not None and role == "consumer" and key not in drives and (
                        m.sink or chest):
                    g.sink.append(key)
                    continue
                ent = entity(key)
                if ent is None:
                    left.append((key, f"no entity stands for it ({role} of {name})"))
                    continue
                side = g.src if role == "driver" else g.dst
                if ent not in side:
                    side.append(ent)
    return [g for g in out.values() if g.src or g.dst or g.supply or g.sink], left


def run(o, flat, asks=None, ticks=3600, cap=True, settle_tol=0.01, settle_n=3, settle_max=None,
        at=(0, 0), layout=None, every=EVERY, trace=None):
    """Stand ``flat``'s design in oracle ``o`` (``layout``: its entities, else the design
    expanded; route entities, keys under ``~``, are dropped), carry its nets by script and
    measure. Windows of ``ticks`` run until the sinks' figures of the last
    ``settle_n`` windows are within ``settle_tol`` of the ``settle_n`` before (or one item) and
    the machines' inputs have stopped filling (an input still filling reads steady and low:
    chain-pmchain read 0.672/s of 0.75 that way; an output slot still filling behind a capped
    sink does not hold the measure back, and its maker's figure reads a little high till it
    is full), or
    ``settle_max`` ticks have run; a move every ``every`` ticks. -> Result, the mean of the
    last ``settle_n`` windows."""
    cat = o.cat
    lay = layout if layout is not None else expand.expand_factory(flat, cat)[0]
    for k in [k for k in lay.entities if k.startswith("~")]:
        del lay.entities[k]
    for r in list(lay.rows()):                    # a piece of belts (a balancer) does not stand
        if cat.kind(r[1]) in oracle.BELT_TYPES and r[0] in lay.entities:
            del lay.entities[r[0]]
    got = o._lua(_LUA_POWER.replace("__SURFACE__", oracle.SURFACE).replace("__FORCE__", oracle.FORCE)
                 .replace("__POWER__", str(oracle.POWER)))
    if got != "ok":
        raise oracle.OracleError(f"the Lua mode's power: {got}")
    things = {}
    if lay.entities:                              # a design of ports and belts alone has none
        p = o.place(lay, at=at, flat=flat)
        if p.dark:
            raise oracle.OracleError(f"{p.name}: {p.dark} powered entities have no power")
        things = {t.key: t for t in p.things}
    grps, left = groups(flat, cat, things)
    asks = asks or {}

    def ref(key):
        t = things[key]
        x, y = oracle._game(cat, t.name, t.cell, t.d)
        return f"{{{oracle._lua_q(t.name)},{x},{y}}}"

    sinks, supplies, rows_lua = [], [], []
    for g in grps:
        si = []
        for name in g.sink:
            sinks.append((name, g.item))
            si.append(len(sinks))
        su = 0
        if g.supply:
            supplies.append((g.supply[0], g.item))
            su = len(supplies)
        rows_lua.append("{" + f"{oracle._lua_q(g.item)},{1 if g.fluid else 0},"
                        f"{{{','.join(ref(k) for k in g.src)}}},"
                        f"{{{','.join(ref(k) for k in g.dst)}}},{su},"
                        f"{{{','.join(map(str, si))}}}" + "}")
    machines = [k for k, t in things.items()
                if cat.kind(t.name) in ("assembling-machine", "furnace", "rocket-silo")]
    for i in range(0, max(len(rows_lua), 1), 60):
        got = o._lua(_LUA_SETUP.replace("__ROWS__", ",".join(rows_lua[i:i + 60]))
                     .replace("__FIRST__", "1" if i == 0 else "0")
                     .replace("__SURFACE__", oracle.SURFACE))
        if got != "ok":
            raise oracle.OracleError(f"{flat.name}: the Lua mode's groups: {got}")
    for i in range(0, len(machines), 200):
        got = o._lua(_LUA_MACHINES.replace("__ROWS__", ",".join(ref(k) for k in machines[i:i + 200]))
                     .replace("__FIRST__", "1" if i == 0 else "0")
                     .replace("__SURFACE__", oracle.SURFACE))
        if got != "ok":
            raise oracle.OracleError(f"{flat.name}: the Lua mode's machines: {got}")
    def ask(name):
        return asks.get(name, asks.get(name.rsplit("/", 1)[0]))
    # a sink with no ask is an intermittent connection: owed no rate, it takes nothing
    caps = [(ask(name) or 0.0) if cap else None for name, _item in sinks]
    allow = [0.0] * len(sinks)
    recipes = {}

    def move(dt):
        for i, c in enumerate(caps):
            if c is not None:
                allow[i] = min(allow[i], 1.0) + c * dt / 60.0
        al = ",".join("-1" if c is None else repr(allow[i]) for i, c in enumerate(caps))
        got = json.loads(o._lua(_LUA_MOVE.replace("__ALLOW__", al).replace("__PLENTY__", str(PLENTY))
                              .replace("__EVERY__", str(int(every))).replace("__FEW__", str(FEW))
                              .replace("__CHEST__", str(CHEST))))
        took = _list(got.get("sink"), len(sinks))
        for i, n in enumerate(took):
            if caps[i] is not None:
                allow[i] -= n
        return took, _list(got.get("supply"), len(supplies))

    def read():
        got = json.loads(o._lua(_LUA_READ))
        m = got.get("m")
        return (m if isinstance(m, list) else []), float(got.get("held") or 0)

    def window():
        took = [0.0] * len(sinks)
        gave = [0.0] * len(supplies)
        before, held0 = read()
        now = o.tick()
        left_ticks = ticks
        while left_ticks > 0:
            n = min(every, left_ticks)
            o._run(n, now)
            now += n
            left_ticks -= n
            t, s = move(n)
            took = [a + b for a, b in zip(took, t)]
            gave = [a + b for a, b in zip(gave, s)]
        after, held1 = read()
        secs = ticks / 60.0
        fill.append((held1 - held0, sum(gave)))
        made = {}
        for b, a in zip(before, after):
            rec = a[1] or b[1]
            if not rec:
                continue
            if rec not in recipes:
                recipes[rec] = json.loads(o._lua(oracle._lua_recipe(rec)))
            sets = a[0] - b[0]
            d = made.setdefault(rec, {"machines": 0, "ran": 0, "products": {}})
            d["machines"] += 1
            d["ran"] += 1 if sets > 0 else 0
            for it, amount in recipes[rec]["products"]:
                d["products"][it] = d["products"].get(it, 0.0) + sets * amount / secs
        return [x / secs for x in took], [x / secs for x in gave], made

    fill = []                  # per window: what the machines' buffers gained, what was supplied
    move(0)
    limit = int(settle_max) if settle_max else max(10 * ticks, 216000)
    k = max(1, int(settle_n))
    floor = 60.0 / (k * ticks)
    wins, t0 = [], o.tick()
    settled = False
    while True:
        wins.append(window())
        if trace is not None:
            trace.append((fill[-1], _flat(wins[-1])))
        if len(wins) >= 2 * k:
            a, b = _mean(wins[-2 * k:-k]), _mean(wins[-k:])
            if all(abs(x - y) <= max(settle_tol * max(abs(x), abs(y)), floor)
                   for x, y in zip(_steady(a), _steady(b))) \
                    and abs(sum(f[0] for f in fill[-k:])) <= max(
                        settle_tol * sum(f[1] for f in fill[-k:]), k):
                settled = True
                break
        if o.tick() - t0 + ticks > limit:
            break
    took, gave, made = _mean(wins[-k:])
    rows = [oracle.Row(name, item, ask(name), took[i], took[i] > 0)
            for i, (name, item) in enumerate(sinks)]
    rows += [oracle.Row(name, item, None, gave[i], None) for i, (name, item) in enumerate(supplies)]
    return Result(rows, made, left, len(wins), settled, ticks * min(k, len(wins)), o.version,
                  len(grps))


def _list(v, n):
    """A Lua array that came back as a list, or as {} when it was empty."""
    return [float(x) for x in v] if isinstance(v, list) else [0.0] * n


def _mean(ws):
    n = len(ws)
    took = [sum(w[0][i] for w in ws) / n for i in range(len(ws[0][0]))]
    gave = [sum(w[1][i] for w in ws) / n for i in range(len(ws[0][1]))]
    made = {}
    for w in ws:
        for rec, d in w[2].items():
            m = made.setdefault(rec, {"machines": d["machines"], "ran": 0, "products": {}})
            m["ran"] = max(m["ran"], d["ran"])
            for it, v in d["products"].items():
                m["products"][it] = m["products"].get(it, 0.0) + v / n
    return took, gave, made


def _steady(w):
    """The figures the settle test reads: the sinks', else (a design with none) the recipes'. A
    recipe's figure steps by whole crafts (chain-pmchain's modules read 0.73 to 0.78/s window
    to window at a steady 0.75), so it never holds a design with sinks back."""
    return list(w[0]) or _flat(w)


def _flat(w):
    took, _gave, made = w
    return list(took) + [v for rec in sorted(made) for _it, v in sorted(made[rec]["products"].items())]


# -- the Lua ---------------------------------------------------------------------------------------
#: free power everywhere: the surface's global electric network and one energy interface on it,
#: so a design with no pole of its own runs
_LUA_POWER = """
local s = game.get_surface('__SURFACE__')
local ok, err = pcall(function()
  if not s.has_global_electric_network then s.create_global_electric_network() end
  if #s.find_entities_filtered{name = 'electric-energy-interface', position = {-200.5, -200.5}} == 0 then
    s.request_to_generate_chunks({-200, -200}, 1)
    s.force_generate_chunk_requests()
    local e = s.create_entity{name = 'electric-energy-interface', position = {-200.5, -200.5},
                              force = '__FORCE__'}
    e.power_production = __POWER__ * 100
    e.electric_buffer_size = __POWER__ * 100
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

#: the groups, kept in the scenario's storage: {item, fluid, {src}, {dst}, supply index, {sink
#: indexes}, turn}
_LUA_SETUP = """
local s = game.get_surface('__SURFACE__')
if __FIRST__ == 1 then storage.fkm = {groups = {}, machines = {}} end
local function find(r)
  local e = s.find_entity(r[1], {r[2], r[3]})
  if not e then error('no ' .. r[1] .. ' at ' .. r[2] .. ',' .. r[3]) end
  return e
end
local ok, err = pcall(function()
  for _, g in pairs({__ROWS__}) do
    local src, dst = {}, {}
    for i, r in pairs(g[3]) do src[i] = find(r) end
    for i, r in pairs(g[4]) do dst[i] = find(r) end
    table.insert(storage.fkm.groups, {item = g[1], fluid = g[2] == 1, src = src, dst = dst,
                                      supply = g[5], sink = g[6], turn = 0})
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

_LUA_MACHINES = """
local s = game.get_surface('__SURFACE__')
if __FIRST__ == 1 then storage.fkm.machines = {} end
local ok, err = pcall(function()
  for _, r in pairs({__ROWS__}) do
    local e = s.find_entity(r[1], {r[2], r[3]})
    if not e then error('no ' .. r[1] .. ' at ' .. r[2] .. ',' .. r[3]) end
    table.insert(storage.fkm.machines, e)
  end
end)
rcon.print(ok and 'ok' or tostring(err))
"""

#: one move of every group. A destination takes into the inventory its kind is fed through; a
#: source gives from the one its kind is emptied from. -> {sink = {n}, supply = {n}}
_LUA_MOVE = """
local allow = {__ALLOW__}
local sunk, gave = {}, {}
for i = 1, #allow do sunk[i] = 0 end
local inv = defines.inventory
local function into(e)
  local t = e.type
  if t == 'lab' then return e.get_inventory(inv.lab_input) end
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then
    return e.get_inventory(inv.chest)
  end
  return e.get_inventory(inv.crafter_input)
end
local function outof(e)
  local t = e.type
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then
    return e.get_inventory(inv.chest)
  end
  return e.get_output_inventory()
end
local function cap(d, item)
  local t = d.type
  if t == 'container' or t == 'logistic-container' or t == 'infinity-container' then return __CHEST__ end
  if t == 'lab' then return __FEW__ end
  if t ~= 'assembling-machine' and t ~= 'furnace' and t ~= 'rocket-silo' then return false end
  local r = d.get_recipe()
  if not r then return nil end
  for _, x in pairs(r.ingredients) do
    if x.name == item then
      local crafts = __EVERY__ * d.crafting_speed / (r.energy * 60)
      return x.amount * (1 + math.ceil(crafts))
    end
  end
  return nil
end
local function full(e, item)
  local t = e.type
  if t ~= 'assembling-machine' and t ~= 'furnace' and t ~= 'rocket-silo' then return nil end
  local r = e.get_recipe()
  if not r then return nil end
  for _, x in pairs(r.products) do
    if x.name == item then
      local crafts = __EVERY__ * e.crafting_speed / (r.energy * 60)
      return (x.amount or x.amount_max) * (2 + math.ceil(crafts))
    end
  end
  return nil
end
local seen, over = {}, {}
for _, g in pairs(storage.fkm.groups) do
  local nd = #g.dst
  g.cap = g.cap or {}
  g.turn = g.turn + 1
  local function give(have)
    local left = have
    for k = 1, nd do
      if left <= 0 then break end
      local ix = (k + g.turn - 2) % nd + 1
      local d = g.dst[ix]
      local put = 0
      local room = left
      local c = g.cap[ix]
      if not c then c = cap(d, g.item) g.cap[ix] = c end
      if c == nil then c = __FEW__ end
      if g.fluid then
        if c then room = math.min(left, c - d.get_fluid_count(g.item)) end
        if room > 0 then put = d.insert_fluid({name = g.item, amount = room}) end
      else
        local di = into(d)
        if di then
          if c then room = math.min(left, c - di.get_item_count(g.item)) end
          if room > 0 then put = di.insert({name = g.item, count = room}) end
        end
        if put == 0 and d.burner then
          local fi = d.get_fuel_inventory()
          if fi and fi.get_item_count(g.item) < __FEW__ then
            put = fi.insert({name = g.item, count = math.min(left, __FEW__)})
          end
        end
      end
      left = left - put
    end
    return have - left
  end
  -- the machines' and chests' own items first; a free supply then fills what room is left
  local ns = #g.src
  for k = 1, ns do
    local e = g.src[(k + g.turn - 2) % ns + 1]
    local have
    local si = nil
    if g.fluid then have = e.get_fluid_count(g.item)
    else si = outof(e) have = si and si.get_item_count(g.item) or 0 end
    if have > 0 then
      local moved = 0
      if nd > 0 then moved = give(have) end
      local left = have - moved
      for _, ix in pairs(g.sink) do
        if left <= 0 then break end
        local n = left
        if allow[ix] >= 0 then
          n = math.min(n, g.fluid and allow[ix] or math.floor(allow[ix]))
          allow[ix] = allow[ix] - n
        end
        sunk[ix] = sunk[ix] + n
        moved = moved + n
        left = left - n
      end
      if moved > 0 then
        if g.fluid then e.remove_fluid({name = g.item, amount = moved})
        else si.remove({name = g.item, count = moved}) end
      end
      local u = e.unit_number
      seen[u] = e
      if left > (full(e, g.item) or left) then over[u] = true end
    end
  end
  if g.supply > 0 then
    local n = 0
    if nd > 0 then n = give(__PLENTY__) end
    gave[g.supply] = (gave[g.supply] or 0) + n
    if #g.src == 0 then
      for _, si in pairs(g.sink) do
        if allow[si] >= 0 then
          local n2 = math.floor(allow[si]) sunk[si] = sunk[si] + n2 allow[si] = allow[si] - n2
        end
      end
    end
  end
end
for u, e in pairs(seen) do e.disabled_by_script = over[u] or false end
rcon.print(helpers.table_to_json({sink = sunk, supply = gave}))
"""

#: every crafting machine's {products_finished, recipe}
_LUA_READ = """
local out = {}
local held = 0
for i, e in pairs(storage.fkm.machines) do
  local r = e.get_recipe()
  out[i] = {e.products_finished, r and r.name or false}
  local v = e.get_inventory(defines.inventory.crafter_input)
  if v then held = held + v.get_item_count() end
end
rcon.print(helpers.table_to_json({m = out, held = held}))
"""
