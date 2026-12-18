"""A shortfall's class (J3, J4).

- **Design-bound**, only when a stated bound proves it: supply below the ask, a port narrower
  than the ask, a seed in the way, a missing pump, or placements the player wrote that shut a
  connection in.
- **Limited by setting**, when the player capped the toolkit's effort (P2, U5).
- **Unresolved**, in every other case. It blames neither side.

A setting never turns a shortfall into design-bound (J4): the bounds are tested on the design
alone, before any setting is looked at, and ``options`` is read only after they all fail.

The bounds are optimistic on purpose: a connection is called bound only where no arrangement of
hands or belts could do it. A cell port is bound by the free cells around it (each could hold a
fast inserter, the ring past that a long-handed one) plus the player's own inserters at it; an
edge port by the belt that crosses it (one lane when the port names a lane).
"""
from __future__ import annotations

from .. import config
from ..asks.table import WRITTEN
from ..design.model import CONSUMER, DRIVER
from ..facts import rates
from ..layout.record import PLAYER, owner_kind
from ..report import DESIGN_BOUND, LIMITED, UNRESOLVED
from . import carriers as carriersmod
from . import flow as flowmod

__all__ = ["classify", "BOUNDS", "bounds"]

#: the stated bounds that prove design-bound
BOUNDS = ("supply below the ask", "port narrower than the ask", "seed in the way",
          "needs a pump", "shut in by placements")
_BEST_HAND = "fast-inserter"
_LONG_HAND = "long-handed-inserter"
_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def classify(flat_net, row, lane_graph, layout, options=None, route_rec=None, *,
             cut=(), long_runs=()) -> tuple:
    """(class, bound or setting, where) for one short connection (``row``, a JudgeRow) or one
    unrouted net (``row`` None)."""
    # TEST: J3 one design for each of the five bounds, one limited, one unresolved
    # TEST: J4 turning a setting off never changes a class to design-bound
    found = bounds(flat_net, row, lane_graph, layout, cut=cut, long_runs=long_runs)
    if found:
        what, where = found[0]
        return DESIGN_BOUND, what, where
    where = _where(flat_net, row, cut, lane_graph)
    if options is not None:
        why = _limited(flat_net, row, lane_graph, options, route_rec, cut)
        if why:
            return LIMITED, why, where
    return UNRESOLVED, "", where


def bounds(flat_net, row, lane_graph, layout, *, cut=(), long_runs=()) -> list:
    """[(bound, where)]: every stated bound that holds on the design alone, strongest first."""
    out = []
    lg = lane_graph
    conn = _conn_of(flat_net, row)
    asked = row.asked if row is not None else flat_net.total
    # supply below the ask
    if flat_net.supply is not None and asked and not config.met(asked, flat_net.supply) and \
            (row is None or row.role == CONSUMER):
        out.append((BOUNDS[0], f"net {flat_net.net}: its drivers supply "
                    f"{flat_net.supply:.3g}/s, {asked:.3g}/s asked"))
    elif row is not None and row.role == CONSUMER:
        # only figures the player wrote bound the supply (A5); a policy figure is no stated
        # bound (P1 derives it from the very asks it would be tested against)
        drv = [c for c in flat_net.connections if c.role == DRIVER and not c.intermittent]
        written = all(c.source == WRITTEN for c in drv)
        drv = [c.figure for c in drv]
        if drv and written and all(f > 0 for f in drv) and not config.met(asked, sum(drv)):
            out.append((BOUNDS[0], f"net {flat_net.net}: its drivers are written to supply "
                        f"{sum(drv):.3g}/s, {asked:.3g}/s asked"))
    # a port narrower than the ask
    conns = [conn] if conn is not None else ([] if row is not None else
                                              [c for c in flat_net.connections if c.figure > 0])
    for c in conns:
        want = row.asked if row is not None else c.figure
        cap = _port_capacity(lg, flat_net, c) if want else None
        if cap is not None and not config.met(want, cap):
            out.append((BOUNDS[1], f"{c.port}: it can take {cap:.3g}/s, {want:.3g}/s asked"))
            break
    # a seed in the way
    layout = lg.flat.layout
    for el in cut:
        e = layout.entities.get(el.key)
        if e is not None and e.owned_by == PLAYER and owner_kind(e.owner) == "net":
            out.append((BOUNDS[2], f"{el.key} at {el.cell[0]},{el.cell[1]}"))
            break
    # a missing pump
    if flat_net.fluid:
        canon = lg.canon
        for run in long_runs:
            if flat_net.net in {canon.get(x, x) for x in run.nets}:
                b = run.box
                out.append((BOUNDS[3], f"one pipe run of {len(run.keys)} pipes spans "
                            f"{run.width}x{run.height} cells ({b[0]},{b[1]} to {b[2]},{b[3]})"))
                break
    # placements the player wrote that shut a connection in
    for c in ([conn] if conn is not None else
              ([] if row is not None else list(flat_net.connections))):
        if _shut_in(lg, c):
            out.append((BOUNDS[4], f"{c.port}: every cell beside it is taken by the player's own "
                        "entities"))
            break
    return out


def _conn_of(flat_net, row):
    if row is None:
        return None
    return next((c for c in flat_net.connections if c.port == row.port), None)


def _where(flat_net, row, cut, lg):
    hands = _hands_cut(row, cut, lg)
    if hands:
        return hands
    if cut:
        el = cut[0]
        return f"{el.key} at {el.cell[0]},{el.cell[1]}"
    conn = _conn_of(flat_net, row)
    if conn is not None:
        if conn.edge is not None:
            (x, y), side = conn.edge
            return f"{conn.port} ({x},{y} {side})"
        if conn.cells:
            return f"{conn.port} ({conn.cells[0][0]},{conn.cells[0][1]})"
        return conn.port
    return f"net {flat_net.net}"


def _hands_cut(row, cut, lg):
    """Where the cut is the inserters at one connection alone (N2, M17): the port is limited by
    the hands that fit, said with their kinds and what they carry; else ""."""
    # TEST: N2 a consumer port held back by its own hands is reported as limited by the hands
    if row is None or not cut:
        return ""
    layout, cat = lg.flat.layout, lg.catalog
    kinds = {}
    for el in cut:
        e = layout.entities.get(el.key)
        if e is None or cat.kind(e.name) != "inserter":
            return ""
        kinds[e.name] = kinds.get(e.name, 0) + 1
    names = ", ".join(f"{n} {k}" for k, n in sorted(kinds.items()))
    return (f"{row.port}: limited by the hands that fit ({names}"
            f"{', able to carry ' + format(row.got, '.3g') + '/s' if getattr(row, 'got', None) is not None else ''}"
            f" of {row.asked:.3g}/s asked; at {', '.join(f'{el.cell[0]},{el.cell[1]}' for el in cut)})")


def _occupied(lg, cell):
    """The entity on ``cell`` unless it is a route piece the toolkit placed (those are free for
    a bound: the router may place them elsewhere)."""
    e = lg.flat.layout.at(lg.catalog, cell)
    if e is None:
        return None
    if e.owned_by != PLAYER:
        return None
    return e


def _own_cells(lg, conn):
    layout, cat = lg.flat.layout, lg.catalog
    if conn.cells:
        mine = set(conn.cells)
        e = layout.entities.get(conn.machine) if conn.machine else None
        if e is not None:
            mine |= set(layout.cells(cat, e))
        return mine
    return set()


def _port_capacity(lg, flat_net, conn):
    """The most any arrangement could carry at a connection (None: not bound by its geometry)."""
    cat = lg.catalog
    layout = lg.flat.layout
    if conn.fluid:
        return None
    if conn.edge is not None:
        from .flat import across
        cell = conn.edge[0] if conn.inner else across(conn.edge)
        e = layout.at(cat, cell)
        if e is None or cat.kind(e.name) not in ("transport-belt", "underground-belt", "splitter"):
            return None
        if e.owned_by != PLAYER:
            # J3 J4: a belt the toolkit placed is no stated bound: another tier may stand there
            # (whether the toolkit may place it is a setting, P2)
            return None
        lane = rates.belt_lane_rate(e.name, cat)
        return lane if conn.lane else 2 * lane
    cells = _own_cells(lg, conn)
    if not cells:
        return None
    fast = rates.inserter_rate(_BEST_HAND, cat=cat) or 2.5
    long = rates.inserter_rate(_LONG_HAND, cat=cat) or 1.2
    ring1 = {(x + dx, y + dy) for x, y in cells for dx, dy in _STEPS} - cells
    ring2 = {(x + 2 * dx, y + 2 * dy) for x, y in cells for dx, dy in _STEPS} - cells - ring1
    cap = 0.0
    for c in ring1:
        e = layout.at(cat, c)
        if e is None or e.owned_by != PLAYER:
            cap += fast
        elif cat.kind(e.name) == "inserter":
            cap += rates.inserter_rate(e.name, cat=cat) or fast
        elif cat.kind(e.name) in ("transport-belt", "underground-belt", "splitter"):
            cap += rates.belt_lane_rate(e.name, cat) * 2     # a belt on the port's own edge
    for c in ring2:
        e = layout.at(cat, c)
        if e is None or e.owned_by != PLAYER:
            cap += long
    return cap


def _shut_in(lg, conn):
    """Every cell a hand or a belt could use at a connection is the player's own, and none of
    them is a carrier."""
    cat = lg.catalog
    layout = lg.flat.layout
    if conn.edge is not None:
        from .flat import across
        cell = conn.edge[0] if conn.inner else across(conn.edge)
        e = _occupied(lg, cell)
        return e is not None and cat.kind(e.name) not in (
            "transport-belt", "underground-belt", "splitter", "pipe", "pipe-to-ground",
            "inserter", "pump", "container")
    cells = _own_cells(lg, conn)
    if not cells:
        return False
    ring1 = {(x + dx, y + dy) for x, y in cells for dx, dy in _STEPS} - cells
    if not ring1:
        return False
    # J3: a long-handed inserter reaches over the first ring from the second, so a connection is
    # shut in only when both rings are the player's own and none of their cells is a carrier
    ring2 = {(x + 2 * dx, y + 2 * dy) for x, y in cells for dx, dy in _STEPS} - cells - ring1
    for c in ring1 | ring2:
        e = layout.at(cat, c)
        if e is None or e.owned_by != PLAYER:
            return False
        if cat.kind(e.name) in ("inserter", "transport-belt", "underground-belt", "splitter"):
            return False
    return True


def _limited(flat_net, row, lg, options, route_rec, cut):
    """The setting that capped the toolkit where it would have helped, or ""."""
    from ..router.result import FAILED, UNFINISHED
    net = flat_net.net
    scope = flat_net.scope
    if route_rec is not None and route_rec.state == UNFINISHED:
        return "the work limit stopped the search (work)"
    if any(_glob(net, g) or net in g for g in options.skip):
        return "the net is skipped (skip)"
    effort = options.effort.of(net, scope)
    asked = row.asked if row is not None else flat_net.total
    cat = lg.catalog
    belt = 2 * rates.belt_lane_rate("transport-belt", cat)
    # J3: a net that never reached the search (its ends could not be made: no item, no entity,
    # no edge) failed for a reason no setting touches
    failed = route_rec is not None and route_rec.state == FAILED and getattr(route_rec, "posed", True)
    if route_rec is not None and route_rec.state == FAILED and not failed:
        return ""
    # J3 P2: a faster tier and a second belt are each a setting; say every one of them that is
    # off and would carry more than the belt the toolkit may place
    # (card 0026: the belt is the one tier the script named for the net, the lowest unnamed; a
    # faster one existing in the catalog is the setting that is off)
    tier = getattr(effort, "tier", "") or "transport-belt"
    if cat.has_entity(tier) and cat.belt_throughput(tier):
        belt = 2 * rates.belt_lane_rate(tier, cat)
    faster = any(cat.has_entity(t) and cat.belt_throughput(t)
                 and 2 * rates.belt_lane_rate(t, cat) > belt + 1e-9
                 for t in ("fast-transport-belt", "express-transport-belt",
                           "turbo-transport-belt"))
    if asked > belt:
        # P2 (card 0033): the router places exactly the tier named, slower than what stands or not;
        # a net that tier leaves short is said plainly, with the figures
        # TEST: P2 tests/test_router_p40_tier_floor.py a net named slower than it stands, short
        stands = _stands_at(lg, flat_net, cat)
        if stands is not None and 2 * rates.belt_lane_rate(stands, cat) > belt + 1e-9:
            return (f"the tier named for it is {tier} ({belt:g}/s a belt), slower than the "
                    f"{stands} it stands at, and it asks {asked:g}/s (effort.tier)")
        off = []
        if faster:
            off.append((f"a belt tier above {tier}", "effort.tier"))
        if not effort.width:
            off.append(("more than one belt", "effort.width"))
        if off:
            words = " and ".join(w for w, _s in off)
            return f"{words} {'is' if len(off) == 1 else 'are'} off ({', '.join(s for _w, s in off)})"
    if effort.inserters and _hands_cut(row, cut, lg):
        top = max((rates.inserter_rate(n, cat=cat) or 0.0) for n in effort.inserters)
        if (rates.inserter_rate(_BEST_HAND, cat=cat) or 0.0) > top + 1e-9:
            return "faster inserters are off (effort.inserters)"
    lane_bound = any(el.kind == "lane" for el in cut)
    if not effort.lanes and (lane_bound or failed):
        return "choosing a lane is off (effort.lanes)"
    if not effort.ground and failed:
        return "going underground is off (effort.ground)"
    if options.work is not None and failed:
        return "the work limit is set (work)"
    return ""


def _stands_at(lg, flat_net, cat):
    """The fastest belt tier among the net's own route pieces in the layout judged, or None."""
    names = set(flat_net.parts) | {flat_net.net}
    best = None
    for e in lg.flat.layout.entities.values():
        o = e.owner
        if owner_kind(o) != "net" or not names & set(o[1:].replace("+", "|").split("|")):
            continue
        for kind in ("underground-belt", "splitter", "transport-belt"):
            if e.name.endswith(kind):
                fam = e.name[:-len(kind)] + "transport-belt"
                if cat.has_entity(fam) and cat.belt_throughput(fam) and (
                        best is None or cat.belt_throughput(fam) > cat.belt_throughput(best)):
                    best = fam
                break
    return best


def _glob(net, pattern):
    import fnmatch
    return fnmatch.fnmatchcase(net, pattern)


_ = (carriersmod, flowmod, UNRESOLVED, DRIVER)
