"""fkcore.hand: entity lines: a hand-written entity list, read as a Literal, checked with the
toolkit's own checks, and written back from the world or from a built instance.

One entity a line, ``NAME X Y [DIR] [key=value ...]`` (docs/DESIGN-ENTITY-LINES.md)::

    positions centre                  # how X Y and DIR read (below); `corner` when left out
    at 430,95                         # where the file's 0,0 stands in the world
    centrifuge 12.5 7.5 recipe=uranium-processing as=cf
    inserter 10.5 7.5 W net=ore logistic=uranium-ore<200
    transport-belt 9.5 7.5 S net=ore port=in:w
    w red cf box                      # a circuit wire between two named entities

**Positions.** ``positions centre`` (4.0.32; what a dump, an eject and a capture write): X Y is
the entity's centre and DIR its facing (N E S W, or NNE ... for rails), the ``.fkp`` entity
line's and the game's own numbers. ``positions corner``, or no such line (juniper's files, hand/bp.py's
format): X Y is the top-left tile, the centre is worked out from the catalog's size, and ``n e s
w`` is the way an inserter's items MOVE (its facing is the other way); ``dir=NNE`` gives a facing.

**Settings** are the ``.fkp``'s words: ``recipe``, ``ug=in|out``, ``filter=a|b``,
``logistic=item<40``, ``if=item<50``, ``read=``, ``signal=``, ``signals=``, ``pick=``/``drop=``,
``net=NAME`` on a carrier. Two are the line's own: ``bar=4`` and ``request=item:n|item:n``.
``raw={...}`` (or ``config=``) is the game's own fields as JSON, to the end of the line. The
first hand words still read: ``lim`` (= ``logistic``), ``type=input|output`` (= ``ug``), ``req=a:1,b:2``,
``filter=a,b``, ``sfilter``, ``prio``. ``rep N DX DY`` ... ``end`` repeats lines.

**Names.** ``as=NAME`` names an entity (a net ends on ``inst.NAME``; a ``w`` line's ends);
``port=NAME:SIDE`` makes a belt or pipe a port of the Literal on that frame edge (n e s w).
Machines without a name are ``asm1``, ``furnace1``, ... in file order, as a capture names them.

:func:`literal_rows` is what ``Literal<file="x.txt">`` and ``fk paste`` read
(``fkcore.literal``); :func:`check` runs the toolkit's checks over the file, alone or with what
stands in the world around it:

- an unknown entity, recipe or key, a line that does not read (reported, never dropped silently);
- ``OVERLAP``: footprints on one tile; ``WORLD``: a file entity on something standing;
- ``NO_POWER`` / ``POWER-SPLIT`` (``cover.check_power``);
- ``PICKUP`` / ``DROP``: an inserter whose tile holds nothing that gives or takes;
- ``VOID`` (4.1.2, with the world read): an inserter that drops onto a tile that destroys what
  lands there, lava or empty space off a platform's edge (``link.void_tiles``): every item it
  drops is gone, at its full rate. A way to void items, said so it is never an accident.
  4.2.0: a ``void X Y`` line (the language's ``Void``: no entity) says the drop onto that tile
  is meant, and then there is no ``VOID`` line; with the world read, ``VOID-GROUND`` says when
  that tile keeps items after all (plain ground, water);
- ``NET``: a named net whose belts do not join, or that runs into another's (``connect``).

:func:`dump_text` writes blueprint entities (a capture of the world) as these lines,
:func:`eject` a built instance of a layout. :func:`blueprint` is hand/bp.py's ``.bp`` text for a
file in its format. Checks warn and never gate. Pure, stdlib only.

A hand file holds the game's own numbers, as a blueprint does: its lines are a game boundary
(SPEC G7). The checks read the file's entities as cells (``cat.origin_of`` of each centre), in
a layout of the file's own frame, and hand the carrier graph (``fkcore.connect``, the router's
side) their centres (``centres.entity_in``).
"""
from __future__ import annotations

import base64
import json
import re
import zlib
from dataclasses import dataclass, field

from . import cells, codec, connect, cover, literal
from . import centres
from . import fkp as fkpmod
from . import quality as _quality

__all__ = ["parse", "parse_file", "build", "literal_rows", "codec_rows", "blueprint", "check",
           "Result", "dump", "dump_text", "eject", "is_hand", "file_at"]

DIR = {"n": 0, "e": 4, "s": 8, "w": 12}
_FACING = {d: i for i, d in enumerate(fkpmod.DIRS)}
_LETTER = {v: k for k, v in DIR.items()}
#: the ``.fkp``'s words a line carries as they are (typed circuit settings: ``fkcore.codec``)
FKP_KEYS = ("recipe", "ug", "filter", "logistic", "if", "read", "signal", "signals",
            "resource_filter", "pick", "drop", "net")
#: the line's own words, and the first hand format's
OWN_KEYS = ("bar", "request", "as", "port", "dir", "raw", "config")
OLD_KEYS = ("req", "lim", "type", "sfilter", "prio")
KEYS = FKP_KEYS + OWN_KEYS + OLD_KEYS
#: the tiles read around a file's entities for the world check: past the widest supply area (a
#: substation's 9) and a long hand's reach
MARGIN = 10
BLUEPRINT_VERSION = 562949954273281     # what hand/bp.py writes
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_JSON_KEY = re.compile(r" (raw|config)=")


@dataclass
class Row:
    line: int                # the source line, from 1
    text: str                # the line as written (comment cut)
    name: str
    x: float
    y: float
    d: str = "n"             # corner: n e s w, the way items move; centre: a facing word
    kv: dict = field(default_factory=dict)
    centre: bool = False


@dataclass
class File:
    rows: list
    problems: list
    at: object = None        # (x, y) of an ``at X,Y`` line
    centre: bool = False
    wires: list = field(default_factory=list)      # [(line, colour, end a, end b)]
    voids: dict = field(default_factory=dict)      # 4.2.0: {(x, y) tile: line} of `void X Y` lines

    @property
    def old(self):
        """Written in hand/bp.py's format alone (so its ``.bp`` text is bp.py's)."""
        return not self.centre and not self.wires and all(
            k in ("recipe", "req", "filter", "bar", "lim", "type", "sfilter", "prio")
            and not (k == "filter" and "|" in v) for r in self.rows for k, v in r.kv.items())


@dataclass
class Built:
    """A file's entities as the toolkit holds them."""
    items: list              # [(Row, name, centre x, centre y, direction, attrs)]
    names: dict              # {name: index}: as= names, and the machines' own (asm1, ...)
    ports: dict              # {name: {"carrier": index, "side": s}}
    wires: list              # [(i, connector, j, connector)]


@dataclass
class Result:
    rows: list
    problems: list           # [str]: the line, then what is wrong
    notes: list              # what the Literal import said (a snapped centre)
    entities: list           # the Literal's entities in file coordinates (fkp.Entity), [] if none
    literal: dict            # the entity list a JSON Literal file holds
    count: int = 0
    world: object = None     # the standing entities read around the file (4.0.30), None offline
    standing: int = 0        # file entities that stand already, as written
    read_world: bool = False
    at: tuple = (0, 0)

    def lines(self, label="hand", show=6):
        """The report: a line per problem, the first ``show`` of each kind (the first word)."""
        out = [f"hand {label}: {len(self.rows)} entities"
               + (f", {len(self.problems)} to look at" if self.problems else ", no problems")
               + (f"; against the world: {len(self.world)} standing around, {self.standing} of "
                  "the file's stand already" if self.read_world else
                  "; the file alone (no world read)")
               + (f"; its 0,0 at {self.at[0]},{self.at[1]}" if tuple(self.at) != (0, 0) else "")]
        seen = {}
        for p in self.problems:
            kind = p.split(" ", 1)[0]
            seen[kind] = seen.get(kind, 0) + 1
            if seen[kind] <= show:
                out.append(f"  {p}")
            elif seen[kind] == show + 1:
                out.append(f"  ... more {kind} lines: --all shows every one")
        if self.notes:
            out += [f"  note: {n}" for n in self.notes]
        return out


# -- reading ----------------------------------------------------------------------------------
def parse(text):
    """-> (rows, problems) of :func:`parse_file`."""
    f = parse_file(text)
    return f.rows, f.problems


def parse_file(text):
    """-> :class:`File`. ``rep`` blocks are expanded as ``hand/bp.py`` does; a line it could not
    read is a problem, and the file goes on."""
    raw = [(i + 1, line.split("#")[0].strip()) for i, line in enumerate(text.splitlines())]
    raw = [(n, line) for n, line in raw if line]
    f = File([], [])
    rows, problems, i = f.rows, f.problems, 0

    def one(n, line, ox, oy):
        # raw={...}: the game's own fields as JSON, to the end of the line
        m = _JSON_KEY.search(line)
        head, rawtext = (line[:m.start()], line[m.end():]) if m else (line, None)
        p = head.split()
        if len(p) < 3:
            problems.append(f"line {n}: {line!r}: NAME X Y [DIR] [key=value ...] expected")
            return
        try:
            x, y = float(p[1]) + ox, float(p[2]) + oy
        except ValueError:
            problems.append(f"line {n}: {line!r}: X and Y are numbers")
            return
        if p[0] == "void":
            # 4.2.0: a Void end, the language's Void: no entity, the tile an inserter drops onto
            # on purpose (lava, or empty space off a platform's edge)
            if len(p) > 3:
                problems.append(f"line {n}: {line!r}: void X Y takes nothing more")
            f.voids[cells.cell_of(x, y)] = n            # the cell under the point
            return
        d, kv = ("N" if f.centre else "n"), {}
        for w in p[3:]:
            if "=" in w:
                k, v = w.split("=", 1)
                if k not in KEYS:
                    problems.append(f"line {n}: {line!r}: {k}= is not carried (keys: "
                                    f"{', '.join(FKP_KEYS + OWN_KEYS)}); left out of the Literal")
                    continue
                kv[k] = v
            elif f.centre and w.upper() in _FACING:
                d = w.upper()
            elif not f.centre and w in DIR:
                d = w
            else:
                problems.append(f"line {n}: {line!r}: {w!r} is no direction ("
                                + ("N E S W, NNE ...: a facing" if f.centre else "n e s w")
                                + ") or key=value")
        if rawtext is not None:
            try:
                kv["raw"] = json.loads(rawtext)
                if not isinstance(kv["raw"], dict):
                    raise ValueError
            except ValueError:
                kv.pop("raw", None)
                problems.append(f"line {n}: {line!r}: raw= is a JSON object to the end of the line; "
                                "left out of the Literal")
        rows.append(Row(n, line, p[0], x, y, d, kv, f.centre))

    while i < len(raw):
        n, line = raw[i]
        word = line.split()[0]
        if word == "positions":
            how = line.split()[1:] or [""]
            if how[0] not in ("centre", "center", "corner") or rows:
                problems.append(f"line {n}: {line!r}: `positions centre` or `positions corner`, "
                                "before the first entity")
            else:
                f.centre = how[0] != "corner"
            i += 1
        elif word == "at":
            try:
                ax, ay = (int(v) for v in line.split(None, 1)[1].replace(" ", "").split(","))
                f.at = (ax, ay)
            except (ValueError, IndexError):
                problems.append(f"line {n}: {line!r}: at X,Y (whole tiles)")
            i += 1
        elif word == "w":
            bits = line.split()
            if len(bits) != 4 or bits[1] not in ("red", "green"):
                problems.append(f"line {n}: {line!r}: w red|green NAME[.in|.out] NAME[.in|.out]")
            else:
                f.wires.append((n, bits[1], bits[2], bits[3]))
            i += 1
        elif word == "rep":
            try:
                _rep, count, dx, dy = line.split()
                count, dx, dy = int(count), float(dx), float(dy)
            except ValueError:
                problems.append(f"line {n}: {line!r}: rep N DX DY expected")
                i += 1
                continue
            ends = [j for j in range(i + 1, len(raw)) if raw[j][1] == "end"]
            if not ends:
                problems.append(f"line {n}: {line!r}: no `end` line; the block is left out")
                i += 1
                continue
            j = ends[0]
            for k in range(count):
                for bn, b in raw[i + 1:j]:
                    one(bn, b, k * dx, k * dy)
            i = j + 1
        elif line == "end":
            problems.append(f"line {n}: `end` with no `rep`")
            i += 1
        else:
            one(n, line, 0, 0)
            i += 1
    return f


def file_at(path):
    """The ``at X,Y`` of a hand file, or None (no such line, or not a hand file)."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError):
        return None
    return parse_file(text).at if is_hand(text) else None


def _requests(pairs):
    return {"sections": [{"index": 1, "filters": [
        {"index": k + 1, "name": _quality.base(n), "quality": _quality.quality_of(n),
         "comparator": "=", "count": c}
        for k, (n, c) in enumerate(pairs)]}]}


def _attrs(name, inserter, kv, say):
    """A line's words as the ``.fkp``'s attrs ({recipe, ug, filter, logistic, ..., net, config}),
    ``config`` the JSON of every game field no attr makes. ``say(text)`` takes what is wrong."""
    attrs, cfg = {}, {}
    for k in ("recipe", "logistic", "if", "read", "signal", "signals", "resource_filter", "pick",
              "drop", "net"):
        if k in kv:
            attrs[k] = kv[k]
    if "lim" in kv and "logistic" not in attrs:
        attrs["logistic"] = kv["lim"]
    ug = kv.get("ug") or {"input": "in", "output": "out"}.get(kv.get("type"), kv.get("type"))
    if ug is not None:
        if ug in ("in", "out"):
            attrs["ug"] = ug
        else:
            say("ug= is in or out")
    if "filter" in kv:
        if inserter:
            attrs["filter"] = kv["filter"].replace(",", "|")
        else:                                   # a storage chest's filter
            cfg["request_filters"] = _requests([(kv["filter"], 0)])
    want = kv.get("request", kv.get("req"))
    if want is not None:
        pairs = []
        for it in re.split(r"[|,]", want):
            n, _c, c = it.partition(":")
            if not c.isdigit():
                say("request= is ITEM:COUNT|ITEM:COUNT")
                continue
            pairs.append((n, int(c)))
        cfg["request_filters"] = _requests(pairs)
    if "sfilter" in kv:
        cfg["filter"] = {"name": _quality.base(kv["sfilter"]),
                         "quality": _quality.quality_of(kv["sfilter"]), "comparator": "="}
        cfg["output_priority"] = kv.get("prio", "left")
    elif "prio" in kv:
        cfg["output_priority"] = kv["prio"]
    if "bar" in kv:
        if str(kv["bar"]).isdigit():
            cfg["bar"] = int(kv["bar"])
        else:
            say("bar= is a number")
    if isinstance(kv.get("raw"), dict):
        cfg.update({k: v for k, v in kv["raw"].items()
                    if k not in ("name", "position", "entity_number", "direction", "tags")})
    try:
        made = game_fields(name, 0, attrs)
    except codec.CodecError as exc:
        say(str(exc).split(": ", 1)[-1])
        attrs = {k: v for k, v in attrs.items() if k in ("recipe", "ug", "net", "pick", "drop")}
        made = game_fields(name, 0, attrs)
    for k in [k for k in cfg if k in made]:
        say(f"raw sets {k}, which a word of the line sets too; the word is kept")
        del cfg[k]
    if cfg:
        attrs["config"] = json.dumps(cfg, sort_keys=True, separators=(",", ":"))
    return attrs


def game_fields(name, direction, attrs):
    """The game's own fields (a blueprint entity's, without name, position, direction and tags)
    that ``attrs`` make, as the codec writes them; the control behaviour the codec gives a machine
    that sets none is left out."""
    e = codec.entity_json({"src": None, "name": name, "x": 0.5, "y": 0.5,  # scan: dropped
                           "direction": direction, "attrs": dict(attrs)}, 1)
    out = {k: v for k, v in e.items()
           if k not in ("entity_number", "name", "position", "direction", "tags")}
    if codec.is_reset(out.get("control_behavior")):
        del out["control_behavior"]
    return out


def build(f, cat):
    """-> :class:`Built` of a parsed file; what is wrong goes on ``f.problems``. An entity the
    catalog does not know is left out (and said)."""
    items, names, ports = [], {}, {}
    for r in f.rows:
        def say(text, r=r):
            f.problems.append(f"line {r.line}: {r.text!r}: {text}")
        if not cat.has_entity(r.name):
            say(f"unknown entity {r.name!r} (the catalog has no such prototype); not in the "
                "Literal")
            continue
        inserter = cat.kind(r.name) == "inserter"
        facing = None
        if "dir" in r.kv:
            facing = _FACING.get(r.kv["dir"].upper())
            if facing is None:
                say(f"dir={r.kv['dir']} is no facing (N, NNE, NE ... NNW)")
        if r.centre:
            d = _FACING[r.d] if facing is None else facing
            cx, cy = r.x, r.y
        else:
            d = DIR[r.d]
            if inserter:
                d = (d + 8) % 16                 # an inserter faces where it picks from
            if facing is not None:
                d = facing
            try:
                cx, cy = _corner_centre(cat, r.name, r.x, r.y, d)
            except ValueError as exc:
                say(f"{exc}; not in the Literal")
                continue
        attrs = _attrs(r.name, inserter, r.kv, say)
        if attrs.get("recipe") and not cat.has_recipe(attrs["recipe"]):
            say(f"unknown recipe {attrs['recipe']!r}")
        k = len(items)
        items.append((r, r.name, cx, cy, d, attrs))
        if "as" in r.kv:
            if not _NAME.match(r.kv["as"]):
                say("as= is a word without dashes (asm10), so a net can name it")
            elif r.kv["as"] in names:
                say(f"as={r.kv['as']} names line {items[names[r.kv['as']]][0].line} already")
            else:
                names[r.kv["as"]] = k
        if "port" in r.kv:
            pname, _c, side = r.kv["port"].partition(":")
            if not _NAME.match(pname) or side.lower() not in literal.SIDES:
                say("port= is NAME:SIDE, the side n, e, s or w (the frame edge it meets)")
            elif pname in ports:
                say(f"port {pname} is on line {items[ports[pname]['carrier']][0].line} already")
            else:
                ports[pname] = {"carrier": k, "side": side.lower()}
    taken = set(names.values())
    for auto, k in literal.machine_names([it[1] for it in items], cat).items():
        if k not in taken and auto not in names:
            names[auto] = k
    wires = []
    for n, colour, a, b in f.wires:
        ends = []
        for end in (a, b):
            key, port = fkpmod.split_end(end)
            if key not in names:
                f.problems.append(f"line {n}: w {colour} {a} {b}: no entity is as={key}")
                break
            ends.append((names[key], codec.connector(colour, port)))
        else:
            wires.append(min(ends[0] + ends[1], ends[1] + ends[0]))
    return Built(items, names, ports, sorted(set(wires)))


def _corner_centre(cat, name, x, y, d):
    """The game position of an entity whose top-left tile is (x, y), facing ``d``: its origin
    is that far inside its footprint (SPEC G11). ValueError for a tile that is not whole."""
    if x != int(x) or y != int(y):
        raise ValueError(f"positions corner: {x},{y} is no tile (whole numbers)")
    f = cells.footprint((0, 0), cat.size(name), d)
    return cat.centre_of(name, (int(x) - f[0], int(y) - f[1]), d)  # scan: whole, checked


def _fatal(problems):
    return [p for p in problems if "unknown recipe" not in p]


def literal_rows(text, cat=None):
    """What the Literal file reader takes of a hand file: (rows [(name, x, y, dir, settings)],
    wires, names {name: index}, ports, problems that left something out)."""
    cat = cat or default_catalog()
    f = parse_file(text)
    b = build(f, cat)
    rows = [(name, cx, cy, d, dict(attrs)) for _r, name, cx, cy, d, attrs in b.items]
    return rows, list(b.wires), dict(b.names), dict(b.ports), _fatal(f.problems)


def codec_rows(text, cat=None, inst="hand"):
    """The file as codec rows ({src, name, x, y, direction, attrs}; ``fk sim paste``), its wires
    as their ``wire`` attrs. -> (rows, problems that left something out)."""
    rows, wires, _names, _ports, problems = literal_rows(text, cat)
    count, out = {}, []
    for name, x, y, d, attrs in rows:
        k = count.get(name, 0)
        count[name] = k + 1
        out.append({"src": f"{inst}/{name}{k}", "name": name, "x": x, "y": y, "direction": d,
                    "attrs": attrs})
    for i, text_ in codec.wire_attrs([r["src"] for r in out], wires).items():
        out[i]["attrs"]["wire"] = text_
    return out, problems


def literal_doc(b, cat):
    """The JSON entity list a Literal file holds (``--literal``): each entity's centre and
    direction, its recipe and underground end, every other game field as ``config``, and the
    names and ports."""
    rows = []
    for _r, name, cx, cy, d, attrs in b.items:
        row = {"name": name, "x": cx, "y": cy, "direction": d}
        for k in ("recipe", "ug", "pick", "drop"):
            if k in attrs:
                row[k] = attrs[k]
        rest = {k: v for k, v in game_fields(name, d, attrs).items() if k not in ("recipe", "type")}
        if rest:
            row["config"] = json.dumps(rest, sort_keys=True, separators=(",", ":"))
        rows.append(row)
    doc = {"entities": rows}
    if b.names:
        doc["names"] = dict(b.names)
    if b.ports:
        doc["ports"] = dict(b.ports)
    return doc


# -- hand/bp.py's blueprint text ------------------------------------------------------------------
def _entity(r, cat, problems):
    """The blueprint entity hand/bp.py makes of a row in its format (the centre from the
    catalog's size), or None when the catalog does not know the name."""
    if not cat.has_entity(r.name) or r.d not in DIR:
        return None
    dd = DIR[r.d]
    kv = r.kv
    try:
        cx, cy = _corner_centre(cat, r.name, r.x, r.y, dd)
    except ValueError:
        return None
    e = {"name": r.name, "position": {"x": cx, "y": cy}}
    inserter = cat.kind(r.name) == "inserter"
    if inserter:
        dd = (dd + 8) % 16                  # a blueprint inserter faces where it picks from
    if dd:
        e["direction"] = dd
    if "recipe" in kv:
        e["recipe"] = kv["recipe"]
    if "req" in kv:
        fs = []
        for k, it in enumerate(kv["req"].split(",")):
            n, _c, c = it.partition(":")
            if c.isdigit():
                fs.append({"index": k + 1, "name": _quality.base(n),
                           "quality": _quality.quality_of(n), "comparator": "=", "count": int(c)})
        e["request_filters"] = {"sections": [{"index": 1, "filters": fs}]}
    if "filter" in kv:
        if inserter:
            e["use_filters"] = True
            e["filters"] = [{"index": k + 1, "name": _quality.base(n),
                             "quality": _quality.quality_of(n), "comparator": "="}
                            for k, n in enumerate(kv["filter"].split(","))]
        else:
            e["request_filters"] = {"sections": [{"index": 1, "filters": [
                {"index": 1, "name": _quality.base(kv["filter"]),
                 "quality": _quality.quality_of(kv["filter"]), "comparator": "=",
                 "count": 0}]}]}
    if "lim" in kv:
        op = "<" if "<" in kv["lim"] else ">"
        it, _op, n = kv["lim"].partition(op)
        if n.lstrip("-").isdigit():
            e["control_behavior"] = {"connect_to_logistic_network": True, "logistic_condition": {
                "first_signal": {"type": "item", "name": it}, "constant": int(n),
                "comparator": op}}
    if "sfilter" in kv:
        e["filter"] = {"name": _quality.base(kv["sfilter"]),
                       "quality": _quality.quality_of(kv["sfilter"]), "comparator": "="}
        e["output_priority"] = kv.get("prio", "left")
    elif "prio" in kv:
        e["output_priority"] = kv["prio"]
    if "bar" in kv and kv["bar"].isdigit():
        e["bar"] = int(kv["bar"])
    if kv.get("type") in ("input", "output"):
        e["type"] = kv["type"]
    return e


def entities(rows, cat, problems=None):
    """-> [(row, blueprint entity)] as hand/bp.py makes them, for the rows the catalog knows."""
    out = []
    for r in rows:
        e = _entity(r, cat, problems)
        if e is not None:
            out.append((r, e))
    return out


def blueprint(pairs, label="hand"):
    """The ``.bp`` string ``hand/bp.py`` writes for the same lines: same entities, same order,
    same JSON, compressed the same way."""
    ents = []
    for k, (_r, e) in enumerate(pairs):
        ents.append(dict(e, entity_number=k + 1))
    doc = {"blueprint": {"item": "blueprint", "label": label, "entities": ents,
                         "version": BLUEPRINT_VERSION}}
    return "0" + base64.b64encode(zlib.compress(json.dumps(doc).encode(), 9)).decode()


def blueprint_text(text, cat, label="hand"):
    """The blueprint string of a hand file: hand/bp.py's own text for a file in its format, the
    codec's (as a build pastes: settings, wires, tags) for one that uses anything newer."""
    f = parse_file(text)
    if f.old:
        return blueprint(entities(f.rows, cat), label)
    rows, _problems = codec_rows(text, cat)
    return codec.blueprint(rows, label=label)


_CAT = []


def default_catalog():
    """The catalog a reader without one uses (the Literal file reader): the default, loaded
    once."""
    if not _CAT:
        from .catalog import Catalog
        _CAT.append(Catalog.load())
    return _CAT[0]


def is_hand(text):
    """Whether a file's text is a hand entity list and not a blueprint string (which starts with
    its version digit) or JSON: its first line that is not blank or a comment starts with a
    letter."""
    for line in str(text).splitlines():
        line = line.split("#")[0].strip()
        if line:
            return line[0].isalpha()
    return False


# -- the checks -----------------------------------------------------------------------------------
def _label(r):
    return f"line {r.line} `{r.text}`"


def drop_tiles(res, cat):
    """4.1.2: the drop tiles of the file's inserters, in the file's coordinates (the tiles a
    ``VOID`` read asks about). -> set of (x, y)."""
    g, out = getattr(res, "_graph", None), set()
    if g is None:
        return out
    for e in res.entities:
        if cat.kind(e.name) == "inserter" and e.key in g.nodes:
            hand = g.inserter_tiles(e.key)
            if hand is not None:
                out.add(hand[1])
    return out


def check(text, cat, label="hand", literal_path=None, world=None, at=None, void=None):
    """Parse ``text`` and run the checks. ``literal_path``: write the Literal's JSON there.
    ``world`` (4.0.30): what stands around the file, a game snapshot's ``things``
    (``link.snapshot``), with the file's 0,0 at ``at`` (the file's own ``at`` line when None,
    else 0,0): a standing pole powers, a standing belt or chest gives and takes, and a standing
    entity on a file tile is said. ``void`` (4.1.2): {(x, y) world tile: tile name} of tiles that
    destroy dropped items (``link.void_tiles``); an inserter dropping onto one is ``VOID``.
    -> :class:`Result`."""
    res_void = dict(void or {})
    f = parse_file(text)
    b = build(f, cat)
    problems = f.problems
    at = tuple(at) if at is not None else (f.at or (0, 0))
    res = Result(f.rows, problems, [], [], literal_doc(b, cat), len(b.items), at=at)
    res.pairs = entities(f.rows, cat) if f.old else []
    res.file, res.built = f, b
    if literal_path:
        with open(literal_path, "w", encoding="utf-8") as fh:
            json.dump(res.literal, fh, indent=1)
    if not b.items:
        return res
    rows = [(name, cx, cy, d, dict(attrs)) for _r, name, cx, cy, d, attrs in b.items]
    rows, snaps = literal.cell_rows(rows, cat)             # the game boundary: origin cells
    for k, (gx, gy) in sorted(snaps.items()):
        name, x, y = rows[k][:3]
        res.notes.append(f"{label}: {name} at ({gx}, {gy}) doesn't fit its size; placed with "
                         f"its origin cell at ({x}, {y})")
    try:
        ents, _size, (ox, oy) = literal.import_entities(label, "hand", cat, notes=res.notes,
                                                        rows=(rows, list(b.wires)))
    except literal.LiteralError as exc:
        problems.append(f"the Literal does not read: {exc}")
        return res
    who = {}
    # the file's frame: the Literal's entities, its frame's first cell set back on the file's
    lay = fkpmod.Layout("factory", label)
    ents = [lay.entity(e.key, e.name, e.xy(e.node)[0] + ox, e.xy(e.node)[1] + oy, e.d(e.node),
                       e.attrs) for e in ents]
    for it, ent in zip(b.items, ents):
        who[ent.key] = it[0]
    res.entities = ents
    res.layout = lay
    around = []
    if world is not None:
        around = _world(res, lay, ents, world, at, cat)
        res.read_world = True
    res.world = around
    res.void = {(x - at[0], y - at[1]): n for (x, y), n in res_void.items()}
    _overlaps(res, lay, ents + around, who, cat)
    _inserters(res, ents, who, cat)
    _power(res, lay, ents + around, who, cat, split=world is None)
    _nets(res, ents, cat)
    _undergrounds(res)
    return res


def _undergrounds(res):
    """4.0.34: two undergrounds of one tier facing each other within reach (``connect``'s
    ``ug-facing`` / ``ug-order``), when one of them is the file's."""
    who, by = res._who, res._by

    def label(key):
        return _label(who[key]) if key in who else _stands(by[key])
    for c in connect.ug_facing_checks(res._graph):
        a, b = c.where.split(", ")
        if a not in who and b not in who:
            continue
        msg = c.msg.split(" are ", 1)[1]
        res.problems.append(f"{c.code.upper()} {label(a)} and {label(b)} are {msg}")


def _world(res, lay, ents, things, at, cat):
    """The standing entities of a snapshot as context, in the file's frame (``lay``'s): those
    the catalog knows and that are not a file entity already standing (same name, same origin
    cell; the summary counts those). Trees, rocks and the like on a file tile get one line. A
    snapshot row holds the game's position: its cell is the game boundary's
    (``cat.origin_of``)."""
    from .scene import box_tiles
    ax, ay = at
    mine = {(e.name, lay.xy(e)) for e in ents}
    tiles = set()
    for e in ents:
        tiles |= lay.cells(cat, e)
    out, stand, count, natural = [], 0, {}, {}
    for t in things or ():
        name, gx, gy = t.get("n"), float(t.get("x", 0)), float(t.get("y", 0))
        if not name:
            continue
        if not cat.has_entity(name):
            box = t.get("box") or [gx, gy, gx, gy]
            hit = {(tx - ax, ty - ay) for tx, ty in box_tiles(box)} & tiles
            if hit:
                natural[name] = natural.get(name, 0) + 1
            continue
        d = t.get("d")
        d = int(d) if d is not None else 0
        try:
            wx, wy = cat.origin_of(name, gx, gy, d)
        except ValueError:
            continue
        if (name, (wx - ax, wy - ay)) in mine:
            stand += 1
            continue
        attrs = {}
        if t.get("rc"):
            attrs["recipe"] = t["rc"]
        if t.get("ug") in ("input", "output"):
            attrs["ug"] = "in" if t["ug"] == "input" else "out"
        k = count.get(name, 0)
        count[name] = k + 1
        e = lay.entity(f"world/{name}{k}", name, wx - ax, wy - ay, d, attrs)
        e.ghost = bool(t.get("g"))
        e.wx, e.wy = wx, wy                  # said in world cells, whatever --at is
        out.append(e)
    res.standing = stand
    if natural:
        res.problems.append("WORLD " + ", ".join(f"{n} x{c}" for n, c in sorted(natural.items()))
                            + " on the file's tiles (the catalog has no size for them: trees and "
                            "rocks are cleared by a paste, a cliff is not)")
    return out


_TILE = re.compile(r"^(\S+): tile (-?\d+),(-?\d+) is already (\S+)$")


def _stands(e):
    """A standing entity of the world, by its world cell."""
    return (f"the world's {e.name} at {e.wx},{e.wy}"
            + (" (a ghost)" if getattr(e, "ghost", False) else ""))


def _overlaps(res, lay, ents, who, cat):
    # the carrier graph is the router's side: it takes the entities by their centres
    g = connect.graph([centres.entity_in(cat, e, lay.node) for e in ents], cat)
    by = {e.key: e for e in ents}

    def label(key):
        return _label(who[key]) if key in who else _stands(by[key])
    for p in g.problems:
        m = _TILE.match(p)
        if m and m.group(1) in by and m.group(4) in by:
            a, b = m.group(1), m.group(4)
            if a not in who and b not in who:
                continue                   # two standing things: not this file's
            if a in who and b in who:
                res.problems.append(f"OVERLAP tile {m.group(2)},{m.group(3)}: {label(a)} and "
                                    f"{label(b)} both stand on it")
            else:
                mine, there = (a, b) if a in who else (b, a)
                res.problems.append(f"WORLD tile {m.group(2)},{m.group(3)}: {label(mine)} is on "
                                    f"{label(there)}")
        elif not p.startswith("world/"):
            key = p.split(":", 1)[0]
            res.problems.append(f"{_label(who[key])}:{p.split(':', 1)[1]}" if key in who else p)
    res._graph = g
    res._by = by
    res._who = who
    return g


def _inserters(res, ents, who, cat):
    g = res._graph
    for e in ents:
        if cat.kind(e.name) != "inserter" or e.key not in g.nodes:
            continue
        hand = g.inserter_tiles(e.key)
        if hand is None:
            res.problems.append(f"HAND {_label(who[e.key])}: faces no cardinal direction")
            continue
        got = {via for _k, via in g.pred.get(e.key, ())} | {via for _k, via in g.succ.get(e.key, ())}
        for tile, via, verb, where in ((hand[0], "pickup", "picks up from", "pickup"),
                                       (hand[1], "drop", "drops into", "drop")):
            if via in got:
                continue
            there = g.at.get(tile)
            r = who[e.key]
            if there is None and via == "drop" and tile in res.file.voids:
                if res.read_world and tile not in getattr(res, "void", {}):
                    res.problems.append(
                        f"VOID-GROUND {_label(r)}: drops onto the void at {tile[0]},{tile[1]} "
                        f"(line {res.file.voids[tile]}), but that tile keeps items: the first "
                        "lands there and the hand stops. A void is lava, or empty space off a "
                        "platform's edge")
                continue
            if there is None and via == "drop" and tile in getattr(res, "void", {}):
                res.problems.append(
                    f"VOID {_label(r)}: drops onto {res.void[tile]} at {tile[0]},{tile[1]}, where "
                    "nothing stands: the game destroys every item it drops, at the hand's full "
                    "rate (a way to void items; build it only to throw them away)")
            elif there is None:
                res.problems.append(
                    f"{where.upper()} {_label(r)}: {verb} tile {tile[0]},{tile[1]}, where nothing "
                    + ("stands, in this file or in the world" if res.read_world else
                       "in this file stands (fine when it is already built in the world; on "
                       "lava, or off a platform's edge, it destroys what it drops)"))
            else:
                n = g.nodes[there]
                res.problems.append(
                    f"{where.upper()} {_label(r)}: {verb} {n.name} at {tile[0]},{tile[1]} "
                    f"({_label(who[there]) if there in who else _stands(res._by[there])}), which "
                    f"{'holds nothing to pick up' if via == 'pickup' else 'takes no items'}")


def _power(res, lay, ents, who, cat, split=True):
    _lines, checks = cover.check_power(lay.copy(entities={e.key: e for e in ents}), cat)
    by = {e.key: e for e in ents}
    for c in checks:
        if c.where.startswith("world/") or (not split and c.where not in who):
            continue        # the world's own loads; and its pole networks reach past the read
        msg = str(c.msg).replace("; --check lays no pole: pin one beside it", "")
        msg = msg.replace("; --check lays no pole", "")
        msg = re.sub(r"hand/[A-Za-z0-9_-]+", lambda m: f"line {who[m.group(0)].line}"
                     if m.group(0) in who else m.group(0), msg)
        msg = re.sub(r"world/[A-Za-z0-9_-]+ at -?[\d.]+,-?[\d.]+", lambda m: _stands(  # scan: text
            by[m.group(0).split(" at ")[0]]) if m.group(0).split(" at ")[0] in by
            else m.group(0), msg)
        msg = msg.replace("the design has no pole", "no pole in the file" + (
            "" if split else " or standing within reach"))
        r = who.get(c.where)
        if r is not None:
            msg = msg.split(" is in no pole's supply area", 1)
            msg = "in no pole's supply area" + msg[1] if len(msg) == 2 else msg[0]
            res.problems.append(f"NO_POWER {_label(r)}: {msg}")
        else:
            res.problems.append(f"{c.code.upper()}: {msg}")


def _nets(res, ents, cat):
    """The nets the file names (``net=``), through ``connect``: a net whose carriers lie in
    several pieces, and a carrier that runs into another net's."""
    who = res._who
    named = {}
    for e in ents:
        if e.key in who and "net" in who[e.key].kv:
            for n in fkpmod.net_names(e.attrs.get("net")):
                named.setdefault(n, []).append(e.key)
    if not named:
        return
    rep = connect.connect(res._graph, cat)

    def lines(text):
        return re.sub(r"hand/[A-Za-z0-9_-]+", lambda m: f"line {who[m.group(0)].line}"
                      if m.group(0) in who else m.group(0), str(text)).replace("hand/", "")
    for n in sorted(named, key=fkpmod.natural_key):
        r = rep.nets.get(n) if hasattr(rep, "nets") else None
        segs = getattr(r, "segments", None) if r is not None else None
        count = len(segs) if isinstance(segs, (list, tuple)) else segs
        if count and count > 1:
            first = [who[k].line for k in named[n]][:1]
            res.problems.append(f"NET {n.replace('hand/', '')}: its {len(named[n])} carriers lie "
                                f"in {count} pieces that do not join (it starts on line "
                                f"{first[0]})")
    for lk in rep.leaks:
        if lk.net in named or any(k in lk.text for n in named for k in named[n]):
            res.problems.append(f"NET {str(lk.net or '').replace('hand/', '')}: {lines(lk.text)}")


# -- writing lines --------------------------------------------------------------------------------
_OPS = {v: k for k, v in codec._COMPARATOR.items()}
#: the game fields each word makes: a word whose field does not come out as the game has it is
#: dropped, and the field travels whole as raw=
_FIELD_WORDS = {"control_behavior": ("logistic", "if"), "use_filters": ("filter",),
                "filters": ("filter",), "request_filters": ("request", "filter"), "bar": ("bar",),
                "recipe": ("recipe",), "type": ("ug",)}


def _condition_text(c):
    """A game condition object as ``item<40``, or None for what the words cannot say."""
    try:
        a = c["first_signal"]["name"]
        op = _OPS[c.get("comparator", "<")]
        b = c["constant"] if "constant" in c else c["second_signal"]["name"]
    except (KeyError, TypeError):
        return None
    return f"{a}{op}{b}"


def _guess(e, inserter):
    """The words a blueprint entity's fields may be written with."""
    kv = {}
    if e.get("recipe"):
        kv["recipe"] = e["recipe"]
    if e.get("type") in ("input", "output"):
        kv["ug"] = "in" if e["type"] == "input" else "out"
    if "bar" in e:
        kv["bar"] = str(e["bar"])
    try:
        if inserter and e.get("filters"):
            kv["filter"] = "|".join(f["name"] for f in e["filters"])
        fs = (e.get("request_filters") or {}).get("sections", [{}])[0].get("filters") or []
        if fs and not inserter:
            if len(fs) == 1 and fs[0].get("count") == 0:
                kv["filter"] = fs[0]["name"]
            else:
                kv["request"] = "|".join(f"{f['name']}:{f['count']}" for f in fs)
        cb = e.get("control_behavior") or {}
        if cb.get("connect_to_logistic_network") and _condition_text(cb.get("logistic_condition")):
            kv["logistic"] = _condition_text(cb["logistic_condition"])
        if cb.get("circuit_enabled") and _condition_text(cb.get("circuit_condition")):
            kv["if"] = _condition_text(cb["circuit_condition"])
    except (KeyError, TypeError, IndexError, AttributeError):
        pass
    return kv


def _words_of(e, cat):
    """(words {key: value}, rest {field: value}) of a blueprint entity: the words that make
    exactly its fields, and every other field for ``raw=``."""
    name = e.get("name")
    inserter = cat.has_entity(name) and cat.kind(name) == "inserter"
    fields = {k: v for k, v in e.items()
              if k not in ("entity_number", "name", "position", "direction", "tags", "wires")}
    if codec.is_reset(fields.get("control_behavior")):
        del fields["control_behavior"]
    kv = _guess(e, inserter)
    while True:
        try:
            attrs = _attrs(name, inserter, kv, lambda _t: None)
            made = game_fields(name, 0, attrs)
        except (codec.CodecError, KeyError, ValueError):
            kv, made = {}, {}
            break
        off = [f for f, v in made.items() if fields.get(f) != v]
        drop = {w for f in off for w in _FIELD_WORDS.get(f, ()) if w in kv}
        if not drop:
            made = {f: v for f, v in made.items() if f not in off}
            break
        kv = {k: v for k, v in kv.items() if k not in drop}
    return kv, {f: v for f, v in fields.items() if f not in made}


def _line(name, cx, cy, d, words, rest, cat, centre=True):
    """One line. -> (line, None) or (None, why it cannot be written)."""
    d = int(d or 0)
    if centre:
        out = [name, _num(cx), _num(cy)]
        if d:
            out.append(fkpmod.DIRS[d % 16])
    else:
        if not cat.has_entity(name):
            return None, f"{name}: the catalog has no such entity"
        inserter = cat.kind(name) == "inserter"
        try:
            if d % 4:
                raise ValueError(d)
            ox, oy = cat.origin_of(name, cx, cy, d)            # the game boundary
        except ValueError:
            return None, f"{name} at {cx},{cy} facing {fkpmod.DIRS[d % 16]}: no top-left tile " \
                         "and n e s w say it (positions centre does)"
        f = cells.footprint((ox, oy), cat.size(name), d)
        out = [name, str(f[0]), str(f[1])]
        letter = _LETTER[(d + 8) % 16 if inserter else d]
        if letter != "n":
            out.append(letter)
    out += [f"{k}={v}" for k, v in words.items()]
    if rest:
        out.append("raw=" + json.dumps(rest, sort_keys=True, separators=(",", ":")))
    return " ".join(out), None


def _clean(v):
    return int(v) if float(v).is_integer() else v


def _num(v):
    """A game position's number as a line writes it: a whole one without a point."""
    v = float(v)
    return str(int(v)) if v == int(v) else repr(v)


def line_of(e, cat, x=None, y=None, centre=True, more=None):
    """A blueprint entity as a line, at centre (x, y) (its own position when None): the words
    that make exactly its fields, every other field as ``raw={...}``, then ``more`` (as=,
    port=). -> (line, why not)."""
    cx = e["position"]["x"] if x is None else x
    cy = e["position"]["y"] if y is None else y
    words, rest = _words_of(e, cat)
    words.update(more or {})
    return _line(e.get("name"), cx, cy, e.get("direction"), words, rest, cat, centre)


def dump(bp_entities, at, cat, origin=(0, 0), centre=True, ports=False):
    """Blueprint entities (``get_blueprint_entities``'s, a decoded blueprint's) standing at world
    positions ``at`` ([[x, y, name]] in their order, ``fk capture``'s; None: their own positions)
    as lines relative to ``origin``, sorted by row then column. ``ports``: the carriers that
    cross the frame's edge get ``port=NAME:SIDE`` (``capture.ports``: n1, e2, ...).
    -> (lines, what could not be written)."""
    found = []
    for k, e in enumerate(bp_entities):
        p = at[k] if at and k < len(at) and at[k] else None
        x = (p[0] if p else e["position"]["x"]) - origin[0]
        y = (p[1] if p else e["position"]["y"]) - origin[1]
        found.append((y, x, k, e))
    found.sort(key=lambda t: t[:3])
    marks = {}
    if ports:
        from . import capture
        edge = capture.ports([(e.get("name"), x, y, e.get("direction")) for y, x, _k, e in found],
                             cat)
        marks = {spec["carrier"]: f"{name}:{spec['side']}" for name, spec in edge.items()}
    lines, out = [], []
    for i, (y, x, _k, e) in enumerate(found):
        line, why = line_of(e, cat, x, y, centre, {"port": marks[i]} if i in marks else None)
        if line is None:
            out.append(why)
        else:
            lines.append(line)
    return lines, out


def dump_text(bp, at, cat, origin=(0, 0), centre=True, ports=False, head=None):
    """A blueprint string standing at ``at`` as a whole hand file: a comment, the ``positions``
    and ``at`` lines, the entities, the blueprint's circuit wires as ``w`` lines (their ends
    named), and what could not be written as comments. -> (text, entities written, left out)."""
    doc = json.loads(zlib.decompress(base64.b64decode(bp[1:])).decode("utf-8"))["blueprint"]
    ents = sorted(doc.get("entities") or [], key=lambda e: e.get("entity_number", 0))
    lines, left = dump(ents, at, cat, origin, centre, ports)
    out = [f"# {head}"] if head else []
    out.append("positions centre" if centre else "positions corner")
    out.append(f"at {origin[0]},{origin[1]}")
    wires = [w for w in doc.get("wires") or [] if isinstance(w, list) and len(w) == 4
             and w[1] not in codec.COPPER and w[3] not in codec.COPPER]
    if wires and not left:
        # name the wires' ends: the line of each is found again by its entity number's place
        order = sorted(range(len(ents)), key=lambda k: (
            (at[k][1] if at and k < len(at) and at[k] else ents[k]["position"]["y"]),
            (at[k][0] if at and k < len(at) and at[k] else ents[k]["position"]["x"]), k))
        place = {ents[k].get("entity_number", k + 1): i for i, k in enumerate(order)}
        ends = {}
        for a, _ca, b, _cb in wires:
            for n in (a, b):
                if n in place and n not in ends:
                    ends[n] = f"c{len(ends) + 1}"
        for n, name in ends.items():
            if " as=" not in lines[place[n]]:
                head_, sep, raw = lines[place[n]].partition(" raw=")
                lines[place[n]] = f"{head_} as={name}" + (sep + raw if sep else "")
            else:
                ends[n] = re.search(r" as=(\S+)", lines[place[n]]).group(1)
        side = {1: ("red", ""), 2: ("green", ""), 3: ("red", ".out"), 4: ("green", ".out")}
        wl = []
        for a, ca, b, cb in wires:
            if a in ends and b in ends and ca in side and cb in side \
                    and side[ca][0] == side[cb][0]:
                wl.append(f"w {side[ca][0]} {ends[a]}{side[ca][1]} {ends[b]}{side[cb][1]}")
            else:
                left.append(f"a wire between entities {a} and {b}")
        lines += sorted(set(wl))
    elif wires:
        left.append(f"{len(wires)} circuit wires (an entity was left out)")
    out += lines + [f"# not written: {w}" for w in left]
    return "\n".join(out) + "\n", len(lines) - (len([ln for ln in lines if ln.startswith("w ")])), left


def dump_blueprint(bp, at, cat, origin=(0, 0), centre=True):
    """:func:`dump` of a blueprint string."""
    doc = json.loads(zlib.decompress(base64.b64decode(bp[1:])).decode("utf-8"))
    ents = sorted(doc["blueprint"].get("entities") or [], key=lambda e: e.get("entity_number", 0))
    return dump(ents, at, cat, origin, centre)


def eject(lay, cat, path):
    """A built instance of a layout as a hand file (docs/DESIGN-ENTITY-LINES.md, "eject"): its
    own entities and its own nets' routes (what ``capture.from_design`` takes), each at its
    centre relative to the instance's origin, with the ``.fkp``'s words as they stand (``net=``
    too), every entity that is no carrier named by its key (``as=m0``), and the layout's circuit
    wires between them as ``w`` lines. -> (text, entity count, the instance's origin)."""
    from . import capture
    rec = lay.insts.get(path)
    if rec is None:
        near = sorted(p for p in lay.insts if path in p)[:6]
        raise capture.CaptureError(f"no instance {path} in the layout"
                                   + (f" (did you mean {', '.join(near)}?)" if near else ""))
    mine = [e for e in lay.entities.values() if e.owner == path or e.owner.startswith(path + "/")
            or e.owner.startswith(f"~{path}/")]
    if not mine:
        raise capture.CaptureError(f"{path} has no entities in the layout")
    if rec.rot % 4 == 0 and rec.kind != "Literal":
        x0, y0 = rec.x, rec.y
    else:
        tiles = set()
        for e in mine:
            tiles |= lay.cells(cat, e)
        x0, y0 = min(t[0] for t in tiles), min(t[1] for t in tiles)
    # a hand file holds the game's positions: each entity's centre (the game boundary)
    at = {e.key: cat.centre_of(e.name, lay.xy(e), lay.dir(e)) for e in mine}
    mine.sort(key=lambda e: (at[e.key][1], at[e.key][0], fkpmod.natural_key(e.key)))
    wired = {fkpmod.split_end(end)[0] for w in lay.wires for end in (w.a, w.b)}
    names, lines = {}, []
    for e in mine:
        words = {}
        for k in FKP_KEYS:
            if k in e.attrs:
                words[k] = e.attrs[k]
        if "net" in words:
            words["net"] = fkpmod.map_nets(words["net"], lambda n: re.sub(r"[^A-Za-z0-9_]", "_",
                                                                          n.split("/")[-1]))
        rest = {}
        if e.attrs.get("config"):
            try:
                rest = json.loads(e.attrs["config"])
            except ValueError:
                rest = {}
        carrier = cat.kind(e.name) in fkpmod.CARRIER_TYPES
        if not carrier or e.key in wired:
            local = e.key[len(path) + 1:] if e.key.startswith(path + "/") else e.key
            name = re.sub(r"[^A-Za-z0-9_]", "_", local)
            if not name or not (name[0].isalpha() or name[0] == "_"):
                name = "e_" + name
            while name in names.values():
                name += "_"
            names[e.key] = name
            words["as"] = name
        line, _why = _line(e.name, at[e.key][0] - x0, at[e.key][1] - y0, lay.dir(e), words,
                           rest, cat)
        lines.append(line)
    wl = []
    for w in lay.wires:
        (ka, pa), (kb, pb) = fkpmod.split_end(w.a), fkpmod.split_end(w.b)
        if ka in names and kb in names and w.colour in ("red", "green"):
            wl.append(f"w {w.colour} {names[ka]}{'.' + pa if pa else ''} "
                      f"{names[kb]}{'.' + pb if pb else ''}")
    head = [f"# {path} ({rec.kind}) as it was built, its origin at {x0},{y0} of its factory "
            "(fk hand dump --design)",
            "positions centre"]
    return "\n".join(head + lines + sorted(set(wl))) + "\n", len(lines), (_clean(x0), _clean(y0))
