"""From one layout of a design to the next, in the game, without a paste: the plan lines that
change each entity that stands the same in both and differs only in its settings. Uses only
``fk.api`` (B18).

    from fk.api import read_layout
    from scripts.switch import switch
    s = switch(read_layout("before.fkp", design), read_layout("after.fkp", design), at=(40, 12))
    print(s.fragment)                  # a block of plan lines: paste it into a plan, or hang it
                                       # on a trigger:  on swap when time >= 10m do [ ... ]
    print("\\n".join(s.lines))          # what changes, and what is listed and not changed

Entities are matched by their cell. For each one that stands in both layouts with one name:

- another recipe                 ``recipe @X,Y MACHINE RECIPE``
- another request                ``request @X,Y NAME ITEM=N ...``
- another direction              ``turn @X,Y NAME DIR``
- other modules                  ``carry MODULE N out|in @X,Y --name NAME``
- a wire only one layout has     ``wire`` / ``cut @X,Y NAME @X,Y NAME COLOUR``

and for one whose name changes to another of its fast-replace group (an inserter and a fast
one), ``upgrade @X,Y NAME TO``. These are the plan's one-cell actions (X13, X18); the lines are
in the order the game takes them: wires cut, upgrades, turns, recipes, requests, modules out
and in, wires added.

Listed and not changed: an entity only one layout has, a cell where the two layouts hold
entities of different kinds, and an entity with a setting no plan line sets (a filter, a
circuit condition, a combinator's program). ``Switch.paste`` is the after layout cut down to
the entities with such a setting: written with ``write_layout`` and pasted, it sets them where
they stand (X10).
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fk.api import Catalog, Misuse, parse_plan, turned, upgrades_in_place

from scripts._common import DIR_WORDS, only, plural

#: what only the toolkit's layout carries: no setting of the game
TOOLKIT_ATTRS = ("net", "own", "host", "power", "patch", "seed", "resource", "fuel")
#: the attributes a plan line sets
PLAN_ATTRS = ("recipe", "recipe_quality", "request_filters", "items")
#: the order the lines are written in
ORDER = ("cut", "upgrade", "turn", "recipe", "request", "carry-out", "carry-in", "wire")


@dataclasses.dataclass(frozen=True)
class Change:
    """One plan line and what it is for: ``kind`` is one of ``ORDER``; ``key`` the entity's key
    in the after layout (empty for a wire); ``cell`` its cell in the game."""
    kind: str
    key: str
    cell: tuple
    line: str


@dataclasses.dataclass(frozen=True)
class Listed:
    """An entity the fragment does not change: ``why`` is ``only-before``, ``only-after``,
    ``another-kind`` (``other`` is the name before) or ``no-plan-line`` (``fields`` names the
    settings that differ)."""
    why: str
    key: str
    name: str
    cell: tuple
    fields: tuple = ()
    other: str = ""


@dataclasses.dataclass(frozen=True)
class Switch:
    """What ``switch`` returns. ``plan`` is the lines in order, ``fragment`` the same as one
    ``[ ... ]`` block; ``paste`` the after layout's entities with a setting no line sets (None
    when there are none); ``same`` counts the entities that are the same in both."""
    changes: tuple = ()
    listed: tuple = ()
    plan: tuple = ()
    fragment: str = ""
    paste: object = None
    lines: tuple = ()
    same: int = 0


def _attrs(e) -> dict:
    return {k: v for k, v in e.attrs if k not in TOOLKIT_ATTRS
            and str(v).strip() not in ("", "[]", "{}", "null")}


def _json(text):
    try:
        return json.loads(text) if isinstance(text, str) else text
    except ValueError:
        return text


def _requests(text):
    """A ``request_filters`` value as the request line's words, or None when a line cannot say
    it: ((item[@quality], count), ...), every filter a plain count of one item."""
    if text is None:
        return ()
    cfg = _json(text)
    if not isinstance(cfg, dict) or any(k != "sections" for k in cfg):
        return None
    tot = {}
    for sec in cfg.get("sections") or ():
        if not isinstance(sec, dict) or any(k not in ("index", "filters") for k in sec):
            return None
        for f in sec.get("filters") or ():
            if not isinstance(f, dict) or "name" not in f \
                    or any(k not in ("index", "name", "quality", "comparator", "count", "type")
                           for k in f) \
                    or f.get("type", "item") != "item" or f.get("comparator", "=") != "=":
                return None
            q = f.get("quality") or "normal"
            name = f["name"] if q == "normal" else f"{f['name']}@{q}"
            tot[name] = tot.get(name, 0) + int(f.get("count", 0))
    return tuple(sorted(tot.items()))


def _modules(text):
    """An ``items`` value (what a blueprint asks to be put in) as {item[@quality]: count}, or
    None when it is no list of item requests."""
    if text is None:
        return {}
    rows = _json(text)
    if not isinstance(rows, list):
        return None
    out = {}
    for r in rows:
        try:
            ident, slots = r["id"], r["items"]["in_inventory"]
            q = ident.get("quality") or "normal"
            name = ident["name"] if q == "normal" else f"{ident['name']}@{q}"
            out[name] = out.get(name, 0) + sum(int(s.get("count", 1)) for s in slots)
        except (KeyError, TypeError, AttributeError):
            return None
    return out


def _wires(layout, x0, y0, stands_as=None) -> set:
    """A layout's wires as {(colour, end, end)}, each end (cell in the game, name, connector),
    the two in order. ``stands_as`` gives the name that stands on a cell where the layout has
    another (an entity it upgrades), so its wires compare with the ones that stand."""
    out = set()
    for w in layout.wires:
        ends = []
        for end in (w.a, w.b):
            key, conn = end, ""
            if key not in layout.entities and "." in key:
                key, _dot, conn = end.rpartition(".")
            e = layout.entities.get(key)
            if e is None:
                ends = None
                break
            x, y = layout.xy(e)
            g = (x + x0, y + y0)
            ends.append((g, (stands_as or {}).get(g, e.name), conn))
        if ends:
            a, b = sorted(ends, key=lambda t: (t[0][1], t[0][0], t[1], t[2]))
            out.add((w.colour, a, b))
    return out


def _wire_end(t) -> str:
    return f"@{t[0][0]},{t[0][1]} {t[1]}" + (f".{t[2]}" if t[2] else "")


def switch(before, after, *, at=(0, 0, 0), catalog=None) -> Switch:
    """The plan lines that take the game from ``before`` to ``after``, two layouts of one
    design pasted at ``at`` = (x, y, rot), for every entity that differs only in settings."""
    cat = catalog or Catalog.load()
    x0, y0 = int(at[0]), int(at[1])
    rot = int(at[2]) % 4 if len(at) > 2 else 0
    if rot:
        before, after = turned(before, rot), turned(after, rot)

    def by_cell(lay):
        out = {}
        for k, e in lay.entities.items():
            c = tuple(lay.xy(e))
            if c in out:
                raise Misuse(f"switch: two entities of one layout on {c[0]},{c[1]}: "
                             f"{out[c]} and {k}")
            out[c] = k
        return out
    was, now = by_cell(before), by_cell(after)
    changes, listed, to_paste, same = [], [], [], 0
    stands = {}                         # game cell -> the name that stands on it in both
    for cell in sorted(set(was) | set(now), key=lambda c: (c[1], c[0])):
        g = (cell[0] + x0, cell[1] + y0)
        where = f"@{g[0]},{g[1]}"
        if cell not in now:
            e = before.entities[was[cell]]
            listed.append(Listed("only-before", e.key, e.name, g))
            continue
        b = after.entities[now[cell]]
        if cell not in was:
            listed.append(Listed("only-after", b.key, b.name, g))
            continue
        a = before.entities[was[cell]]
        mine = []
        if a.name != b.name:
            if not upgrades_in_place(a.name, b.name, cat):
                listed.append(Listed("another-kind", b.key, b.name, g, other=a.name))
                continue
            mine.append(Change("upgrade", b.key, g, f"upgrade {where} {a.name} {b.name}"))
        stands[g] = a.name
        da, db = (before.dir(a) or 0) % 16, (after.dir(b) or 0) % 16
        if da != db:
            mine.append(Change("turn", b.key, g, f"turn {where} {a.name} {DIR_WORDS[db]}"))
        sa, sb = _attrs(a), _attrs(b)
        left = sorted(k for k in set(sa) | set(sb)
                      if k not in PLAN_ATTRS and sa.get(k) != sb.get(k))
        ra, rb = sa.get("recipe"), sb.get("recipe")
        qa, qb = sa.get("recipe_quality"), sb.get("recipe_quality")
        if (ra, qa) != (rb, qb):
            if rb is None:
                left.append("recipe")           # no line takes a recipe away
            else:
                rec = rb if qb in (None, "normal") or "@" in rb else f"{rb}@{qb}"
                mine.append(Change("recipe", b.key, g, f"recipe {where} {a.name} {rec}"))
        if _json(sa.get("request_filters")) != _json(sb.get("request_filters")):
            want = _requests(sb.get("request_filters"))
            if want is None:
                left.append("request_filters")  # a request a line cannot say (a group, a range)
            else:
                mine.append(Change("request", b.key, g, " ".join(
                    [f"request {where} {a.name}"] + [f"{i}={n}" for i, n in want])))
        if _json(sa.get("items")) != _json(sb.get("items")):
            ma, mb = _modules(sa.get("items")), _modules(sb.get("items"))
            if ma is None or mb is None:
                left.append("items")
            else:
                for item in sorted(set(ma) | set(mb)):
                    n = mb.get(item, 0) - ma.get(item, 0)
                    if n:
                        mine.append(Change("carry-in" if n > 0 else "carry-out", b.key, g,
                                           f"carry {item} {abs(n)} {'in' if n > 0 else 'out'} "
                                           f"{where} --name {a.name}"))
        if left:
            listed.append(Listed("no-plan-line", b.key, b.name, g, tuple(left)))
            to_paste.append(b.key)
        if not mine and not left:
            same += 1
        changes += mine
    wa, wb = _wires(before, x0, y0), _wires(after, x0, y0, stands)
    for w in sorted(wa ^ wb, key=lambda w: (w[1][0][1], w[1][0][0], w[2][0][1], w[2][0][0],
                                            w[0], w[1][2], w[2][2])):
        colour, p, q = w
        if stands.get(p[0]) != p[1] or stands.get(q[0]) != q[1]:
            continue                    # an end that does not stand in both: the paste's wire
        word = "wire" if w in wb else "cut"
        changes.append(Change(word, "", p[0], f"{word} {_wire_end(p)} {_wire_end(q)} {colour}"))
    changes.sort(key=lambda c: ORDER.index(c.kind))
    plan = tuple(c.line for c in changes)
    fragment = "[\n" + "".join(f"  {line}\n" for line in plan) + "]" if plan else ""
    if fragment:
        parse_plan(fragment)            # the fragment reads as a plan, or this raises
    paste = only(after, to_paste) if to_paste else None
    return Switch(tuple(changes), tuple(listed), plan, fragment, paste,
                  tuple(_lines(changes, listed, same)), same)


def _lines(changes, listed, same):
    n = len({c.cell for c in changes})
    out = [f"switch: {plural(len(changes), 'plan line')} at {plural(n, 'cell')}; "
           f"{same} the same in both; {len(listed)} listed, not changed"]
    out += [f"  {c.line}" for c in changes]
    said = {"only-before": "stands only before: a removal's (decon X0,Y0,X1,Y1)",
            "only-after": "stands only after: a paste's",
            "another-kind": "another kind of entity on its cell: a paste's",
            "no-plan-line": "no plan line sets"}
    for x in listed:
        out.append(f"  listed {x.name} {x.cell[0]},{x.cell[1]} {x.key}: {said[x.why]}"
                   + (f" {', '.join(x.fields)} (in Switch.paste)" if x.fields else "")
                   + (f" (before: {x.other})" if x.other else ""))
    return out


def _example():
    """Corpus ``sushi-red``, and the same layout with the second assembler on another recipe,
    a hand turned, a hand made a bulk one, a chest's request changed, a filter set and a belt
    gone."""
    from fk.api import elaborate, read_layout
    from scripts._common import corpus
    d = elaborate(corpus("sushi-red"))
    before = read_layout(os.path.join(os.path.dirname(corpus("sushi-red")), "layout.fkp"), d)
    ents = before.entities
    hand, end = ents["~packs/i0"], ents["~mix/i2"]
    req = {"sections": [{"index": 1, "filters": [
        {"index": 1, "name": "copper-plate", "quality": "normal", "comparator": "=",
         "count": 400}]}]}
    after = before.with_entities(add=[
        ents["a2/m/m"].with_attrs(recipe="iron-gear-wheel"),
        ents["cu/c/m/m"].with_attrs(request_filters=json.dumps(req, sort_keys=True,
                                                               separators=(",", ":"))),
        before.entity(end.key, "bulk-inserter", *before.xy(end), before.dir(end), end.attrs),
        before.entity(hand.key, hand.name, *before.xy(hand), ((before.dir(hand) or 0) + 8) % 16,
                      hand.attrs),
        ents["~mix/i0"].with_attrs(use_filters="true"),
    ], remove=["~packs/b5"])
    s = switch(before, after, at=(40, 12))
    print("\n".join(s.lines))
    print("on swap when time >= 10m do", s.fragment)
    print("to paste for the rest:", sorted(s.paste.entities))


if __name__ == "__main__":
    _example()
