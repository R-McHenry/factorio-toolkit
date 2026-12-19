"""``power_budget`` and ``check_power_budget``: what a power net makes against what it draws (Q14).

For each power net id of a layout (M26) the budget weighs what the net's sources of power make
against what its consumers draw at full work. Nets a power switch joins are weighed together, as
the one network they are with the switch closed. An entity's net is the id the call gives for it,
else the id of a pole that supplies it, else 0.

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

from dataclasses import dataclass

from ..facts import facts as _facts
from ..facts import quality as _quality
from ..facts import rates as _rates
from ..facts.catalog import Catalog
from ..geom import reach as R
from ..layout.record import owner_kind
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
    """One power network's budget (Q14): a power net id, or the ids a switch joins."""
    nets: tuple                     # its power net ids
    draw_w: float                   # W its consumers draw at full work
    make_w: object                  # W its sources make; None when one's output is not known
    consumers: tuple                # ((kind, count, W), ...), the kind that draws most first
    sources: tuple                  # ((kind, count, W | None), ...), the kind that makes most first
    solar: bool = False             # a solar panel is among the sources, at its day's average

    @property
    def where(self) -> str:
        return "power " + "+".join(self.nets)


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


def _net_ids(layout, cat, keys, idm) -> dict:
    """{entity key: power net id}: the id the call gives, else the id of a pole that supplies
    the entity (a pole's ``power`` attribute), else 0."""
    ents = layout.entities
    out = {k: idm[k] for k in keys if k in idm}
    rest = [k for k in keys if k not in out]
    tagged = [e for e in ents.values() if A.is_pole(cat, e.name)
              and owner_kind(e.owner) != "wire" and e.attr("power") not in (None, DEFAULT_ID)]
    if rest and tagged:
        idx, box = BoxIndex(), {}
        for k in rest:
            box[k] = A.entity_box(layout, ents[k], cat)
            idx.add(k, box[k])
        for p in sorted(tagged, key=lambda e: A.natkey(e.key)):
            area = A.supply_box(layout, p, cat)
            for k in idx.near(area):
                if k not in out and R.cells_in_area(box[k], area):
                    out[k] = str(p.attr("power"))
    for k in rest:
        out.setdefault(k, DEFAULT_ID)
    return out


def _groups(ids, switches) -> dict:
    """{power net id: the ids it is weighed with}: itself, and every id a switch joins it to."""
    parent = {i: i for i in ids}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    sides = {}
    for sk, _conn, sid in switches:
        sides.setdefault(sk, []).append(str(sid))
        parent.setdefault(str(sid), str(sid))
    for joined in sides.values():
        for other in joined[1:]:
            a, b = find(joined[0]), find(other)
            if a != b:
                parent[max(a, b, key=A.natkey)] = min(a, b, key=A.natkey)
    out = {}
    for i in parent:
        out.setdefault(find(i), []).append(i)
    return {root: tuple(sorted(members, key=A.natkey)) for root, members in out.items()}


def power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple:
    """The budget of each power network of ``layout`` as it stands (Q14): a ``PowerBudget`` for
    each power net id that has a consumer or a source, the ids a power switch joins as one.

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

    net = _net_ids(layout, cat, sorted(set(draws) | set(makes), key=A.natkey), idm)
    groups = _groups(sorted(set(net.values()), key=A.natkey), switches)
    root = {i: r for r, members in groups.items() for i in members}
    out = []
    for r in sorted(groups, key=A.natkey):
        mine = [k for k in net if root[net[k]] == r]
        if not mine:
            continue
        by_kind, src_kind = {}, {}
        for k in mine:
            name = _quality.base(ents[k].name)
            if k in draws:
                n, w = by_kind.get(name, (0, 0.0))
                by_kind[name] = (n + 1, w + draws[k])
            if k in makes:
                n, w = src_kind.get(name, (0, 0.0))
                made = makes[k][0]
                src_kind[name] = (n + 1, None if w is None or made is None else w + made)
        known = all(w is not None for _n, w in src_kind.values())
        out.append(PowerBudget(
            nets=groups[r],
            draw_w=sum(w for _n, w in by_kind.values()),
            make_w=sum(w for _n, w in src_kind.values()) if known else None,
            consumers=tuple(sorted(((name, n, w) for name, (n, w) in by_kind.items()),
                                   key=lambda t: (-t[2], t[0]))),
            sources=tuple(sorted(((name, n, w) for name, (n, w) in src_kind.items()),
                                 key=lambda t: (-(t[2] or 0.0), t[0]))),
            solar=any(makes[k][1] for k in mine if k in makes)))
    return tuple(out)
    # TEST: Q14 tests/test_power_kinds_budget.py modules and beacons raise a machine's draw; a
    #       burner and an accumulator are neither drawn for nor counted as a source


def check_power_budget(layout, *, ids=None, switches=(), catalog=None) -> tuple:
    """The power budget check, a call (Q14, B10): findings from a layout as it stands.

    - ``power-short``: a network's consumers draw more at full work than its sources make, with
      both figures and the kinds that draw most;
    - ``no-source``: a network has consumers and nothing that makes power. Power that stands in
      a game counts once it is in the layout (``join_standing``).

    ``ids`` and ``switches`` as ``power_budget`` takes them."""
    found = []
    for b in power_budget(layout, ids=ids, switches=switches, catalog=catalog):
        n = sum(c for _k, c, _w in b.consumers)
        if not n:
            continue
        joined = " (power nets joined by a switch, weighed as one)" if len(b.nets) > 1 else ""
        if not b.sources:
            found.append(Finding(
                NO_SOURCE, b.where,
                f"{n} consumer{'s' if n != 1 else ''} draw{'' if n != 1 else 's'} "
                f"{_watts(b.draw_w)} at full work and nothing on the net makes power{joined}: "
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
