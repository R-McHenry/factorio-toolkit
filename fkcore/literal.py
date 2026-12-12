"""fkcore.literal: entities from a blueprint or an entity list, as a Literal's pinned entities.

``Literal<file="plant-w3.json", box="x0,y0,x1,y1">`` (CORE-V1.md §5): every entity is written by
hand somewhere else, here a file in the game codebase. Two file shapes are read:

- the kickoff's entity list (``v4-hand/kickoff/plant-w3.json``): ``{"entities": [{name, wx, wy,
  d}, ...]}`` in world positions (``bx``/``by`` or ``x``/``y`` are accepted too). When the file
  also holds its blueprint (``"bp": "0e..."``), each entity takes its game settings from the
  blueprint entity of the same name at its blueprint position (``bx``/``by``, else its world
  position);
- a blueprint string (a ``.txt`` holding one, or a JSON ``{"bp": "0e..."}`` without an entity
  list), read with ``fkcore.codec``;
- 4.0.31: a hand entity list (``fkcore.hand``: a text file of ``NAME X Y [DIR] [key=value ...]``
  lines, X Y the top-left tile in the file's own frame), read as the blueprint it makes; its
  machines are named as a capture names them (``asm1``, ``furnace1``, ...).

A bare JSON list of entities is the entity list too (1.4.2: the 2005 player's ``[{name, x, y}]``
file read as a blueprint string, "a blueprint string starts with a version digit"). A listed entity
may set itself (2.0.16): ``recipe``, ``ug``, ``config`` (the game's fields as JSON text), or the
sugar ``request`` ({"logistic-robot": 50}) and ``request_filters``, so a two-entity fixture needs no
blueprint at all.

The game settings travel verbatim (``fkcore.codec``): ``recipe``, an underground's ``ug``, every
other game field as ``config`` JSON (a requester's request, an inserter's circuit condition, a
reactor's temperature read), and each circuit wire between two entities inside the box as
``wire``. V1 has no circuit model, so only a Literal carries them. Copper wires are not kept: the
codec derives them.

The file holds the game's positions; the reader turns each into its origin cell and direction
(``cat.origin_of``, the game boundary: blueprint tile (x, y) is cell (x, y), SPEC G19), and
everything after it is cells. A position the entity's size can't stand at (old blueprint formats
put some half a tile off) is taken at the nearest one it can, and the import says so.

``box`` (``x0,y0,x1,y1``, its first and last cells) keeps the entities whose origin cell lies
inside it and is the Literal's frame. Without a box the frame is the box of the entities' cells.
3.0.1 (origins, not edges): the frame is only the Literal's extent. Its origin is the file's own
cell (0, 0), and ``@(x, y)`` puts that cell at (x, y) (``expand.origin_hints``), so a file that
grows west or north moves nothing that stood, and several Literals cut from one capture at one
``@(x, y)`` sit as they stood.

2.1 (PLAN-2.1 H): a JSON file may name its machines, ``"names": {"asm10": 37}``, a name to the
index of an entity in the file's list (from 0; a blueprint's entity order when the file holds
only ``bp``). ``automall.asm10`` is then a net end like any machine's (``names_of``, read by
``fkcore.elaborate``). ``fk capture`` writes a name for each machine it captures.

3.0 (Literal ports, FRICTION-REVIEW-3.0 U4): a JSON file may name its ports, ``"ports":
{"heavy": {"carrier": 12, "side": "e"}}``: a pipe or belt of the file (its index) and the frame
edge it meets (n, e, s, w, in the file's own frame). ``plant.heavy`` is then a net end on that edge,
as a module's port is: a net into it ends on the tile beside the carrier on that side, a net out
of it starts there, and the carrier's whole group of touching pipes (or belts) carries the net
(``ports_of``), so no other net's pipe may stand beside it.

Keys are ``<inst>/<prototype><k>`` in file order. Carriers get a net by connectivity, since a file
has no netlist: each group of touching pipes is ``<inst>/fluid<k>``, each group of touching belts
``<inst>/belt<k>``, each inserter ``<inst>/hand<k>`` (one inserter is a route). Rename them in source
when they matter. Pure, stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re

from . import cells
from . import codec
from . import fkp as fkpmod
from . import snapshot
from .transform import Node

__all__ = ["LiteralError", "read_entities", "cell_rows", "import_entities", "signature",
           "names_of", "machine_names", "ports_of", "SIDES"]

#: a port's side: the frame edge, as a heading (N E S W = 0..3)
SIDES = {"n": 0, "e": 1, "s": 2, "w": 3}

_DIRS = {0, 4, 8, 12}
_PIPES = ("pipe", "pipe-to-ground", "pump")
_BELTS = ("transport-belt", "underground-belt", "splitter", "loader", "loader-1x1")
#: the attrs of a blueprint row that are the game's own settings (net and tags.fkp are not)
_SETTINGS = ("recipe", "ug", "config", "pick", "drop")   # 3.0: an inserter's own vectors
#: exp10 finding 16: a listed entity's keys that say where it stands, or that the list reads as sugar
_PLACE_KEYS = frozenset({"name", "x", "y", "wx", "wy", "bx", "by", "position", "d",
                         "direction", "request", "request_filters"})


class LiteralError(ValueError):
    pass


#: 2.1.32: {(path, text digest): (rows, wires)}: a capture's 6000-entity blueprint was decoded again
#: for every Literal cut from it (a 9-bay loop: 36 s of elaborate, mostly this)
_PARSED = {}


def read_entities(path, cat=None):
    """The file's entities as [(name, x, y, dir, settings)], x, y each one's origin cell, and its
    circuit wires: :func:`_read_entities` read through the game boundary (:func:`cell_rows`),
    once per file text (callers get their own lists). ``cat`` None takes the default catalog."""
    rows, wires, _drops, _snaps = _parsed(path, cat)
    return [(n, x, y, d, dict(st)) for n, x, y, d, st in rows], list(wires)


def read_drops(path):
    """exp10 finding 16: {row index: [what of that listed entity is dropped, and why]} of a JSON entity
    list: the keys a Literal can't carry (a field the codec writes from the row itself)."""
    return {k: list(v) for k, v in _parsed(path)[2].items()}


def _parsed(path, cat=None):
    cat = codec.default_catalog(cat)
    text = snapshot.read(path)
    key = (os.path.abspath(path), hashlib.sha1(text.encode("utf-8")).hexdigest(), id(cat))
    if key not in _PARSED:
        if len(_PARSED) > 256:
            _PARSED.clear()
        drops = {}
        rows, wires = _read_entities(path, drops)
        rows, snaps = cell_rows(rows, cat)
        _PARSED[key] = (rows, wires, drops, snaps)
    return _PARSED[key]


def cell_rows(rows, cat):
    """Rows at the game's positions -> (rows at their origin cells, {row index: the position it
    was snapped from}). The game boundary (``cat.origin_of``); a position the entity's size can't
    stand at is snapped to the nearest one it can (:func:`_snap`). A name the catalog lacks is at
    the cell under its position (the import refuses it)."""
    out, snaps = [], {}
    for k, (name, gx, gy, d, settings) in enumerate(rows):
        if not cat.has_entity(name):
            x, y = cells.cell_of(gx, gy)
        else:
            try:
                x, y = cat.origin_of(name, gx, gy, d)
            except ValueError:
                x, y = _snap(cat, name, gx, gy, d)
                snaps[k] = (gx, gy)
        out.append((name, x, y, d, settings))
    return out, snaps


def _read_entities(path, drops=None):
    """-> (rows, wires) from an entity-list JSON or a blueprint string file. rows: [(name, x, y,
    dir, settings)] in file order, ``settings`` the entity's game settings (``recipe``, ``ug``,
    ``config``); wires: the circuit wires [(i, ci, j, cj)] between rows, as row indices.

    A listed entity may set itself: ``recipe``, ``ug`` and ``config`` verbatim, or the sugar
    ``request`` ({"logistic-robot": 50}) / ``request_filters`` (the game's own fields), turned into
    ``config`` (2.0.16: before this, a two-entity fixture -- a requester and an inserter -- could
    not say what the chest asks for in an entity list at all, so every player hand-wrote a
    blueprint string; the 0928 player generated one from the toolkit's source, over ssh). The
    blueprint, if the file also holds one, sets what the list leaves unset.

    exp10 finding 16: a listed entity's ``control_behavior`` is kept as its raw ``cb``
    settings (the fields ``set ... cb.FIELD=`` writes), and its other game fields (``filters``,
    ``bar``, ...) as ``bp``; it was dropped without a word. ``drops`` ({row index: [text]}) gets
    what a listed entity can't carry."""
    text = snapshot.read(path)
    data = None
    if path.lower().endswith(".json"):
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise LiteralError(f"{path}: not JSON ({exc})") from None
    if isinstance(data, list):
        data = {"entities": data}
    listed = isinstance(data, dict) and isinstance(data.get("entities"), list)
    if isinstance(data, dict) and not listed and not data.get("bp"):
        raise LiteralError(f'{path}: a Literal file is a blueprint string (.txt), JSON {{"bp": '
                           f'"0e..."}}, or an entity list: [{{"name", "x", "y", "direction"}}, '
                           f'...] (or {{"entities": [...]}})')
    bp = data.get("bp") if isinstance(data, dict) else text.strip()
    if data is None:
        got = _hand(path, text)
        if got is not None:
            return got[0], got[1]
    got, wires = [], []
    if bp or not listed:
        try:
            got, _desc, wires = codec.parse_blueprint(bp)
        except codec.CodecError as exc:
            raise LiteralError(f"{path}: {exc}") from None
    if not listed:
        return [(r["name"], float(r["x"]), float(r["y"]), r["direction"], _settings(r["attrs"]))
                for r in got], wires
    # the list says what stands where; the blueprint, matched by name and position, how it is set
    at = {(r["name"], float(r["x"]), float(r["y"])): k for k, r in enumerate(got)}
    rows, row_of = [], {}
    for e in data["entities"]:
        x = e.get("wx", e.get("bx", e.get("x")))
        y = e.get("wy", e.get("by", e.get("y")))
        if x is None and isinstance(e.get("position"), dict):
            x, y = e["position"]["x"], e["position"]["y"]
        d = e.get("d", e.get("direction"))
        k = at.get((e["name"], float(e.get("bx", x)), float(e.get("by", y))))
        if d is None and k is not None:
            d = got[k]["direction"]          # 2.1.31: a capture's list leaves it to the blueprint
        if k is not None:
            row_of[k] = len(rows)
        lost = []
        own = _own_settings(e, lost)
        if lost and drops is not None:
            drops[len(rows)] = lost
        rows.append((e["name"], float(x), float(y), None if d is None else int(d),
                     own or (_settings(got[k]["attrs"]) if k is not None else {})))
    return rows, [(row_of[i], ci, row_of[j], cj) for i, ci, j, cj in wires
                  if i in row_of and j in row_of]


def _hand(path, text):
    """4.0.31: a hand entity list (``fkcore.hand``: ``NAME X Y [DIR] [key=value ...]`` a line) as
    (rows, wires, names, ports), None for any other text. A line that would leave something out
    (an unknown entity or key) stops the read: a Literal holds what its file says."""
    from . import hand
    if not hand.is_hand(text):
        return None
    rows, wires, names, ports, problems = hand.literal_rows(text)
    if problems:
        more = f" ... and {len(problems) - 3} more" if len(problems) > 3 else ""
        raise LiteralError(f"{path}: " + "; ".join(problems[:3]) + more
                           + " (fk hand check FILE lists them)")
    return rows, wires, names, ports


def _hand_doc(path):
    """A hand file's names and ports as a JSON Literal file holds them, None for any other
    file."""
    if path.lower().endswith(".json"):
        return None
    got = _hand(path, snapshot.read(path))
    return None if got is None else {"names": got[2], "ports": got[3]}


def _own_settings(e, lost=None):
    """The settings a listed entity writes itself: ``recipe``/``ug``/``config`` verbatim, or
    ``request`` / ``request_filters`` as the ``config`` text the game takes. ``{}`` when it sets
    nothing (then the file's blueprint, if any, decides).

    exp10 finding 16: its ``control_behavior`` becomes its ``cb`` attr and any other game field its ``bp``
    attr, the raw settings ``set`` writes, so a ``set LIT.NAME: cb.FIELD=...`` adds to them.
    ``lost`` gets a line for each key no attr can carry."""
    out = {k: e[k] for k in _SETTINGS if k in e}
    _raw_settings(e, out, [] if lost is None else lost)
    if "config" in out:
        return out
    fields = None
    if isinstance(e.get("request_filters"), dict):
        fields = {"request_filters": e["request_filters"]}
    elif isinstance(e.get("request"), dict):
        filters = [{"comparator": "=", "count": int(count), "index": i, "name": item,
                    "quality": "normal"}
                   for i, (item, count) in enumerate(sorted(e["request"].items()), 1)]
        if filters:
            fields = {"request_filters": {"sections": [{"filters": filters, "index": 1}]}}
    if fields is not None:
        out["config"] = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return out


def _raw_settings(e, out, lost):
    """exp10 finding 16: a listed entity's ``control_behavior`` -> ``out["cb"]`` and its other game fields
    -> ``out["bp"]`` (JSON objects, as ``set ... cb.`` / ``bp.`` write them). A ``config`` that
    also holds a ``control_behavior`` gives it to ``cb`` (the codec writes one control behaviour),
    the listed one winning a field both set. A key no attr carries (a field the codec writes from
    the row) goes to ``lost``."""
    cb = e.get("control_behavior")
    if cb is not None and not isinstance(cb, dict):
        lost.append(f"control_behavior is {json.dumps(cb)}, not an object of fields")
        cb = None
    if cb:
        cb = dict(cb)
        if isinstance(out.get("config"), str):
            try:
                cfg = json.loads(out["config"])
            except ValueError:
                cfg = None
            if isinstance(cfg, dict) and isinstance(cfg.get("control_behavior"), dict):
                had = cfg.pop("control_behavior")
                for k, v in had.items():
                    if k in cb and cb[k] != v:
                        lost.append(f"config's control_behavior.{k} ({json.dumps(v)}): the "
                                    f"listed control_behavior sets it to {json.dumps(cb[k])}")
                    cb.setdefault(k, v)
                if cfg:
                    out["config"] = codec.config_text(cfg)
                else:
                    del out["config"]
        out["cb"] = codec.config_text(cb)
    bp = {}
    for k in sorted(e):
        if k in _PLACE_KEYS or k in _SETTINGS or k == "control_behavior":
            continue
        if k in codec.BP_REFUSED or k == "quality":
            lost.append(f"{k}: the build writes {k} from the design"
                        + (" (an entity's quality is its name's @quality)" if k == "quality"
                           else ""))
            continue
        bp[k] = e[k]
    if bp:
        out["bp"] = codec.config_text(bp)


def _settings(attrs):
    """A blueprint row's game settings: ``recipe``/``ug``/``config``, and its circuit settings,
    which the codec reads back typed (``if``, ``read``, ...; 2.1: they were dropped before).
    exp10 finding 16: its raw ``cb``/``bp`` too (a blueprint the toolkit wrote carries them in tags.fkp, and
    the codec has dropped the fields they make)."""
    return {k: attrs[k] for k in _SETTINGS + codec.CIRCUIT_ATTRS + codec.RAW_ATTRS
            if k in attrs}


def _box(text):
    """A ``box="x0,y0,x1,y1"`` parameter -> the box, its first and last cells."""
    try:
        return cells.area(text)
    except ValueError:
        raise LiteralError(f"box must be \"x0,y0,x1,y1\", its first and last cells, got "
                           f"{text!r}") from None


#: 2.1.32: the kinds whose facing matters: a turned Literal turns them (a blueprint leaves a north
#: one's direction out, and a None one stayed north, so a turned bay's train stops faced its rails'
#: wrong side and no train could reach them)
FACING = frozenset({"train-stop", "rail-signal", "rail-chain-signal", "straight-rail",
                    "half-diagonal-rail", "curved-rail-a", "curved-rail-b", "legacy-straight-rail",
                    "legacy-curved-rail", "inserter", "transport-belt", "underground-belt",
                    "splitter", "loader", "loader-1x1", "pipe-to-ground", "pump", "offshore-pump",
                    "constant-combinator", "arithmetic-combinator", "decider-combinator",
                    "selector-combinator", "locomotive", "cargo-wagon", "fluid-wagon",
                    "artillery-wagon", "mining-drill", "boiler", "generator", "storage-tank"})



def _kept(rows, box):
    """The indices of ``rows`` whose origin cell lies in ``box`` (the parameter's text; None:
    all)."""
    if box is None:
        return list(range(len(rows)))
    b = _box(box)
    return [k for k, r in enumerate(rows) if cells.in_box(b, (r[1], r[2]))]


def import_entities(path, inst, cat, box=None, notes=None, rows=None, dropped=None, node=None):
    """-> (entities in the file's own cells, the Literal's box): each entity at its origin cell in
    the file, in ``node`` (default: a node of its own, ``literal:<inst>``), and the box (x0, y0,
    x1, y1, first and last cells) that is the Literal's area about the file's cell (0, 0), its
    origin (SPEC G19). ``rows``:
    (rows, wires) already read at their origin cells (``fkcore.hand``'s check), ``path`` then
    only a label. ``dropped`` (exp10 finding 16): gets ``(entity key, text)`` for each key of a
    listed entity that the Literal can't carry (:func:`read_drops`).

    3.0 (the walker's blueprints): an entity whose position doesn't fit its size (old blueprint
    formats put some half a tile off) is taken at the nearest one that fits (the reader's
    :func:`_snap`), and ``notes`` gets a line naming it, instead of the build stopping on a
    ValueError."""
    node = Node(f"literal:{inst}") if node is None else node
    drops = read_drops(path) if rows is None else {}
    snaps = _parsed(path, cat)[3] if rows is None else {}
    rows, wires = read_entities(path, cat) if rows is None else rows
    kept = _kept(rows, box)
    pos = {k: n for n, k in enumerate(kept)}
    wires = [(pos[i], ci, pos[j], cj) for i, ci, j, cj in wires if i in pos and j in pos]
    lost = {pos[k]: texts for k, texts in drops.items() if k in pos}
    if notes is not None:
        for k in kept:
            if k in snaps:
                name, x, y = rows[k][:3]
                notes.append(f"{path}: {name} at ({snaps[k][0]}, {snaps[k][1]}) doesn't fit its "
                             f"size; placed with its origin cell at ({x}, {y})")
    rows = [rows[k] for k in kept]
    if not rows:
        raise LiteralError(f"{path}: no entities" + (f" inside box {box}" if box else ""))
    unknown = sorted({r[0] for r in rows if not cat.has_entity(r[0])})
    if unknown:
        raise LiteralError(f"{path}: prototypes the catalog lacks: {', '.join(unknown)}")
    if box is not None:
        frame = _box(box)
    else:
        every = [c for r in rows for c in cat.cells(r[0], (r[1], r[2]), r[3])]
        frame = (min(c[0] for c in every), min(c[1] for c in every),
                 max(c[0] for c in every), max(c[1] for c in every))
    count, out = {}, []
    for n, (name, x, y, d, settings) in enumerate(rows):
        if dropped is not None:
            dropped.extend((f"{inst}/{name}{count.get(name, 0)}", t) for t in lost.get(n, ()))
        k = count.get(name, 0)
        count[name] = k + 1
        if d is None and cat.kind(name) in FACING:
            d = 0            # 2.1.32: north, which a blueprint leaves out, so a turn turns it too
        out.append(fkpmod.Entity(f"{inst}/{name}{k}", name, node.piece(x, y, d),
                                 dict(settings)))
    for n, text in codec.wire_attrs([e.key for e in out], wires).items():
        out[n].attrs["wire"] = text
    _name_nets(out, inst, cat)
    return out, tuple(int(v) for v in frame)


def row_keys(path, inst, box=None):
    """2.1.33: {file row index: entity key} of the entities ``import_entities`` keeps, keyed as it
    keys them (``inst/<name><k>``), so a capture wire's ends can be found in the Literals cut
    from it."""
    rows, _wires = read_entities(path)
    kept = _kept(rows, box)
    count, out = {}, {}
    for k in kept:
        name = rows[k][0]
        n = count.get(name, 0)
        count[name] = n + 1
        out[k] = f"{inst}/{name}{n}"
    return out


def box_cuts(path, box, cat):
    """2.1.33 (lab FRICTION 30): [(name, x, y, kept)] of every entity of ``path`` whose cells lie
    both inside and outside ``box``, x, y its origin cell. A Literal keeps an entity by its
    origin cell, so a cut one is either left out (a hole: the station unit lost the last curve of
    each turn, and no train found a path) or kept sticking out over its neighbour."""
    rows, _wires = read_entities(path, cat)
    b = _box(box)
    near = (b[0] - 8, b[1] - 8, b[2] + 8, b[3] + 8)
    out = []
    for name, x, y, d, _settings in rows:
        if not cells.in_box(near, (x, y)) or not cat.has_entity(name):
            continue
        ts = cat.cells(name, (x, y), d)
        inside = sum(1 for c in ts if cells.in_box(b, c))
        if 0 < inside < len(ts):
            out.append((name, x, y, cells.in_box(b, (x, y))))
    return out


def _snap(cat, name, gx, gy, d):
    """The origin cell of the entity of ``name`` facing ``d`` whose game position is nearest
    (gx, gy), a position its size can't stand at (the game boundary: each candidate's position is
    ``cat.centre_of``'s). A tie goes to the cell further east, then south."""
    cx, cy = cells.cell_of(gx, gy)
    best = None
    for x in (cx - 1, cx, cx + 1):
        for y in (cy - 1, cy, cy + 1):
            px, py = cat.centre_of(name, (x, y), d)
            far = (px - gx) ** 2 + (py - gy) ** 2       # scan: a distance in the game's units
            if best is None or (far, -x, -y) < best[0]:
                best = ((far, -x, -y), (x, y))
    return best[1]


def _nodes(ents):
    """The node a Literal's entities stand in (``import_entities`` makes them in one)."""
    nodes = {id(e.node): e.node for e in ents}
    if len(nodes) > 1:
        raise LiteralError("a Literal's entities stand in one node")
    return next(iter(nodes.values()), None)


def _name_nets(ents, inst, cat):
    """Give every carrier one net: touching pipes / belts group, each inserter alone."""
    node = _nodes(ents)
    by_tile = {}
    for e in ents:
        for t in fkpmod.cells_of(cat, e, node):
            by_tile[t] = e
    groups = {"fluid": [], "belt": []}
    seen = set()
    # 4.0.33 (the swarm's refinery block, 189 entities: its crude header, water row and gas row
    # came out as one group of 151 carriers, so the three nets at its ports each named the lot):
    # pipes group as the game joins them, not by touching. A pipe-to-ground joins at its open
    # side and with its pair underground; one that only stands beside a pipe does not.
    joined = {}
    by_key = {e.key: e for e in ents}
    try:
        from . import centres
        from . import connect as connectmod
        # the router's side holds centres (``fkcore.centres``): the pipes go in that way
        g = connectmod.graph([centres.entity_in(cat, e, node) for e in ents
                              if e.name in _PIPES or cat.kind(e.name) in _PIPES], cat)
        for (ka, _ba), (kb, _bb), _via in g.joins:
            joined.setdefault(ka, set()).add(kb)
            joined.setdefault(kb, set()).add(ka)
    except (KeyError, ValueError, AttributeError):
        joined = None                    # a catalog without their boxes: by touching, as before
    for e in ents:
        # 4.0.32: a carrier whose file names its net (a hand line's net=) keeps it, under the
        # instance, and is no part of a group found by touching
        if e.attrs.get("net"):
            e.attrs["net"] = fkpmod.map_nets(e.attrs["net"], lambda n: f"{inst}/{n}")
            seen.add(e.key)
    for e in ents:
        if e.key in seen:
            continue
        kind = cat.kind(e.name)
        if kind == "inserter":
            e.attrs["net"] = f"{inst}/hand{sum(1 for x in ents[:ents.index(e)] if cat.kind(x.name) == 'inserter')}"
            continue
        family = "fluid" if e.name in _PIPES or kind in _PIPES else \
            "belt" if kind in _BELTS else None
        if family is None or e.key in seen:
            continue
        group, todo = [], [e]
        while todo:
            cur = todo.pop()
            if cur.key in seen:
                continue
            seen.add(cur.key)
            group.append(cur)
            if family == "fluid" and joined is not None:
                todo += [by_key[k] for k in sorted(joined.get(cur.key, ()), key=fkpmod.natural_key)
                         if k not in seen and not by_key[k].attrs.get("net")]
                continue
            for tx, ty in fkpmod.cells_of(cat, cur, node):
                for nx, ny in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
                    o = by_tile.get((nx, ny))
                    if o is None or o.key in seen or o.attrs.get("net"):
                        continue
                    ok = cat.kind(o.name)
                    if (family == "fluid" and (o.name in _PIPES or ok in _PIPES)) or \
                            (family == "belt" and ok in _BELTS):
                        todo.append(o)
        net = f"{inst}/{family}{len(groups[family])}"
        groups[family].append(net)
        for g in group:
            g.attrs["net"] = net


_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
#: 2.1, ``fk capture``'s names: a machine's prototype (or its kind) -> the stem of its name
_STEMS = {"chemical-plant": "chem", "oil-refinery": "refinery", "centrifuge": "centrifuge",
          "rocket-silo": "silo"}
_KIND_STEMS = {"assembling-machine": "asm", "furnace": "furnace", "mining-drill": "drill",
               "lab": "lab", "rocket-silo": "silo"}


def machine_names(names, cat):
    """``{name: index}`` for the machines among ``names`` (entity names in file order): ``asm1``,
    ``asm2``, ... ``furnace1``, ... ``drill1``, ``lab1``, numbered from 1 per stem, as ``fk
    capture`` writes them (2.1). Crafters, drills and labs: what a Literal makes machines of."""
    out, count = {}, {}
    for k, name in enumerate(names):
        try:
            kind = cat.kind(name)
        except KeyError:
            continue
        stem = _STEMS.get(name) or _KIND_STEMS.get(kind)
        if stem is None:
            continue
        count[stem] = count.get(stem, 0) + 1
        out[f"{stem}{count[stem]}"] = k
    return out


def names_of(path, ents, box=None):
    """``{name: entity key}`` from a JSON Literal file's ``"names"`` (2.1): each name an index
    into the file's entities (from 0), mapped to the key ``import_entities`` gave it (``ents``,
    after ``box``). {} when the file names nothing."""
    if not path.lower().endswith(".json"):
        data = _hand_doc(path)
    else:
        try:
            data = json.loads(snapshot.read(path))
        except ValueError:
            return {}
    if not isinstance(data, dict) or not data.get("names"):
        return {}
    names = data["names"]
    if not isinstance(names, dict):
        raise LiteralError(f'{path}: "names" maps a name to an entity\'s index, like '
                           '{"asm10": 37}')
    rows, _wires = read_entities(path)
    pos = {k: n for n, k in enumerate(_kept(rows, box))}
    out = {}
    for name, idx in names.items():
        if not _NAME.match(str(name)):
            raise LiteralError(f"{path}: names {name}: a name is a word without dashes (asm10), "
                               "so a net can name it")
        if isinstance(idx, bool) or not isinstance(idx, int) or not 0 <= idx < len(rows):
            raise LiteralError(f"{path}: names {name}: {idx!r} is no entity's index (the file has "
                               f"{len(rows)}, from 0)")
        if idx not in pos:
            continue        # 2.1.31: outside this Literal's box; one capture cuts into several
        out[str(name)] = ents[pos[idx]].key
    return out


def _json(path):
    if not path.lower().endswith(".json"):
        return _hand_doc(path)
    try:
        data = json.loads(snapshot.read(path))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def ports_of(path, ents, cat, box=None):
    """``{name: (entity key, side)}`` from a JSON Literal file's ``"ports"`` (3.0): each a
    ``{"carrier": index, "side": "n|e|s|w"}``, the carrier a pipe, pipe-to-ground or belt of the
    file (its index from 0) and the side the frame edge it meets. {} when the file has none."""
    data = _json(path)
    if data is None or not data.get("ports"):
        return {}
    ports = data["ports"]
    if not isinstance(ports, dict):
        raise LiteralError(f'{path}: "ports" maps a name to {{"carrier": index, "side": "e"}}')
    rows, _wires = read_entities(path, cat)
    pos = {k: n for n, k in enumerate(_kept(rows, box))}
    out = {}
    for name, spec in ports.items():
        if not _NAME.match(str(name)):
            raise LiteralError(f"{path}: ports {name}: a name is a word without dashes (heavy), "
                               "so a net can name it")
        idx = spec.get("carrier") if isinstance(spec, dict) else None
        side = str(spec.get("side", "")).lower() if isinstance(spec, dict) else ""
        if isinstance(idx, bool) or not isinstance(idx, int) or not 0 <= idx < len(rows):
            raise LiteralError(f"{path}: ports {name}: carrier {idx!r} is no entity's index (the "
                               f"file has {len(rows)}, from 0)")
        if side not in SIDES:
            raise LiteralError(f"{path}: ports {name}: side {side!r} is not n, e, s or w")
        if idx not in pos:
            raise LiteralError(f"{path}: ports {name}: entity {idx} ({rows[idx][0]}) lies outside "
                               f"box {box}")
        kind = cat.kind(rows[idx][0]) if cat.has_entity(rows[idx][0]) else None
        if rows[idx][0] not in _PIPES and kind not in _PIPES and kind not in _BELTS:
            raise LiteralError(f"{path}: ports {name}: entity {idx} is a {rows[idx][0]}; a port's "
                               "carrier is a pipe, a pipe-to-ground or a belt")
        out[str(name)] = (ents[pos[idx]].key, side)
    return out


_RUNS = {"pipe", "pipe-to-ground", "storage-tank"}
_BELT_RUNS = {"transport-belt", "underground-belt", "splitter"}


def port_items(ents, key, cat):
    """(gives, takes), each {item: {entity key}}: the items the carrier ``key`` of a Literal's
    entities ``ents`` carries and the machines that put them on it or take them off, as their
    recipes say (3.0). A pipe: the fluid of every machine box its pipes reach (an output box
    gives, an input box takes). A belt: what inserters put on its belts from a machine's recipe
    or a drill's ore (gives), and the solid ingredients of the machines inserters feed from
    them (takes). Both empty when nothing in the file says."""
    from . import centres, connect
    node = _nodes(ents)
    # the router's side holds centres (``fkcore.centres``): the entities go in that way, and
    # what comes back is keys, kinds and fluids
    g = connect.graph([centres.entity_in(cat, e, node) for e in ents], cat)
    gives, takes = {}, {}
    if key not in g.nodes:
        return gives, takes
    if g.nodes[key].kind in _RUNS:
        near = {}
        for a, b, _via in g.joins:
            near.setdefault(a, []).append(b)
            near.setdefault(b, []).append(a)
        todo = [nid for nid in g.boxes if nid[0] == key]
        seen = set(todo)
        while todo:
            nid = todo.pop()
            for m in near.get(nid, ()):
                if m in seen:
                    continue
                seen.add(m)
                if g.nodes[m[0]].kind in _RUNS:
                    todo.append(m)
                    continue
                b = g.boxes[m]
                if b.fluid is None:
                    continue
                if b.production in ("output", "input-output"):
                    gives.setdefault(b.fluid, set()).add(m[0])
                if b.production in ("input", "input-output"):
                    takes.setdefault(b.fluid, set()).add(m[0])
        return gives, takes
    run, todo = {key}, [key]
    while todo:
        k = todo.pop()
        for adj in (g.succ, g.pred):
            for m, _via in adj.get(k, ()):
                if m not in run and g.nodes[m].kind in _BELT_RUNS:
                    run.add(m)
                    todo.append(m)

    def solids(into, key, side):
        recipe = g.nodes[key].recipe
        if not recipe or not cat.has_recipe(recipe):
            return
        for r in cat.recipe(recipe).get(side) or ():
            if r.get("type") != "fluid":
                into.setdefault(r["name"], set()).add(key)

    for k in run:
        for m, via in g.pred.get(k, ()):
            n = g.nodes[m]
            if via == "mine" and n.resource:
                gives.setdefault(n.resource, set()).add(m)
            elif via == "drop":
                for src, v in g.pred.get(m, ()):
                    if v == "pickup":
                        solids(gives, src, "products")
        for m, via in g.succ.get(k, ()):
            if via == "pickup":
                for dst, v in g.succ.get(m, ()):
                    if v == "drop":
                        solids(takes, dst, "ingredients")
    return gives, takes


def signature(ents, box):
    """Over keys, origin cells, directions, attrs (nets and game settings) and the area ``box``:
    a file edit that changes any of them makes the instance stale. The digest reads every cell
    from the box's first one and the box as its columns and rows, so the same content in the same
    area hashes the same wherever the file's origin stands (and as it did before no-size)."""
    node = _nodes(ents)
    x0, y0 = int(box[0]), int(box[1])
    rows = sorted([e.row(node) for e in ents], key=lambda r: r[0])
    rows = [[k, n, x - x0, y - y0, d, sorted(a.items())] for k, n, x, y, d, a in rows]
    blob = json.dumps([rows, [int(box[2]) - x0 + 1, int(box[3]) - y0 + 1]], separators=(",", ":"))
    return hashlib.sha1(blob.encode()).hexdigest()[:10]


def _clean(v):
    """A whole number as an int (a cell read from text)."""
    return int(v) if float(v).is_integer() else v


def resolve(fk_path, file):
    """A Literal's file, relative to the .fk that names it (inside the game codebase)."""
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(fk_path)), file))
