"""The views: functions of a reading and, optionally, a layout (X2, X5, X6).

``inspect``, ``walk``, ``compare`` (``fk.game.compare``), ``census``, ``stock`` and ``look``
(``fk.game.look``, which also takes the terrain of the area: X19). No view
makes a game call of its own. A view prints the same lines with and without a layout: with one,
a line names the path and the declared net; without one, the cell and the found net (X5). The
naming is the first two columns of a line; every other column is the same either way.

Entities the layout does not explain are in every view under their found nets (X6): a view
matches the layout first (X4), then fills each remaining carrier's net from the nets that
stand (X3).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..geom import cells as _cells
from ..layout.text import DIR_NAMES, natural_key
from ..report import Result, Finding, Misuse
from .reading import GHOST, ORDERED_OUT, STANDING

__all__ = ["View", "inspect", "walk", "census", "stock", "look", "line_of", "prepared"]


@dataclass(frozen=True)
class View(Result):
    rows: tuple = ()


def prepared(reading, layout=None, *, at=(0, 0, 0), record=None, catalog=None):
    """The reading a view works on: matched to ``layout`` when one is given (X4), then with the
    nets that stand (X3) so no entity is without one (X6). A reading already prepared is
    returned as it is."""
    from . import found, match
    if layout is not None:
        reading = match.match(reading, layout, at=at, record=record, catalog=catalog)
    if not reading.nets:
        reading = found.found_nets(reading, catalog=catalog)
    return reading


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.load()


def _where(layout, key) -> str:
    x, y = layout.xy(layout.entities[key])
    return f"{x},{y}"


def _items(holds, labels=None) -> str:
    """``item=count`` pairs, most first."""
    tot = {}
    for label, item, n in holds:
        if labels is None or label in labels:
            tot[item] = tot.get(item, 0) + n
    return " ".join(f"{i}={n:g}" for i, n in sorted(tot.items(), key=lambda kv: (-kv[1], kv[0])))


def line_of(reading, key: str, layout=None) -> str:
    """One entity's line: its path and declared net when matched, else its cell and found net
    (X5), then its name, direction, state, what it asks the logistic network for, what is
    ordered into it and has not arrived, what it holds and what it is doing (``request
    stone=80 | chest stone=50``, ``awaits uranium-fuel-cell=10``)."""
    # TEST: X2 tests/test_runner_pass_views.py a requester's requests are on its inspect line
    lay = reading.layout
    e = lay.entities[key]
    s = reading.seen.get(key)
    from .reading import Seen
    s = s or Seen()
    who = s.path or _where(lay, key)
    net = s.net or "-"
    d = lay.dir(e)
    head = f"{who} {net} {e.name} {DIR_NAMES[(d or 0) % 16]}"
    if e.attr("recipe"):
        head += f" [{e.attr('recipe')}]"
    if s.state == GHOST:
        head += " ghost"
    elif s.state == ORDERED_OUT:
        head += " DECON"
    if s.doing:
        head += f" {s.doing}"
    if s.upgrade:
        head += f" ->{s.upgrade}"
    parts = []
    if s.requests:                  # what it asks for, beside what it holds (X2)
        parts.append("request " + " ".join(f"{i}={n:g}" for i, n in s.requests))
    if s.awaits:                    # ordered in, robots still to bring it (X2)
        parts.append("awaits " + " ".join(f"{i}={n:g}" for i, n in s.awaits))
    lanes = {}
    for label, item, n in s.holds:
        if label.startswith("lane"):
            lanes.setdefault(label, []).append((label, item, n))
    if lanes:
        parts.append(" ".join(f"{k} {_items(v)}" for k, v in sorted(lanes.items())))
    by_label = {}
    for label, item, n in s.holds:
        if not label.startswith("lane"):
            by_label.setdefault(label, []).append((label, item, n))
    for label, v in sorted(by_label.items()):
        parts.append(f"{label} {_items(v)}")
    if s.progress:
        parts.append(f"progress {s.progress:.0%}")
    return head + (" | " + " | ".join(parts) if parts else "")


def _order(reading, keys):
    lay = reading.layout
    return sorted(keys, key=lambda k: (lay.xy(lay.entities[k])[::-1], natural_key(k)))


def inspect(reading, layout=None, *, limit=None, names=(), ghosts: bool = False,
            carry=(), at=(0, 0, 0), record=None, catalog=None, **kw) -> View:
    """What stands in the area, one line for each entity, every one unless ``limit`` is given.
    ``names`` keep those only, ``ghosts`` only ghosts, ``carry`` only carriers holding any of
    those items."""
    reading = prepared(reading, layout, at=at, record=record, catalog=catalog)
    keys = list(reading.layout.entities)
    if names:
        keys = [k for k in keys if reading.layout.entities[k].name in names]
    if ghosts:
        keys = [k for k in keys if reading.seen[k].state == GHOST]
    if carry:
        want = set(carry)
        keys = [k for k in keys if want & {i for _l, i, _n in reading.seen[k].holds}]
    keys = _order(reading, keys)
    ng = sum(1 for k in keys if reading.seen[k].state == GHOST)
    a = reading.area
    head = (f"inspect: {len(keys)} entities in {a[0]},{a[1]},{a[2]},{a[3]} at tick "
            f"{reading.tick}" + (f" ({ng} ghosts)" if ng else ""))
    lines = [head] + [line_of(reading, k) for k in (keys if limit is None else keys[:limit])]
    if limit is not None and len(keys) > limit:
        lines.append(f"... {len(keys) - limit} more (--limit {limit})")
    return View(rows=tuple(keys), lines=tuple(lines))


def census(reading, layout=None, *, at=(0, 0, 0), record=None, catalog=None, **kw) -> View:
    """Counts by name (and recipe): standing, ghosts, ordered out."""
    reading = prepared(reading, layout, at=at, record=record, catalog=catalog)
    lay = reading.layout
    groups = {}
    for k, e in lay.entities.items():
        g = groups.setdefault((e.name, e.attr("recipe") or ""),
                              {STANDING: 0, GHOST: 0, ORDERED_OUT: 0, "x": 0, "y": 0, "n": 0,
                               "doing": {}})
        s = reading.seen[k]
        g[s.state] += 1
        x, y = lay.xy(e)
        g["x"] += x
        g["y"] += y
        g["n"] += 1
        if s.doing:
            g["doing"][s.doing] = g["doing"].get(s.doing, 0) + 1
    rows, lines = [], [f"census: {len(lay.entities)} entities at tick {reading.tick}"]
    for (name, rc), g in sorted(groups.items(), key=lambda kv: (-kv[1]["n"], kv[0])):
        rows.append((name, rc, g["n"], g[STANDING], g[GHOST], g[ORDERED_OUT]))
        states = ", ".join(f"{v} {k}" for k, v in sorted(g["doing"].items(),
                                                         key=lambda kv: (-kv[1], kv[0])))
        counts = f"standing {g[STANDING]}" + (f" ghost {g[GHOST]}" if g[GHOST] else "") + (
            f" ordered-out {g[ORDERED_OUT]}" if g[ORDERED_OUT] else "")
        lines.append(f"{g['n']:6d}  {name}" + (f" [{rc}]" if rc else "")
                     + f"  around {g['x'] // g['n']},{g['y'] // g['n']}  {counts}"
                     + (f"  {states}" if states else ""))
    return View(rows=tuple(rows), lines=tuple(lines))


def stock(reading, layout=None, *, at=(0, 0, 0), record=None, catalog=None, **kw) -> View:
    """What the area holds, by item: in chests, in machines, on belts, in hands and in fluid
    boxes."""
    catalog = _catalog(catalog)
    reading = prepared(reading, layout, at=at, record=record, catalog=catalog)
    lay = reading.layout
    by = {}
    for k, e in lay.entities.items():
        s = reading.seen[k]
        if s.state == GHOST:
            continue
        kind = catalog.kind(e.name)
        for label, item, n in s.holds:
            if label.startswith("lane"):
                where = "belts"
            elif label == "fluid":
                where = "fluids"
            elif label == "hand":
                where = "hands"
            elif kind in ("container", "logistic-container", "infinity-container"):
                where = "chests"
            else:
                where = "machines"
            by.setdefault(item, {}).setdefault(where, 0)
            by[item][where] += n
    rows, lines = [], [f"stock: {len(by)} items at tick {reading.tick}"]
    for item, w in sorted(by.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        for where, n in sorted(w.items()):
            rows.append((item, where, n))
        lines.append(f"{item:28s} " + "  ".join(f"{where} {n:g}" for where, n in sorted(w.items())))
    return View(rows=tuple(rows), lines=tuple(lines))


# -- walk ----------------------------------------------------------------------------------------

def _net_named(reading, name):
    for n in reading.nets:
        if n.path == name:
            return n
    hits = [n for n in reading.nets if name in n.path]
    return hits[0] if len(hits) == 1 else None


def walk(reading, net: str, layout=None, *, at=(0, 0, 0), record=None, catalog=None,
         **kw) -> View:
    """One net walked from its drivers to its consumers: each carrier in flow order with what
    it holds, and where the flow stops. ``net`` is a declared net's path or a found net's name."""
    catalog = _catalog(catalog)
    reading = prepared(reading, layout, at=at, record=record, catalog=catalog)
    lay = reading.layout
    found = _net_named(reading, net)
    keys = set(found.carriers) if found else set()
    if not keys:
        keys = {k for k, s in reading.seen.items() if s.net and (s.net == net or net in
                s.net.replace("|", " ").split())}
    if not keys:
        return View(findings=(Finding("no-net", net, "no carrier of that net in the reading"),),
                    lines=(f"walk {net}: nothing stands on it",))
    cell_key = {}
    for k in keys:
        for c in lay.cells(catalog, lay.entities[k]):
            cell_key[c] = k
    kind = {k: catalog.kind(lay.entities[k].name) for k in keys}

    def after(k):
        e = lay.entities[k]
        if kind[k] in ("pipe", "pipe-to-ground", "storage-tank", "inserter"):
            return []
        sx, sy = _cells.side_step(_cells.side_of_dir((lay.dir(e) or 0) % 16))
        out = []
        if kind[k] == "underground-belt" and e.attr("ug") == "in":
            x, y = lay.xy(e)
            for n in range(1, int(catalog.entity(e.name).get("max_distance") or 5) + 1):
                o = cell_key.get((x + sx * n, y + sy * n))
                if (o and kind[o] == "underground-belt" and lay.entities[o].attr("ug") == "out"
                        and lay.dir(lay.entities[o]) == lay.dir(e)):
                    return [o]
            return []
        for c in lay.cells(catalog, e):
            o = cell_key.get((c[0] + sx, c[1] + sy))
            if o and o != k and o not in out:
                out.append(o)
        return out

    nxt = {k: after(k) for k in keys}
    fed = {o for v in nxt.values() for o in v}
    heads = _order(reading, [k for k in keys if k not in fed and kind[k] != "inserter"]) or \
        _order(reading, list(keys))
    order, seen_k = [], set()
    stack = list(reversed(heads))
    while stack:
        k = stack.pop()
        if k in seen_k:
            continue
        seen_k.add(k)
        order.append(k)
        stack.extend(reversed(nxt.get(k, [])))
    for k in _order(reading, keys):                 # pipes, inserters and what the walk missed
        if k not in seen_k:
            order.append(k)
    lines = [f"walk {found.path if found else net}: {len(keys)} carriers"
             + (f", carrying {' '.join(found.items)}" if found and found.items else "")]
    if found:
        for c in found.drivers():
            lines.append(f"  from {c.name} at {c.cell[0]},{c.cell[1]}"
                         + (f" ({' '.join(c.items)})" if c.items else ""))
    for k in order:
        lines.append("  " + line_of(reading, k))
    stops = [k for k in order if kind[k] in ("transport-belt", "underground-belt", "splitter")
             and not nxt.get(k)]
    for k in stops:
        e = lay.entities[k]
        sx, sy = _cells.side_step(_cells.side_of_dir((lay.dir(e) or 0) % 16))
        x, y = lay.xy(e)
        beyond = lay.at(catalog, (x + sx, y + sy))
        lines.append(f"  stops at {x},{y}: " + (f"into {beyond.name}" if beyond
                                                else "nothing beyond"))
    if found:
        for c in found.consumers():
            lines.append(f"  to {c.name} at {c.cell[0]},{c.cell[1]}"
                         + (f" ({' '.join(c.items)})" if c.items else ""))
    return View(rows=tuple(order), lines=tuple(lines))

# TEST: X2 every view runs on a saved reading with no game
# TEST: X5 a view's lines with and without a layout differ only in the naming columns
# TEST: X6 an unexplained entity appears in every view under its found net


from .look import look  # noqa: E402  (the text picture of an area, X19)
