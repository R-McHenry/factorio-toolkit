"""The look: an area of a game drawn as text, the ground and what stands on one picture (X19).

A function of a reading, the terrain of the area and, optionally, a layout; it makes no game
call (the command does the reads). One character a cell, rows running with y increasing
downward as the game draws; ``scale`` N draws one character for N by N cells.

Ground and what stands never share a character. The ground is ``.`` free, ``?`` ungenerated,
``~`` a blocking tile, ``#`` a cliff, ``t`` a tree, ``r`` a rock, ``n`` a nest and a lower-case
letter for each resource. What stands is an arrow for a belt by its direction, an upper-case
letter or a sign by kind, ``%`` a ghost of any kind and ``!`` a cell where the layout lands on
something it cannot stand on.
"""
from __future__ import annotations

from ..layout.text import natural_key
from .reading import GHOST

__all__ = ["look", "GROUND", "KINDS", "GHOST_CH", "CLASH", "OTHER", "BUDGET"]

#: ground characters, in the order a merged character takes them (the first wins)
GROUND = {"cliff": "#", "blocked": "~", "rock": "r", "tree": "t", "nest": "n",
          "free": ".", "ungenerated": "?"}
#: a resource's character; any other resource is ``x``
RESOURCES = {"iron-ore": "i", "copper-ore": "c", "coal": "k", "stone": "s",
             "uranium-ore": "u", "crude-oil": "o"}
OTHER_RESOURCE = "x"
#: what stands: a character by the catalog's kind; any other kind is ``*``
KINDS = {"underground-belt": "U", "splitter": "S", "inserter": "I", "electric-pole": "P",
         "pipe": "=", "pipe-to-ground": "H", "container": "C", "logistic-container": "C",
         "infinity-container": "C", "assembling-machine": "A", "furnace": "F",
         "mining-drill": "M", "lab": "L", "roboport": "R", "storage-tank": "T",
         "pump": "O", "offshore-pump": "O", "boiler": "B", "generator": "E",
         "solar-panel": "N", "accumulator": "Y", "beacon": "K", "radar": "D", "wall": "W",
         "gate": "G", "ammo-turret": "X", "electric-turret": "X", "fluid-turret": "X",
         "artillery-turret": "X", "rocket-silo": "Z"}
#: a transport belt by its direction (north, east, south, west)
BELTS = ("^", ">", "v", "<")
OTHER = "*"
GHOST_CH = "%"
CLASH = "!"
#: the characters of grid a look draws at most when no scale is named: the player is shown
#: about 20 KB of a command's output, and a grid cut off part way is no picture
BUDGET = 12000
#: kinds that walk over what is built, so a layout under them is no clash
WALKS = ("spider-vehicle", "spider-leg")

_WHY = {"blocked": "blocking ground", "cliff": "a cliff", "tree": "a tree", "rock": "a rock",
        "nest": "a nest", "ungenerated": "ungenerated ground", "stands": "what stands"}


def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.load()


def _ground_of(terrain):
    """cell -> (class, name) for every cell with ground other than free; and the resource
    amounts by name."""
    g = {}
    amounts = {}

    def put(cells, cls, name):
        for c in cells:
            g.setdefault(c, (cls, name))

    # the order is the precedence within a cell
    for c in terrain.ungenerated:
        g[c] = ("ungenerated", "ungenerated")
    put(terrain.cliffs, "cliff", "cliff")
    for name, cells in sorted(terrain.blocked.items()):
        put(cells, "blocked", name)
    for name, cells in sorted((terrain.rocks or {}).items()):
        put(cells, "rock", name)
    put(terrain.trees, "tree", "tree")
    for name, cells in sorted((terrain.nests or {}).items()):
        put(cells, "nest", name)
    for name, cells in sorted(terrain.resources.items()):
        put(cells, "resource", name)
        amounts[name] = sum(cells.values())
    return g, amounts


def _ground_ch(cls, name):
    if cls == "resource":
        return RESOURCES.get(name, OTHER_RESOURCE)
    return GROUND[cls]


def _entity_ch(catalog, name, d, ghost):
    if ghost:
        return GHOST_CH
    kind = catalog.kind(name)
    if kind == "transport-belt":
        return BELTS[((d or 0) % 16) // 4]
    return KINDS.get(kind, OTHER)


def _axis(x0, n, scale, width):
    """The two lines above the grid: x values, and a tick under each."""
    labels = [" "] * (n + 8)
    ticks = [" "] * n
    step = 10 * scale
    last_end = -1
    for c in range(n):
        lo = x0 + c * scale
        span = range(lo, lo + scale)
        if not any(v % step == 0 for v in span):
            if any(v % (step // 2) == 0 for v in span):
                ticks[c] = "'"
            continue
        ticks[c] = "|"
        text = str(lo)
        if c > last_end:
            for i, ch in enumerate(text):
                labels[c + i] = ch
            last_end = c + len(text)
    pad = " " * (width + 1)
    return [pad + "".join(labels).rstrip(), pad + "".join(ticks).rstrip()]


def look(reading, terrain, layout=None, *, at=(0, 0, 0), scale=None, catalog=None,
         **kw):
    """The area of ``terrain`` (its box) drawn as a grid of characters, with a header (the
    area, the tick, the scale), x and y axes, and a legend of the characters that appear.
    ``layout`` is drawn where it would stand once pasted at ``at``: over what stands where it is
    the same entity, and ``!`` on each cell where it lands on blocking ground, a cliff, a tree,
    a rock, a nest, ungenerated ground or something else that stands. ``scale`` N draws one
    character for N by N cells; without it the scale is 1, or the least that keeps the grid
    within ``BUDGET`` characters."""
    # TEST: X19 tests/test_look.py ground, a belt, a ghost, a layout's clash, the wide form
    from .match import placed
    from .views import View
    catalog = _catalog(catalog)
    x0, y0, x1, y1 = terrain.box
    w, h = x1 - x0 + 1, y1 - y0 + 1

    def inside(c):
        return x0 <= c[0] <= x1 and y0 <= c[1] <= y1

    ground, amounts = _ground_of(terrain)
    # what stands: cell -> (char, name, key, ghost)
    stands = {}
    lay = reading.layout
    standing_by = {}                # (name, origin cell, direction) -> key: the same entity
    for k in sorted(lay.entities, key=natural_key):
        e = lay.entities[k]
        s = reading.seen.get(k)
        ghost = bool(s and s.state == GHOST)
        d = lay.dir(e)
        ch = _entity_ch(catalog, e.name, d, ghost)
        standing_by[(e.name, tuple(lay.xy(e)), (d or 0) % 16)] = k
        for c in lay.cells(catalog, e):
            if inside(c):
                stands.setdefault(c, (ch, e.name, k, ghost))
    # the layout where it would stand
    planned, clash = {}, {}
    lay_keys, built = [], set()     # the layout's keys; those that already stand
    if layout is not None:
        want = placed(layout, at)
        for k in sorted(want.entities, key=natural_key):
            e = want.entities[k]
            d = want.dir(e)
            same = standing_by.get((e.name, tuple(want.xy(e)), (d or 0) % 16))
            ch = _entity_ch(catalog, e.name, d, False)
            lay_keys.append(k)
            if same is not None:
                built.add(k)
            for c in want.cells(catalog, e):
                if not inside(c):
                    continue
                st = stands.get(c)
                gr = ground.get(c, ("free", "free"))[0]
                if st is not None and st[2] != same and catalog.kind(st[1]) not in WALKS:
                    clash[c] = ("stands", st[1], e.name)
                elif st is None and gr in _WHY:
                    clash[c] = (gr, ground[c][1], e.name)
                else:
                    planned.setdefault(c, (ch, e.name, k))

    # the scale: named, or the least that keeps the grid within the budget
    if scale is None:
        scale = 1
        while ((w + scale - 1) // scale + 8) * ((h + scale - 1) // scale + 3) > BUDGET:
            scale += 1
        chosen = scale > 1
    else:
        scale = int(scale)
        if scale < 1:
            from ..report import Misuse
            raise Misuse(f"look: --scale is a whole number of cells, 1 or more, got {scale}")
        chosen = False
    cols, rows = (w + scale - 1) // scale, (h + scale - 1) // scale

    # precedence of a merged character: a clash, then what stands (and the layout), the kind
    # on most cells of the block; then a ghost, a cliff, a blocking tile, a nest; then
    # whichever of a tree, a rock or a resource is on most cells; then free, then ungenerated
    order = {"cliff": 0, "blocked": 1, "nest": 2, "tree": 3, "rock": 3, "resource": 3,
             "free": 4, "ungenerated": 5}

    def cell_ch(c):
        if c in clash:
            return CLASH, 0
        p = planned.get(c)
        if p is not None:
            return p[0], 1
        st = stands.get(c)
        if st is not None:
            return st[0], (2 if st[3] else 1)
        cls, name = ground.get(c, ("free", "free"))
        return _ground_ch(cls, name), 3 + order[cls]

    # most of a wide area is free ground: only the cells with something on them are gone through
    free = _ground_ch("free", "free"), 3 + order["free"]
    ground = {c: v for c, v in ground.items() if inside(c)}
    blocks = {}                     # (row, column) -> {char: (cells, rank)}
    for c in {*ground, *stands, *planned, *clash}:
        ch, rank = cell_ch(c)
        b = blocks.setdefault(((c[1] - y0) // scale, (c[0] - x0) // scale), {})
        b[ch] = (b[ch][0] + 1 if ch in b else 1, rank)
    grid = []
    for r in range(rows):
        line = []
        for q in range(cols):
            b = blocks.get((r, q))
            if b is None:
                line.append(free[0])
                continue
            left = min(scale, h - r * scale) * min(scale, w - q * scale) \
                - sum(n for n, _rank in b.values())
            if left:
                b[free[0]] = left, free[1]
            line.append(min(b, key=lambda k: (b[k][1], -b[k][0], k)) if len(b) > 1 else
                        next(iter(b)))
        grid.append("".join(line))

    # the legend: each character that appears, with the names it stands for and a count
    seen_ch = set("".join(grid))
    ents = {}                       # char -> {name: count}
    for k, e in lay.entities.items():
        if not any(inside(c) for c in lay.cells(catalog, e)):
            continue
        s = reading.seen.get(k)
        ch = _entity_ch(catalog, e.name, lay.dir(e), bool(s and s.state == GHOST))
        ents.setdefault(ch, {}).setdefault(e.name, 0)
        ents[ch][e.name] += 1
    if layout is not None:
        want = placed(layout, at)
        for k in lay_keys:
            e = want.entities[k]
            if k in built:              # it stands: counted once, as what stands
                continue
            if not any(inside(c) for c in want.cells(catalog, e)):
                continue
            ch = _entity_ch(catalog, e.name, want.dir(e), False)
            nm = e.name + " (layout)"
            ents.setdefault(ch, {}).setdefault(nm, 0)
            ents[ch][nm] += 1
    gcount = {}                     # (class, char) -> {name: cells}
    if len(ground) < w * h:
        gcount["free", free[0]] = {"free": w * h - len(ground)}
    for cls, name in ground.values():
        d = gcount.setdefault((cls, _ground_ch(cls, name)), {})
        d[name] = d.get(name, 0) + 1

    def names(d, unit=""):
        one = unit[:-1] if unit.endswith("s") else unit
        return ", ".join(f"{n} {v}{one if v == 1 else unit}" for n, v in sorted(d.items(),
                                                            key=lambda kv: (-kv[1], kv[0])))

    legend = []
    dirs = dict(zip(BELTS, ("north", "east", "south", "west")))
    for ch in sorted(ents, key=lambda c: (c == OTHER, c == GHOST_CH, c)):
        if ch not in seen_ch:
            continue
        what = names(ents[ch])
        if ch in dirs:
            what += f" (moving {dirs[ch]})"
        if ch == GHOST_CH:
            what = "ghost: " + what
        legend.append(f"  {ch}  {what}")
    if clash and CLASH in seen_ch:
        why = {}
        for cls, name, _lname in clash.values():
            label = f"on {_WHY[cls]}" + ("" if cls in ("cliff", "tree", "ungenerated")
                                          else f" ({name})")
            why[label] = why.get(label, 0) + 1
        legend.append(f"  {CLASH}  the layout cannot stand here: " + names(why, " cells"))
    ground_order = ("resource", "cliff", "blocked", "rock", "tree", "nest", "free",
                    "ungenerated")
    for (cls, ch), d in sorted(gcount.items(), key=lambda kv: (ground_order.index(kv[0][0]),
                                                                kv[0][1])):
        if ch not in seen_ch:
            continue
        if cls == "resource":
            what = ", ".join(f"{n} {v} cell{'s' if v != 1 else ''} ({amounts.get(n, 0):,} units)"
                             for n, v in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))
        elif cls == "free":
            what = f"free ground {d['free']} cell" + ("s" if d["free"] != 1 else "")
        elif cls in ("cliff", "tree", "ungenerated"):
            n = sum(d.values())
            what = f"{cls} {n} cell" + ("s" if n != 1 else "")
        else:
            what = names(d, " cells")
        legend.append(f"  {ch}  {what}")

    head = (f"look {x0},{y0},{x1},{y1} at tick {reading.tick}: "
            + ("1 character a cell" if scale == 1 else
               f"1 character = {scale}x{scale} cells"
               + (f" (--scale {scale}: the area is too wide to draw a character a cell)"
                  if chosen else ""))
            + "; x across, y down")
    if layout is not None:
        n_clash = len(clash)
        head += (f"; layout {layout.name or 'given'} at @{at[0]},{at[1]}"
                 + (f",{at[2]}" if len(at) > 2 and at[2] else "")
                 + f": {len(lay_keys)} entities ({len(built)} already "
                 + ("stands" if len(built) == 1 else "stand") + "), "
                 + (f"{n_clash} cells where it cannot stand (!)" if n_clash
                    else "every cell clear"))
    ylabels = [str(y0 + r * scale) for r in range(rows)]
    width = max(len(s) for s in ylabels) if ylabels else 1
    lines = [head] + _axis(x0, cols, scale, width)
    lines += [f"{lab:>{width}} {row}" for lab, row in zip(ylabels, grid)]
    if scale > 1:
        lines.append(f"legend (each character the first of: {CLASH} the layout cannot stand, "
                     f"what stands (the kind on most cells), {GHOST_CH} a ghost, "
                     f"# cliff, ~ blocking ground, n nest, whichever of t tree, r rock or an ore "
                     f"is on most cells, . free, ? ungenerated; entities counted, ground in "
                     f"cells):")
    else:
        lines.append("legend (entities counted, ground in cells):")
    lines += legend
    rows_out = tuple(sorted((c, v[2], v[0], v[1]) for c, v in clash.items()))
    return View(rows=rows_out, lines=tuple(lines))
