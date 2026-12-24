"""Everything that stands, as a map's rows, and the pastes it came by, as blocks (V13).

The rows come from the first of these that is given: a game folder's paste record (X17), the
layouts, a play's record, a reading. The others fill in what it lacks: a layout gives an entity
its direction and settings, a play the time its paste was built, a reading the pieces nothing
else names.
"""
from __future__ import annotations

import os

from ..covers import areas as A
from ..facts import rates
from ..geom.reach import centre_in_area
from ..layout import text
from .block import entities_of
from .play import words_of
from .tables import Place

__all__ = ["Row", "Block", "Layouts", "from_record", "from_layouts", "from_play", "from_reading",
           "Served", "replaced", "gone"]


class Row:
    """One entity of the map."""
    __slots__ = ("key", "name", "x", "y", "d", "box", "net", "attrs", "block", "paste", "tick",
                 "built", "gone")

    def __init__(self, key, name, x, y, d=-1, box=None, net=None, attrs=None, block=None,
                 paste=None, tick=None, built=None):
        self.key, self.name, self.x, self.y, self.d, self.box = key, name, x, y, d, box
        self.net, self.attrs, self.block, self.paste = net, attrs, block, paste
        self.tick, self.built, self.gone = tick, built, None


class Block:
    """One layout as it was pasted: its file, its place and its surface. ``file`` is None for
    a paste whose layout is not at hand (``by`` is then the paste's own name)."""

    def __init__(self, file, surface, place=(0, 0, 0), by=None):
        self.file, self.surface, self.place, self.by = file, surface, tuple(place), by
        self.id = None

    @property
    def word(self) -> str:
        return os.path.splitext(os.path.basename(self.file))[0] if self.file else str(self.by)


class Layouts:
    """Layout files, each read once while it is as it was."""

    def __init__(self, catalog):
        self.catalog, self._have, self._now = catalog, {}, {}

    def look(self):
        """From here on a file that changed is read again."""
        self._now = {}

    def _of(self, path) -> dict:
        got = self._now.get(path)
        if got is None:
            got = self._now[path] = self._read(path)
        return got

    def _read(self, path) -> dict:
        st = os.stat(path)
        sig = (st.st_mtime_ns, st.st_size)
        got = self._have.get(path)
        if got is None or got["sig"] != sig:
            got = self._have[path] = {"sig": sig}
        return got

    def layout(self, path):
        got = self._of(path)
        if "layout" not in got:
            got["layout"] = text.load(path)
        return got["layout"]

    def entities(self, path) -> list:
        got = self._of(path)
        if "entities" not in got:
            got["entities"] = entities_of(self.layout(path), self.catalog)
        return got["entities"]

    def pieces(self, path) -> set:
        """{(key, name, x, y)} of a layout, in its own cells."""
        got = self._of(path)
        if "pieces" not in got:
            got["pieces"] = {tuple(r[:4]) for r in self.entities(path)}
        return got["pieces"]

    def placed(self, path, place) -> dict:
        """{(x, y, name): entity} of the layout pasted at ``place``."""
        got = self._of(path)
        key = ("placed", tuple(place))
        if key not in got:
            spot, out = Place(*place), {}
            for k, name, x, y, d, box, net, attrs in self.entities(path):
                if not spot.here:
                    x, y = spot.cell(x, y)
                    d, box = spot.d(d), spot.box(box)
                out[x, y, name] = (k, d, box, net, attrs)
            got[key] = out
        return got[key]


def _fill(row: Row, at: dict):
    """The direction, box and settings a layout gives the row it holds."""
    got = at.get((row.x, row.y, row.name))
    if got is not None:
        _k, row.d, row.box, net, row.attrs = got
        row.net = net or row.net


def _place_by_keys(layouts, path, rows) -> tuple | None:
    """Where a layout was pasted, told by the cells its keys stand on: the place most of up to
    fifty rows agree on."""
    here = {k: (x, y) for k, _n, x, y, *_ in layouts.entities(path)}
    votes = {}
    some = [r for r in rows if r.key in here][:50]
    for r in some:
        for rot in range(4):
            x, y = Place(0, 0, rot).cell(*here[r.key])
            p = (r.x - x, r.y - y, rot)
            votes[p] = votes.get(p, 0) + 1
    if not votes:
        return None
    best = max(votes, key=lambda p: (votes[p], p == (0, 0, 0), -p[2]))
    return best if votes[best] * 2 > len(some) else None


def from_record(record, layouts: Layouts, by_name: dict, resolve, play=None, earlier=None) -> tuple:
    """``({surface: [Row]}, [Block])``. ``by_name``: {a layout's name: [its files]}; ``resolve``: the
    file a paste's words name, or None; ``earlier``: the plays beside this one, for the pastes it
    does not have."""
    groups = {}
    for r in record.rows:
        row = Row(r.key, r.name, *r.cell, net=r.net, paste=r.by, tick=r.tick)
        groups.setdefault((r.by, r.tick, r.surface), []).append(row)
    acts = {}
    for a in (play.actions if play is not None else ()):
        if a["cells"]:
            acts.setdefault((a["by"], a["tick"]), []).append(a)
    if earlier is not None:
        for a in earlier.actions({(by, tick) for by, tick, _s in groups} - set(acts)):
            acts.setdefault((a["by"], a["tick"]), []).append(a)
    surfaces, blocks = {}, {}

    def block(file, surface, place=(0, 0, 0), by=None):
        key = (file or by, surface, tuple(place))
        if key not in blocks:
            blocks[key] = Block(file, surface, place, by)
        return blocks[key]
    usual = next((r.surface for r in record.rows if r.surface), None) or "nauvis"
    for (by, tick, surface), rows in groups.items():
        surface = surface or usual
        surfaces.setdefault(surface, []).extend(rows)
        # of two pastes in one tick the later has the cells both hold
        mine = [(a, {(c[0][0], c[0][1], c[1]): c[2] if len(c) > 2 else "" for c in a["cells"]})
                for a in reversed(acts.get((by, tick), ()))]
        left = []
        for row in rows:
            at = (row.x, row.y, row.name)
            a = next((a for a, cells in mine if cells.get(at) == row.key), None) \
                or next((a for a, cells in mine if at in cells), None)
            if a is None:
                left.append(row)
                continue
            row.built = a["built"]
            said = words_of(a["words"])
            file = resolve(said["file"]) if said["file"] else None
            if file is None and said["file"] is None:
                continue                    # one entity pasted by name: it is of no layout
            row.block = block(file, surface, said["place"], by)
        for file in by_name.get(by, ()) if left else ():
            place = _place_by_keys(layouts, file, left)
            if place is None:
                continue
            at, still = layouts.placed(file, place), []
            for row in left:
                if (row.x, row.y, row.name) in at:
                    row.block = block(file, surface, place, by)
                else:
                    still.append(row)
            left = still
        if not mine:                        # what no layout at hand holds is a block all the same
            for row in left:
                row.block = block(None, surface, by=by)
        for row in rows:
            if row.block is not None and row.block.file:
                _fill(row, layouts.placed(row.block.file, row.block.place))
    for rows in surfaces.values():
        rows.sort(key=lambda r: (r.tick, r.y, r.x, r.name))     # a later paste adds rows at the end
    return surfaces, [b for b in blocks.values()]


def from_layouts(files, layouts: Layouts, surface: str, play=None) -> tuple:
    """The layouts as they were compiled, each at 0,0. A play says when a piece was pasted. Two
    layouts of one spot (versions of a design) cannot stand together: one with more than a tenth
    of its pieces on those before it has a map of its own, under its file's name."""
    first = {}
    for a in (play.actions if play is not None else ()):
        for c in a["cells"]:
            first.setdefault((c[0][0], c[0][1], c[1]), a)
    maps, blocks, seen, held = {surface: []}, [], set(), set()
    for f in files:
        some = layouts.entities(f)
        cells = [{(x, y) for y in range(r[5][1], r[5][3] + 1) for x in range(r[5][0], r[5][2] + 1)}
                 for r in some]
        if 10 * sum(not held.isdisjoint(c) for c in cells) > len(some):
            b = Block(f, os.path.splitext(os.path.basename(f))[0])
            blocks.append(b)
            maps[b.surface] = maps.get(b.surface, []) + [Row(*r, b) for r in some]
            continue
        held.update(*cells)
        b, rows = Block(f, surface), maps[surface]
        blocks.append(b)
        for k, name, x, y, d, box, net, attrs in some:
            if (x, y, name) in seen:                # a pole two layouts both list
                continue
            seen.add((x, y, name))
            row = Row(k, name, x, y, d, box, net, attrs, b)
            a = first.get((x, y, name))
            if a is not None:
                row.paste, row.tick, row.built = a["by"], a["tick"], a["built"]
            rows.append(row)
    return maps, blocks


def from_play(play, layouts: Layouts, resolve, usual: str) -> tuple:
    """What a play pasted and did not take away again: a record made from the play itself."""
    from ..game.record import Record, update

    class _Changed:                         # what ``update`` reads of a write
        pass
    record = Record()
    for a in play.actions:
        if a["cells"] or a["gone"]:
            c = _Changed()
            c.pasted = [((p[0][0], p[0][1]), p[1], p[2] if len(p) > 2 else "") for p in a["cells"]]
            c.removed = [((p[0][0], p[0][1]), p[1]) for p in a["gone"]]
            c.by, c.call, c.tick = a["by"], a["call"], a["tick"]
            record = update(record, c, a["surface"] or usual)
    return from_record(record, layouts, {}, resolve, play)


def from_reading(reading, catalog) -> dict:
    """What stands in one reading, with the keys and nets it was matched to (X4)."""
    rows = []
    for k, name, x, y, d, box, net, attrs in entities_of(reading.layout, catalog):
        s = reading.seen.get(k)
        rows.append(Row((s.key if s else None) or k, name, x, y, d, box,
                        (s.net if s else None) or net, attrs))
    return {reading.surface: rows}


class Served:
    """What the poles and roboports of a whole surface serve. A block alone cannot tell: its power
    and its robots come from the blocks beside it."""

    def __init__(self, rows, catalog):
        self.catalog, self.supplied, self.ports = catalog, set(), []
        for r in rows:
            kind = catalog.kind(r.name) if catalog.has_entity(r.name) else ""
            d = max(r.d or 0, 0)
            if kind == "electric-pole":
                x0, y0, x1, y1 = A.supply_box_at(catalog, r.name, (r.x, r.y), d)
                self.supplied.update((x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1))
            elif kind == "roboport":
                self.ports.append(A.square2_at(A.centre2_at(catalog, r.name, (r.x, r.y), d),
                                               rates.logistic_radius(r.name, catalog)))

    def powered(self, r) -> bool:
        b = r.box
        return any((x, y) in self.supplied for y in range(b[1], b[3] + 1)
                   for x in range(b[0], b[2] + 1))

    def reached(self, r) -> bool:
        c = A.centre2_at(self.catalog, r.name, (r.x, r.y), max(r.d or 0, 0))
        return any(centre_in_area(c, box) for box in self.ports)

    def holds(self, f: dict, rows) -> bool:
        """Whether a finding on a cover of one block still holds on the whole surface."""
        if f["step"] not in ("place_poles", "place_roboports", "power-budget"):
            return True
        if f["code"] != "unserved" or f["row"] < 0:
            return False                    # on a network, which is not this block's alone
        r = rows[f["row"]]
        return not (self.powered(r) if f["step"] == "place_poles" else self.reached(r))


def replaced(rows, catalog) -> list:
    """Of a record's rows, those on a cell of a later paste's piece, each with the later tick as
    ``gone``: the record lists a piece until something it writes takes it away, and the game took
    these as the later paste was built."""
    on, out = {}, {}
    for r in sorted(rows, key=lambda r: r.tick or 0):
        b = r.box or (catalog.box(r.name, (r.x, r.y), 0) if catalog.has_entity(r.name)
                      else (r.x, r.y, r.x, r.y))
        for y in range(b[1], b[3] + 1):
            for x in range(b[0], b[2] + 1):
                old = on.get((x, y))
                if old is not None and (old.tick or 0) < (r.tick or 0):
                    old.gone = r.tick
                    out[id(old)] = old
                on[x, y] = r
    return list(out.values())


def gone(surfaces: dict, play, layouts: Layouts, resolve, usual: str) -> dict:
    """{surface: [Row]} of what a play pasted that no longer stands, each with the tick an action
    took it away or ordered it out (-1 where only the record shows it is gone). A play that went
    on after the record was copied says nothing of what it pasted since."""
    have = {s: {(r.x, r.y, r.name) for r in rows} for s, rows in surfaces.items()}
    last = max((r.tick or 0 for rows in surfaces.values() for r in rows), default=0)
    out, stood = {}, {}
    for a in play.actions:
        surface = a["surface"] or usual
        for g in a["gone"]:
            row = stood.pop((surface, g[0][0], g[0][1], g[1]), None)
            if row is not None:
                row.gone = a["tick"]
                out.setdefault(surface, []).append(row)
        if not a["cells"]:
            continue
        said = words_of(a["words"])
        file = resolve(said["file"]) if said["file"] else None
        at = layouts.placed(file, said["place"]) if file else {}
        for c in a["cells"]:
            (x, y), name, key = c[0][:2], c[1], c[2] if len(c) > 2 else ""
            row = Row(key, name, x, y, paste=a["by"], tick=a["tick"], built=a["built"])
            _fill(row, at)
            stood[surface, x, y, name] = row
    for (surface, x, y, name), row in stood.items():
        if row.tick <= last and (x, y, name) not in have.get(surface, ()):
            row.gone = -1
            out.setdefault(surface, []).append(row)
    return {s: sorted((r for r in rows if r.gone < 0 or r.gone > r.tick),
                      key=lambda r: (r.tick, r.y, r.x, r.name)) for s, rows in out.items()}

# TEST: V13 tests/test_atlas_base.py each row of a record finds the layout file of its paste, two
#       pastes of one name among them; a layout pasted elsewhere is a block of its own
