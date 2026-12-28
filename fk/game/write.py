"""Writing a game: the paste and the named calls (X10-X16, X20, X21, W1, K17, Y14, Y15).

These functions are the only writes of a game (W1). Each takes a ``Game`` (live, planner or
oracle: the same calls, K13), returns what it changed as data, and is logged with its call and
its tick (X16). No write registers a handler or a command, and every call takes seconds at most
(X15): nothing reacts in the game after a write (Y15). Each is also a command and a plan action
with the same words (K17).

Every write updates the record of the game folder (X17). On a ``Game`` whose ``free`` is true
(the planner, K13) entities are built at once and what stood in their way is destroyed; on any
other game a paste pastes ghosts, for robots to construct, and what stood in their way is
ordered out.

Entities are addressed in the game by their origin tile (G7: cell (x, y) is tile (x, y)); a
position of the game is made only by ``fk.geom.boundary``.
"""
from __future__ import annotations

import dataclasses
import json
import math
import re
from dataclasses import dataclass

from ..geom import boundary, cells as _cells
from ..layout import Layout
from ..report import Result, Finding, Misuse
from . import link, record as _record
from .match import placed
from .read import area_of, game_area

__all__ = ["Changed", "paste", "remove", "paste_entity", "turn", "set_recipe", "set_request",
           "add_wire", "cut_wire", "upgrade", "research", "decon", "carry", "lua", "ACTIONS"]

_UG_TYPE = {"in": "input", "out": "output"}
_CONNECTOR = {("red", ""): "circuit_red", ("green", ""): "circuit_green",
              ("red", "in"): "combinator_input_red", ("green", "in"): "combinator_input_green",
              ("red", "out"): "combinator_output_red", ("green", "out"): "combinator_output_green",
              ("copper", ""): "pole_copper", ("copper", "left"): "power_switch_left_copper",
              ("copper", "right"): "power_switch_right_copper"}


@dataclass(frozen=True)
class Changed(Result):
    """What a write changed (X16)."""
    call: str = ""
    tick: int = 0
    pasted: tuple = ()              # ((cell, name, key), ...) pasted, as entities or ghosts
    removed: tuple = ()             # ((cell, name), ...) taken out of the game
    changed: tuple = ()             # ((cell, name, field, old, new), ...)
    wires: tuple = ()               # ((colour, end, end), ...) wires added or cut
    ordered: tuple = ()             # ((cell, name), ...) ordered out, still standing
    by: str = ""                    # the paste's name, for the record (X17)
    upgrading: tuple = ()           # ((cell, name, to), ...) a paste marked for upgrade, still
                                    # standing as ``name`` until robots swap it (X10, K16)
    turned: tuple = ()              # ((cell, name, from, to), ...) pieces a paste found standing
                                    # on its cell turned another way: the game orders the old one
                                    # out (it is in ``ordered`` too) and pastes the ghost turned;
                                    # the paste is built when the piece stands facing ``to`` (X10,
                                    # K16)
    bill: tuple = ()                # ((item, needed, held, technology), ...) by item: what robots
                                    # must bring for a paste that left ghosts, and what the force's
                                    # logistic networks hold of each now; ``technology`` names what
                                    # unlocks a short item the force cannot make yet, else "" (X20)

    intended: tuple = ()           # strict layout paste (cell, name, relevant direction or -1),
                                   # the cell the one each piece will stand on
    moved: tuple = ()              # (that cell, name, the cell it was pasted on) where they differ

    @property
    def short(self) -> tuple:
        """The rows of ``bill`` the networks hold too few of (X20)."""
        return tuple(r for r in self.bill if r[2] < r[1])


# -- shared ---------------------------------------------------------------------------------------

def _catalog(catalog):
    if catalog is not None:
        return catalog
    from ..facts.catalog import Catalog
    return Catalog.shared()


def _vars(game) -> dict:
    return {"SURFACE": link.q(game.surface), "FORCE": link.q(game.force),
            "FREE": "true" if game.free else "false"}


def _json(reply: str, what: str):
    try:
        return json.loads(reply.strip())
    except ValueError:
        raise link.LinkError(f"{what}: the game answered {reply.strip()[:300]!r}") from None


def _facing(catalog, name, d):
    return None if catalog.size(name) == (1, 1) else d


def _cell_of_row(catalog, row):
    """The origin cell of an entity the game reports by position (G7)."""
    try:
        return boundary.from_game(row["x"], row["y"], catalog.size(row["n"]),
                                  _facing(catalog, row["n"], int(row.get("d") or 0)))
    except (KeyError, ValueError):
        return None


def _tile(cell):
    x, y = boundary.tile_of(cell)
    return x, y


def _finish(game, call: str, args, *, by="", pasted=(), removed=(), changed=(), wires=(),
            ordered=(), upgrading=(), turned=(), bill=(), findings=(), lines=()) -> Changed:
    """Build the ``Changed`` of a write, log it (X16) and update the record (X17)."""
    tick = game.tick()
    ch = Changed(call=call, tick=tick, pasted=tuple(pasted), removed=tuple(removed),
                 changed=tuple(changed), wires=tuple(wires), ordered=tuple(ordered),
                 by=by or call, upgrading=tuple(upgrading), turned=tuple(turned),
                 bill=tuple(bill), findings=tuple(findings), lines=tuple(lines))
    logged = {"pasted": [[list(c), n, k] for c, n, k in ch.pasted],
              "removed": [[list(c), n] for c, n in ch.removed],
              "ordered": [[list(c), n] for c, n in ch.ordered],
              "upgrading": [[list(c), n, t] for c, n, t in ch.upgrading],
              "turned": [[list(c), n, a, b] for c, n, a, b in ch.turned],
              "changed": [[list(c) if c else None, n, f, o, v] for c, n, f, o, v in ch.changed],
              "wires": ch.wires}
    if ch.bill:
        logged["bill"] = [list(r) for r in ch.bill]
    game.log(call, args, logged, tick)
    if ch.pasted or ch.removed:
        rec = _record.load(game.folder)
        _record.save(_record.update(rec, ch, game.surface), game.folder)
    return ch


def _edit(game, ops) -> list:
    """Run edit ops; each result is {r, old}."""
    if not ops:
        return []
    out = []
    for i in range(0, len(ops), 40):
        part = ops[i:i + 40]
        code = link.lua_text("edit", **_vars(game), OPS=link.q(json.dumps(part)),
                             FIND=link.lua_text("find"))
        out += _json(game.lua(code), "edit")
    return out


def _refusals(call, ops, results):
    out = []
    for o, r in zip(ops, results):
        if r.get("r") != "ok":
            out.append(Finding(f"{call}-{r.get('r')}", f"{o['x']},{o['y']}",
                               f"{o['name']}: the game said {r.get('r')}", step=call))
    return out


# -- the paste ------------------------------------------------------------------------------------

def _bill(res, by, findings, lines) -> tuple:
    """X20: the bill a paste's own call read (``lua/bill.lua``), as ``Changed.bill`` rows sorted by
    item; an item of a quality other than normal is ``ITEM@QUALITY``. What is held short is a line
    for the player (``short: transport-belt 240 of 100 held``, the most missing first), and the
    short items the force cannot make yet a second, each with the technology that unlocks it
    (``needs research: assembling-machine-2 (automation-2)``). They inform and refuse nothing:
    robots construct a ghost whose item the network holds, researched or not. A paste that lacks
    nothing adds no line. A bill the game could not read is a warning."""
    if res.get("bill_err"):
        findings.append(Finding("paste-bill", by, "what the paste lacks was not read: "
                                f"{res['bill_err']}", step="paste", warning=True))
    rows = []
    for r in res.get("bill") or ():
        q = r.get("q") or "normal"
        rows.append((r["i"] if q == "normal" else f"{r['i']}@{q}", int(r.get("n") or 0),
                     int(r.get("h") or 0), str(r.get("t") or "")))
    rows.sort()
    short = sorted((r for r in rows if r[2] < r[1]), key=lambda r: (r[2] - r[1], r[0]))
    if short:
        lines.append(f"paste {by}: short: "
                     + ", ".join(f"{i} {n} of {h} held" for i, n, h, _t in short))
    locked = [f"{i} ({t})" for i, _n, _h, t in short if t]
    if locked:
        lines.append(f"paste {by}: needs research: " + ", ".join(locked))
    return tuple(rows)


def _stage(game, bp: str) -> str:
    """The Lua expression for the blueprint string: a literal when it fits one command, else the
    pieces are put one after another into ``storage.fk_bp``, which the paste Lua clears in the
    same command that reads it (X15: nothing stays)."""
    if len(bp) <= link.CHUNK:
        return link.q(bp)
    parts = link.chunks(bp)
    game.lua(f"storage.fk_bp = {link.q(parts[0])} rcon.print(#storage.fk_bp)")
    for p in parts[1:]:
        game.lua(f"storage.fk_bp = storage.fk_bp .. {link.q(p)} rcon.print(#storage.fk_bp)")
    got = game.lua("rcon.print(#storage.fk_bp)").strip()
    if got != str(len(bp)):
        game.lua("storage.fk_bp = nil rcon.print('cleared')")
        raise link.LinkError(f"the blueprint arrived with {got} of {len(bp)} characters")
    return "storage.fk_bp"


def _anchor(layout, catalog):
    """Where ``build_blueprint`` is called so every entity lands on its own position: the centre
    of the box of the layout's cells (G7)."""
    box = layout.box(catalog)
    size = _cells.box_size(box)
    low = _cells.north_box(size)
    return box, boundary.to_game((box[0] - low[0], box[1] - low[1]), size)


def _with_pole_set(game, layout, at, want, catalog):
    """(the layout to send, the copper wires to cut). The layout with every pole in reach of the
    poles it pastes, standing or ghost, and the layout's wires among them all (Y14,
    ``fk.circuits.copper.paste_set``, which wants the reading matched to the layout). The wires
    to cut: ((cell, name), (cell, name)) of each copper wire the game has between two poles of
    the layout that the layout lacks (Y13, Y16: a pole destroyed with no ghost joins its
    neighbours, and pasting it again would leave them that wire); a wire to a pole
    the layout does not hold is the comparison's to list (Y17). The layout as it is, and no wire
    to cut, where the copper module is not there."""
    poles = [k for k, e in want.entities.items() if catalog.kind(e.name) == "electric-pole"]
    if not poles:
        return want, ()
    try:
        from ..circuits import copper
        from ..facts import rates
        from ..geom import Mismatch
        from . import read as _read, match as _match
        reach = max(math.ceil(float(rates.wire_reach(want.entities[k].name, catalog) or 0))
                    for k in poles)
        b = want.box(catalog)
        around = (b[0] - reach, b[1] - reach, b[2] + reach, b[3] + reach)
        rd = _match.match(_read.read(game, around, catalog=catalog, live=False), layout, at=at,
                          catalog=catalog)
        ps = copper.paste_set(layout, poles, rd, catalog, at=at)
    except NotImplementedError:
        return want, ()
    cut = _wires_to_cut(layout, rd, catalog)
    extra = {}
    for k, e in ps.entities.items():
        if k in want.entities:
            continue
        try:
            x, y = want.xy(e)
            d = want.dir(e)
        except Mismatch:
            x, y = rd.layout.xy(e)
            d = rd.layout.dir(e)
        extra[k] = want.entity(k, e.name, x, y, d, e.attrs)
    wires = {(w.colour, w.a, w.b): w for w in tuple(want.wires) + tuple(ps.wires)}
    return (dataclasses.replace(want, entities={**want.entities, **extra},
                                wires=tuple(wires[k] for k in sorted(wires))), cut)


def _wires_to_cut(layout, reading, catalog) -> tuple:
    """((cell, name), (cell, name)) of each copper wire of ``reading`` (matched to ``layout``)
    between two poles of the layout that the layout has no copper wire between (Y13), in the
    reading's cells and names."""
    from ..layout.text import split_end
    have = {frozenset((split_end(w.a)[0], split_end(w.b)[0]))
            for w in layout.wires if w.colour == "copper"}
    mine = {k for k, e in layout.entities.items() if catalog.kind(e.name) == "electric-pole"}
    rl, out = reading.layout, []
    for w in rl.wires:
        if w.colour != "copper":
            continue
        ends, rows = [], []
        for end in (w.a, w.b):
            rk = split_end(end)[0]
            seen = reading.seen.get(rk)
            ends.append(seen.key if seen is not None else None)
            e = rl.entities.get(rk)
            rows.append((tuple(rl.xy(e)), e.name) if e is not None else None)
        if None in rows or not all(k in mine for k in ends) or frozenset(ends) in have:
            continue
        out.append(tuple(sorted(rows)))
    return tuple(sorted(set(out)))


def paste(game, layout, at=(0, 0, 0), *, name: str = "", ghosts: bool | None = None,
          forced: bool = False, catalog=None) -> Changed:
    """The only write of a layout (X10). It pastes what the layout has and removes only what
    stands on those cells; it removes nothing for being absent from the layout (X11).

    Poles are pasted with the layout's copper wires and every pole within reach listed (Y13,
    Y14, ``fk.circuits.copper.paste_set``). The record is updated (X17). ``name`` names the
    action for a plan (K16) and is what the record says pasted each entity. ``ghosts``: None, as
    ghosts unless the game is free; True, as ghosts always; False, built at once (a free game
    only).

    ``forced`` is a player's forced paste (the plan and command word ``force``; not the game's
    force, ``game.force``): the game is asked for any ground under the paste it has not
    generated. Not forced (the default), a paste whose area holds a chunk the game has not
    generated pastes nothing and generates nothing: its ``Changed`` has nothing pasted and
    carries the error finding ``paste-ungenerated`` naming the chunks (X10, R2), as a paste the
    game refuses whole (``paste-failed``) does. Clearing cliffs and pasting landfill under a
    paste are not tied to it (they are done and said either way, X10).

    A paste that leaves ghosts returns its bill (X20): ``Changed.bill`` is each item robots must
    bring for it (the item that places each ghost, tile ghosts among them, each piece marked for
    upgrade, the modules and fuel it orders into entities) with what the force's logistic
    networks hold of it now, counted in the paste's own call; its lines name what is short and
    which short items wait on research (``_bill``). A paste that builds at once has no bill.
    """
    # TEST: X20 tests/test_paste_bill.py (the fake link), tests/test_paste_bill_live.py (a kickoff
    # planner: the kit's count of an item, a short item and the research it waits on)
    from ..layout import blueprint
    catalog = _catalog(catalog)
    if ghosts is False and not game.free:
        raise Misuse("a paste builds at once only on a free game (the planner); this one pastes "
                     "ghosts")
    now_free = game.free and ghosts is not True
    # K31: a layout that names what the game does not have is refused with the name
    for k, e in sorted(layout.entities.items()):
        if not catalog.has_entity(e.name):
            raise Misuse(f"paste {name or layout.name or 'paste'}: nothing in the game is "
                         f"named {e.name!r} (the layout's entity {k})")
    want = placed(layout, at)
    pasted = tuple((tuple(want.xy(e)), e.name, k) for k, e in sorted(want.entities.items()))
    by = name or layout.name or "paste"
    if not want.entities:
        return _finish(game, "paste", {"name": by, "at": list(at)}, by=by)
    sending, cut = _with_pole_set(game, layout, at, want, catalog)
    ground = _foundation(game, want, catalog, now_free, by) if _on_platform(game) else None
    bp = blueprint.encode(blueprint.to_blueprint(sending, catalog))
    box, (ax, ay) = _anchor(sending, catalog)
    x0, y0, x1, y1 = game_area(box)
    vars_ = _vars(game)
    vars_["FREE"] = "true" if now_free else "false"
    vars_["FORCED"] = "true" if forced else "false"
    # X20: the foundation ghosts pasted for it before this call are the hub's to bring too
    also = "{}"
    if ground and ground[2]:
        also = "{[" + link.q(FOUNDATION_ITEM) + "] = " + str(int(ground[2])) + "}"
    expr = _stage(game, bp)
    try:
        code = _compact(link.lua_text("paste", **vars_, BP=expr, AX=ax, AY=ay, X0=x0, Y0=y0,
                                      X1=x1, Y1=y1, ALSO=also, BILL=link.lua_text("bill")))
        res = _json(game.lua(code), "paste")
    finally:
        if expr == "storage.fk_bp":
            game.lua("storage.fk_bp = nil rcon.print('cleared')")
    if res.get("held"):
        # X10, R2: not forced, a paste onto ground the game has not generated pastes nothing and
        # generates nothing; it fails as a paste the game refuses whole does (an error finding,
        # nothing pasted, the call logged)
        chunks = [tuple(c) for c in res.get("chunks") or ()]
        where = ", ".join(f"{cx},{cy} (tiles {cx * 32},{cy * 32} to {cx * 32 + 31},"
                          f"{cy * 32 + 31})" for cx, cy in chunks[:8])
        n = int(res.get("ungenerated") or len(chunks))
        more = f" and {n - 8} more" if n > 8 else ""
        return _finish(game, "paste", {"name": by, "at": list(at), "entities": 0,
                                       "forced": False}, by=by,
                       findings=(Finding("paste-ungenerated", by,
                                         f"{n} chunk{'s' if n != 1 else ''} under the paste "
                                         f"{'are' if n != 1 else 'is'} not generated: chunk "
                                         f"{where}{more}; nothing pasted, nothing generated; a "
                                         "forced paste (force) would generate them",
                                         step="paste"),),
                       lines=(f"paste {by}: not pasted, {n} chunks under it not generated",))
    findings = []
    lines = [f"paste {by}: {res.get('built', 0)} ghosts built over {len(pasted)} entities"]
    if ground:
        findings += ground[0]
        lines += ground[1]
    if res.get("err"):
        findings.append(Finding("paste-failed", by, str(res["err"]), step="paste"))
        pasted = ()
    elif res.get("read") == 0 and want.entities:
        # the game took the blueprint and read no entity from it: one field it cannot take does that
        findings.append(Finding("paste-failed", by,
                                f"the game read none of the {len(want.entities)} pieces out of the "
                                "blueprint: a setting of one of them is not what the game takes",
                                step="paste", advice="paste halves of the layout to find the piece"))
        pasted = ()
    if res.get("ungenerated"):
        # R2, X10: nothing is pasted on ground the game has not generated; a forced paste asks for
        # the chunks under its area, and says so where some are still not there
        findings.append(Finding("paste-ungenerated", by,
                                f"{res['ungenerated']} chunks under the paste are not generated: "
                                "the game pasted nothing there", step="paste"))
    refused = _refused_rows(game, catalog, res, by, now_free, findings, lines)
    if refused:
        pasted = tuple(r for r in pasted if (r[0], r[1]) not in refused)
    if res.get("failed") and not res.get("unbuilt"):
        findings.append(Finding("revive-failed", by,
                                f"{res['failed']} ghosts would not stand (something in the way "
                                "the paste cannot clear)", step="paste", warning=True))
    marked, was = [], {}
    for row in res.get("marked") or ():
        cell = _cell_of_row(catalog, row)
        if cell is not None:
            marked.append((cell, row["n"]))
            was.setdefault((cell, row["n"]), int(row.get("d") or 0))
    marked = tuple(dict.fromkeys(marked))
    # X10, K16: a piece pasted where the same piece stands turned another way. The game
    # (2.1, a superforced blueprint) neither turns it in place nor marks it for upgrade: it orders
    # the old one out and pastes the ghost turned, and robots take the one and construct the
    # other. The piece keeps its name and its cell, so the paste's built test reads its direction
    # TEST: X10 K16 tests/test_planner_p45_turned_built.py, tests/test_game_live_p45.py
    turned = []
    if was and not res.get("err"):
        for k, e in sorted(want.entities.items()):
            c = (tuple(want.xy(e)), e.name)
            to = int(want.dir(e) or 0)
            if c in was and was[c] != to and (c[0], c[1], k) in pasted:
                turned.append((c[0], c[1], was[c], to))
        if turned:
            how = ("taken up and pasted again turned" if now_free
                   else "ordered out and pasted again turned as ghosts")
            where = ", ".join(f"{n} at {c[0]},{c[1]}" for c, n, _a, _b in turned[:4])
            more = " ..." if len(turned) > 4 else ""
            lines.append(f"paste {by}: {len(turned)} turned where it stands, {how} "
                         f"({where}{more})")
    # what the paste only marked for upgrade (no ghost, nothing ordered out): it stands as it
    # was until robots swap it, and the paste is not built before (K16); a free paste swaps it
    upgrading = []
    if not now_free:
        for row in res.get("upgrading") or ():
            cell = _cell_of_row(catalog, row)
            if cell is not None:
                upgrading.append((cell, row["n"], row.get("to") or ""))
        if upgrading:
            lines.append(f"paste {by}: {len(upgrading)} marked for upgrade")
    wires = tuple((w.colour, w.a, w.b) for w in sending.wires if w.colour == "copper")
    changed = []
    if cut and not res.get("err"):
        # Y13, Y16: the copper wires among the layout's poles are the layout's after the paste
        # TEST: Y13 Y16 tests/test_game_live_p26.py (the pole pasted again: its neighbours' wire
        # cut)
        ops = [_wire_ops("cut", a, b, "copper") for a, b in cut]
        got = _edit(game, ops)
        findings.extend(_refusals("paste-cut", ops, got))
        for (a, b), r in zip(cut, got):
            if r.get("r") == "ok":
                changed.append((a[0], a[1], "copper-wire", tuple(b[0]), None))
        if changed:
            lines.append(f"paste {by}: {len(changed)} copper wires the layout lacks cut")
    bill = _bill(res, by, findings, lines)
    if now_free:
        removed, ordered = marked, ()
    else:
        removed, ordered = (), marked
    return _finish(game, "paste", {"name": by, "at": list(at), "entities": len(pasted),
                                   "forced": bool(forced)}, by=by,
                   pasted=pasted, removed=removed, ordered=ordered, upgrading=upgrading,
                   turned=turned, wires=wires, bill=bill,
                   changed=changed, findings=findings, lines=lines)


#: a space platform's surface, as the game names one: ``platform-<index>``
PLATFORM_SURFACE = re.compile(r"platform-\d+$")
#: the item that places a platform's foundation tile
FOUNDATION_ITEM = "space-platform-foundation"


def _on_platform(game) -> bool:
    """Whether the game's surface is named as a space platform's (the foundation Lua checks the
    surface itself and does nothing on one that is no platform)."""
    return bool(PLATFORM_SURFACE.match(str(game.surface or "")))


def _deck(want, catalog) -> set:
    """The cells of ``want`` that want foundation: every cell its pieces take, but for those a
    thruster or a collector needs empty (its exhaust, its mouth: Z9), some of which its own
    footprint covers. Foundation there and the game refuses the piece."""
    from ..facts import platform
    cells, empty = set(), set()
    for e in want.entities.values():
        cells |= {tuple(c) for c in want.cells(catalog, e)}
        rule = platform.edge_rule(e.name, want.dir(e) or 0)     # (a file leaves north out)
        if rule:
            x, y = want.xy(e)
            empty |= {(x + dx, y + dy) for dx, dy in rule[1]}
    return cells - empty


def _foundation(game, want, catalog, free: bool, by: str):
    """Foundation under every cell of ``want`` (a layout placed where it is pasted) that is empty
    space, before the paste on a platform (X10, Z7): tile ghosts for the hub to build, or pasted at
    once where ``free``. -> (findings, lines, tile ghosts pasted). A cell joined to standing
    foundation by no chain of cells is an island the platform never pastes: a warning names
    them."""
    cells = _deck(want, catalog)
    runs = []
    for y in sorted({c[1] for c in cells}):
        xs = sorted(c[0] for c in cells if c[1] == y)
        start = prev = xs[0]
        for x in xs[1:]:
            if x != prev + 1:
                runs.append([y, start, prev])
                start = x
            prev = x
        runs.append([y, start, prev])
    vars_ = _vars(game)
    vars_["FREE"] = "true" if free else "false"
    expr = _stage(game, json.dumps(runs))
    try:
        res = _json(game.lua(_compact(link.lua_text("foundation", **vars_, RUNS=expr))),
                    "foundation")
    finally:
        if expr == "storage.fk_bp":
            game.lua("storage.fk_bp = nil rcon.print('cleared')")
    if not res.get("platform"):
        return (), (), 0
    findings, lines = [], []
    n = int(res.get("pasted") or 0) + int(res.get("ghosts") or 0)
    if n:
        lines.append(f"paste {by}: foundation under {n} cells "
                     + ("pasted" if res.get("pasted") else "as ghosts, for the hub to build"))
    island = [tuple(c) for c in res.get("island") or ()]
    if island:
        cells_txt = ", ".join(f"{x},{y}" for x, y in island[:8])
        more = f" and {len(island) - 8} more" if len(island) > 8 else ""
        findings.append(Finding("platform-island", by,
                                f"{len(island)} cells under the paste touch no foundation the "
                                f"platform stands on: a platform never pastes them, and what "
                                f"stands on them stays a ghost: {cells_txt}{more}", step="paste",
                                warning=True))
    return tuple(findings), tuple(lines), int(res.get("ghosts") or 0)


def _compact(code: str) -> str:
    """A Lua file as one command: its first line (the comment that names it) and the rest with
    comments stripped and lines joined, as the console takes it (``link.lua_one_line``)."""
    head, _, rest = code.partition("\n")
    return head + "\n" + link.lua_one_line(rest)


def _why(game, rows) -> list:
    """R2: why the game refuses each of ``rows`` ({n, x, y, d}, game positions) to a player,
    one line each (``lua/why.lua``; it changes nothing)."""
    if not rows:
        return []
    out = []
    for i in range(0, len(rows), 40):
        part = [{k: r.get(k) for k in ("n", "x", "y", "d")} for r in rows[i:i + 40]]
        code = link.lua_text("why", SURFACE=link.q(game.surface), ROWS=link.q(json.dumps(part)))
        got = _json(game.lua(code), "why")
        out += list(got) if isinstance(got, list) else [""] * len(part)
    return out


def _refused_rows(game, catalog, res, by, free, findings, lines) -> set:
    """R2, X10: what the game would not paste for a player, named. Each piece the game pasted no
    ghost for and that does not stand there already (``refused``), and each ghost a free paste
    could not build (``unbuilt``), is a finding naming the piece, its cell and why; it is not
    in ``pasted``. A cliff under a ghost (ordered out; destroyed where things are free) and water
    under one (a landfill ghost; pasted where things are free) are warnings naming the cells: the
    game does both for a player's superforced paste, with cliff explosives and landfill, and the
    paste says so rather than doing it silently. Returns the (cell, name) not pasted."""
    out = set()
    for key, code in (("refused", "paste-refused"), ("unbuilt", "paste-unbuilt")):
        rows = list(res.get(key) or ())
        for row, w in zip(rows, _why(game, rows)):
            row["why"] = w
        for row in rows:
            cell = _cell_of_row(catalog, row)
            where = f"{cell[0]},{cell[1]}" if cell else f"{row.get('x')},{row.get('y')}"
            if cell is not None:
                out.add((tuple(cell), row["n"]))
            verb = "pastes no ghost for it" if key == "refused" else "would not build it"
            findings.append(Finding(code, where, f"{row['n']} of paste {by}: the game {verb} "
                                    f"there ({row.get('why') or 'refused'}); not pasted",
                                    step="paste"))
    if out:
        lines.append(f"paste {by}: {len(out)} pieces the game refuses a player, not pasted")
    cliffs = res.get("cliffs") or ()
    if cliffs:
        at = ", ".join(f"{c['o']} at {c['x']:g},{c['y']:g}" for c in cliffs)
        done = ("destroyed (a player clears a cliff only with cliff explosives)" if free else
                "ordered out: robots clear it only with cliff explosives")
        findings.append(Finding("paste-cliff", by, f"{len(cliffs)} cliffs under the paste "
                                f"{done}: {at}", step="paste", warning=True))
    fill = res.get("landfill") or ()
    if fill:
        cells = " ".join(f"{math.floor(t['x'])},{math.floor(t['y'])}" for t in fill)
        done = "pasted" if free else "pasted as ghosts, for robots with landfill"
        findings.append(Finding("paste-landfill", by, f"{len(fill)} cells of water under the "
                                f"paste: landfill {done}: {cells}", step="paste", warning=True))
    return out


# -- removal ---------------------------------------------------------------------------------------

def _remove_run(game, call, *, ops, area, order, catalog) -> Changed:
    x0, y0, x1, y1 = game_area(area) if area else (0, 0, 0, 0)
    vars_ = _vars(game)
    code = link.lua_text("remove", **vars_, OPS=link.q(json.dumps(ops)), ORDER=str(order).lower(),
                         X0=x0, Y0=y0, X1=x1, Y1=y1, FIND=link.lua_text("find"))
    rows = _json(game.lua(code), call)
    gone, ordered, findings = [], [], []
    for row in rows:
        if row.get("how") == "left":            # a vehicle: no cell, a place
            findings.append(Finding(f"{call}-vehicle",
                                    f"{math.floor(row['x'])},{math.floor(row['y'])}",
                                    f"{row['n']} stands in the area and is left as it is",
                                    step=call, warning=True))
            continue
        cell = _cell_of_row(catalog, row)
        if cell is None:
            continue
        if row.get("how") == "destroyed":
            gone.append((cell, row["n"]))
        elif row.get("how") == "ordered":
            ordered.append((cell, row["n"]))
        else:
            findings.append(Finding(f"{call}-refused", f"{cell[0]},{cell[1]}",
                                    f"{row['n']}: the game refused the order", step=call))
    return _finish(game, call, {"ops": ops, "area": area}, removed=gone, ordered=ordered,
                   findings=findings,
                   lines=(f"{call}: {len(gone)} removed, {len(ordered)} ordered out",
                          *(f.text() for f in findings if f.warning)))


def _entity_ops(entities):
    return {"entities": [{"name": n, "x": _tile(c)[0], "y": _tile(c)[1]} for c, n in entities]}


def remove(game, *, area=None, entities=None, comparison=None, dropped_from=None, at=(0, 0, 0),
           of=None, catalog=None) -> Changed:
    """Removal (X11): by ``area``, by a list of ``entities`` ((cell, name) rows), by a
    ``comparison``'s "not in the layout" list, or everything the record has that the layout
    ``dropped_from`` no longer holds (pasted at ``at``). Exactly one is given. Entities are
    destroyed where things are free; elsewhere they are ordered out and ghosts are destroyed."""
    given = [x for x in (area, entities, comparison, dropped_from) if x is not None]
    if len(given) != 1:
        raise Misuse("remove takes exactly one of area, entities, comparison, dropped_from")
    catalog = _catalog(catalog)
    if area is not None:
        box = area_of(area)
        return _remove_run(game, "remove", ops={"area": True}, area=box, order=False,
                           catalog=catalog)
    if comparison is not None:
        entities = [(d.cell, d.name) for d in comparison.game_only]
    elif dropped_from is not None:
        rows = _record.dropped(_record.load(game.folder), dropped_from, at, of,
                               surface=game.surface)
        entities = [(r.cell, r.name) for r in rows]
    return _remove_run(game, "remove", ops=_entity_ops(entities), area=None, order=False,
                       catalog=catalog)


def decon(game, *, area=None, entities=None, dropped_from=None, at=(0, 0, 0), of=None,
          catalog=None) -> Changed:
    """Order out (mark for deconstruction) rather than remove at once: the plan word ``decon``
    (K3). Robots take what is ordered out to storage; on every game, the planner too. By
    ``area``, by a list of ``entities``, or everything the record has that the layout
    ``dropped_from`` (pasted at ``at``; ``of``: only what pastes named ``of``... pasted) no longer
    holds: the robot way of ``remove(dropped_from=...)`` (X11). A ghost is destroyed at once.
    What is ordered out stands until a robot takes it: ``Changed.ordered`` lists it."""
    # TEST: X11 decon(dropped_from=) orders out exactly what remove(dropped_from=) would remove
    given = [x for x in (area, entities, dropped_from) if x is not None]
    if len(given) != 1:
        raise Misuse("decon takes exactly one of area, entities, dropped_from")
    catalog = _catalog(catalog)
    if area is not None:
        return _remove_run(game, "decon", ops={"area": True}, area=area_of(area), order=True,
                           catalog=catalog)
    if dropped_from is not None:
        rows = _record.dropped(_record.load(game.folder), dropped_from, at, of,
                               surface=game.surface)
        entities = [(r.cell, r.name) for r in rows]
    return _remove_run(game, "decon", ops=_entity_ops(entities), area=None, order=True,
                       catalog=catalog)


# -- the paste of one entity -----------------------------------------------------------------------

def _wire_end(end):
    """(cell, name[, connector]) -> (cell, name, connector)."""
    cell, name = tuple(end[0]), end[1]
    return cell, name, (end[2] if len(end) > 2 else "")


def _wire_ops(op, a, b, colour):
    ca, na, ka = _wire_end(a)
    cb, nb, kb = _wire_end(b)
    ta, tb = _tile(ca), _tile(cb)
    return {"op": op, "name": na, "x": ta[0], "y": ta[1], "conn": _CONNECTOR[(colour, ka)],
            "name2": nb, "x2": tb[0], "y2": tb[1], "conn2": _CONNECTOR[(colour, kb)]}


def _poles_in_reach(game, name, cell, catalog):
    """The poles of the game, standing or ghost, within reach of a pole of ``name`` at ``cell``
    (Y14): (cell, name) rows from one read."""
    from ..facts import rates
    from . import read as _read
    reach = float(rates.wire_reach(name, catalog) or 0)
    r = math.ceil(reach)
    rd = _read.read(game, (cell[0] - r, cell[1] - r, cell[0] + r, cell[1] + r), catalog=catalog,
                    **_read.FOR_LOOK)
    here = boundary.to_game(cell, catalog.size(name))
    out = []
    lay = rd.layout
    for e in lay.entities.values():
        if catalog.kind(e.name) != "electric-pole":
            continue
        c = tuple(lay.xy(e))
        if c == tuple(cell) and e.name == name:
            continue
        there = boundary.to_game(c, catalog.size(e.name))
        both = min(reach, float(rates.wire_reach(e.name, catalog) or 0))
        if math.dist(here, there) <= both:
            out.append((c, e.name))
    return out


def paste_entity(game, name: str, cell, d: int = 0, *, attrs=None, catalog=None, layout=None,
                 at=(0, 0, 0), forced: bool = False) -> Changed:
    """The paste of one entity (X12): an entity by name at a cell, for what a blueprint does not
    hold. A pole pasted this way joins nothing by itself: the write lists the poles in reach and
    joins those the layout's wires name (Y14); ``layout`` (pasted at ``at``) is where those wires
    are read. ``attrs`` takes ``recipe``, ``quality`` and ``ug``; any other attribute is reported.
    An entity the game refuses a player is ``paste-refused`` naming why, nothing pasted (R2).
    ``forced`` (as for a layout's paste, X10) asks the game for the ground under it first; not
    forced, an entity on ground the game has not generated is refused so and generates nothing.
    Pasted as a ghost it returns its bill and says what is short, as a layout's paste does (X21,
    X20). The plan action and command ``paste NAME @X,Y [DIR] [force]`` (K17)."""
    # TEST: X21 tests/test_paste_bill.py (the fake link), tests/test_paste_bill_live.py
    catalog = _catalog(catalog)
    attrs = dict(attrs or {})
    size = catalog.size(name)
    gx, gy = boundary.to_game(cell, size, _facing(catalog, name, d))
    extra, unset = [], []
    for k, v in sorted(attrs.items()):
        if k == "recipe":
            extra.append(f"spec.recipe = {link.q(str(v).split('@')[0])}")
        elif k == "quality":
            extra.append(f"spec.quality = {link.q(v)}")
        elif k == "ug" and v in _UG_TYPE:
            extra.append(f"spec.type = {link.q(_UG_TYPE[v])}")
        else:
            unset.append(k)
    code = link.lua_text("paste_entity", **_vars(game), NAME=link.q(name), GX=gx, GY=gy,
                         D=int(d or 0), FORCED="true" if forced else "false",
                         EXTRA="\n".join(extra), BILL=link.lua_text("bill"))
    res = _json(game.lua(code), "paste")
    findings, lines = [], []
    if res.get("ungenerated") and not res.get("err"):
        # X10, X12: not forced, an entity pasted on ground the game has not generated generates
        # nothing
        res["err"] = ("the game refuses it to a player: the ground there is not generated (chunk "
                      f"{math.floor(gx / 32)},{math.floor(gy / 32)}); a forced paste (force) "
                      "would generate it")
    if res.get("refused") and not res.get("err"):
        why = _why(game, [{"n": name, "x": gx, "y": gy, "d": int(d or 0)}])
        res["err"] = "the game refuses it to a player: " + (why[0] if why else "refused")
    if not res.get("ok"):
        # R2: the game's check for a player's hand refused it (or the game built nothing)
        # TEST: X12 R2 tests/test_game_live_p30.py (an entity one tile off a valid cell is refused)
        findings.append(Finding("paste-refused" if res.get("refused") else "paste-failed",
                                f"{cell[0]},{cell[1]}",
                                f"{name}: {res.get('err') or 'not pasted'}", step="paste"))
    for k in unset:
        findings.append(Finding("paste-attr", f"{cell[0]},{cell[1]}",
                                f"{name}: pasting one entity does not set {k}", step="paste",
                                warning=True))
    wires, key = [], None
    want = placed(layout, at) if layout is not None else None
    if want is not None:
        for k, e in want.entities.items():
            if e.name == name and tuple(want.xy(e)) == tuple(cell):
                key = k
    pasted = ((tuple(cell), name, key or f"paste/{cell[0]},{cell[1]},{name}"),) if res.get("ok") \
        else ()
    if res.get("ok") and catalog.kind(name) == "electric-pole":
        near = _poles_in_reach(game, name, tuple(cell), catalog)
        theirs = {}
        if want is not None and key is not None:
            for w in want.wires:
                if w.colour != "copper":
                    continue
                for mine, other in ((w.a, w.b), (w.b, w.a)):
                    if mine.rpartition(".")[0] == key or mine == key:
                        ek = other.rpartition(".")[0] if other.rpartition(".")[2] in (
                            "left", "right") else other
                        eo = want.entities.get(ek)
                        if eo is not None:
                            theirs[(tuple(want.xy(eo)), eo.name)] = True
        ops = []
        for c, n in near:
            joined = (c, n) in theirs
            lines.append(f"pole in reach: {n} at {c[0]},{c[1]}"
                         + (" (joined: the layout's wire)" if joined else " (not joined)"))
            if joined:
                ops.append(_wire_ops("wire", (tuple(cell), name), (c, n), "copper"))
                wires.append(("copper", (tuple(cell), name), (c, n)))
        got = _edit(game, ops)
        findings += _refusals("wire", ops, got)
    bill = _bill(res, name, findings, lines)
    return _finish(game, "paste", {"name": name, "cell": list(cell), "d": d, "attrs": attrs,
                                   "forced": bool(forced)},
                   pasted=pasted, wires=wires, bill=bill, findings=findings, lines=lines)


# -- the free actions ------------------------------------------------------------------------------

def _one(game, call, op, cell, name, field, new, args, **more):
    t = _tile(cell)
    ops = [dict(op=op, name=name, x=t[0], y=t[1], **more)]
    got = _edit(game, ops)
    bad = _refusals(call, ops, got)
    changed = () if bad else ((tuple(cell), name, field, got[0].get("old"), new),)
    lines = []
    if call == "recipe" and not bad:
        for it in got[0].get("removed") or ():
            item = it["name"]
            if it.get("quality", "normal") != "normal":
                item += "@" + it["quality"]
            changed += ((tuple(cell), name, "removed-item", item, it["count"]),)
            lines.append(f"recipe at {cell}: game removed {it['count']} {item}")
    return _finish(game, call, args, changed=changed, findings=bad, lines=lines)


def turn(game, cell, name: str, d: int) -> Changed:
    """Turn an entity (X13)."""
    return _one(game, "turn", "turn", cell, name, "direction", int(d),
                {"cell": list(cell), "name": name, "d": d}, d=int(d))


def set_recipe(game, cell, name: str, recipe: str) -> Changed:
    """Set a recipe (X13)."""
    base, _s, q = str(recipe).partition("@")
    return _one(game, "recipe", "recipe", cell, name, "recipe", recipe,
                {"cell": list(cell), "name": name, "recipe": recipe}, recipe=base,
                quality=q or "normal")


def _requests(requests):
    out = []
    items = requests.items() if isinstance(requests, dict) else requests
    for r in items:
        item, lo = r[0], r[1]
        hi = r[2] if len(r) > 2 else None
        base, _s, q = str(item).partition("@")
        out.append([base, q or "normal", lo, hi])
    return out


def set_request(game, cell, name: str, requests) -> Changed:
    """Set a logistic request (X13): ``requests`` is {item: count} or rows (item, min[, max])."""
    rows = _requests(requests)
    return _one(game, "request", "request", cell, name, "request",
                tuple(tuple(r) for r in rows),
                {"cell": list(cell), "name": name, "requests": rows}, requests=rows)


def _wire(game, call, op, a, b, colour) -> Changed:
    if colour not in ("red", "green", "copper"):
        raise Misuse(f"a wire is red, green or copper, got {colour!r}")
    ops = [_wire_ops(op, a, b, colour)]
    got = _edit(game, ops)
    bad = _refusals(call, ops, got)
    wires = () if bad else ((colour, tuple(_wire_end(a)[:2]), tuple(_wire_end(b)[:2])),)
    return _finish(game, call, {"a": a, "b": b, "colour": colour}, wires=wires, findings=bad)


def add_wire(game, a, b, colour: str) -> Changed:
    """Add a wire between two entities (X13): red, green or copper. An end is ``(cell, name)``
    or ``(cell, name, connector)`` for a combinator (``in``, ``out``) or a power switch
    (``left``, ``right``)."""
    return _wire(game, "wire", "wire", a, b, colour)


def cut_wire(game, a, b, colour: str) -> Changed:
    """Cut a wire (X13, Y17)."""
    return _wire(game, "cut", "cut", a, b, colour)


def upgrade(game, cell, name: str, to: str) -> Changed:
    """Order an upgrade (X13). The record's row of the entity, when it has one, goes under the
    new name at once (X17), as a paste that marks an upgrade does."""
    ch = _one(game, "upgrade", "upgrade", cell, name, "name", to,
              {"cell": list(cell), "name": name, "to": to}, to=to)
    if ch.changed:
        rec = _record.load(game.folder)
        new = _record.renamed(rec, cell, name, to, ch.tick, game.surface)
        if new is not rec:
            _record.save(new, game.folder)
    return ch


def carry(game, cell, item: str, count: int, way: str = "in", *, name: str | None = None,
          inventory: str | None = None, slot: int | None = None) -> Changed:
    """Robots carry ``count`` of ``item`` into (``way="in"``) or out of (``"out"``) the entity on
    ``cell`` (X18): the game's own item request on it, or on its ghost's insert plan when only
    a ghost stands (in only). ``name`` picks the entity when several stand there. ``inventory``
    is a ``defines.inventory`` name (``fuel``, ``chest``, ``crafter_input`` ...); without it the
    entity's kind picks it: fuel into a burner, modules into module slots, ammunition into a
    turret, robots into a roboport, else a machine's input (its output, out) or a chest.
    ``slot`` (0-based, as an insert plan counts) asks for that one slot. It only asks: robots
    bring the items from the network or take them to it, and the request waits until they do.
    The ``Changed`` row is ``(cell, entity, "carry in" | "carry out", (asked, stock), (item,
    count))``: what it asked for and what the network holds of the item (X16)."""
    # TEST: X18 carry in fuel to a stone furnace: it lands in the fuel inventory
    # TEST: X18 carry out of a chest: the items arrive in a storage chest
    # TEST: X18 slot= asks for that one slot; a ghost's request goes on its insert plan
    if way not in ("in", "out"):
        raise Misuse(f"carry is in or out, got {way!r}")
    if int(count) < 1:
        raise Misuse(f"carry {count}: at least one")
    t = _tile(cell)
    code = link.lua_text("carry", **_vars(game), ITEM=link.q(item), N=int(count),
                         NAME=link.q(name) if name else "nil",
                         INV=link.q(inventory) if inventory else "nil", WAY=link.q(way),
                         SLOT=str(int(slot)) if slot is not None else "nil", X=t[0], Y=t[1])
    res = _json(game.lua(code), "carry")
    args = {"cell": list(cell), "item": item, "count": int(count), "way": way, "name": name,
            "inventory": inventory, "slot": slot}
    if not res.get("ok"):
        return _finish(game, "carry", args, findings=(Finding(
            "carry-refused", f"{cell[0]},{cell[1]}", str(res.get("why")), step="carry"),))
    asked, stock = int(res.get("asked") or 0), int(res.get("stock") or 0)
    findings = []
    if asked < int(count):
        findings.append(Finding("carry-short", f"{cell[0]},{cell[1]}",
                                f"{res.get('name')}: room for {asked} of {count} {item}"
                                if way == "in" else
                                f"{res.get('name')}: holds {asked} of {count} {item}",
                                step="carry", warning=True))
    if way == "in" and stock < asked:
        findings.append(Finding("carry-waits", item, f"the network holds {stock} {item} of the "
                                f"{asked} asked: the request waits", step="carry", warning=True))
    if not res.get("reach"):
        findings.append(Finding("carry-unreached", f"{cell[0]},{cell[1]}",
                                "no roboport's construction area reaches it: the request waits",
                                step="carry", warning=True))
    what = (tuple(cell), res.get("name"), f"carry {way}", (asked, stock), (item, int(count)))
    lines = (f"carry {way}: {asked} {item} {'into' if way == 'in' else 'out of'} "
             f"{res.get('name')}{' (ghost)' if res.get('ghost') else ''} at {cell[0]},{cell[1]} "
             f"(inventory {res.get('inventory')}); the network holds {stock}",)
    return _finish(game, "carry", args, changed=(what,), findings=findings, lines=lines)


def research(game, techs) -> Changed:
    """Queue research (X13, K35): each technology after the prerequisites it still lacks. A
    name already researched is skipped and said in a line, with no finding; a name written
    without its level (``mining-productivity``) is its first level not researched yet; a
    technology with levels left (an infinite one) is queued at its next level, and a line says
    which."""
    # TEST: K35 a researched name is a line and no finding; a name without its level queues
    #       the next level
    names = [techs] if isinstance(techs, str) else list(techs)
    code = link.lua_text("research", FORCE=link.q(game.force), NAMES=link.q(json.dumps(names)))
    res = _json(game.lua(code), "research")
    findings = [Finding("research-refused", str(f).split(" ")[0], str(f), step="research")
                for f in res.get("failed") or ()]
    changed = tuple((None, "research", "queue", None, t) for t in res.get("added") or ())
    lines = [f"research queue: {' '.join(res.get('queue') or ()) or 'empty'}"]
    levels = res.get("levels") or {}
    if levels:
        lines.append("queued at its next level: " + ", ".join(
            f"{t} level {int(n)}" for t, n in sorted(dict(levels).items())))
    if res.get("skipped"):
        lines.append(f"already researched, skipped: {' '.join(res['skipped'])}")
    return _finish(game, "research", {"techs": names}, changed=changed, findings=findings,
                   lines=tuple(lines))


def lua(game, code: str) -> Changed:
    """Generic Lua, for actions no named call does (X14). Run once; it may register nothing
    (X15: text that calls script.on_* or commands.add_* is refused as a misuse)."""
    # TEST: X15 Lua that registers a handler or a command is refused
    try:
        link.assert_safe(code)
    except link.LinkError as exc:
        raise Misuse(str(exc)) from None
    reply = game.lua(code)
    return _finish(game, "game", {"code": code}, lines=(reply.strip(),) if reply.strip() else ())


#: the write calls by the word a command and a plan use (K17); ``paste`` with an entity's name
#: in place of a layout file is ``paste_entity`` (X12)
ACTIONS = {"paste": paste, "remove": remove, "decon": decon, "turn": turn,
           "recipe": set_recipe, "request": set_request, "wire": add_wire, "cut": cut_wire,
           "upgrade": upgrade, "research": research, "carry": carry, "game": lua}

# TEST: X10 after a paste nothing outside the layout's cells changed
# TEST: X11 each of the four ways
# TEST: X12 X13 X14 each named call changes what it says and returns it
# TEST: X16 the result lists what changed and writes.jsonl has the call and tick
# TEST: Y14 holds for a paste of a layout of one pole and for the paste of one entity
# TEST: K17 every plan action word is a command of fk.cli with the same words
