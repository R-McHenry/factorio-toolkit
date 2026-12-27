"""``power_budget`` and ``check_power_budget``: what a power net makes against what it draws (Q14).

The budget weighs what the sources of power of one grid make against what its consumers draw at
full work. A grid is the poles that copper joins, with the layout's wires as they would be
written (``fk.circuits.copper.wires_of``: its own rows, and poles of one power net id in reach,
never a pole placed for a circuit wire), and what those poles supply. Two grids with no wire
between them are weighed apart, whatever their ids; grids a power switch joins are weighed
together, as the one network they are with the switch closed. An entity's id is the one the call
gives for it, else that of a pole that supplies it, else 0.

- A layout with no pole has no grids to tell apart: each power net id is weighed as one.
- An entity in no supply area counts on the one grid of its id; where its id has several, its
  consumers are weighed by themselves, with no source.
- An entity the poles of two grids supply is on one of them, and the game chooses which: a
  consumer is counted on each, a source on neither, so that no shortfall is hidden.

The figures are the game's (F2, ``fk.facts.rates``):

- a consumer draws its energy use, times the consumption its modules and the beacons that reach
  it give it (never under a fifth), and its drain besides; an entity whose drain is its whole
  use (a beacon; a roboport, counted at what it draws standing idle) draws that one figure, and
  a beacon of a quality its quality's share of it;
- a machine that burns fuel draws no electricity, and an accumulator neither draws nor makes;
- a source makes its greatest output, at its quality; a solar panel is counted at its average
  over a day (``rates.SOLAR_DAY_SHARE`` of its output at noon), and a finding that counts one
  says so; an energy interface makes its ``power_production`` where the layout sets it;
- a source whose output the facts do not hold (a lightning rod) makes an unknown amount: its net
  has a source, and is never reported short.

What stands in a game counts when it is in the layout: ``join_standing`` adds the sources of
power a reading shows (Q3). A consumer that stands and is not in the layout is not weighed.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..facts import facts as _facts
from ..facts import quality as _quality
from ..facts import rates as _rates
from ..facts.catalog import Catalog
from ..geom import reach as R
from ..layout.record import owner_kind
from ..layout.text import split_end
from ..report import Finding
from . import areas as A
from .power import DEFAULT_ID
from .spots import BoxIndex

__all__ = ["power_budget", "check_power_budget", "PowerBudget", "SHORT", "NO_SOURCE"]

#: the codes of the budget's findings (Q14)
SHORT = "power-short"        # a net's consumers draw more than its sources make
NO_SOURCE = "no-source"      # a net with consumers and nothing that makes power

_TICKS = 60                  # an energy interface's settings are J a tick
_SHOWN = 3                   # the kinds a finding names


@dataclass(frozen=True)
class PowerBudget:
    """One power grid's budget (Q14): poles copper joins and what they supply, the grids a
    switch joins as one."""
    nets: tuple                     # its power net ids
    draw_w: float                   # W its consumers draw at full work
    make_w: object                  # W its sources make; None when one's output is not known
    consumers: tuple                # ((kind, count, W), ...), the kind that draws most first
    sources: tuple                  # ((kind, count, W | None), ...), the kind that makes most first
    solar: bool = False             # a solar panel is among the sources, at its day's average
    grid: str = ""                  # its first pole, where another budget has one of its ids
    shared: tuple = ()              # ((kind, count), ...) sources it shares with another grid
    #                                 and does not count
    switched: bool = False          # grids or ids a switch joins are in it
    loose: bool = False             # consumers in no supply area, of an id with several grids

    @property
    def where(self) -> str:
        at = " (no pole)" if self.loose else f" at {self.grid}" if self.grid else ""
        return "power " + "+".join(self.nets) + at


def _watts(w) -> str:
    for unit, f in (("GW", 1e9), ("MW", 1e6), ("kW", 1e3)):
        if abs(w) >= f:
            text = f"{w / f:.3g}"
            return f"{text if 'e' not in text else round(w / f)} {unit}"
    return f"{w:.3g} W"


def _quality_of(e):
    name, q = _quality.split(e.name)
    return name, (e.attr("quality") or q or _quality.NORMAL)


def _multiplier(q, which) -> float:
    return float((_quality._table().get(q) or {}).get(which, 1.0))


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _consumption(layout, cat, keys) -> dict:
    """{entity key: the factor on its energy use} for the entities of ``keys`` that take modules:
    1 and the consumption of the modules they hold and of the beacons that reach them (each
    beacon at its distribution effectivity, the sum shared as 1/sqrt(count)), never under the
    game's floor. The same reading of modules and beacons as a machine's nominal speed (A2)."""
    from ..asks import nominal as N
    ents = layout.entities
    slotted = {}
    for k in keys:
        e = ents[k]
        name = _quality.base(e.name)
        row = _facts.entity(name) or {}
        if row.get("module_slots") and not A.is_beacon(cat, name):
            slotted[k] = row
    if not slotted:
        return {}
    recipes = _facts.load().get("recipes") or {}
    own = {}
    for k, row in slotted.items():
        recipe = ents[k].attr("recipe")
        allowed = (recipes.get(_quality.split(recipe)[0]) or {}).get("effects") if recipe else None
        own[k] = sum(eff.get("consumption", 0.0)
                     for eff in N._slotted(N._modules(ents[k]), row, allowed))
    reach, count = {}, {}
    beacons = [e for e in ents.values() if A.is_beacon(cat, _quality.base(e.name))]
    if beacons:
        idx, box = BoxIndex(), {}
        for k in slotted:
            box[k] = A.entity_box(layout, ents[k], cat)
            idx.add(k, box[k])
        for b in beacons:
            brow = _facts.entity(_quality.base(b.name)) or {}
            share = float(brow.get("distribution_effectivity") or 1.0)
            gives = share * sum(eff.get("consumption", 0.0)
                                for eff in N._slotted(N._modules(b), brow))
            area = A.effect_box(layout, b, cat)
            for k in idx.near(area):
                if R.cells_in_area(box[k], area):
                    count[k] = count.get(k, 0) + 1
                    reach[k] = reach.get(k, 0.0) + gives
    return {k: max(N._FLOOR, 1.0 + own[k] + reach.get(k, 0.0) * N._profile(count.get(k, 0)))
            for k in slotted}


def _grids(layout, cat) -> list:
    """The grids of the layout's poles: [(pole keys in order, power net id)], joined by copper as
    a write of the layout joins them (Y13)."""
    from ..circuits.copper import wires_of
    ents = layout.entities
    parent = {k: k for k, e in ents.items()
              if A.is_pole(cat, e.name) and owner_kind(e.owner) != "wire"}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for w in wires_of(layout, cat) if parent else ():
        a, b = split_end(w.a)[0], split_end(w.b)[0]
        if a in parent and b in parent:
            parent[find(a)] = find(b)
    out = {}
    for k in sorted(parent, key=A.natkey):
        out.setdefault(find(k), []).append(k)
    return [(tuple(keys), str(ents[keys[0]].attr("power") or DEFAULT_ID))
            for keys in out.values()]


def _covering(layout, cat, keys, grids) -> dict:
    """{entity key: the indices of the grids a pole of which supplies it}."""
    ents = layout.entities
    out = {k: set() for k in keys}
    idx, box = BoxIndex(), {}
    for k in keys:
        box[k] = A.entity_box(layout, ents[k], cat)
        idx.add(k, box[k])
    for i, (poles, _pid) in enumerate(grids):
        for p in poles:
            area = A.supply_box(layout, ents[p], cat)
            for k in idx.near(area):
                if R.cells_in_area(box[k], area):
                    out[k].add(i)
    return out


def _units(layout, cat, keys, idm, grids) -> dict:
    """{entity key: ((unit, its id), ...)}: what the entity is weighed on before any switch.
    A unit is a grid ("grid", i), a power net id with no grid ("id", id), or the entities of an
    id with several grids that none of them supplies ("loose", id)."""
    covering = _covering(layout, cat, keys, grids) if grids else {}
    of_id = {}
    for i, (_poles, pid) in enumerate(grids):
        of_id.setdefault(pid, []).append(i)
    out = {}
    for k in keys:
        cover = sorted(covering.get(k, ()))
        if k in idm:
            cover = [i for i in cover if grids[i][1] == idm[k]] or cover
        if cover:
            out[k] = tuple((("grid", i), idm.get(k, grids[i][1])) for i in cover)
            continue
        pid = idm.get(k, DEFAULT_ID)
        mine = of_id.get(pid, ())
        unit = ("grid", mine[0]) if len(mine) == 1 else ("loose" if mine else "id", pid)
        out[k] = ((unit, pid),)
    return out


def _switched(layout, grids, units, switches) -> list:
    """The sets of units a power switch joins: those its copper wires reach, and for a side
    ``switches`` names that no wire reaches, every unit of that side's power net id."""
    grid_of = {p: ("grid", i) for i, (poles, _pid) in enumerate(grids) for p in poles}
    sides = {}                                   # switch key -> {connector: units}
    for w in layout.wires:
        if w.colour != "copper":
            continue
        for x, y in ((w.a, w.b), (w.b, w.a)):
            pole, other, conn = split_end(x)[0], y, None
            if y not in layout.entities and "." in y:
                other, conn = y.rsplit(".", 1)
            if pole in grid_of and other not in grid_of:
                sides.setdefault(other, {}).setdefault(conn, set()).add(grid_of[pole])
    named = {}
    for sk, conn, sid in switches:
        named.setdefault(sk, []).append((conn, str(sid)))
    every = {u for mine in units.values() for u, _pid in mine}
    every |= {("grid", i) for i in range(len(grids))}
    out = []
    for sk in sorted(set(sides) | set(named), key=A.natkey):
        joined = set().union(*sides.get(sk, {}).values())
        for conn, sid in named.get(sk, ()):
            if conn in sides.get(sk, {}):
                continue
            joined |= {u for u in every
                       if (grids[u[1]][1] if u[0] == "grid" else u[1]) == sid}
        out.append(joined)
    return out


def power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple:
    """The budget of each power grid of ``layout`` as it stands (Q14): a ``PowerBudget`` for
    each group of poles copper joins that has a consumer or a source, the groups a power switch
    joins as one. A layout with no pole has one for each power net id.

    ``ids``: {entity key: power net id} (``power_ids(design, layout)``); an entity the map leaves
    out is of the id of a pole that supplies it, else of id 0. ``switches``: ((switch key,
    connector, power net id), ...) (``power_switches(design)``)."""
    cat = catalog or Catalog.load()
    ents = layout.entities
    idm = {k: str(v) for k, v in (ids or {}).items()}
    draws, makes = {}, {}                        # key -> W ; key -> (W | None, a solar panel?)
    electric = []
    for k, e in ents.items():
        name, q = _quality_of(e)
        if not cat.has_entity(name) or A.is_pole(cat, name):
            continue
        kind = cat.kind(name)
        if A.makes_power(name, cat):
            w = _rates.power_output(name, cat)
            if kind == "electric-energy-interface":
                made = _number(e.attr("power_production"))
                w = w if made is None else made * _TICKS
                used = _number(e.attr("power_usage"))
                if used:
                    draws[k] = used * _TICKS
            elif w is not None:
                w *= _multiplier(q, "default_multiplier")
                if kind == "solar-panel":
                    w *= _rates.SOLAR_DAY_SHARE
            makes[k] = (w, kind == "solar-panel")
        elif kind != "accumulator" and A.runs_on_electricity(name, cat):
            electric.append(k)
    factor = _consumption(layout, cat, electric)
    for k in electric:
        name, q = _quality_of(ents[k])
        use, drain = _rates.power_draw(name, cat)
        if A.is_beacon(cat, name):
            use *= _multiplier(q, "beacon_power_usage_multiplier")
        draws[k] = use * factor.get(k, 1.0) + drain

    grids = _grids(layout, cat)
    units = _units(layout, cat, sorted(set(draws) | set(makes), key=A.natkey), idm, grids)
    parent, bridged = {}, set()

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for joined in _switched(layout, grids, units, switches):
        first, *rest = sorted(joined) or [None]
        for other in rest:
            parent[find(other)] = find(first)
            bridged |= {first, other}

    groups = {}                  # root unit -> {entity key: (ids, counted as source?)}
    for k, mine in units.items():
        roots = {}
        for u, pid in mine:
            roots.setdefault(find(u), set()).add(pid)
        for r, pids in roots.items():
            groups.setdefault(r, {})[k] = (pids, len(roots) == 1)
    switched = {find(u) for u in bridged}

    out = []
    for r, members in groups.items():
        by_kind, src_kind, shared = {}, {}, {}
        for k, (_pids, sole) in members.items():
            name = _quality.base(ents[k].name)
            if k in draws:
                n, w = by_kind.get(name, (0, 0.0))
                by_kind[name] = (n + 1, w + draws[k])
            if k in makes and sole:
                n, w = src_kind.get(name, (0, 0.0))
                made = makes[k][0]
                src_kind[name] = (n + 1, None if w is None or made is None else w + made)
            elif k in makes:
                shared[name] = shared.get(name, 0) + 1
        known = all(w is not None for _n, w in src_kind.values())
        out.append((r, PowerBudget(
            nets=tuple(sorted(set().union(*(p for p, _s in members.values())), key=A.natkey)),
            draw_w=sum(w for _n, w in by_kind.values()),
            make_w=sum(w for _n, w in src_kind.values()) if known else None,
            consumers=tuple(sorted(((name, n, w) for name, (n, w) in by_kind.items()),
                                   key=lambda t: (-t[2], t[0]))),
            sources=tuple(sorted(((name, n, w) for name, (n, w) in src_kind.items()),
                                 key=lambda t: (-(t[2] or 0.0), t[0]))),
            solar=any(makes[k][1] for k, (_p, sole) in members.items() if sole and k in makes),
            shared=tuple(sorted(shared.items())),
            switched=r in switched,
            loose=r[0] == "loose")))

    pole_of = {}                             # root unit -> its first pole
    for i, (poles, _pid) in enumerate(grids):
        r = find(("grid", i))
        pole_of[r] = min(pole_of.get(r, poles[0]), poles[0], key=A.natkey)
    seen = {}
    for _r, b in out:
        for n in b.nets:
            seen[n] = seen.get(n, 0) + 1
    out = [dataclasses.replace(b, grid=pole_of.get(r, ""))
           if not b.loose and any(seen[n] > 1 for n in b.nets) else b for r, b in out]
    out.sort(key=lambda b: (tuple(A.natkey(n) for n in b.nets), b.loose, A.natkey(b.grid)))
    return tuple(out)
    # TEST: Q14 tests/test_power_kinds_budget.py modules and beacons raise a machine's draw; a
    #       burner and an accumulator are neither drawn for nor counted as a source


def check_power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple:
    """The power budget check, a call (Q14, B10): findings from a layout as it stands.

    - ``power-short``: a grid's consumers draw more at full work than its sources make, with
      both figures and the kinds that draw most;
    - ``no-source``: a grid has consumers and nothing that makes power. Power that stands in
      a game counts once it is in the layout (``join_standing``).

    ``ids`` and ``switches`` as ``power_budget`` takes them."""
    found = []
    for b in power_budget(layout, ids=ids, switches=switches, catalog=catalog):
        n = sum(c for _k, c, _w in b.consumers)
        if not n:
            continue
        joined = " (power nets joined by a switch, weighed as one)" if b.switched else ""
        if b.shared:
            both = ", ".join(f"{c} {k}" for k, c in b.shared)
            joined += (f" (also supplied by poles of two grids, and counted on neither since the "
                       f"game puts it on one: {both})")
        if not b.sources:
            what = (f"{n} consumer{'s' if n != 1 else ''} draw{'' if n != 1 else 's'} "
                    f"{_watts(b.draw_w)} at full work")
            found.append(Finding(
                NO_SOURCE, b.where,
                f"{what} in no pole's supply area, on none of the grids: supply them (place_poles)"
                if b.loose else
                f"{what} and nothing on the net makes power{joined}: "
                "place a source, or pass in the power that stands in the game (join_standing)",
                step="power-budget"))
        elif b.make_w is not None and b.draw_w > b.make_w * (1 + 1e-9):
            made = ", ".join(f"{c} {k}" for k, c, _w in b.sources)
            solar = ("; a solar panel is counted at its average over a day, "
                     f"{_rates.SOLAR_DAY_SHARE:.0%} of its output at noon" if b.solar else "")
            most = ", ".join(f"{c} {k} {_watts(w)}" for k, c, w in b.consumers[:_SHOWN])
            found.append(Finding(
                SHORT, b.where,
                f"its consumers draw {_watts(b.draw_w)} at full work and its sources make "
                f"{_watts(b.make_w)} ({made}{solar}){joined}; the most is drawn by {most}",
                step="power-budget"))
    return tuple(found)
    # TEST: Q14 tests/test_power_kinds_budget.py one steam engine too few is power-short with
    #       both figures; none is no-source; a standing source passed in gives neither
