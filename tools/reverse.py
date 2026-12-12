"""reverse: a published blueprint into fk designs, the first rungs of PLAN-3.0 §3g (3.0).

    python tools/reverse.py POST.json "LABEL SUBSTRING" OUT_DIR [--furnace-recipe iron-plate]

Takes one blueprint out of a factorioprints post (a book's page whose label holds the
substring), and builds it four ways with the toolkit's own build (offline, no game: elaborate,
place, route, write_layout), each in its own game folder under OUT_DIR:

- ``literal``: the whole blueprint as one ``Literal``: exact at once, understood not at all;
- ``held``: each machine a ``Machine`` (or ``Lab``, ``Chest``) at its place, the nets the walker
  infers from the entities (fkcore.walk, the same inference as on a live base), the belts and
  inserters of each net held as the original (a ``held`` net file), the belts where a net enters
  or leaves the blueprint as one-belt Literals with a named belt;
- ``seeded``: the same, each net seeded with its original inserters, the router lays the belts;
- ``routed``: the same with nothing held: the router lays every net.

Each build's layout is scored against the original, entity by entity (``score``): machines
exact / moved or other / missing, carriers (belts, undergrounds, splitters, inserters, pipes)
exact / other carriers on its tiles / missing, and what the build added. Poles, lamps and
combinators are counted apart (power is its own step). OUT_DIR/score.txt has the table and each
rung's own route and check lines. Pre-2.0 blueprints are read as the game reads them: directions
doubled, renamed prototypes renamed.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import sys
import time
import zlib
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fkcore import cells, design, fkp, lanes, link, walk  # noqa: E402
from fkcore import buildrun  # noqa: E402
from fkcore import build as B  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
MARGIN = 6
#: the built factory's frame: every held, seeded and drawn piece is an entity of it
MAIN = fkp.Layout("factory", "main")
#: 1.x names the 2.0 game renames on import
RENAME = {"stack-inserter": "bulk-inserter", "filter-inserter": "fast-inserter",
          "stack-filter-inserter": "bulk-inserter",
          "logistic-chest-passive-provider": "passive-provider-chest",
          "logistic-chest-active-provider": "active-provider-chest",
          "logistic-chest-requester": "requester-chest", "logistic-chest-storage": "storage-chest",
          "logistic-chest-buffer": "buffer-chest"}
MACHINES = walk.MACHINE_KINDS
CARRIERS = fkp.CARRIER_TYPES


def build_steps(game):
    """The build each rung gets (offline: no size step, so elaborate reads no sizing)."""
    d = B.read_surface(game, "nauvis", cat=CAT,
                       unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = B.stop_on(d, "invariant")
    d = B.read_terrain(d, "none")
    d = B.elaborate(d, sized=False)
    d = B.place(d)
    d = B.route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
                group_budget=10, hand="any", ug="yellow")
    d = B.checks(d)
    d = B.report_rates(d)
    return B.write_layout(d)


def blueprints(post):
    """[(label, version, entities)] of a factorioprints post JSON."""
    s = post["blueprintString"]
    doc = json.loads(zlib.decompress(base64.b64decode(s[1:])))
    out = []

    def walk_(o):
        if "blueprint_book" in o:
            for b in o["blueprint_book"].get("blueprints", []):
                walk_(b)
        elif "blueprint" in o:
            bp = o["blueprint"]
            out.append((bp.get("label", ""), bp.get("version", 0), bp.get("entities", [])))
    walk_(doc)
    return out


def normalise(version, ents):
    """-> [{name, x, y, direction, recipe?, ug?}] as 2.0 has them, each at its origin cell, the
    first cell of the piece at 0,0; and what was dropped: the names the catalog doesn't know and
    the entities at a position their size can't stand at."""
    major = (version >> 48) & 0xffff
    read, unknown = [], set()
    for e in ents:
        name = RENAME.get(e["name"], e["name"])
        if not CAT.has_entity(name):
            unknown.add(name)
            continue
        d = int(e.get("direction") or 0) * (2 if major < 2 else 1)
        read.append((name, e["position"]["x"], e["position"]["y"], d, e))
    # some pre-2.0 strings put every position half a tile up-left (a 1x1 at a whole number):
    # they hold a cell's corner where the game holds its middle
    ones = [r for r in read if CAT.size(r[0]) == (1, 1)]
    hx, hy = (0, 0)
    if ones and 2 * sum(r[1] % 1 == 0 for r in ones) > len(ones):
        hx, hy = cells.centre_of((0, 0))
    rows = []
    for name, gx, gy, d, e in read:
        try:
            x, y = CAT.origin_of(name, gx + hx, gy + hy, d)      # the game boundary
        except ValueError:
            unknown.add(f"{name} at {gx},{gy} (no place its size stands at)")
            continue
        row = {"name": name, "x": x, "y": y, "direction": d}
        if e.get("recipe"):
            row["recipe"] = RENAME.get(e["recipe"], e["recipe"])
        if CAT.kind(name) == "underground-belt":
            row["ug"] = {"input": "in", "output": "out"}.get(e.get("type"), "in")
        rows.append(row)
    x0 = min(_row_box(r)[0] for r in rows)
    y0 = min(_row_box(r)[1] for r in rows)
    for r in rows:
        r["x"], r["y"] = r["x"] - x0, r["y"] - y0
    return rows, sorted(unknown)


def _row_box(r):
    """The box a row's entity covers, its first and last cells."""
    return CAT.box(r["name"], (r["x"], r["y"]), r["direction"])


def as_dump(rows, at=0):
    """A walker read of entity rows (no live state): the same inference as on a live base. A
    read holds what the game reports: each row's game position and bounding box (the game
    boundary), the piece moved by (at, at)."""
    out = []
    for i, r in enumerate(rows):
        name, cell, d = r["name"], (r["x"] + at, r["y"] + at), r["direction"]
        gx, gy = CAT.centre_of(name, cell, d)
        row = {"n": name, "t": CAT.kind(name), "x": gx, "y": gy, "d": d,
               "u": i, "box": list(link.game_area(CAT.box(name, cell, d)))}
        if r.get("recipe"):
            row["rc"] = r["recipe"]
        if r.get("ug"):
            row["ug"] = {"in": "input", "out": "output"}[r["ug"]]
        out.append(row)
    return {"rows": out, "area": None, "protos": {}, "recipes": {}}


def _cell(e):
    """A walker entity's origin cell and direction."""
    return (e.x, e.y), e.dir                # scan: walk.Ent holds its origin cell and direction


def _low(e):
    """The first cell of the box a walker entity covers."""
    cell, d = _cell(e)
    return CAT.box(e.name, cell, d)[:2]


def _file_row(name, cell, d, ug=None):
    """An entity as a Literal's JSON file holds it: at its game position (the file's form)."""
    gx, gy = CAT.centre_of(name, cell, d)
    row = {"name": name, "x": _num(gx), "y": _num(gy), "direction": d}
    if ug:
        row["ug"] = ug
    return row


# -- the design of a rung ------------------------------------------------------------------------
def _num(v):
    v = float(v)
    return int(v) if v.is_integer() else v


def design_rung(rows, w, rung, furnace_recipe, gdir):
    """-> (main.fk text, {net: [fkp.Entity]} to hold, {net: [Entity]} to seed, notes)."""
    notes = []
    if rung == "literal":
        file_rows = []
        for r in rows:
            row = _file_row(r["name"], (r["x"], r["y"]), r["direction"], r.get("ug"))
            if r.get("recipe"):
                row["recipe"] = r["recipe"]
            file_rows.append(row)
        with open(os.path.join(gdir, "piece.json"), "w", encoding="utf-8") as fh:
            json.dump({"entities": file_rows}, fh)
        return f'blk = Literal<file="piece.json"> @({MARGIN}, {MARGIN})\n', {}, {}, notes
    lines, inst = [], {}
    k = 0
    for key, e in w.ents.items():
        kind = e.row["t"]
        if kind not in MACHINES:
            continue
        k += 1
        name = f"m{k}"
        tx, ty = _low(e)
        if kind in ("assembling-machine", "furnace", "chemical-plant", "oil-refinery"):
            rc = e.row.get("rc")
            if not rc and kind == "furnace":
                rc = furnace_recipe
                notes.append(f"{name}: a blueprint furnace has no recipe; took {rc}")
            if not rc:
                notes.append(f"{name} {e.name}: no recipe in the blueprint, left out")
                continue
            lines.append(f"{name} = Machine<entity={e.name}, recipe={rc}> @({tx}, {ty})")
        elif kind == "lab":
            lines.append(f"{name} = Lab @({tx}, {ty})")
            if e.name != "lab":
                notes.append(f"{name}: {e.name} as a plain lab")
        elif kind in ("container", "logistic-container"):
            lines.append(f"{name} = Chest<plain> @({tx}, {ty})")
            notes.append(f"{name}: {e.name} as Chest<plain> (an iron chest)")
        else:
            notes.append(f"{name}: {e.name} ({kind}) has no kind here, left out")
            continue
        inst[key] = name
    # the belts where a net enters or leaves the blueprint: one-belt Literals with a named belt
    held, seeds, edge = {}, {}, {}
    nets = []
    ne = 0
    for nname, net in sorted(w.nets.items(), key=lambda kv: fkp._natural_key(kv[0])):
        if net.fluid:
            notes.append(f"{nname}: a fluid net, left out")
            continue
        drv = [inst[d] for d in net.drivers if d in inst]
        con = [inst[c] for c in net.consumers if c in inst]
        if not drv and not con:
            continue
        g = w.graph
        if not drv:
            heads = [c for c in net.carriers if not g.pred.get(c)]
            for hk in heads[:2]:
                ne += 1
                lit = _edge_lit(w, hk, f"e{ne}", gdir, lines, edge, True, notes)
                if lit:
                    drv.append(lit)
        if not con:
            tails = [c for c in net.carriers if not g.succ.get(c)]
            for tk in tails[:2]:
                ne += 1
                lit = _edge_lit(w, tk, f"e{ne}", gdir, lines, edge, False, notes)
                if lit:
                    con.append(lit)
        if not drv or not con:
            notes.append(f"{nname}: no end the language can name on one side, left out")
            continue
        # an edge-fed net carries what its consumers take that nothing in the piece makes
        made_here = {p for k_ in inst for p in walk._products(w.ents[k_], {}, CAT)}
        items = sorted(set(net.wanted) - made_here)
        itxt = f" items {', '.join(items)}" if items and drv[0].startswith("e") else ""
        nets.append(f"net {nname}{itxt}: {', '.join(dict.fromkeys(drv))} -> "
                    f"{', '.join(dict.fromkeys(con))}")
        hands = sorted({v for m, lst in w.ins.items() for n_, v in lst if n_ == nname} |
                       {v for m, lst in w.outs.items() for n_, v in lst if n_ == nname})
        mine = [c for c in net.carriers if c not in edge] + hands
        held[nname] = [_entity(w, c, nname, i) for i, c in enumerate(mine)]
        # fk seed pins belts, undergrounds and splitters only (an inserter is refused): seed the
        # net's own splitters and undergrounds
        pins = [c for c in net.carriers if c not in edge and g.nodes[c].kind in
                ("splitter", "underground-belt")]
        if pins:
            seeds[nname] = [_entity(w, c, nname, i, "p") for i, c in enumerate(pins)]
    # hand links machine -> machine
    nh = 0
    for m, lst in w.outs.items():
        for n_, v in lst:
            if n_.startswith("hand:") and m in inst and n_[5:] in inst:
                nh += 1
                hn = f"h{nh}"
                nets.append(f"net {hn}: {inst[m]} -> {inst[n_[5:]]}")
                held[hn] = [_entity(w, v, hn, 0)]
    text = "\n".join(lines) + "\n\n" + "\n".join(nets) + "\n"
    return text, held, seeds, notes


_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


def module_rung(rows, w, furnace_recipe, gdir, size):
    """The ``module`` rung: no routing inside. The piece is a sealed module framed at its
    bounding box, every net held as extracted (its belts and its hands), a port where a belt
    crosses the frame, poles and the rest a Literal; outside, a DNP chest a few tiles past each
    port is the end the language can name, and only the outside nets are routed.
    -> (main.fk text, held {net: [Entity]}, notes, the frame on the surface: a box, its first
    and last cells)."""
    notes = []
    W, H = size
    frame = (MARGIN, MARGIN, MARGIN + W - 1, MARGIN + H - 1)
    body, inst, outer, held = [], {}, [], {}
    on_belts = {m for n in w.nets.values() if not n.fluid for m in n.drivers + n.consumers}
    k = 0
    for key, e in w.ents.items():
        kind = e.row["t"]
        if kind not in MACHINES:
            continue
        k += 1
        name = f"m{k}"
        tx, ty = (v - MARGIN for v in _low(e))
        if kind in ("assembling-machine", "furnace", "chemical-plant", "oil-refinery"):
            rc = e.row.get("rc")
            if not rc and kind == "furnace":
                rc = furnace_recipe
                notes.append(f"{name}: a blueprint furnace has no recipe; took {rc}")
            if not rc:
                notes.append(f"{name} {e.name}: no recipe in the blueprint, in the rest Literal")
                continue
            if not CAT.has_fluid_boxes(e.name) and any(
                    CAT.is_fluid(i) for i in list(walk._ingredients(e, {}, CAT))
                    + list(walk._products(e, {}, CAT))):
                # Space Age machines: the catalog has no fluid boxes for them (read_facts)
                notes.append(f"{name} {e.name} {rc}: fluids, but no fluid boxes in the catalog; "
                             f"in the rest Literal")
                continue
            body.append(f"  {name} = Machine<entity={e.name}, recipe={rc}> @({tx}, {ty})")
        elif kind == "lab":
            body.append(f"  {name} = Lab @({tx}, {ty})")
        elif kind in ("container", "logistic-container"):
            if key not in on_belts:
                continue           # a chest no belt touches (a buffer by a tower): kept as is
            body.append(f"  {name} = Chest<plain> @({tx}, {ty})")
            if e.name != "iron-chest":
                notes.append(f"{name}: {e.name} as Chest<plain> (an iron chest)")
        else:
            notes.append(f"{name}: {e.name} ({kind}) has no kind here, in the rest Literal")
            continue
        inst[key] = name
    g = w.graph
    used = set()
    ports, nets = [], []
    np_ = 0
    occ = {t for e in w.ents.values() for t in e.tiles}
    # net -> [(name, x, y, dir, ug)] drawn in to reach the frame, each at its cell
    drawn = defaultdict(list)

    def inside(x, y):
        return cells.in_box(frame, (x, y))

    def port(nname, ck, head, items):
        """A port where the line of carrier ``ck`` meets the frame (into it when ``head``),
        drawing belts over the empty tiles between (or an underground end where the blueprint
        cut a pair), or None when the line meets something first."""
        nonlocal np_
        n = g.nodes[ck]
        dx, dy = _STEP.get(n.dir, (0, 0))
        if head:
            dx, dy = -dx, -dy
        gap = (n.kind == "underground-belt" and ck not in g.pairs
               and n.ug == ("out" if head else "in"))
        for tx, ty in n.tiles:
            path, (x, y) = [], (tx + dx, ty + dy)
            while inside(x, y) and (gap or (x, y) not in occ):
                path.append((x, y))
                x, y = x + dx, y + dy
            if inside(x, y):
                continue                       # it meets an entity: an end inside the frame
            belt = n.name.replace("underground-belt", "transport-belt").replace(
                "splitter", "transport-belt")
            if gap:
                reach = int(CAT.entity(n.name).get("max_distance") or 5)
                if not path or path[-1] in occ or len(path) > reach:
                    notes.append(f"{nname}: {ck} pairs under the frame's edge with an end "
                                 f"outside the piece; no tile on the edge for its partner")
                    return None
                ex, ey = path[-1]
                drawn[nname].append((n.name, ex, ey, n.dir, "in" if head else "out"))
            else:
                drawn[nname] += [(belt, px, py, n.dir, None) for px, py in path]
            side = "w" if x < frame[0] else "e" if x > frame[2] else "n" if y < frame[1] \
                else "s"
            ix, iy = x - dx, y - dy                         # the tile just inside
            pos = (iy - frame[1]) if side in "we" else (ix - frame[0])
            np_ += 1
            pn = f"p{np_}"
            its = (items + items)[:2] if items else ["iron-plate", "iron-plate"]
            ports.append(f"  port {pn} : {'in' if head else 'out'} {its[0]} | {its[1]} "
                         f"@{side}{pos}")
            # the DNP chest: three tiles past the edge, in line (belt, hand, chest)
            pinfo[pn] = (head, its, x + 2 * dx, y + 2 * dy, dx, dy)
            return pn
        return None

    pinfo = {}
    lg = lanes.build(g, CAT)           # the walker's own graph (the router's form): no layout

    def dnp_ends(pn):
        """The outside of port ``pn``: a DNP chest past it as the end the language can name (a
        requester for an in port: it can drive a net). A port of two items gets a net per lane
        (`lanes`), and an in port a requester per item."""
        head, its, cx, cy, dx, dy = pinfo[pn]
        two = its[0] != its[1]
        out = []
        if not head:
            out.append(f"x{pn} = Chest<plain, dnp> @({cx}, {cy})")
            if not two:
                return out + [f"net o{pn}: blk.{pn} -> x{pn}"]
            return out + [f"net o{pn}{k} items {it}: blk.{pn} -> x{pn}"
                          for k, it in zip("ab", its)] + [f"lanes o{pn}a | o{pn}b"]
        if not two:
            return [f'x{pn} = Chest<requester, item="{its[0]}", dnp> @({cx}, {cy})',
                    f"net o{pn} items {its[0]}: x{pn} -> blk.{pn}"]
        for k, it in zip("ab", its):
            ox, oy = (cx + (dy != 0) * (k == "b"), cy + (dx != 0) * (k == "b"))
            out += [f'x{pn}{k} = Chest<requester, item="{it}", dnp> @({ox}, {oy})',
                    f"net o{pn}{k} items {it}: x{pn}{k} -> blk.{pn}"]
        return out + [f"lanes o{pn}a | o{pn}b"]

    for nname, net in sorted(w.nets.items(), key=lambda kv: fkp._natural_key(kv[0])):
        if net.fluid:
            notes.append(f"{nname}: a fluid net, left out")
            continue
        drv = [inst[d] for d in net.drivers if d in inst]
        con = [inst[c] for c in net.consumers if c in inst]
        made_here = {p for k_ in inst for p in walk._products(w.ents[k_], {}, CAT)}
        items = sorted(set(net.wanted) - made_here) or sorted(net.made) or sorted(net.items)
        items = [it for it in items if not CAT.is_fluid(it)]    # a belt carries no fluid
        if any((CAT.entity(w.ents[c].name).get("energy") or {}).get("source") == "burner"
               for c in net.consumers if c in inst):
            items = sorted(set(items) | {"coal"})      # a burner's fuel: a blueprint can't say
        # every belt end on the frame's edge is a port, whatever else the net has (a tileable
        # piece passes its belts through); an end inside the frame is just an end
        heads = [hk for hk in net.carriers if not g.pred.get(hk)]
        every = sorted(set(items) | {it for it in net.made if not CAT.is_fluid(it)})
        # what reaches each tail: an item goes on at the heads (what comes in) or at its makers'
        # drops, and runs along the belts (a blueprint has no contents to say)
        reach = {}
        for it in every:
            src = list(heads) if it in items else []
            for d in net.drivers:
                if d in inst and it in walk._products(w.ents[d], {}, CAT):
                    for n_, v in w.outs.get(d, ()):
                        if n_ == nname:
                            src += [b for b, via in g.succ.get(v, ()) if via == "drop"]
                    src += [b for b, via in g.succ.get(d, ()) if via == "mine"]
            seen, todo = set(src), list(src)
            while todo:
                for b, via in g.succ.get(todo.pop(), ()):
                    if via in walk._JOIN and b not in seen:
                        seen.add(b)
                        todo.append(b)
            reach[it] = seen
        pin = [p for p in (port(nname, hk, True, items) for hk in heads) if p]
        pout = [p for p in (port(nname, tk, False, [it for it in every if tk in reach[it]]
                                 or every)
                            for tk in net.carriers if not g.succ.get(tk)) if p]
        drv, con = pin + drv, con + pout
        if not drv or not con:
            notes.append(f"{nname}: no end on one side, left out")
            continue
        # any: a pass-through (in and out ports) or a split output (two out ports) needs each
        # driver to reach some end, not every end
        anyw = " any" if pout and (pin or len(pout) > 1) else ""
        hands = sorted({v for m, lst in w.ins.items() for n_, v in lst if n_ == nname} |
                       {v for m, lst in w.outs.items() for n_, v in lst if n_ == nname})
        if len(every) == 2 and (pin or pout):
            # two items on a belt through a port: a net per item, a lane each (`lanes`), so a
            # lane that backs up holds only its own item (no CLOG). The port's `a | b` is the
            # lanes' order: a blueprint holds no belt contents to say which lane is which.
            subs = []
            for it in every:
                sn = f"{nname}_{it.replace('-', '_')}"
                sd = [p for p in pin if it in items] + [inst[d] for d in net.drivers if d in inst
                                         and it in walk._products(w.ents[d], {}, CAT)]
                sc = [inst[c] for c in net.consumers if c in inst
                      and (it in walk._ingredients(w.ents[c], {}, CAT)
                           or (it == "coal" and (CAT.entity(w.ents[c].name).get("energy")
                                                 or {}).get("source") == "burner"))] + \
                    [p for p in pout if it in pinfo[p][1]]
                nets.append(f"  net {sn} items {it}{anyw}: {', '.join(dict.fromkeys(sd))} -> "
                            f"{', '.join(dict.fromkeys(sc))}")
                subs.append(f"blk/{sn}")
            # the lane an item made here lands on (its maker's drop, fkcore.lanes) is its lane;
            # two items that both come in keep the port's order (a blueprint says no more)
            hint = {}
            for k_, it in enumerate(every):
                for d in net.drivers:
                    if d not in inst or it not in walk._products(w.ents[d], {}, CAT):
                        continue
                    for n_, v in w.outs.get(d, ()):
                        if n_ == nname:
                            hint.update({it: e.dst[1] for e in lg.out.get((v, ""), ())
                                         if e.via == "drop" and e.dst[1]})
            if len(hint) == 1:
                (it, ln), = hint.items()
                if (ln == "L") != (it == every[0]):
                    subs.reverse()
            nets.append(f"  lanes {subs[0][4:]} | {subs[1][4:]}")
            hkey = hnet = "|".join(subs)
            notes.append(f"{nname}: {', '.join(every)} as two nets on one belt, "
                         + ("lanes by where the maker drops" if hint
                            else "lanes in the port's order (the blueprint says no more)"))
        else:
            itxt = f" items {', '.join(every)}" if pin and items else ""
            nets.append(f"  net {nname}{itxt}{anyw}: {', '.join(dict.fromkeys(drv))} -> "
                        f"{', '.join(dict.fromkeys(con))}")
            hkey = hnet = f"blk/{nname}"
        mine = list(net.carriers) + hands
        used.update(mine)
        # a shared belt is net=a|b, its inserters net=a+b (fkp)
        held[hkey] = [_entity(w, c, hnet.replace("|", "+") if c in hands else hnet, i)
                      for i, c in enumerate(mine)]
        for j, (dn, x, y, d, ug) in enumerate(drawn.get(nname, ())):
            held[hkey].append(MAIN.entity(
                f"~{hkey}/d{j}", dn, x, y, d, dict({"net": hnet}, **({"ug": ug} if ug else {}))))
        if drawn.get(nname):
            notes.append(f"{nname}: drew {len(drawn[nname])} carriers in to reach the frame")
    # hands machine -> machine: one net per giving machine, a hand to each taker
    nh = 0
    by_src = defaultdict(list)
    for m, lst in w.outs.items():
        for n_, v in lst:
            if n_.startswith("hand:") and m in inst and n_[5:] in inst:
                by_src[m].append((n_[5:], v))
    for m, lst in by_src.items():
        nh += 1
        hn = f"h{nh}"
        nets.append(f"  net {hn}: {inst[m]} -> {', '.join(dict.fromkeys(inst[t] for t, _ in lst))}")
        held[f"blk/{hn}"] = [_entity(w, v, f"blk/{hn}", i) for i, (_, v) in enumerate(lst)]
        used.update(v for _, v in lst)
    # everything else (poles, lamps, combinators, hands and belts of no net, machines of no
    # kind here: turrets, heating towers, fluid machines the catalog can't plumb) as one Literal
    rest = [e for key, e in w.ents.items() if key not in inst and key not in used]
    if rest:
        x0 = min(_low(e)[0] for e in rest)
        y0 = min(_low(e)[1] for e in rest)
        lrows = []
        for e in rest:
            (ex, ey), d = _cell(e)
            lrows.append(_file_row(e.name, (ex - x0, ey - y0), d, e.attrs.get("ug")))
        with open(os.path.join(gdir, "rest.json"), "w", encoding="utf-8") as fh:
            json.dump({"entities": lrows}, fh)
        body.append(f'  rest = Literal<file="rest.json"> @({x0 - MARGIN}, {y0 - MARGIN})')
        kinds = defaultdict(int)
        for e in rest:
            kinds[e.name] += 1
        notes.append("in the rest Literal: " + ", ".join(f"{v} {k}" for k, v in
                                                          sorted(kinds.items())))
    for pn in pinfo:
        outer += dnp_ends(pn)
    text = (f"module Piece box (0,0) ({W - 1},{H - 1}) {{\n" + "\n".join(ports + body + nets) + "\n}\n\n"
            f"blk = Piece @({MARGIN}, {MARGIN})\n" + "\n".join(outer) + "\n")
    return text, held, notes, frame


def _edge_lit(w, key, name, gdir, lines, edge, head, notes):
    """A Literal of the belts where a net enters (``head``) or leaves the piece, named at its
    first plain belt: only a belt can be a named net end, so a splitter or an underground at
    the edge goes into the Literal with the belts up to the first plain one."""
    g = w.graph
    chain, k = [key], key
    while g.nodes[k].kind != "transport-belt" and len(chain) < 6:
        nxt = [b for b, v in (g.succ if head else g.pred).get(k, ()) if b in w.net_of
               and b not in chain]
        if not nxt:
            break
        k = nxt[0]
        chain.append(k)
    if g.nodes[k].kind != "transport-belt":
        notes.append(f"{name}: no plain belt near the edge at {key} to name")
        return None
    if len(chain) > 1:
        notes.append(f"{name}: the edge {g.nodes[key].kind} {key} can't be a named end; the "
                     f"Literal takes {len(chain)} carriers and names {k}")
    ents = [w.ents[c] for c in chain]
    x0 = min(_low(e)[0] for e in ents)
    y0 = min(_low(e)[1] for e in ents)
    rows = []
    for e in ents:
        (ex, ey), d = _cell(e)
        rows.append(_file_row(e.name, (ex - x0, ey - y0), d, e.attrs.get("ug")))
        edge[e.key] = name
    with open(os.path.join(gdir, f"{name}.json"), "w", encoding="utf-8") as fh:
        json.dump({"entities": rows, "names": {"b": len(chain) - 1}}, fh)
    lines.append(f'{name} = Literal<file="{name}.json"> @({x0}, {y0})')
    return f"{name}.b"


def _entity(w, key, net, i, pre="h"):
    """A walker entity as a carrier of ``net`` in the factory's frame, at its origin cell."""
    e = w.ents[key]
    attrs = {"net": net}
    if e.attrs.get("ug"):
        attrs["ug"] = e.attrs["ug"]
    (x, y), d = _cell(e)
    return MAIN.entity(f"~{net}/{pre}{i}", e.name, x, y, d, attrs)


# -- build and score ------------------------------------------------------------------------------
def build(gdir, fk_text, held, seeds, size):
    with open(os.path.join(gdir, "main.fk"), "w", encoding="utf-8") as fh:
        fh.write(fk_text)
    with open(os.path.join(gdir, "nauvis.surface"), "w", encoding="utf-8") as fh:
        fh.write("surface nauvis\nmode play\nterrain none\ncatalog base\n"
                 f"place main = main origin 0,0 rot 0 box 0,0 {size[0] - 1},{size[1] - 1}\n")
    out = os.path.join(gdir, "out")
    for net, ents in held.items():
        design.write_net(out, "main", net, "held", ents)
    for net, ents in seeds.items():
        design.write_net(out, "main", net, "unrouted", [], "seeded by reverse.py")
        design.seed(out, "main", net, ents)
    log = []
    t = time.time()
    code = buildrun.call(build_steps, gdir, echo=log.append, resume=False).code
    took = time.time() - t
    lay = None
    path = os.path.join(gdir, "main.fkp")
    if os.path.exists(path):
        lay = fkp.load(path)
    return code, took, lay, log


def score(rows, lay, frame=None):
    """{category: {exact, other, missing}} plus extra: the original against the layout (within
    ``frame``, a box, when one is given: what a module rung lays outside it is its DNP ends).
    An entity is (name, x, y, direction, ug), (x, y) its origin cell."""
    want = []
    for r in rows:
        want.append((r["name"], r["x"] + MARGIN, r["y"] + MARGIN, r.get("direction", 0),
                     r.get("ug")))
    got = []
    for e in (lay.entities.values() if lay else ()):
        x, y = lay.xy(e)
        g = (e.name, x, y, int(lay.dir(e) or 0), e.attrs.get("ug"))
        if frame and not cells.in_box(frame, _middle(g)):
            continue
        got.append(g)
    tiles = {}
    for g in got:
        for t in _tiles(g):
            tiles[t] = g
    exact_set = set(got)
    stands = {_stand(g) for g in got}
    res = defaultdict(lambda: defaultdict(int))
    matched = set()
    for wnt in want:
        cat = _cat(wnt[0])
        directional = cat == "carrier"
        # a machine is the same machine on the same cells, whatever way it faces
        hit = wnt in exact_set or (not directional and _stand(wnt) in stands)
        if hit:
            res[cat]["exact"] += 1
            matched.add(_stand(wnt))
            continue
        on = {tiles.get(t) for t in _tiles(wnt)} - {None}
        if any(_cat(o[0]) == cat for o in on):
            res[cat]["other"] += 1
        else:
            res[cat]["missing"] += 1
    extra = defaultdict(int)
    wanted = set(want)
    for g in got:
        if _stand(g) not in matched and g not in wanted:
            extra[_cat(g[0])] += 1
    return res, extra


def _cat(name):
    k = CAT.kind(name) if CAT.has_entity(name) else ""
    return "machine" if k in MACHINES else "carrier" if k in CARRIERS else "other"


def _box(t):
    """The box an entity (name, x, y, direction, ...) covers, its first and last cells."""
    name, x, y, d = t[0], t[1], t[2], t[3]
    return CAT.box(name, (x, y), d) if CAT.has_entity(name) else (x, y, x, y)


def _stand(t):
    """Where an entity stands, whatever way it faces: its name and the box it covers."""
    return t[0], _box(t)


def _tiles(t):
    return set(cells.box_cells(_box(t)))


def _middle(t):
    """The cell under the middle of an entity (name, x, y, direction, ...), from its doubled
    centre."""
    name, x, y, d = t[0], t[1], t[2], t[3]
    size = CAT.size(name) if CAT.has_entity(name) else (1, 1)
    cx2, cy2 = cells.centre2((x, y), size, d)
    return cx2 // 2, cy2 // 2


def _span(rows, axis):
    """The piece's extent along ``axis`` (0: x, 1: y) as the plot is sized from it: the furthest
    entity middle plus one, rounded up to whole cells (a piece whose last column holds a
    one-cell entity gets one column more than its box). Worked in doubled whole numbers."""
    far = max(cells.centre2((r["x"], r["y"]), CAT.size(r["name"]), r["direction"])[axis]
              for r in rows)
    return (far + 3) // 2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("post")
    ap.add_argument("label")
    ap.add_argument("out")
    ap.add_argument("--furnace-recipe", default="iron-plate")
    ap.add_argument("--rungs", default="literal,module,held,seeded,routed")
    a = ap.parse_args(argv)
    with open(a.post, encoding="utf-8") as fh:
        post = json.load(fh)
    bps = [b for b in blueprints(post) if a.label.lower() in b[0].lower()]
    if not bps:
        print("no blueprint with that label")
        return 2
    label, version, ents = bps[0]
    rows, unknown = normalise(version, ents)
    for r in rows:              # a blueprint furnace has no recipe: the walk needs the guess too
        if CAT.kind(r["name"]) == "furnace" and not r.get("recipe"):
            r["recipe"] = a.furnace_recipe
    os.makedirs(a.out, exist_ok=True)
    w = walk.infer(as_dump(rows), CAT)
    size = (_span(rows, 0) + 2 * MARGIN, _span(rows, 1) + 2 * MARGIN)
    report = [f"# {post['title']}: {label} ({len(rows)} entities"
              + (f"; not in the catalog, dropped: {', '.join(unknown)}" if unknown else "") + ")",
              f"walker: {walk.summary(w)[0]}",
              f"nets: " + "; ".join(n.label() + f" {len(n.drivers)}->{len(n.consumers)}"
                                    for n in w.nets.values() if n.drivers or n.consumers)]
    wd = as_dump(rows, MARGIN)
    wm = walk.infer(wd, CAT)
    for rung in a.rungs.split(","):
        gdir = os.path.join(a.out, rung)
        shutil.rmtree(gdir, ignore_errors=True)
        os.makedirs(gdir)
        frame = None
        if rung == "module":
            fk_text, held, notes, frame = module_rung(
                [dict(r) for r in rows], wm, a.furnace_recipe, gdir,
                (size[0] - 2 * MARGIN, size[1] - 2 * MARGIN))
            seeds = {}
        else:
            fk_text, held, seeds, notes = design_rung([dict(r) for r in rows], wm, rung,
                                                      a.furnace_recipe, gdir)
        if rung not in ("held", "module"):
            held = {}
        if rung != "seeded":
            seeds = {}
        code, took, lay, log = build(gdir, fk_text, held, seeds, size)
        res, extra = score(rows, lay, frame)
        line = [f"## {rung}: build exit {code}, {took:.1f} s"]
        for cat in ("machine", "carrier", "other"):
            r = res.get(cat, {})
            tot = sum(r.values())
            if tot:
                line.append(f"  {cat}s {tot}: exact {r.get('exact', 0)}, "
                            f"other {r.get('other', 0)}, missing {r.get('missing', 0)}"
                            f" ({100 * r.get('exact', 0) / tot:.0f}% exact)")
        line.append("  extra: " + (", ".join(f"{k} {v}" for k, v in sorted(extra.items()))
                                   or "none"))
        line += [f"  note: {n}" for n in notes[:12]]
        if len(notes) > 12:
            line.append(f"  ... {len(notes) - 12} more notes")
        for fname in ("route.txt", "report_checks.txt"):
            p = os.path.join(gdir, "out", fname)
            if os.path.exists(p):
                with open(p, encoding="utf-8") as fh:
                    first = [ln.rstrip() for ln in fh if ln.strip()][:4]
                line += [f"  {fname}: {ln[:200]}" for ln in first]
        errs = [ln for ln in log if re.search(r"error|refused|invariant|stop", str(ln), re.I)]
        line += [f"  log: {str(ln)[:200]}" for ln in errs[:5]]
        report += line
        print("\n".join(line), flush=True)
    with open(os.path.join(a.out, "score.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(report) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
