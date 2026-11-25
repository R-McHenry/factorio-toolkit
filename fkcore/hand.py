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

:func:`blueprint` writes the ``.bp`` string the same way ``hand/bp.py`` does, so a paste step does
not change. Checks warn and never gate. Pure, stdlib only.
"""
from __future__ import annotations

import base64
import json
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
KEYS = ("recipe", "req", "filter", "bar", "lim", "type", "sfilter", "prio")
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

    def lines(self, label="hand", show=6):
        """The report: a line per problem, the first ``show`` of each kind (the first word)."""
        out = [f"hand {label}: {len(self.rows)} entities"
               + (f", {len(self.problems)} to look at" if self.problems else ", no problems")]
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
        p = line.split()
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


def _label(r):
    return f"line {r.line} `{r.text}`"


def check(text, cat, label="hand", literal_path=None):
    """Parse ``text`` and run the checks. ``literal_path``: where the Literal file goes (a
    temporary file when None). -> :class:`Result`; ``.pairs`` holds ``entities()``."""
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
    count, who = {}, {}
    ents = [fkpmod.Entity(e.key, e.name, e.x + ox, e.y + oy, e.dir, e.attrs) for e in ents]
    for (r, _e), ent in zip(pairs, ents):
        who[ent.key] = r
    res.entities = ents
    _overlaps(res, ents, who, cat)
    _inserters(res, ents, who, cat)
    _power(res, ents, who, cat)
    return res


_TILE = re.compile(r"^(\S+): tile (-?\d+),(-?\d+) is already (\S+)$")


def _overlaps(res, ents, who, cat):
    g = connect.graph(ents, cat)
    for p in g.problems:
        m = _TILE.match(p)
        if m and m.group(1) in who and m.group(4) in who:
            a, b = who[m.group(1)], who[m.group(4)]
            res.problems.append(f"OVERLAP tile {m.group(2)},{m.group(3)}: {_label(a)} and "
                                f"{_label(b)} both stand on it")
        else:
            res.problems.append(f"{p}")
    res._graph = g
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
                    "in this file stands (fine when it is already built in the world)")
            else:
                n = g.nodes[there]
                res.problems.append(
                    f"{where.upper()} {_label(r)}: {verb} {n.name} at {tile[0]},{tile[1]} "
                    f"({_label(who[there])}), which {'holds nothing to pick up' if via == 'pickup' else 'takes no items'}")


def _power(res, ents, who, cat):
    class Lay:
        entities = {e.key: e for e in ents}
    _lines, checks = cover.check_power(Lay, cat)
    for c in checks:
        msg = str(c.msg).replace("; --check lays no pole: pin one beside it", "")
        msg = re.sub(r"hand/[A-Za-z0-9_-]+", lambda m: f"line {who[m.group(0)].line}"
                     if m.group(0) in who else m.group(0), msg)
        r = who.get(c.where)
        if r is not None:
            msg = msg.split(" is in no pole's supply area", 1)
            msg = "in no pole's supply area" + msg[1] if len(msg) == 2 else msg[0]
            res.problems.append(f"NO_POWER {_label(r)}: {msg}")
        else:
            res.problems.append(f"{c.code.upper()}: {msg}")
