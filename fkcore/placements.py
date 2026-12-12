"""fkcore.placements: the registry of what was pasted, one record per artifact (3.1, PLAN-3.1
31-placements; Rory 11-08).

Agents either track objects in the world with the toolkit, or they don't; a design that meets
something it didn't paste reports a MISMATCH line (``--over-foreign``, ``fk adopt`` and ``fk own``
take it). "Several small adjustments at those points beat a big world-object tracking system"
(Rory 11-08). So the registry is a json file per surface, ``out/placements/<surface>.json``, next to the per-entity
record ``out/own/<surface>.json`` (``fkcore.own``, which stays underneath: what the applies pasted,
entity by entity). It lives in ``out`` because it is a record of the world, not a design input
(nothing in ``game/`` reads it to lay anything out), and per surface because areas are.

One record per paste, replaced on a rebuild (the same id, or the same module pasted inside its
old area), never piled up. ``origin`` is a cell and ``area`` a box, its first and last cells:

    {"id": "iron", "surface": "nauvis", "module": "smelting", "instance": "iron",
     "artifact": "store:3f2a...", "origin": [40, -20], "rot": 0, "area": [40, -20, 69, 9],
     "tick": 123456, "label": "fk build nauvis.build.fkb", "source": "build",
     "file": null, "count": 212}

- ``fk build``'s apply writes one per factory (plot) in the paste, id = the factory's name on the
  surface, plus ``shared`` for the surface's own entities (cover roboports, shared infra);
- a build alone (``fkcore.alone``) writes one into the game's registry for its slot;
- ``fk paste FILE --at X,Y [--rot R] [--as NAME]`` writes one for the captured Literal file or
  blueprint it pasted as ghosts (``source: paste``, ``file``);
- ``fk register AREA MODULE[/INSTANCE] | --as NAME`` says what stands in AREA is that artifact.

The artifact key is the compile store's key when the module has one (``store:<key>``,
``fkcore.compiled``), else a hash of the pasted rows relative to the origin (``rows:<sha>``).

What reads it: ``sense`` (a standing entity inside a placement that is not this design's is
``placed``, explained, not a foreign change; on a design tile it is a MISMATCH whose owner is the
placement), ``fk look ID`` / ``fk diff ID`` (the placement's area, headed by its module and
origin), ``fk capture --from ID`` (the selection as source, anchored where it stands), ``fk adopt
ID``. The file says it holds boxes of cells (``"cells": true``); ``load`` refuses one that does
not. Pure but for ``load`` / ``save``;
stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass, field

from . import cells
from . import fkp as fkpmod

__all__ = ["Record", "path", "load", "save", "put", "put_all", "unique_id", "rows_key", "cell_rows",
           "artifact_of", "from_apply", "explaining", "at", "find", "resolve", "head", "lines",
           "paste_rows", "SHARED"]

#: the id of the surface's own entities in a build's paste (no plot)
SHARED = "shared"


@dataclass
class Record:
    id: str
    surface: str
    module: str                        # the module (or --as NAME, or the surface for SHARED)
    instance: str | None = None        # the factory / instance on the surface, when it has one
    artifact: str | None = None        # store:<key> | rows:<sha> | None (register: unknown)
    origin: list = field(default_factory=lambda: [0, 0])     # a cell
    rot: int = 0
    area: list = field(default_factory=lambda: [0, 0, 0, 0])  # a box: first and last cells
    tick: int | None = None
    label: str = ""
    source: str = "build"              # build | alone | paste | register
    file: str | None = None            # fk paste: the file pasted (relative to the game folder)
    count: int = 0                     # entities in the paste
    #: 41-hull (PLAN-ORGANIC H4): the placement's frame as row runs ``[[y, x0, x1], ...]``
    #: (columns x0 to x1 of row y, both included) on the map when it is not its ``area`` box (a
    #: shaped module); None for a box
    frame: list | None = None

    def contains(self, x, y):
        """True when cell (x, y) is inside the record's area: its frame's cells when it has one,
        else its box."""
        if self.frame:
            return any(ry == y and a <= x <= b for ry, a, b in self.frame)
        return cells.in_box(self.area, (x, y))

    def as_json(self):
        return asdict(self)


def path(game, surface):
    # exp10: the planner's registry when fk sim runs the command (FK_RECORDS: own.path)
    return os.path.join(os.environ.get("FK_RECORDS") or game, "out", "placements",
                        f"{surface}.json")


def load(game, surface):
    """{id: Record} of ``surface``'s registry; {} when there is none yet. A file without
    ``"cells": true`` holds half-open areas and is a ValueError."""
    p = path(game, surface)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as fh:
        data = json.load(fh)
    out = {}
    if data.get("cells") is not True:
        raise ValueError(f"{p}: this placements file does not hold boxes of cells: delete it and "
                         "register the placements again")
    for row in data.get("placements") or ():
        try:
            rec = Record(**{k: row.get(k) for k in Record.__dataclass_fields__ if k in row})
        except TypeError:
            continue
        out[rec.id] = rec
    return out


def save(game, surface, records):
    p = path(game, surface)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    rows = [records[k].as_json() for k in sorted(records, key=fkpmod.natural_key)]
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"surface": surface,
                   "about": "what was pasted, one record per artifact (fkcore.placements)",
                   "cells": True, "placements": rows}, fh, indent=1)
        fh.write("\n")


def put(records, rec):
    """``records`` with ``rec`` in it: a record of the same id goes (a rebuild replaces, it does
    not pile up). -> records."""
    records = dict(records or {})
    records[rec.id] = rec
    return records


def put_all(game, surface, recs):
    """Load, put each of ``recs``, save. -> the registry."""
    records = load(game, surface)
    for rec in recs:
        records = put(records, rec)
    save(game, surface, records)
    return records


def unique_id(records, stem, module, origin):
    """The id for a paste of ``module`` at ``origin`` named by ``stem``: an existing record of the
    same module whose area holds the origin (a rebuild: its id), else ``stem``, ``stem-2``, ...
    not yet taken."""
    for rec in records.values():
        if rec.module == module and rec.contains(*origin):
            return rec.id
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(stem)).strip("-") or "paste"
    name, n = stem, 2
    while name in records:
        name, n = f"{stem}-{n}", n + 1
    return name


def cell_rows(rows, cat=None):
    """Codec rows (the game's positions) as the rows :func:`rows_key` takes: each ``x``, ``y``
    its origin cell (``cat.origin_of``; ``cat`` None takes the default catalog)."""
    from .codec import default_catalog
    cat = default_catalog(cat)
    out = []
    for r in rows:
        x, y = cat.origin_of(r["name"], float(r["x"]), float(r["y"]), r.get("direction"))
        out.append({"name": r["name"], "x": x, "y": y, "direction": r.get("direction")})
    return out


def rows_key(rows, origin=(0, 0)):
    """``rows:<sha>`` over the pasted rows' names, origin cells relative to the cell ``origin``
    and directions: the artifact key of a paste no compile store entry stands for. ``rows``:
    ``{name, x, y, direction}`` at their origin cells (scene things are; codec rows go through
    :func:`cell_rows`)."""
    ox, oy = origin
    rel = sorted(((r["name"], r["x"] - ox, r["y"] - oy, r.get("direction")) for r in rows),
                 key=lambda q: (q[0], q[1], q[2], -1 if q[3] is None else q[3]))
    blob = json.dumps(rel, separators=(",", ":"))
    return "rows:" + hashlib.sha1(blob.encode()).hexdigest()[:12]


def artifact_of(out, module, rows, origin=(0, 0), cat=None):
    """The compile store's current key for ``module`` (``store:<key>``) when it has one under
    ``out``, else :func:`rows_key` of the codec rows ``rows``."""
    if out and module:
        from . import compiled
        key = compiled.current(out, module)
        if key:
            return f"store:{key}"
    return rows_key(cell_rows(rows, cat), origin)


def _factory_of(src, s):
    """The plot (factory) a composed key belongs to, or None for the surface's own."""
    local = src.split(":", 1)[-1]
    first = local.split("/", 1)[0]
    return first if first in s.plots else None


def from_apply(s, rows, cat, modules=None, out=None, tick=None, label=""):
    """The records of a build's paste of ``rows`` (its codec rows, ``apply.scope_rows``) on the
    composed surface ``s``: one per plot with rows in the paste (id = the factory, origin and
    rot the plot's, area the plot's box grown to its rows), plus ``SHARED`` for the surface's own
    rows. ``modules``: {factory: module name} (the surface file's places)."""
    from .apply import scope_area
    by = {}
    for r in rows:
        by.setdefault(_factory_of(r["src"], s), []).append(r)
    recs = []
    for factory, mine in sorted(by.items(), key=lambda kv: (kv[0] is None, kv[0] or "")):
        box = scope_area(mine, cat, margin=0)
        if factory is None:
            recs.append(Record(SHARED, s.name, s.name, None, rows_key(cell_rows(mine, cat)),
                               [box[0], box[1]], 0, list(box), tick, label, "build", None,
                               len(mine)))
            continue
        p = s.plots[factory]
        module = (modules or {}).get(factory) or p.params.get("module") or factory
        area = list(cells.union(p.box(), box))
        recs.append(Record(factory, s.name, module, factory,
                           artifact_of(out, module, mine, p.corner(), cat), list(p.corner()),
                           int(p.rot), area, tick, label, "build", None, len(mine)))
    return recs


def explaining(records, s):
    """The records that explain standing entities for a diff of the composed surface ``s``: every
    placement but the design's own (its plots' ids and ``SHARED``): those are explained by the
    design and the own record, and what stands in them and is not the design's is the diff's
    difference, as before."""
    mine = set(s.plots) | {SHARED}
    return [records[k] for k in sorted(records or {}, key=fkpmod.natural_key) if k not in mine]


def at(records, x, y):
    """The first record (by id) whose area holds cell (x, y), or None."""
    recs = list(records.values()) if isinstance(records, dict) else list(records or ())
    for rec in sorted(recs, key=lambda r: fkpmod.natural_key(r.id)):
        if rec.contains(x, y):
            return rec
    return None


def find(game, pid, surface=None):
    """(surface, Record) of placement ``pid`` in ``surface``'s registry, or in every registry of
    the game when none is named; None when there is none."""
    folder = os.path.dirname(path(game, "x"))                  # FK_RECORDS on the planner
    names = [f"{surface}.json"] if surface else (sorted(os.listdir(folder))
                                                 if os.path.isdir(folder) else [])
    for name in names:
        if not name.endswith(".json"):
            continue
        recs = load(game, name[:-5])
        if pid in recs:
            return name[:-5], recs[pid]
    return None


def is_area(text):
    return bool(re.fullmatch(r"-?\d+,-?\d+,-?\d+,-?\d+", (text or "").strip()))


def resolve(game, text, surface=None):
    """``X0,Y0,X1,Y1`` -> (None, area); a placement id -> (its Record, its area). An area is a
    box, its first and last cells. KeyError when the id is unknown (its text names the ids there
    are)."""
    if is_area(text):
        return None, cells.area(text)
    got = find(game, text, surface)
    if got is None:
        have = []
        folder = os.path.dirname(path(game, "x"))
        if os.path.isdir(folder):
            for name in sorted(os.listdir(folder)):
                if name.endswith(".json"):
                    have += sorted(load(game, name[:-5]))
        raise KeyError(f"no placement {text!r}" + (f" (placements: {', '.join(have[:12])}"
                                                   f"{' ...' if len(have) > 12 else ''})"
                                                   if have else " (no placements recorded yet)"))
    return got[1], tuple(got[1].area)


def head(rec):
    """One line that says what the placement is, in source terms."""
    what = rec.module if not rec.instance or rec.instance == rec.module \
        else f"{rec.module} as {rec.instance}"
    out = (f"placement {rec.id}: {what} at {fkpmod.fmt(rec.origin[0])},{fkpmod.fmt(rec.origin[1])}"
           + (f" rot {rec.rot}" if rec.rot else "")
           + f", area {cells.area_text(rec.area)}, {rec.count} entities")
    if rec.artifact:
        out += f", {rec.artifact}"
    out += f" ({rec.source}" + (f" of {rec.file}" if rec.file else "") \
        + (f", tick {rec.tick}" if rec.tick is not None else "") + ")"
    return out


def lines(records):
    """The registry as a listing."""
    if not records:
        return ["placements: none recorded yet (a build's apply, fk paste, fk register write them)"]
    return [f"placements: {len(records)}"] + [f"  {head(records[k])}"
                                              for k in sorted(records, key=fkpmod.natural_key)]


def turned(cat, name, cell, d, rot):
    """An entity of ``name`` at origin ``cell`` facing ``d``, turned ``rot`` quarter turns
    clockwise about cell (0, 0) (G9): -> (its origin cell, its direction). Its cells turn with
    it. One with no direction keeps none where its turned cells stand as its north footprint (a
    square one, by the origin of the turned box); a turned one that isn't square gets the turn
    as its direction."""
    rot = int(rot) % 4
    if not rot:
        return tuple(cell), d
    if d is not None:
        return cells.turn(cell[0], cell[1], rot), cells.turn_dir(d, rot)
    box = cells.turn_box(cat.box(name, tuple(cell), None), rot)
    w, h = cat.size(name)
    if cells.box_size(box) != (w, h):
        return cells.turn(cell[0], cell[1], rot), cells.turn_dir(None, rot)
    low = cells.north_box((w, h))
    return (box[0] - low[0], box[1] - low[1]), None


def paste_rows(file, inst, cat, at, rot=0):
    """The codec rows of a Literal file (``fkcore.literal``: a blueprint string, a ``{"bp"}`` or
    an entity list, a capture's file) placed with its own origin, the file's cell (0, 0), on cell
    ``at`` and turned ``rot`` quarter turns clockwise about it (3.0.1: origins, not edges; G17).
    Keyed ``<inst>/<name><k>`` as a Literal's entities are, with their settings and circuit
    wires; each row at its game position (``cat.centre_of``), the blueprint's side."""
    from . import literal
    ents, _size, (x0, y0) = literal.import_entities(file, inst, cat)
    rows = []
    for e in ents:
        ex, ey = e.xy(e.node)                   # the Literal's own frame, its first cell (0, 0)
        (tx, ty), d = turned(cat, e.name, (ex + x0, ey + y0), e.d(e.node), rot)
        gx, gy = cat.centre_of(e.name, (at[0] + tx, at[1] + ty), d)
        rows.append({"src": e.key, "name": e.name, "x": _num(gx), "y": _num(gy),
                     "direction": d, "attrs": dict(e.attrs)})
    return rows


def _num(v):
    return int(v) if v == int(v) else v


#: 68-paste P3: the owner of an ``fk paste``'s rows in the own record and its design:
#: ``<surface>:paste/<placement id>/<name><k>``
PASTE_OWNER = "paste"


def paste_head(surface, pid):
    """The key prefix of placement ``pid``'s rows (``fk paste``) on ``surface``."""
    return f"{surface}:{PASTE_OWNER}/{pid}/"


def paste_key(key):
    """``paste_head``'s inverse: (surface, placement id, the row's own key) of an own-record key
    a paste wrote, or None for any other key."""
    surface, sep, rest = str(key or "").partition(f":{PASTE_OWNER}/")
    if not sep or "/" not in rest:
        return None
    pid, row = rest.split("/", 1)
    return surface, pid, row


def paste_surface(surface, pid, rows, cat, wires=()):
    """68-paste P3: the design an ``fk paste`` applies, a composed surface holding the pasted
    rows (:func:`paste_rows`) alone, keyed under :func:`paste_head`, so the paste runs on the
    engine a build runs on (``apply.apply``): what stands is diffed and classified, upgraded,
    turned and written in place, foreign things hold their tiles, and the own record keeps it.
    ``wires`` (5.0.11, exp10 finding 17): ``fkp.Wire`` records whose ends are the rows' own keys
    (a pasted layout's ``w`` lines), keyed under the head as the rows are; before it, a sim paste
    of a .fkp dropped them, and robots built its combinators with no wire at all."""
    from . import compose, fkp as fkpmod
    ps = compose.Surface(name=surface)
    head = paste_head(surface, pid)
    for row in rows:
        key = head + str(row["src"]).split("/", 1)[-1]
        d = row.get("direction")
        # the codec row's game position -> the entity's origin cell (the game boundary)
        x, y = cat.origin_of(row["name"], float(row["x"]), float(row["y"]), d)
        tiles = tuple(sorted(cat.cells(row["name"], (x, y), d)))
        ps.entities[key] = compose.Placed(key, row["name"], x, y, d,
                                          dict(row.get("attrs") or {}), None, tiles)
        for tile in tiles:
            ps.tiles[tile] = key
    ps.wires = fkpmod.sort_wires(fkpmod.Wire(w.net, w.colour, head + w.a, head + w.b)
                                 for w in wires or ())
    return ps
