"""Waves of biters against a layout, in the oracle (O10): does it hold, and what does each wave take from it.

The layout is pasted in a bare world, on a strip of land as wide as it is with the void on both sides, so that nothing walks round it.
Six assembling machines stand behind it as the base. Each wave is drawn from the game's own table of what nests send at an
evolution, gathers out of the turrets' reach and attacks as one of the game's groups does. Deaths are written down by the
scenario at the tick they happen (``storage.fk_waves``), never sampled.
"""
from __future__ import annotations

# TEST: O10 tests/test_oracle_waves.py what is refused, how a run is read; live: the examples of examples/defence

import json
from dataclasses import dataclass

from ..design.model import DRIVER
from ..facts.quality import base
from ..report import Finding, Misuse, Result
from . import standin as S
from .oracle import Oracle

SECOND = 60
GROUP = 200                 # the most the game puts in one group (map settings: max_unit_group_size)
BEHIND = 20                 # tiles from the layout's back to the base
BASE = "assembling-machine-1"
FULL = 10                   # magazines an inserter keeps in a turret
SIDES = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}


@dataclass(frozen=True)
class Wave:
    """One wave and what it took."""
    size: int
    mix: tuple = ()                 # ((unit, how many), ...)
    killed: int = 0
    held: bool = False              # every enemy dead in the time, and nothing of the base lost
    seconds: float = 0.0            # from its start to its last death; of one that came through, to the end of the run
    lost: tuple = ()                # ((entity, how many), ...) of the layout
    base: int = 0                   # machines of the base that fell
    hurt: float = 0.0               # hit points the layout stands below full, after it
    ammo: tuple = ()                # ((item, how many), ...) put into turrets by hand
    fluid: float = 0.0              # units put into turrets by hand
    energy: float = 0.0             # MJ drawn, all consumers of the layout
    robots: int = 0                 # construction robots that fell, in it and in the rest after it
    missing: tuple = ()             # ((entity, how many), ...) of the layout that do not stand after the rest


@dataclass(frozen=True)
class WaveRun(Result):
    """What waves did to a layout (O10)."""
    held: bool = False              # every wave
    waves: tuple = ()               # Wave, in the order they came
    lost: tuple = ()                # ((entity, (x, y), wave, seconds into it), ...), in the order they fell
    game_version: str = ""


def strip(box, side, distance, behind=BEHIND):
    """Where things are, in cells, for a layout of cells ``box`` attacked from ``side``. -> (land: the box of cells that stays,
    base: the cell in the middle of the base, start: the cell a wave gathers round, across: tiles from side to side)."""
    x0, y0, x1, y1 = box
    dx, dy = SIDES[side]
    mx, my = (x0 + x1 + 1) // 2, (y0 + y1 + 1) // 2
    far, back = distance + 30, behind + 12
    if dy:
        land = (x0, y0 - (far if dy < 0 else back), x1, y1 + (far if dy > 0 else back))
        front, rear = (y0, y1) if dy < 0 else (y1, y0)
        return land, (mx, rear - dy * behind), (mx, front + dy * distance), x1 - x0 + 1
    land = (x0 - (far if dx < 0 else back), y0, x1 + (far if dx > 0 else back), y1)
    front, rear = (x0, x1) if dx < 0 else (x1, x0)
    return land, (rear - dx * behind, my), (front + dx * distance, my), y1 - y0 + 1


def _lua_world(land, at, across, vertical, closed, evolution) -> str:
    """The surface made hostile, the land cut to a strip, and the base."""
    x0, y0, x1, y1 = land
    return f"""local s, f = game.get_surface('oracle'), game.forces['oracle']
s.peaceful_mode = false s.no_enemies_mode = false
game.forces.enemy.set_evolution_factor({evolution}, s)
local mine = {{}} for _, e in pairs(storage.fk_mine) do if e.valid then mine[e.unit_number or 0] = true end end
for _, e in pairs(s.find_entities_filtered{{force = f}}) do if not mine[e.unit_number or 0] then e.destructible = false end end
if {str(closed).lower()} then local v = {{}}
  for x = {x0 - 12}, {x1 + 12} do for y = {y0 - 12}, {y1 + 12} do
    if (x < {x0} or x > {x1} or y < {y0} or y > {y1}) and s.count_entities_filtered{{area = {{{{x + 0.1, y + 0.1}}, {{x + 0.9, y + 0.9}}}}, limit = 1}} == 0 then
      v[#v + 1] = {{name = 'out-of-map', position = {{x, y}}}} end end end
  s.set_tiles(v, false) end
local w = {{base = {{}}, at = {{{at[0]}, {at[1]}}}, ammo = {{}}, fluid = 0, stray = {{}}}}
for i = 0, 5 do local o = (i - 2.5) * {max(4.0, across / 6.5):.3f}
  local p = {f"{{{at[0]} + o, {at[1]}}}" if vertical else f"{{{at[0]}, {at[1]} + o}}"}
  p = s.find_non_colliding_position('{BASE}', p, 12, 1)
  w.base[#w.base + 1] = p and s.create_entity{{name = '{BASE}', position = p, force = f}} end
storage.fk_wave = w rcon.print(#w.base)"""


#: the layout's own entities, remembered before anything else is put down
_LUA_MINE = """storage.fk_mine = {} local s = game.get_surface('oracle')
for _, t in ipairs(helpers.json_to_table(%s)) do local e = s.find_entity(t[1], {t[2], t[3]})
  if e then storage.fk_mine[#storage.fk_mine + 1] = e end end rcon.print(#storage.fk_mine)"""

#: robots in every roboport, the stock in every logistic chest, a ghost for what falls
_LUA_ROBOTS = """local a = helpers.json_to_table(%s) local s, f = game.get_surface('oracle'), game.forces['oracle'] local ports, chests = 0, 0
f.create_ghost_on_entity_death = true storage.fk_places = {}
for i, e in pairs(storage.fk_mine) do storage.fk_places[i] = {e.name, e.position}
  if e.type == 'roboport' then ports = ports + 1 e.insert{name = 'construction-robot', count = a.robots}
  elseif e.type == 'logistic-container' then chests = chests + 1 for item, n in pairs(a.stock) do e.insert{name = item, count = n} end end end
rcon.print(ports .. ' ' .. chests)"""

#: what the right side of a power switch feeds lives by the switch
_LUA_SWITCHES = """local s, n = game.get_surface('oracle'), 0
for _, w in pairs(s.find_entities_filtered{type = 'power-switch'}) do
  local c = w.get_wire_connector(defines.wire_connector_id.power_switch_right_copper, false) local id
  for _, x in pairs(c and c.connections or {}) do id = x.target.owner.electric_network_id end
  for _, e in pairs(s.find_entities_filtered{type = 'electric-energy-interface'}) do
    if id and e.electric_network_id == id then e.destroy() n = n + 1 end end end rcon.print(n)"""

#: what robots put back is the layout's again
_LUA_AGAIN = """if storage.fk_places then local s = game.get_surface('oracle')
  for i, p in pairs(storage.fk_places) do if not storage.fk_mine[i] or not storage.fk_mine[i].valid then storage.fk_mine[i] = s.find_entity(p[1], p[2]) end end end
"""
_LUA_MISSING = _LUA_AGAIN + """local s = game.get_surface('oracle') local out, bots = {}, 0
for i, p in pairs(storage.fk_places) do if not storage.fk_mine[i] then out[p[1]] = (out[p[1]] or 0) + 1 end end
for _, l in pairs(storage.fk_waves[s.index].lost) do if l[1] == 'construction-robot' then bots = bots + 1 end end
rcon.print(helpers.table_to_json{missing = out, robots = bots})"""

#: turrets by hand, as an inserter or a pipe keeps them: ``ammo`` {turret: item}, ``fluid`` the name or ''
_LUA_FEED = """local ammo, fluid = helpers.json_to_table(%s), %s local w, dry = storage.fk_wave, 0
for _, t in pairs(storage.fk_mine) do if t.valid then
  if t.type == 'ammo-turret' or t.type == 'artillery-turret' then
    local inv = t.get_inventory(t.type == 'ammo-turret' and defines.inventory.turret_ammo or defines.inventory.artillery_turret_ammo)
    local item = ammo[t.name]
    if item then local short = FULL - inv.get_item_count(item)
      if short > 0 then w.ammo[item] = (w.ammo[item] or 0) + inv.insert{name = item, count = short} end end
    if inv.is_empty() then dry = dry + 1 end
  elseif t.type == 'fluid-turret' then
    if fluid ~= '' then w.fluid = w.fluid + t.insert_fluid{name = fluid, amount = 200} end
    if t.get_fluid_count() < 1 then dry = dry + 1 end
  end end end
""".replace("FULL", str(FULL))


def _lua_send(size, mix, start, across, vertical, seed) -> str:
    """One wave drawn and sent. ``mix`` {unit: share} or {} for the nests' own at the surface's evolution."""
    return f"""local s, w = game.get_surface('oracle'), storage.fk_wave
local d = game.create_random_generator({seed * 9973 + 11})
local mix = helpers.json_to_table({S.lua_q(json.dumps(mix))})
if not next(mix) then local evo = game.forces.enemy.get_evolution_factor(s)
  for _, n in ipairs{{'biter-spawner', 'spitter-spawner'}} do local one, sum = {{}}, 0
    for _, u in pairs(prototypes.entity[n].result_units) do local k, p = 0, u.spawn_points
      if evo >= p[#p].evolution_factor then k = p[#p].weight end
      for i = 1, #p - 1 do local a, b = p[i], p[i + 1]
        if evo >= a.evolution_factor and evo < b.evolution_factor then
          k = a.weight + (b.weight - a.weight) * (evo - a.evolution_factor) / (b.evolution_factor - a.evolution_factor) end end
      if k > 0 then one[u.unit] = k sum = sum + k end end
    for u, k in pairs(one) do mix[u] = (mix[u] or 0) + k / sum / 2 end end end
local names, sum = {{}}, 0 for u, k in pairs(mix) do names[#names + 1] = u sum = sum + k end table.sort(names)
local R, half, side = 3 + 0.9 * math.sqrt({size}), {across} / 2 - 2, (d() - 0.5) * {across} / 2
local made, count = {{}}, {{}}
for _ = 1, {size} do
  local at, u = d() * sum, names[#names] for _, n in ipairs(names) do at = at - mix[n] if at <= 0 then u = n break end end
  local a, q = d() * 2 * math.pi, R * math.sqrt(d())
  local o, l = math.max(-half, math.min(half, side + q * math.cos(a))), q * math.sin(a)
  local p = s.find_non_colliding_position(u, {f"{{{start[0]} + o, {start[1]} + l}}" if vertical else f"{{{start[0]} + l, {start[1]} + o}}"}, 30, 0.5)
  local e = p and s.create_entity{{name = u, position = p, force = 'enemy'}}
  if e then made[#made + 1] = e count[u] = (count[u] or 0) + 1 end end
storage.fk_waves = {{[s.index] = {{killed = {{}}, lost = {{}}, from = game.tick}}}} w.ammo = {{}} w.fluid = 0 w.energy = nil w.stray = {{}}
for i = 1, #made, {GROUP} do
  local g = s.create_unit_group{{position = made[i].position, force = 'enemy'}}
  for j = i, math.min(i + {GROUP - 1}, #made) do g.add_member(made[j]) end
  g.set_command{{type = defines.command.attack_area, destination = w.at, radius = 16, distraction = defines.distraction.by_enemy}}
  g.start_moving() end
rcon.print(helpers.table_to_json(count))"""


_LUA_ENERGY = """local function drawn() local j, seen = 0, {}
  for _, e in pairs(storage.fk_mine) do if e.valid and e.type == 'electric-pole' and not seen[e.electric_network_id] then
    seen[e.electric_network_id] = true for _, v in pairs(e.electric_network_statistics.input_counts) do j = j + v end end end return j end
"""

#: a unit whose group has broken up goes on to the base, as one of an attack does
_LUA_LOOK = _LUA_ENERGY + """local s, w = game.get_surface('oracle'), storage.fk_wave local r = storage.fk_waves[s.index] local alive = 0
w.energy = w.energy or drawn()
for _, u in pairs(s.find_entities_filtered{type = 'unit', force = 'enemy'}) do alive = alive + 1 local c = u.commandable
  if game.tick % 300 < 60 and c and not c.parent_group and not (c.has_command and w.stray[u.unit_number]) then w.stray[u.unit_number] = true
    c.set_command{type = defines.command.attack_area, destination = w.at, radius = 16, distraction = defines.distraction.by_enemy} end end
local fell = 0 for _, e in pairs(w.base) do if not e.valid then fell = fell + 1 end end
rcon.print(helpers.table_to_json{alive = alive, base = fell, dry = dry})"""

_LUA_READ = _LUA_ENERGY + """local s, w = game.get_surface('oracle'), storage.fk_wave local r = storage.fk_waves[s.index] local hurt = 0
for _, e in pairs(storage.fk_mine) do if e.valid and e.health then hurt = hurt + e.max_health - e.health end end
rcon.print(helpers.table_to_json{killed = r.killed, lost = r.lost, last = r.last and r.last - r.from or 0, hurt = hurt, ammo = w.ammo, fluid = w.fluid,
  energy = (drawn() - (w.energy or drawn())) / 1e6})"""


def run_waves(design, layout, *, waves=(100,), evolution=0.5, mix=None, side="n", closed=True, base_at=None, ammo=None, fluid="",
              table=None, seconds=75, warmup=0, distance=60, seed=1, research=None, factorio=None, catalog=None,
              robots=0, stock=None, rest=0) -> WaveRun:
    """Send waves of biters against a layout in the oracle and say how it held (O10).

    ``waves``: the size of each; the next is sent when the last is dead, on what is left standing. ``evolution`` 0 to 1 picks who comes, by
    the game's table of what nests send, half from each kind of nest; ``mix`` names them instead ({unit: share}). ``side``: where they come
    from, n e s w. ``closed``: the land ends at the layout's two other sides; False leaves it open, and they may walk round.
    ``base_at``: the cell the base stands round (left out: 20 tiles behind the layout). ``ammo`` {turret: item} and
    ``fluid`` are put into the turrets each second, by hand. With an ask ``table`` the design's own ends are supplied instead (O2),
    after ``warmup`` seconds to fill. ``seconds``: how long a wave may live. A wall holds a wave when all of it is dead by then and
    the base is whole. ``seed``: another number, other places and another draw. ``robots``: that many construction robots in each roboport of
    the layout, ``stock`` {item: count} in each of its logistic chests, and what falls leaves a ghost; ``rest``: the seconds between a wave's end and the next."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    waves = (waves,) if isinstance(waves, int) else tuple(int(n) for n in waves)
    if not waves or min(waves) < 1:
        raise Misuse(f"waves={waves!r}: the size of each wave, one at least", advice="waves=(50, 100, 200)")
    if side not in SIDES:
        raise Misuse(f"side={side!r}: one of n, e, s, w")
    if not 0 <= evolution <= 1:
        raise Misuse(f"evolution={evolution!r}: from 0 to 1")
    if distance < 45:
        raise Misuse(f"distance={distance}: a wave gathers out of every turret's reach, 45 tiles or more")
    kinds = {base(e.name) for e in layout.entities.values()}
    guns = {k for k in kinds if catalog.entity(k).get("type") == "ammo-turret"}
    ammo = dict(ammo or {})
    for k in sorted(set(ammo) - guns):
        raise Misuse(f"ammo names {k}, and the layout has none", advice=f"it has {', '.join(sorted(guns)) or 'no turret that takes ammunition'}")
    found = []
    vertical = side in "ns"
    with Oracle(factorio=factorio, name="waves", research=research, catalog=catalog) as o:
        p = o.paste(layout, design=design, table=table, logistic=bool(robots))
        o._send(_LUA_SWITCHES)
        x0, y0, x1, y1 = (p.box[0] + 2, p.box[1] + 2, p.box[2] - 2, p.box[3] - 2)
        land, at, start, across = strip((x0, y0, x1, y1), side, distance)
        at = tuple(base_at) if base_at else at
        o._send(S.lua_generate((land[0] - 12, land[1] - 12, land[2] + 12, land[3] + 12)))
        own = [[t.name, *S.game_pos(catalog, t.name, t.cell, t.d)] for t in p.things.values()]
        got = int(o._send(_LUA_MINE % S.lua_q(json.dumps(own))))
        if robots:
            ports, chests = o._send(_LUA_ROBOTS % S.lua_q(json.dumps({"robots": int(robots), "stock": dict(stock or {})}))).split()
            if ports == "0" or chests == "0":
                raise Misuse(f"robots={robots}: the layout has {ports} roboports and {chests} logistic chests", advice="Keeper of defence.fk has both")
        if table is not None:
            done = set()
            for r in table.rows:
                if r.role == DRIVER and r.port not in done and o._lookup(p, r.port, r.role)[0].kind != "none":
                    done.add(r.port)
                    pd = design.ports.get(r.port)       # turrets ask for nothing until they shoot: the written rate, not the ask's
                    o.supply(design, table, r.port, rate=float(pd.rate) if pd is not None and pd.rate_written and pd.rate else None)
        o._send(_lua_world(land, at, across, vertical, closed, evolution))
        feed = (_LUA_AGAIN if robots else "") + _LUA_FEED % (S.lua_q(json.dumps(ammo)), S.lua_q(fluid))
        o._send(feed + "rcon.print(1)")
        o.advance(max(1, int(warmup)) * SECOND, warmup=True)
        full = None
        for _ in range(60 if fluid else 0):                     # the pipes between the turrets fill up first: no wave used that
            now = float(o._send(feed + "rcon.print(w.fluid)"))
            if full is not None and now - full < 1:
                break
            full = now
            o.advance(SECOND, warmup=True)
        rows, fallen = [], []
        for i, size in enumerate(waves, 1):
            o._send(feed + "rcon.print(1)")
            count = json.loads(o._send(_lua_send(size, dict(mix or {}), start, across, vertical, seed + 1000 * (i - 1)))) or {}
            now, dry = {"alive": size, "base": 0}, []
            for t in range(seconds):
                o.advance(SECOND)
                now = json.loads(o._send(feed + _LUA_LOOK))
                dry.append(now["dry"])
                if not now["alive"] or now["base"]:
                    break
            r = json.loads(o._send(_LUA_READ))
            lost = {}
            for name, x, y, tick, _by in r["lost"] or ():
                if (name, round(x, 1), round(y, 1)) in {(n, round(a, 1), round(b, 1)) for n, a, b in own}:
                    lost[name] = lost.get(name, 0) + 1
                    fallen.append((name, (int(x // 1), int(y // 1)), i, round(tick / SECOND, 1)))
            held = not now["alive"] and not now["base"]
            after = {"missing": {}, "robots": 0}
            for _ in range(int(rest) if held else 0):
                o.advance(SECOND)
                o._send(feed + "rcon.print(1)")
            if robots:
                after = json.loads(o._send(_LUA_MISSING))
            rows.append(Wave(size=sum(count.values()), mix=tuple(sorted(count.items())), killed=sum(dict(r["killed"] or {}).values()), held=held,
                             seconds=round(r["last"] / SECOND, 1) if held else float(len(dry)), lost=tuple(sorted(lost.items())), base=now["base"], hurt=round(r["hurt"]),
                             ammo=tuple(sorted(dict(r["ammo"] or {}).items())), fluid=round(r["fluid"]), energy=round(r["energy"], 1),
                             robots=after["robots"], missing=tuple(sorted(dict(after["missing"] or {}).items()))))
            if any(dry):
                found.append(Finding("turret-empty", f"wave {i}", f"up to {max(dry)} turrets at once had nothing to shoot, in {sum(map(bool, dry))} of the "
                                     f"{len(dry)} seconds", step="waves", warning=True,
                                     advice="ammo={turret: item} and fluid= feed them by hand, or table= supplies the design's own nets"))
            if not held:
                why = f"{now['base']} machines of the base fell" if now["base"] else f"{now['alive']} were alive after {seconds} s"
                found.append(Finding("line-lost", f"wave {i}", f"{size} came through: {why}", step="waves"))
                break
        version, force = o.version, o.force_line()
    if got != len(own):
        found.append(Finding("not-watched", layout.name, f"{len(own) - got} entities of the layout were not found again", step="waves", warning=True))
    lines = [f"waves: from the {side}, evolution {evolution:g}, {across} tiles of front, seed {seed}, game {version}; {force}"]
    say = lambda kv: ", ".join(f"{v:g} {k}" for k, v in kv)                                                           # noqa: E731
    fed = "; what the design's own nets brought is not counted" if table is not None else ""
    for i, w in enumerate(rows, 1):
        used = [*w.ammo, *([(fluid, w.fluid)] if w.fluid else []), *([("MJ", w.energy)] if w.energy else [])]
        lines.append(f"  {i}. {w.size} ({say(w.mix)}): {'held' if w.held else 'LOST'} {'in' if w.held else 'after'} {w.seconds:g} s, {w.killed} killed; lost {say(w.lost) or 'nothing'}, "
                     f"{w.hurt:g} hit points down; used {say(used) or 'nothing'}{fed}"
                     + (f"; {w.robots} robots lost, after {rest:g} s of rest missing {say(w.missing) or 'nothing'}" if robots else ""))
    lines += [f.text() for f in found]
    return WaveRun(held=len(rows) == len(waves) and all(w.held for w in rows), waves=tuple(rows), lost=tuple(fallen), game_version=version,
                   findings=tuple(found), lines=tuple(lines))
