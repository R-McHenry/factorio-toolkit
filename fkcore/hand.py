"""fkcore.hand: a hand-written entity list (juniper's ``hand/NAME.txt``) read as a Literal, and
checked with the toolkit's own checks (4.0.29).

One entity a line, ``NAME X Y [DIR] [key=value ...]``, X Y the entity's top-left tile::

    centrifuge 441 101 recipe=uranium-processing
    fast-inserter 442 100 n filter=uranium-238
    rep 4 0 3            # the lines up to ``end``, N times, shifted by DX DY each time
    end

``n e s w`` is the way an inserter's items MOVE (its blueprint direction is the pickup side, so
the other way). Keys carried: ``recipe``, ``req`` (a requester's requests), ``filter`` (an
inserter's filters or a storage chest's), ``bar``, ``lim`` (an inserter's logistic condition),
``type=input|output`` (an underground), ``sfilter`` and ``prio`` (a splitter's).

:func:`literal` turns the rows into a Literal's entity list (the file ``Literal<file="x.json">``
reads: positions are centres, worked out from the catalog's sizes, and the game's own fields
travel as ``config``); :func:`check` runs the toolkit's checks over what the Literal reads back:

- an unknown entity name, recipe or key, a malformed line (reported, never dropped silently);
- footprints that overlap (``connect.graph``: "tile x,y is already ...");
- an electric entity in no pole's supply area, and pole networks out of wire reach
  (``cover.check_power``);
- an inserter whose pickup or drop tile holds nothing that gives or takes (``connect.graph``'s
  pickup and drop edges).

4.0.30: ``check(world=...)`` takes what stands around the file (a game snapshot's ``things``):
a standing pole powers, a standing belt gives, and what stands on a file tile is a ``WORLD``
line. :func:`dump` writes blueprint entities (a capture of the world) back as these lines, a
setting no key carries as ``raw={...}`` (the game's fields as JSON, to the end of the line).

:func:`blueprint` writes the ``.bp`` string the same way ``hand/bp.py`` does, so a paste step does
not change. Checks warn and never gate. Pure, stdlib only.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import tempfile
import zlib
from dataclasses import dataclass, field

from . import connect, cover, literal
from . import fkp as fkpmod

__all__ = ["parse", "literal_of", "blueprint", "check", "Result"]

DIR = {"n": 0, "e": 4, "s": 8, "w": 12}
#: the keys a line may carry; anything else is reported, not carried
KEYS = ("recipe", "req", "filter", "bar", "lim", "type", "sfilter", "prio", "raw")
#: the tiles read around a file's entities for the world check: past the widest supply area (a
#: substation's 9) and a long hand's reach
MARGIN = 10
BLUEPRINT_VERSION = 562949954273281     # what hand/bp.py writes


@dataclass
class Row:
    line: int                # the source line, from 1
    text: str                # the line as written (comment cut)
    name: str
    x: float
    y: float
    d: str = "n"
    kv: dict = field(default_factory=dict)


@dataclass
class Result:
    rows: list
    problems: list           # [str]: the line, then what is wrong
    notes: list              # what the Literal import said (a snapped centre)
    entities: list           # the Literal's entities in file coordinates (fkp.Entity), [] if none
    literal: dict            # the entity list the Literal file holds
    count: int = 0
    world: object = None     # the standing entities read around the file (4.0.30), None offline
    standing: int = 0        # file entities that stand already, as written
    read_world: bool = False

    def lines(self, label="hand", show=6):
        """The report: a line per problem, the first ``show`` of each kind (the first word)."""
        out = [f"hand {label}: {len(self.rows)} entities"
               + (f", {len(self.problems)} to look at" if self.problems else ", no problems")
               + (f"; against the world: {len(self.world)} standing around, {self.standing} of "
                  "the file's stand already" if self.read_world else
                  "; the file alone (no world read)")]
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


def parse(text):
    """-> (rows, problems). ``rep`` blocks are expanded as ``hand/bp.py`` does; a line it could
    not read is a problem, and the file goes on."""
    raw = [(i + 1, line.split("#")[0].strip()) for i, line in enumerate(text.splitlines())]
    raw = [(n, line) for n, line in raw if line]
    rows, problems, i = [], [], 0

    def one(n, line, ox, oy):
        # raw={...}: the game's own fields as JSON, to the end of the line (4.0.30, what a dump
        # writes for a setting no key carries)
        line_, _sep, rawtext = line.partition(" raw=")
        p = line_.split()
        if len(p) < 3:
            problems.append(f"line {n}: {line!r}: NAME X Y [DIR] [key=value ...] expected")
            return
        try:
            x, y = float(p[1]) + ox, float(p[2]) + oy
        except ValueError:
            problems.append(f"line {n}: {line!r}: X and Y are numbers")
            return
        d, kv = "n", {}
        for w in p[3:]:
            if "=" in w:
                k, v = w.split("=", 1)
                if k not in KEYS:
                    problems.append(f"line {n}: {line!r}: {k}= is not carried (keys: "
                                    f"{', '.join(KEYS)}); left out of the Literal")
                    continue
                kv[k] = v
            elif w in DIR:
                d = w
            else:
                problems.append(f"line {n}: {line!r}: {w!r} is no direction (n e s w) or key=value")
        if _sep:
            try:
                kv["raw"] = json.loads(rawtext)
                if not isinstance(kv["raw"], dict):
                    raise ValueError
            except ValueError:
                kv.pop("raw", None)
                problems.append(f"line {n}: {line!r}: raw= is a JSON object to the end of the line; "
                                "left out of the Literal")
        rows.append(Row(n, line, p[0], x, y, d, kv))

    while i < len(raw):
        n, line = raw[i]
        if line.startswith("rep "):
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
    return rows, problems


def _entity(r, cat, problems):
    """The blueprint entity of a row (hand/bp.py's, with the centre from the catalog's size), or
    None when the catalog does not know the name."""
    if not cat.has_entity(r.name):
        problems.append(f"line {r.line}: {r.text!r}: unknown entity {r.name!r} (the catalog has no "
                        "such prototype); not in the Literal")
        return None
    w, h = cat.size(r.name)
    dd = DIR[r.d]
    if dd in (4, 12):
        w, h = h, w
    kv = r.kv
    e = {"name": r.name, "position": {"x": r.x + w / 2, "y": r.y + h / 2}}
    inserter = cat.kind(r.name) == "inserter"
    if inserter:
        dd = (dd + 8) % 16                  # a blueprint inserter faces where it picks from
    if dd:
        e["direction"] = dd
    if "recipe" in kv:
        if cat.has_recipe(kv["recipe"]):
            e["recipe"] = kv["recipe"]
        else:
            e["recipe"] = kv["recipe"]
            problems.append(f"line {r.line}: {r.text!r}: unknown recipe {kv['recipe']!r}")
    if "req" in kv:
        fs = []
        for k, it in enumerate(kv["req"].split(",")):
            n, _c, c = it.partition(":")
            if not c.isdigit():
                problems.append(f"line {r.line}: {r.text!r}: req= is ITEM:COUNT,ITEM:COUNT")
                continue
            fs.append({"index": k + 1, "name": n, "quality": "normal", "comparator": "=",
                       "count": int(c)})
        e["request_filters"] = {"sections": [{"index": 1, "filters": fs}]}
    if "filter" in kv:
        if inserter:
            e["use_filters"] = True
            e["filters"] = [{"index": k + 1, "name": n, "quality": "normal", "comparator": "="}
                            for k, n in enumerate(kv["filter"].split(","))]
        else:
            e["request_filters"] = {"sections": [{"index": 1, "filters": [
                {"index": 1, "name": kv["filter"], "quality": "normal", "comparator": "=",
                 "count": 0}]}]}
    if "lim" in kv:
        op = "<" if "<" in kv["lim"] else ">"
        it, _op, n = kv["lim"].partition(op)
        if not n.lstrip("-").isdigit():
            problems.append(f"line {r.line}: {r.text!r}: lim= is ITEM<N or ITEM>N")
        else:
            e["control_behavior"] = {"connect_to_logistic_network": True, "logistic_condition": {
                "first_signal": {"type": "item", "name": it}, "constant": int(n),
                "comparator": op}}
    if "sfilter" in kv:
        e["filter"] = {"name": kv["sfilter"], "quality": "normal", "comparator": "="}
        e["output_priority"] = kv.get("prio", "left")
    elif "prio" in kv:
        e["output_priority"] = kv["prio"]
    if "bar" in kv:
        if kv["bar"].isdigit():
            e["bar"] = int(kv["bar"])
        else:
            problems.append(f"line {r.line}: {r.text!r}: bar= is a number")
    if "type" in kv:
        if kv["type"] in ("input", "output"):
            e["type"] = kv["type"]
        else:
            problems.append(f"line {r.line}: {r.text!r}: type= is input or output")
    if isinstance(kv.get("raw"), dict):
        e.update({k: v for k, v in kv["raw"].items() if k not in ("name", "position",
                                                                  "entity_number")})
    return e


def entities(rows, cat, problems):
    """-> [(row, blueprint entity)] for the rows the catalog knows."""
    out = []
    for r in rows:
        e = _entity(r, cat, problems)
        if e is not None:
            out.append((r, e))
    return out


def literal_of(pairs, cat):
    """The Literal's entity list (``{"entities": [...], "names": {...}}``) of ``entities()``:
    each entity's centre and direction, its recipe and underground end, and every other game field
    as ``config`` (what the codec writes back as the blueprint entity's own fields)."""
    rows = []
    for _r, e in pairs:
        row = {"name": e["name"], "x": e["position"]["x"], "y": e["position"]["y"],
               "direction": e.get("direction", 0)}
        if "recipe" in e:
            row["recipe"] = e["recipe"]
        if "type" in e:
            row["ug"] = "in" if e["type"] == "input" else "out"
        rest = {k: v for k, v in e.items()
                if k not in ("name", "position", "direction", "recipe", "type")}
        if rest:
            row["config"] = json.dumps(rest, sort_keys=True, separators=(",", ":"))
        rows.append(row)
    doc = {"entities": rows}
    names = literal.machine_names([r["name"] for r in rows], cat)
    if names:
        doc["names"] = names
    return doc


def blueprint(pairs, label="hand"):
    """The ``.bp`` string ``hand/bp.py`` writes for the same lines: same entities, same order,
    same JSON, compressed the same way."""
    ents = []
    for k, (_r, e) in enumerate(pairs):
        ents.append(dict(e, entity_number=k + 1))
    doc = {"blueprint": {"item": "blueprint", "label": label, "entities": ents,
                         "version": BLUEPRINT_VERSION}}
    return "0" + base64.b64encode(zlib.compress(json.dumps(doc).encode(), 9)).decode()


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


def as_blueprint(text, cat=None, label="hand"):
    """4.0.31: a hand entity list as the blueprint string the Literal reader and the paste read
    (:func:`blueprint`), with the names of its machines (``literal.machine_names``: asm1, ...).
    -> (blueprint string, names, problems): ``problems`` the lines that left something out (an
    unknown entity or key, a line that does not read); an unknown recipe is not one."""
    cat = cat or default_catalog()
    rows, problems = parse(text)
    pairs = entities(rows, cat, problems)
    names = literal.machine_names([e["name"] for _r, e in pairs], cat)
    return (blueprint(pairs, label), names,
            [p for p in problems if "unknown recipe" not in p])


def _label(r):
    return f"line {r.line} `{r.text}`"


def check(text, cat, label="hand", literal_path=None, world=None, at=(0, 0)):
    """Parse ``text`` and run the checks. ``literal_path``: where the Literal file goes (a
    temporary file when None). ``world`` (4.0.30): what stands around the file, a game snapshot's
    ``things`` (``link.snapshot``), with the file's 0,0 at ``at``: a standing pole powers, a
    standing belt or chest gives and takes, and a standing entity on a file tile is said.
    -> :class:`Result`; ``.pairs`` holds ``entities()``."""
    rows, problems = parse(text)
    pairs = entities(rows, cat, problems)
    doc = literal_of(pairs, cat)
    res = Result(rows, problems, [], [], doc, len(pairs))
    res.pairs = pairs
    if not pairs:
        return res
    tmp = None
    path = literal_path
    if path is None:
        fd, tmp = tempfile.mkstemp(suffix=".json", prefix="fk-hand-")
        os.close(fd)
        path = tmp
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1)
        # a Literal's key is <inst>/<prototype><k> in file order: the rows' order
        try:
            ents, _size, (ox, oy) = literal.import_entities(path, "hand", cat, notes=res.notes)
        except literal.LiteralError as exc:
            problems.append(f"the Literal does not read: {exc}")
            return res
    finally:
        if tmp is not None:
            os.unlink(tmp)
    who = {}
    ents = [fkpmod.Entity(e.key, e.name, e.x + ox, e.y + oy, e.dir, e.attrs) for e in ents]
    for (r, _e), ent in zip(pairs, ents):
        who[ent.key] = r
    res.entities = ents
    around = []
    if world is not None:
        around = _world(res, ents, world, at, cat)
        res.read_world = True
    res.world = around
    _overlaps(res, ents + around, who, cat)
    _inserters(res, ents, who, cat)
    _power(res, ents + around, who, cat, split=world is None)
    return res


def _world(res, ents, things, at, cat):
    """The standing entities of a snapshot as context, in the file's coordinates: those the
    catalog knows and that are not a file entity already standing (same name, same centre; the
    summary counts those). Trees, rocks and the like on a file tile get one line."""
    ax, ay = at
    mine = {(e.name, float(e.x), float(e.y)) for e in ents}
    tiles = set()
    for e in ents:
        tiles |= fkpmod.tiles_of(cat, e)
    out, stand, count, natural = [], 0, {}, {}
    for t in things or ():
        name, x, y = t.get("n"), float(t.get("x", 0)) - ax, float(t.get("y", 0)) - ay
        if not name:
            continue
        if not cat.has_entity(name):
            box = t.get("box") or [x + ax, y + ay, x + ax, y + ay]
            hit = {(tx, ty) for tx in range(math.floor(box[0] - ax), math.ceil(box[2] - ax))
                   for ty in range(math.floor(box[1] - ay), math.ceil(box[3] - ay))} & tiles
            if hit:
                natural[name] = natural.get(name, 0) + 1
            continue
        if (name, x, y) in mine:
            stand += 1
            continue
        d = t.get("d")
        attrs = {}
        if t.get("rc"):
            attrs["recipe"] = t["rc"]
        if t.get("ug") in ("input", "output"):
            attrs["ug"] = "in" if t["ug"] == "input" else "out"
        k = count.get(name, 0)
        count[name] = k + 1
        e = fkpmod.Entity(f"world/{name}{k}", name, x, y, int(d) if d is not None else 0, attrs)
        try:
            fkpmod.tiles_of(cat, e)
        except ValueError:
            continue
        e.ghost = bool(t.get("g"))
        e.wx, e.wy = x + ax, y + ay          # said in world tiles, whatever --at is
        out.append(e)
    res.standing = stand
    if natural:
        res.problems.append("WORLD " + ", ".join(f"{n} x{c}" for n, c in sorted(natural.items()))
                            + " on the file's tiles (the catalog has no size for them: trees and "
                            "rocks are cleared by a paste, a cliff is not)")
    return out


_TILE = re.compile(r"^(\S+): tile (-?\d+),(-?\d+) is already (\S+)$")


def _stands(e):
    return (f"the world's {e.name} at {fkpmod.fmt(getattr(e, 'wx', e.x))},"
            f"{fkpmod.fmt(getattr(e, 'wy', e.y))}"
            + (" (a ghost)" if getattr(e, "ghost", False) else ""))


def _overlaps(res, ents, who, cat):
    g = connect.graph(ents, cat)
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
            res.problems.append(f"{p}")
    res._graph = g
    res._by = by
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
            if there is None:
                res.problems.append(
                    f"{where.upper()} {_label(r)}: {verb} tile {tile[0]},{tile[1]}, where nothing "
                    + ("stands, in this file or in the world" if res.read_world else
                       "in this file stands (fine when it is already built in the world)"))
            else:
                n = g.nodes[there]
                res.problems.append(
                    f"{where.upper()} {_label(r)}: {verb} {n.name} at {tile[0]},{tile[1]} "
                    f"({_label(who[there]) if there in who else _stands(res._by[there])}), which {'holds nothing to pick up' if via == 'pickup' else 'takes no items'}")


def _power(res, ents, who, cat, split=True):
    class Lay:
        entities = {e.key: e for e in ents}
    _lines, checks = cover.check_power(Lay, cat)
    by = {e.key: e for e in ents}
    for c in checks:
        if c.where.startswith("world/") or (not split and c.where not in who):
            continue        # the world's own loads; and its pole networks reach past the read
        msg = str(c.msg).replace("; --check lays no pole: pin one beside it", "")
        msg = re.sub(r"hand/[A-Za-z0-9_-]+", lambda m: f"line {who[m.group(0)].line}"
                     if m.group(0) in who else m.group(0), msg)
        msg = re.sub(r"world/[A-Za-z0-9_-]+ at -?[\d.]+,-?[\d.]+", lambda m: _stands(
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


# -- the world as hand lines (4.0.30) ---------------------------------------------------------
_LETTER = {v: k for k, v in DIR.items()}
#: blueprint fields that say nothing a line needs: the entity's number, and what an export
#: adds to every entity of a kind
_NOISE = ("entity_number", "name", "position", "direction", "tags")


def _guess(e, inserter):
    """The keys a blueprint entity's fields may be written with: {key: value}, each to be kept
    only if it makes exactly the entity's own field (:func:`line_of`)."""
    kv = {}
    if e.get("recipe"):
        kv["recipe"] = e["recipe"]
    if e.get("type") in ("input", "output"):
        kv["type"] = e["type"]
    if "bar" in e:
        kv["bar"] = str(e["bar"])
    try:
        if inserter and e.get("filters"):
            kv["filter"] = ",".join(f["name"] for f in e["filters"])
        fs = (e.get("request_filters") or {}).get("sections", [{}])[0].get("filters") or []
        if fs and not inserter:
            if len(fs) == 1 and fs[0].get("count") == 0:
                kv["filter"] = fs[0]["name"]
            else:
                kv["req"] = ",".join(f"{f['name']}:{f['count']}" for f in fs)
        lc = (e.get("control_behavior") or {}).get("logistic_condition") or {}
        if lc.get("comparator") in ("<", ">") and "constant" in lc:
            kv["lim"] = f"{lc['first_signal']['name']}{lc['comparator']}{lc['constant']}"
        if isinstance(e.get("filter"), dict) and e.get("output_priority"):
            kv["sfilter"], kv["prio"] = e["filter"]["name"], e["output_priority"]
        elif e.get("output_priority"):
            kv["prio"] = e["output_priority"]
    except (KeyError, TypeError, IndexError, AttributeError):
        pass
    return kv


def line_of(e, cat, x=None, y=None):
    """A blueprint entity as a hand line, at centre (x, y) (its own position when None): the keys
    that make exactly its fields, and every other field as ``raw={...}``. -> (line, why not) with
    line None for what a line cannot say (an unknown entity, a direction that is no n e s w)."""
    name = e.get("name")
    if not cat.has_entity(name):
        return None, f"{name}: the catalog has no such entity"
    d = int(e.get("direction") or 0)
    inserter = cat.kind(name) == "inserter"
    if d not in _LETTER:
        return None, f"{name}: direction {d} is no n e s w"
    w, h = cat.size(name)
    if d in (4, 12):
        w, h = h, w
    cx = e["position"]["x"] if x is None else x
    cy = e["position"]["y"] if y is None else y
    tx, ty = cx - w / 2, cy - h / 2
    if tx != int(tx) or ty != int(ty):
        return None, f"{name} at {cx},{cy}: its centre does not fit its size"
    letter = _LETTER[(d + 8) % 16 if inserter else d]
    kv, probs = {}, []
    base = Row(0, "", name, tx, ty, letter, {})
    plain = _entity(base, cat, probs) or {}
    for k, v in _guess(e, inserter).items():
        trial = dict(kv, **{k: v})
        if k == "prio" and "sfilter" in _guess(e, inserter):
            trial["sfilter"] = _guess(e, inserter)["sfilter"]
        made = _entity(Row(0, "", name, tx, ty, letter, trial), cat, []) or {}
        if all(e.get(f) == val for f, val in made.items() if f not in _NOISE):
            kv = trial
    made = _entity(Row(0, "", name, tx, ty, letter, kv), cat, []) or plain
    rest = {f: v for f, v in e.items() if f not in _NOISE and made.get(f) != v}
    words = [name, fkpmod.fmt(int(tx)), fkpmod.fmt(int(ty))]
    if letter != "n":
        words.append(letter)
    words += [f"{k}={v}" for k, v in kv.items()]
    if rest:
        words.append("raw=" + json.dumps(rest, sort_keys=True, separators=(",", ":")))
    return " ".join(words), None


def dump(bp_entities, at, cat, origin=(0, 0)):
    """Blueprint entities (``get_blueprint_entities``'s, a decoded blueprint's) standing at world
    positions ``at`` ([[x, y, name]] in their order, ``fk capture``'s; None: their own positions)
    as hand lines relative to ``origin``, sorted by row then column. -> (lines, left out)."""
    rows, out = [], []
    for k, e in enumerate(bp_entities):
        p = at[k] if at and k < len(at) and at[k] else None
        x = (p[0] if p else e["position"]["x"]) - origin[0]
        y = (p[1] if p else e["position"]["y"]) - origin[1]
        line, why = line_of(e, cat, x, y)
        if line is None:
            out.append(why)
        else:
            rows.append((y, x, line))
    return [ln for _y, _x, ln in sorted(rows)], out


def dump_blueprint(bp, at, cat, origin=(0, 0)):
    """:func:`dump` of a blueprint string."""
    doc = json.loads(zlib.decompress(base64.b64decode(bp[1:])).decode("utf-8"))
    ents = sorted(doc["blueprint"].get("entities") or [], key=lambda e: e.get("entity_number", 0))
    return dump(ents, at, cat, origin)
