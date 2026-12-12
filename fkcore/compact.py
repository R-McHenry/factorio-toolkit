"""fkcore.compact: the compaction loop (52-compact): ``fk compact FILE [MODULE ...]``.

The routability Lagrangian of ``fkcore.layout`` with a pull toward the frame's centre, run inside a
frame that shrinks to what the layout holds. For one sealed module (a river, the core) whose
inside is rigid bodies placed by hints::

    L(P, lambda) = sum_n w_n c_n(P, lambda) + sum_t lambda_t (u_t(P) - 1)+ + mu sum_i a_i d_i(P)

the first two terms are ``fk layout``'s (relaxed wire length and crowding); the third is
``layout.Params.pull`` (mu, milli-tiles per tile per 100 tiles of footprint): body i's footprint
a_i times the Manhattan distance d_i from its centre to the frame's centre. A body moves toward
the middle while its belts do not grow by more than the pull it gains, and never closer than
``gap`` free tiles to another body (``layout.Params.gap``: the channel a pole or a belt needs).

**Bodies.** What touches (footprints within one tile, diagonals too) moves as one rigid body: a
column with the loose beacons round it, two stacks built against each other. A body never turns.
A loose instance that touches nothing is a body of its own (a roboport, a chest, a reserved area),
pulled like the rest.

**One squeeze** (``squeeze``): place with the pull, take the box round the bodies (their
footprints and belt ends) grown by ``margin`` tiles, and make it the new frame: every body keeps
its place relative to the others, and each of the module's ports moves along its own side to face
the belt end of its partner inside, so the frame's edge follows what it holds. It repeats while
the frame shrinks by at least one per cent, every body fits and every net reaches its consumers,
up to ``rounds`` times. The module's origin never moves: the frame is a box about it that shrinks
round the bodies. The result writes back (``write``): the module's ``box (x0,y0) (x1,y1)``, each
port's ``@(x, y, side)``, each moved member's ``@(x, y)`` hint, nothing else.

**The world** above (``fk compact FILE --world``) is the territory placer's (``fkcore.territory``,
``fk layout FILE --all --write``): it re-tessellates the smaller frames round what is pinned.

**The loop with the build** (``fk compact FILE --build FKB --rounds N``): each round compacts
every module named (or every sealed module at the top level with a frame of its own), re-places
the world, builds on paper (``fk build FKB``), reads the result
(``report_checks``: nets unrouted; the layout: entities, belts, poles, beacons, roboports, used
tiles, the box round the modules) and keeps the round when every net routed. The rounds run loose
to tight (``schedule``: the first a tile looser in gap and margin, then the margin a tile tighter
each round, the pull doubling). Each squeezed module is built alone first (``alone_build``); one
that leaves a net unrouted alone, or on its own level in the world, is squeezed again from the
best round's file a tile looser (its slack, up to ``max_slack``, then frozen). A net unrouted only
on the top level restores the last good round's files and stops. Every round's sources, layout
and numbers stand in ``compact/rN`` beside the file, the best in ``compact/best``.

Stdlib only; the Lagrangian runs in the kernel when it has ``pull`` (fkroute 0.5), else Python.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field

from . import cells, layout
from .layout import Params, Spec, SpecInst

__all__ = ["CParams", "Body", "Compaction", "bodies_of", "compaction", "squeeze", "write",
           "compact_file", "measure", "main"]


@dataclass
class CParams:
    pull: int = 200            # layout.Params.pull of the first squeeze
    gap: int = 1               # free tiles between two bodies
    margin: int = 2            # free tiles between the bodies and the frame's edge
    rounds: int = 20           # squeezes at most
    sweeps: int = 10           # the Lagrangian's cap per squeeze (the next squeeze goes on)
    steps: tuple = (8, 4, 2, 1)
    min_gain: int = 10         # per mille of the frame's area a squeeze must take, or it stops
    jobs: int = 4              # modules squeezed at once, each in a process of its own
    max_slack: int = 2         # the loop: tiles a module that fails alone may loosen by


@dataclass
class Body:
    """A rigid body: ``members`` its spec instance indexes, ``origin`` the first cell of its
    footprint's box when it was formed: the body's own cell (0, 0), which never turns (the
    members' cells are relative to it)."""
    members: list
    origin: tuple
    tiles: list = field(default_factory=list)


@dataclass
class Compaction:
    """One module's compaction: the module's spec (``built``), its bodies, the spec over bodies
    (``spec``: bodies first, then the module's ports, fixed), each port's side, and the frame and
    shift so far (``box``, the frame's first and last cells about the module's origin; ``shift``
    (dx, dy) per body from where it stood when formed). The spec's box is the frame."""
    module: str
    built: object
    bodies: list
    spec: Spec
    ports: list                 # [(spec index in ``spec``, port key, side)]
    box: tuple
    shift: list
    log: list = field(default_factory=list)


# -- bodies ---------------------------------------------------------------------------------------
def bodies_of(spec, skip=()):
    """[[spec index]]: the placed instances (not ``skip``, not empty footprints) whose footprints
    touch (Chebyshev distance 1, diagonals too), joined; in order of each body's first member."""
    tiles_of = {}
    owner = {}
    for i, si in enumerate(spec.insts):
        if i in skip or si.at is None:
            continue
        x, y, rot = si.at
        ts = [(x + dx, y + dy) for dx, dy in si.shapes[rot][0]]
        if not ts:
            continue
        tiles_of[i] = ts
        for t in ts:
            owner[t] = i
    parent = {i: i for i in tiles_of}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, ts in tiles_of.items():
        for x, y in ts:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    j = owner.get((x + dx, y + dy))
                    if j is not None and j != i:
                        a, b = find(i), find(j)
                        if a != b:
                            parent[max(a, b)] = min(a, b)
    groups = {}
    for i in sorted(tiles_of):
        groups.setdefault(find(i), []).append(i)
    return [groups[k] for k in sorted(groups)]


def compaction(flat, cat, module, cp=None):
    """The ``Compaction`` of the first instance of sealed module ``module`` in ``flat``: its
    inside's spec as ``fk layout FILE MODULE --all`` builds it, its bodies, the spec over them."""
    from .hull import laying_out
    cp = cp or CParams()
    laying_out(flat, module)
    built = layout.build_spec(flat, cat, module, True, None, Params())
    spec = built.spec
    port_idx = [k for k, p in enumerate(built.paths) if p is None]
    groups = bodies_of(spec, skip=set(port_idx))
    bodies, insts, remap = [], [], {}
    for b, members in enumerate(groups):
        tiles, gl = [], []
        for i in members:
            x, y, rot = spec.insts[i].at
            tiles.extend((x + dx, y + dy) for dx, dy in spec.insts[i].shapes[rot][0])
        ox, oy = min(t[0] for t in tiles), min(t[1] for t in tiles)
        own = {(tx - ox, ty - oy) for tx, ty in tiles}
        for i in members:
            x, y, rot = spec.insts[i].at
            for g, grp in enumerate(spec.insts[i].shapes[rot][1]):
                rel = [(x + dx - ox, y + dy - oy) for dx, dy in grp]
                if all(t in own for t in rel):
                    continue            # an attach its own body covers: nothing can reach it
                remap[(i, g)] = (b, len(gl))
                gl.append(rel)
        shape = (sorted(own, key=lambda t: (t[1], t[0])), gl)
        bodies.append(Body(members, (ox, oy), shape[0]))
        insts.append(SpecInst(f"body{b}:{built.paths[members[0]]}", [shape], (ox, oy, 0), True))
    ports = []
    for k in port_idx:
        key = spec.insts[k].name
        port = flat.ports.get(key)
        side = getattr(port, "side", None) or "n"
        remap[(k, 0)] = (len(insts), 0)
        ports.append((len(insts), key, side))
        insts.append(SpecInst(key, spec.insts[k].shapes, spec.insts[k].at, False))
    nets = []
    for net in spec.nets:
        terms = [remap[(i, g)] + (d,) for i, g, d in net.terms if (i, g) in remap]
        if any(d for _i, _g, d in terms) and any(not d for _i, _g, d in terms):
            nets.append(layout.SpecNet(net.name, net.weight, terms, net.stem))
    cspec = Spec(spec.box, list(spec.blocked), insts, nets, Params())
    return Compaction(module, built, bodies, cspec, ports, tuple(spec.box),
                      [(0, 0)] * len(bodies))


# -- the squeeze ----------------------------------------------------------------------------------
def _port_tile(side, k, box):
    """The tile of ``side`` of ``box`` in column (n, s) or row (e, w) ``k``."""
    x0, y0, x1, y1 = box
    if side == "n":
        return (k, y0)
    if side == "s":
        return (k, y1)
    if side == "w":
        return (x0, k)
    return (x1, k)


def _place_ports(c, at, box):
    """{spec index: tile}: each port on its side of the frame ``box``, facing the nearest belt end
    of its partners inside (bodies at ``at``), two tiles at least from the next port on its side,
    in the order the ports stood."""
    spec = c.spec
    occupied = set()
    for i, a in at.items():
        if a is not None:
            occupied.update((a[0] + dx, a[1] + dy) for dx, dy in spec.insts[i].shapes[0][0])
    want = {}
    for pi, key, side in c.ports:
        cur = spec.insts[pi].shapes[0][1][0][0]
        best = None
        for net in spec.nets:
            if not any(i == pi for i, _g, _d in net.terms):
                continue
            for i, g, _d in net.terms:
                if i == pi or at.get(i) is None:     # another port: no body to face
                    continue
                for dx, dy in spec.insts[i].shapes[0][1][g]:
                    t = (at[i][0] + dx, at[i][1] + dy)
                    d = abs(t[0] - cur[0]) + abs(t[1] - cur[1])
                    if best is None or (d, t) < best:
                        best = (d, t)
        lo, hi = (box[0], box[2]) if side in "ns" else (box[1], box[3])
        if best is None:
            k = cur[0] if side in "ns" else cur[1]
        else:
            k = best[1][0] if side in "ns" else best[1][1]
        want[pi] = (side, max(lo, min(hi, k)), cur[0] if side in "ns" else cur[1])
    out = {}
    for side in "nesw":
        lo, hi = (box[0], box[2]) if side in "ns" else (box[1], box[3])
        on = sorted((v[2], pi, v[1]) for pi, v in want.items() if v[0] == side)
        ks, last = [], lo - 2
        for _old, pi, k in on:
            k = max(k, last + 2)
            ks.append([pi, k])
            last = k
        over = (ks[-1][1] - hi) if ks else 0
        if over > 0:                     # pushed past the far end: slide them back
            nxt = hi + 2
            for e in reversed(ks):
                e[1] = min(e[1], nxt - 2)
                nxt = e[1]
        taken = set()
        for pi, k in ks:
            k = max(lo, k)
            for d in range(hi - lo + 1):         # off a body's tile, nearest first
                hit = [kk for kk in (k + d, k - d) if lo <= kk <= hi
                       and _port_tile(side, kk, box) not in occupied
                       and _port_tile(side, kk, box) not in taken]
                if hit:
                    k = hit[0]
                    break
            taken.add(_port_tile(side, k, box))
            out[pi] = _port_tile(side, k, box)
    return out


def _reach_all(res, c):
    return not res.unreached and all(res.at[i] is not None for i in range(len(c.bodies)))


def _state(c):
    """A copy of what a squeeze changes: the bodies' and ports' spec instances, the box, the
    frame and the shifts."""
    return ([(si.at, si.shapes) for si in c.spec.insts], c.spec.box, c.box, list(c.shift))


def _restore_state(c, st):
    insts, sbox, box, shift = st
    for si, (at, shapes) in zip(c.spec.insts, insts):
        si.at, si.shapes = at, shapes
    c.spec.box, c.box, c.shift = sbox, box, list(shift)


def _set_ports(c, tiles):
    for pi, _key, _side in c.ports:
        c.spec.insts[pi].shapes = [([], [[tiles[pi]]])] * 4


def _boxes(spec, i, at):
    """The footprint box of body ``i`` at ``at``: its first and last cells."""
    tiles = spec.insts[i].shapes[0][0]
    return (at[0] + min(t[0] for t in tiles), at[1] + min(t[1] for t in tiles),
            at[0] + max(t[0] for t in tiles), at[1] + max(t[1] for t in tiles))


def _push_axis(boxes, lo, hi, gap, axis):
    """1-D compaction along ``axis`` (0: x, 1: y) of the boxes (first and last cells) into the
    cells ``lo`` to ``hi``: a box past an end is pushed in, and pushes the boxes it meets on the
    way (those within ``gap`` across the axis that stood clear of it along it), keeping ``gap``
    free cells between. -> the shift per box, or None when the pushes from the two ends
    collide."""
    n = len(boxes)
    a0, a1 = (0, 2) if axis == 0 else (1, 3)
    c0, c1 = (1, 3) if axis == 0 else (0, 2)
    cross = [[j for j in range(n) if j != i and boxes[i][c0] <= boxes[j][c1] + gap
              and boxes[j][c0] <= boxes[i][c1] + gap] for i in range(n)]
    pos = [b[a0] for b in boxes]
    size = [b[a1] - b[a0] + 1 for b in boxes]          # cells along the axis
    before = [[j for j in cross[i] if boxes[j][a1] + gap < boxes[i][a0]] for i in range(n)]
    after = [[j for j in cross[i] if boxes[i][a1] + gap < boxes[j][a0]] for i in range(n)]
    for i in sorted(range(n), key=lambda k: pos[k]):
        need = max([lo] + [pos[j] + size[j] + gap for j in before[i]])
        if pos[i] < need:
            pos[i] = need
    for i in sorted(range(n), key=lambda k: -(pos[k] + size[k])):
        last = min([hi] + [pos[j] - gap - 1 for j in after[i]])
        if pos[i] + size[i] - 1 > last:
            pos[i] = last - size[i] + 1
    for i in range(n):
        if pos[i] < lo or pos[i] + size[i] - 1 > hi:
            return None
        if any(pos[j] + size[j] + gap > pos[i] for j in before[i]):
            return None
    return [pos[i] - boxes[i][a0] for i in range(n)]


def _push(spec, nb, here, ax, ay, box, m, gap):
    """The bodies at ``here`` pushed into the frame ``box`` along each axis that shrank (by
    ``ax`` or ``ay`` at each end; ``_push_axis``), ``m`` cells off the edge. -> the new positions
    or None."""
    at = [(x, y, 0) for x, y, _r in here]
    for axis, s in enumerate((ax, ay)):
        if not s:
            continue
        boxes = [_boxes(spec, i, at[i]) for i in range(nb)]
        lo, hi = (box[0], box[2]) if axis == 0 else (box[1], box[3])
        shift = _push_axis(boxes, lo + m, hi - m, gap, axis)
        if shift is None:
            return None
        at = [(a[0] + shift[i], a[1], 0) if axis == 0 else (a[0], a[1] + shift[i], 0)
              for i, a in enumerate(at)]
    return at


def _cut(spec, nb, here, box, m):
    """The bodies at ``here`` in the frame ``box``; one no longer inside the margin is taken off
    (None): the next squeeze places it again where it fits nearest its partners (the layout's
    start)."""
    at = []
    for i, (x, y, _r) in enumerate(here):
        tiles, groups = spec.insts[i].shapes[0]
        pts = list(tiles) + [t for g in groups for t in g]
        inside = all(box[0] + m <= x + dx <= box[2] - m and box[1] + m <= y + dy <= box[3] - m
                     for dx, dy in pts)
        at.append((x, y, 0) if inside else None)
    return at


def _valid(spec, nb):
    """Every body stands where the layout's rules let it (``layout._State.fits``: on free cells
    of the box, the gap kept, every belt end usable)."""
    ks = layout.kernel_spec(spec)
    st = layout._State(ks)
    for i, si in enumerate(ks.insts):
        if si.at is not None:
            st.put(i, si.at)
    return all(ks.insts[i].at is not None and st.fits(i, ks.insts[i].at) for i in range(nb))


def squeeze(c, cp=None):
    """Shrink ``c``'s frame round its bodies, squeeze by squeeze (the module docstring); ``c`` is
    left at the last squeeze where every body fits and every net reaches its consumers. ->
    the report lines.

    A squeeze places with the pull and makes the box round the bodies (plus the margin) the
    frame. When that takes less than ``min_gain`` (a body held at the edge by its port's belt),
    the next squeeze is **forced**: the frame shrinks by a twenty-fifth of each side (two tiles at
    least) at each end, both axes, else the height alone, else the width alone, and the bodies
    are pushed in along it (``_push_axis``: a body past the margin pushes what it meets, the gap
    kept), else (both axes) the bodies the frame no longer holds taken off and placed again
    nearest their partners (``_cut``), the ports sliding in with the edge; the first of the four
    where every body still stands by the layout's rules (``_valid``; a cut is judged by the
    squeeze that places it) is the next frame. A squeeze where a body fits
    nowhere or a net is unreached goes back to the frame before and stops."""
    cp = cp or CParams()
    spec = c.spec
    nb = len(c.bodies)
    out = []
    box = tuple(c.box)
    good = _state(c)
    forced = None                 # (the frame before it) while a forced squeeze is pending
    for r in range(cp.rounds):
        spec.params = Params(sweeps=cp.sweeps, steps=tuple(cp.steps), pull=cp.pull, gap=cp.gap)
        t0 = time.perf_counter()
        res = layout.place(spec)
        took = time.perf_counter() - t0
        if not _reach_all(res, c):
            nofit = sum(1 for i in range(nb) if res.at[i] is None)
            unreached = len({n for n, _t in res.unreached})
            _restore_state(c, good)
            out.append(f"squeeze {r + 1}: {nofit} bodies fit nowhere, {unreached} nets unreached "
                       f"in {_bt(box)}: back to {_bt(c.box)}, stop")
            forced = None
            break
        xs, ys = [], []
        for i in range(nb):
            x, y, _rot = res.at[i]
            tiles, groups = spec.insts[i].shapes[0]
            for dx, dy in tiles:
                xs.append(x + dx)
                ys.append(y + dy)
            for g in groups:
                for dx, dy in g:
                    xs.append(x + dx)
                    ys.append(y + dy)
        m = cp.margin
        nbox = (max(box[0], min(xs) - m), max(box[1], min(ys) - m),
                min(box[2], max(xs) + m), min(box[3], max(ys) + m))
        nw, nh = cells.box_size(nbox)
        belts = sum(max(0, v) for v in res.after) // layout.MILLI
        ref = forced or box
        rw, rh = cells.box_size(ref)
        gain = 1000 - (nw * nh * 1000) // max(1, rw * rh)
        out.append(f"squeeze {r + 1}: frame {_bt(ref)} -> {_bt(nbox)} ({gain / 10:.1f}% less"
                   f"{', forced' if forced else ''}), estimated belts {belts}, {res.sweeps} sweeps, "
                   f"{took:.1f} s")
        forced = None
        for i in range(nb):
            x, y, _rot = res.at[i]
            spec.insts[i].at = (x, y, 0)
            ox, oy = c.bodies[i].origin
            c.shift[i] = (x - ox, y - oy)
        _set_ports(c, _place_ports(c, {i: spec.insts[i].at for i in range(nb)}, nbox))
        spec.box, spec.blocked = nbox, []
        box = nbox
        c.box = box
        good = _state(c)
        if gain >= cp.min_gain or r + 1 >= cp.rounds:
            continue
        # forced: a twenty-fifth of a side off each end, the bodies pushed in along that axis
        w, h = cells.box_size(box)
        sx, sy = max(2, w // 25), max(2, h // 25)
        here = [spec.insts[i].at for i in range(nb)]
        ports_here = [spec.insts[pi].shapes for pi, _k, _s in c.ports]
        got = None
        for ax, ay, cut in ((sx, sy, False), (0, sy, False), (sx, 0, False), (sx, sy, True)):
            fbox = (box[0] + ax, box[1] + ay, box[2] - ax, box[3] - ay)
            fw, fh = cells.box_size(fbox)
            if fw <= 2 * m or fh <= 2 * m:
                continue
            at = _cut(spec, nb, here, fbox, m) if cut else \
                _push(spec, nb, here, ax, ay, fbox, m, cp.gap)
            if at is None:
                continue
            for i in range(nb):
                spec.insts[i].at = at[i]
            _set_ports(c, _place_ports(c, {i: at[i] for i in range(nb)}, fbox))
            spec.box = fbox
            if cut or _valid(spec, nb):     # a cut is judged by the squeeze that places it
                got = fbox
                break
            for i in range(nb):
                spec.insts[i].at = here[i]
            for (pi, _k, _s), sh in zip(c.ports, ports_here):
                spec.insts[pi].shapes = sh
            spec.box = box
        if got is None:
            out.append("  no frame a twenty-fifth smaller holds the bodies pushed in: stop")
            break
        forced = box
        box = got
    if forced:                    # the rounds ran out on a forced frame no squeeze placed
        _restore_state(c, good)
    c.log.extend(out)
    return out


def _bt(b):
    """A box as the source writes it: ``(x0,y0) (x1,y1)``."""
    return f"({b[0]},{b[1]}) ({b[2]},{b[3]})"


# -- writing it back ------------------------------------------------------------------------------
_BOX = re.compile(r"\bbox\s*\(\s*-?\d+\s*,\s*-?\d+\s*\)\s*\(\s*-?\d+\s*,\s*-?\d+\s*\)")
_PORTPOS = re.compile(r"@\(\s*-?\d+\s*,\s*-?\d+\s*,\s*([nesw][LR]?)\s*\)")


def write(c, flat, cat, path):
    """Write ``c`` into the source: the module line's ``box``, each port's position, each moved
    member's hint. -> (the file written, lines changed)."""
    src = layout._module_file(path, c.module) or os.path.abspath(path)
    with open(src, encoding="utf-8") as fh:
        lines = fh.read().splitlines(keepends=True)
    changed = 0
    mline = next((k for k, ln in enumerate(lines)
                  if re.match(rf"\s*module\s+{re.escape(c.module)}\b", ln)), None)
    if mline is None:
        raise ValueError(f"no module {c.module} in {src}")
    x0, y0, x1, y1 = c.box
    new = _BOX.sub(f"box {_bt(c.box)}", lines[mline], count=1)
    if new != lines[mline]:
        lines[mline] = new
        changed += 1
    # the module's body: up to the closing brace at the line's indent
    end = next((k for k in range(mline + 1, len(lines)) if lines[k].startswith("}")), len(lines))
    for pi, key, side in c.ports:
        name = key.rsplit(".", 1)[-1].rsplit("/", 1)[-1]
        t = c.spec.insts[pi].shapes[0][1][0][0]
        k = t[0] if side in "ns" else t[1]
        for j in range(mline + 1, end):
            if re.match(rf"\s*port\s+{re.escape(name)}\s*:", lines[j]):
                code, hash_, comment = lines[j].partition("#")
                cx, cy = {"n": (k, y0), "s": (k, y1), "w": (x0, k), "e": (x1, k)}[side]
                code2 = _PORTPOS.sub(lambda mm: f"@({cx}, {cy}, {mm.group(1)})", code, count=1)
                if code2 != code:
                    lines[j] = code2 + hash_ + comment
                    changed += 1
                break
    spec = c.built.spec
    for b, body in enumerate(c.bodies):
        dx, dy = c.shift[b]
        if not dx and not dy:
            continue
        for i in body.members:
            p = c.built.paths[i]
            inst = flat.insts[p]
            x, y, rot = spec.insts[i].at
            ln = inst.line
            if not 0 < ln <= len(lines):
                continue
            lines[ln - 1] = layout.hint_line(lines[ln - 1],
                                             layout.spec_hint(flat, cat, p, (x + dx, y + dy, rot)))
            changed += 1
    with open(src, "w", encoding="utf-8", newline="") as fh:
        fh.write("".join(lines))
    return src, changed


# -- the file -------------------------------------------------------------------------------------
def sealed_modules(flat):
    """The module types of the top level's sealed instances that hold placed instances of their
    own (what a squeeze can move), in source order, each once."""
    seen = []
    for inst in flat.scopes.get("", {}).values():
        if inst.module is None or inst.box is None or inst.module in seen:
            continue
        if "patch" in inst.hints:
            continue
        kids = flat.scopes.get(inst.path, {})
        # bodies to move: two placed children at least, one of them a module (a column, a
        # stack); an oil field's or a shore's machines stand where the ground has them
        if sum(1 for k in kids.values() if "at" in k.hints) >= 2 \
                and any(k.module is not None for k in kids.values()):
            seen.append(inst.module)
    return seen


def _head(c, cp):
    return (f"compact {c.module}: {len(c.bodies)} bodies from "
            f"{sum(len(b.members) for b in c.bodies)} instances, {len(c.ports)} ports, "
            f"{len(c.spec.nets)} nets; frame {_bt(c.box)}; pull {cp.pull}, "
            f"gap {cp.gap}, margin {cp.margin}")


def module_flat(path, module, cat):
    """``module`` elaborated alone: a one-line design beside the file that declares it
    (``import M from "file.fk"`` and ``m = M @(0, 0)``), so a squeeze reads one module's inside
    and not the whole world; the design file is removed again. -> the Flat."""
    from .elaborate import elaborate_file
    src = layout._module_file(path, module)
    if src is None:
        raise ValueError(f"no module {module} in {path} or its imports")
    folder = os.path.dirname(src)
    tmp = os.path.join(folder, f"_compact_{module}.fk")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f'import {module} from "{os.path.basename(src)}"\nm = {module} @(0, 0)\n')
    try:
        return elaborate_file(tmp, cat)
    finally:
        os.remove(tmp)


def _squeeze_one(path, module, cpd):
    """A worker's squeeze of one module, elaborated alone (``module_flat``): -> (the squeeze
    lines, box, shifts, {port spec index: tile})."""
    from .catalog import Catalog
    cp = CParams(**cpd)
    cat = Catalog.load()
    c = compaction(module_flat(path, module, cat), cat, module, cp)
    lines = squeeze(c, cp)
    tiles = {pi: c.spec.insts[pi].shapes[0][1][0][0] for pi, _k, _s in c.ports}
    return lines, c.box, list(c.shift), tiles


def compact_file(path, cat, modules=None, cp=None, write_=False, log=print, jobs=1):
    """Squeeze each module of ``modules`` (default ``sealed_modules`` of the design at ``path``),
    each elaborated alone (``module_flat``); with ``write_`` the results go into the source;
    ``jobs`` > 1 squeezes that many modules at once, each in a process of its own (the squeeze
    is the same). -> {module: (old box, new box)}."""
    from .elaborate import elaborate_file
    cp = cp or CParams()
    mods = list(modules or sealed_modules(elaborate_file(path, cat)))
    done = {}
    if jobs > 1 and len(mods) > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=min(jobs, len(mods))) as ex:
            futs = {m: ex.submit(_squeeze_one, os.path.abspath(path), m, dict(cp.__dict__))
                    for m in mods}
            for m, f in futs.items():
                try:
                    done[m] = f.result()
                except Exception as exc:          # one module's failure is its line, not the run's
                    done[m] = exc
    got = {}
    for mod in mods:
        try:
            flat = module_flat(path, mod, cat)
            c = compaction(flat, cat, mod, cp)
        except ValueError as exc:
            log(f"compact {mod}: {exc}")
            continue
        old = c.box
        log(_head(c, cp))
        if isinstance(done.get(mod), Exception):
            log(f"  failed: {type(done[mod]).__name__}: {done[mod]}")
            continue
        if mod in done:
            lines, box, shift, tiles = done[mod]
            c.box, c.shift = tuple(box), [tuple(s) for s in shift]
            for pi, t in tiles.items():
                c.spec.insts[pi] = SpecInst(c.spec.insts[pi].name, [([], [[tuple(t)]])] * 4,
                                            (0, 0, 0), False)
        else:
            lines = squeeze(c, cp)
        for line in lines:
            log(f"  {line}")
        got[mod] = (old, c.box)
        if write_ and c.box != old:
            src, n = write(c, flat, cat, path)
            log(f"  wrote {n} lines into {os.path.basename(src)}: box {_bt(c.box)}")
    return got


# -- measuring a build ----------------------------------------------------------------------------
_COUNT = {"belts": ("transport-belt", "underground-belt", "splitter"),
          "poles": ("medium-electric-pole", "small-electric-pole", "big-electric-pole",
                    "substation"),
          "beacons": ("beacon",), "roboports": ("roboport",)}


def _centre2(cat, lay, e):
    """An entity's centre in doubled integers: a rail's is its cell's corner (its position), a
    prototype the catalog lacks reads as one cell."""
    cell, d = lay.xy(e), lay.dir(e)
    if cat.has_entity(e.name) and cat.is_rail(e.name):
        return 2 * cell[0], 2 * cell[1]
    size = cat.size(e.name) if cat.has_entity(e.name) else (1, 1)
    return cells.centre2(cell, size, d)


def measure(fkp_path, report_checks=None, timings=None):
    """The numbers of a built layout: entities, belts (every belt, underground end and splitter),
    poles, beacons, roboports, used tiles (entity footprints), the box round the top level's
    module instances that are not pinned on ore; and from the build's ``report_checks.txt`` the
    unrouted nets, from ``timings.txt`` the route step's seconds."""
    from . import fkp
    from .catalog import Catalog
    lay = fkp.load(fkp_path)
    cat = Catalog.load()
    out = {"entities": 0, "belts": 0, "poles": 0, "beacons": 0, "roboports": 0}
    used = set()
    for e in lay.entities.values():
        out["entities"] += 1
        for key, names in _COUNT.items():
            if e.name.endswith(names):
                out[key] += 1
        try:
            used |= lay.cells(cat, e)
        except Exception:            # a prototype the catalog lacks: its origin cell
            used.add(lay.xy(e))
    out["used_tiles"] = len(used)
    box = None
    by_top = {}
    for e in lay.entities.values():
        by_top.setdefault(e.key.split("/", 1)[0], []).append(e)
    for p, inst in lay.insts.items():
        if "/" in p or inst.kind in ("Mine", "OilField", "Shore"):
            continue
        ents = by_top.get(p, [])
        if not ents:
            continue
        # the span of the entities' centres, in doubled integers (``cells.centre2``)
        twice = [_centre2(cat, lay, e) for e in ents]
        xs = [c[0] for c in twice]
        ys = [c[1] for c in twice]
        b = (min(xs), min(ys), max(xs), max(ys))
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                     max(box[2], b[2]), max(box[3], b[3]))
    if box is not None:
        out["module_box"] = f"{(box[2] - box[0]) // 2 + 1}x{(box[3] - box[1]) // 2 + 1}"  # scan: doubled
    if report_checks and os.path.exists(report_checks):
        with open(report_checks, encoding="utf-8") as fh:
            text = fh.read()
        m = re.search(r"(\d+) nets: (\d+) connected, (\d+) open, (\d+) unrouted", text)
        if m:
            out["nets"], out["open"], out["unrouted"] = int(m.group(1)), int(m.group(3)), \
                int(m.group(4))
    if timings and os.path.exists(timings):
        with open(timings, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r"route\s+line\s+\d+\s+([\d.]+) s", line)
                if m:
                    out["route_s"] = float(m.group(1))
    return out


# -- the loop with the build ----------------------------------------------------------------------
def _sources(folder):
    return sorted(f for f in os.listdir(folder) if f.endswith(".fk"))


def _snapshot(folder, dest, extra=()):
    os.makedirs(dest, exist_ok=True)
    for f in _sources(folder) + [f for f in extra if os.path.exists(os.path.join(folder, f))]:
        shutil.copy2(os.path.join(folder, f), os.path.join(dest, f))


def _restore(src, folder):
    for f in os.listdir(src):
        if f.endswith(".fk"):
            shutil.copy2(os.path.join(src, f), os.path.join(folder, f))


def unplace(path, cat, modules):
    """Take the ``@(x, y)`` hint off every top-level instance of ``modules`` in the file at
    ``path`` (what the squeeze changed): the world placer places them again; everything else
    (what stands on ore, a shore, an oil field placed by hand) keeps its hint. -> the instances."""
    from .elaborate import elaborate_file
    flat = elaborate_file(path, cat)
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines(keepends=True)
    done = []
    for inst in flat.scopes.get("", {}).values():
        if inst.module in modules and "at" in inst.hints and "patch" not in inst.hints:
            k = inst.line - 1
            if 0 <= k < len(lines):
                new = layout._HINT.sub("", lines[k], count=1)
                if new != lines[k]:
                    lines[k] = new
                    done.append(inst.path)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("".join(lines))
    return done


def world(path, cat, modules=None, log=print):
    """Re-place the top level's sealed modules of ``modules`` (default ``sealed_modules``) round
    what is pinned: their hints taken off (``unplace``), then the territory placer (``fk layout
    FILE --write``) places them. -> exit code."""
    from .elaborate import elaborate_file
    if modules is None:
        modules = sealed_modules(elaborate_file(path, cat))
    gone = unplace(path, cat, set(modules))
    log(f"world: {len(gone)} instances to place again: {', '.join(gone)}")
    flat = elaborate_file(path, cat)
    lines, code = layout.layout_file(path, flat, cat, None, False, True)
    for line in lines:
        log(f"  {line}")
    return code


#: the build of one module alone on paper (``alone_build``): the flower's own steps, no terrain
ALONE_SCRIPT = '''"""nauvis.build.py (fkcore.compact): one module alone on paper."""
import sys

from fkcore.build import *  # noqa: F403 - the steps


def build(game):
    d = read_surface(game, "nauvis",
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "none")
    d = elaborate(d)
    d = size(d)
    d = report_rates(d)
    d = place(d)
    d = route(d, only="stale", effort="high", hand="any", ug=["yellow", "red", "blue"])
    d = hands(d, "maximize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = tier(d, "maximize", every=True, allow=["yellow", "red", "blue"])
    d = cover_power(d, pole="any")
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


if __name__ == "__main__":
    build(sys.argv[1])
'''


def alone_build(path, module, dest, script=ALONE_SCRIPT):
    """Build sealed module ``module`` alone on paper, the level below the world (each level
    clean alone before composing): a folder ``dest`` with the design's sources, a one-line
    design (``m = M`` placed so its box starts at (1, 1), on a plot a tile bigger round it), its
    surface file and ``script``;
    the build runs there in a process of its own. -> {"unrouted", "open", "route_s", "build_s",
    "exit", "levels"} read from its ``out``."""
    from .elaborate import elaborate_file
    from .catalog import Catalog
    src = layout._module_file(path, module)
    folder = os.path.dirname(src)
    if os.path.isdir(dest):
        shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest, exist_ok=True)
    for f in _sources(folder):
        if not f.startswith("_compact_"):
            shutil.copy2(os.path.join(folder, f), os.path.join(dest, f))
    for f in os.listdir(folder):              # what the sources read beside them (kits, drills)
        if f.endswith(".json") and not f.endswith(".terrain.json"):
            shutil.copy2(os.path.join(folder, f), os.path.join(dest, f))
    name = "alone"
    design = os.path.join(dest, name + ".fk")
    with open(design, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f'import {module} from "{os.path.basename(src)}"\nm = {module} @(0, 0)\n')
    x0, y0, x1, y1 = elaborate_file(design, Catalog.load()).insts["m"].box
    w, h = x1 - x0 + 1, y1 - y0 + 1
    with open(design, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f'import {module} from "{os.path.basename(src)}"\n'
                 f'm = {module} @({1 - x0}, {1 - y0})\n')
    with open(os.path.join(dest, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {name} = {name} origin 0,0 rot 0 box 0,0 "
                 f"{int(w) + 1},{int(h) + 1}\n")
    with open(os.path.join(dest, "nauvis.build.py"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(script)
    outd = os.path.join(dest, "out")
    for _ in range(2):     # once more on an error before the report (a file lock on Windows)
        code, secs = build(dest, "nauvis.build.py", os.path.join(dest, "build.log"))
        if code == 0 or os.path.exists(os.path.join(outd, "report_checks.txt")):
            break
        shutil.rmtree(outd, ignore_errors=True)
    got = {"exit": code, "build_s": round(secs)}  # scan: seconds
    rc = os.path.join(outd, "report_checks.txt")
    if os.path.exists(rc):
        with open(rc, encoding="utf-8") as fh:
            m = re.search(r"(\d+) nets: (\d+) connected, (\d+) open, (\d+) unrouted", fh.read())
        if m:
            got["open"], got["unrouted"] = int(m.group(3)), int(m.group(4))
    tm = os.path.join(outd, "timings.txt")
    if os.path.exists(tm):
        with open(tm, encoding="utf-8") as fh:
            for line in fh:
                mm = re.match(r"route\s+line\s+\d+\s+([\d.]+) s", line)
                if mm:
                    got["route_s"] = float(mm.group(1))
    got["levels"] = route_levels(os.path.join(outd, "route.txt"))
    return got


def alone_gate(path, modules, root, log=print):
    """Each of ``modules`` built alone (``alone_build``) in ``root/<module>``, one after another
    (memory): the gate before the world, a module that does not route alone never goes in.
    -> {module: alone_build's numbers}."""
    out = {}
    for m in modules:
        got = alone_build(path, m, os.path.join(root, m))
        out[m] = got
        log(f"  {m} alone: exit {got.get('exit')}, {got.get('unrouted', '?')} unrouted, "
            f"{got.get('open', '?')} open, route {got.get('route_s', '?')} s")
    return out


def build(folder, script, log_path=None, env=None):
    """``fk build SCRIPT`` in ``folder`` (a subprocess, this Python and PYTHONPATH). ->
    (exit code, seconds)."""
    t0 = time.time()
    cmd = [sys.executable, "-u", "-m", "fkcore", "build", script]   # -u: the log as it goes
    env = dict(env or os.environ)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # this fkcore, any cwd
    env["PYTHONPATH"] = os.pathsep.join([here] + [p for p in [env.get("PYTHONPATH")] if p])
    with open(log_path or os.devnull, "w", encoding="utf-8") as fh:
        code = subprocess.call(cmd, cwd=folder, stdout=fh, stderr=subprocess.STDOUT, env=env)
    return code, time.time() - t0


def schedule(cp, rounds):
    """The loop's rounds, loose to tight: [{pull, gap, margin}]: the first a tile looser than
    ``cp`` (gap and margin), then ``cp``, then a margin a tile tighter each round (one at least);
    the pull doubles every round."""
    out = []
    for k in range(rounds):
        if k == 0:
            gap, margin = cp.gap + 1, cp.margin + 1
        else:
            gap, margin = cp.gap, max(1, cp.margin - (k - 1))
        out.append({"pull": cp.pull * (2 ** k), "gap": gap, "margin": margin})
    return out


_LEVEL = re.compile(r"^\s*level\s+(?:(\S+) \((\w+)\)|the top level):\s+(\d+) nets searched, "
                    r"(\d+) failed")


def route_levels(route_txt):
    """{module type: nets failed} from the route step's ``level`` lines (``out/route.txt``), the
    top level under ''; {} when the file has none."""
    out = {}
    if not os.path.exists(route_txt):
        return out
    with open(route_txt, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = _LEVEL.match(line)
            if m:
                key = m.group(2) or ""
                out[key] = out.get(key, 0) + int(m.group(4))
    return out


def _save(state_path, state):
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)


def loop(path, cat, script, rounds=3, modules=None, cp=None, log=print):
    """The compaction loop with the build (the module docstring). A round squeezes every module
    not frozen and builds each alone: one that leaves a net unrouted alone goes back to the best
    round's file and is squeezed again with gap and margin a tile looser (its slack), frozen
    there past ``cp.max_slack``. Then the round re-places the world, builds and reads it. Every
    net routed: the round is the best. Else each module whose own level left a net unrouted (the
    route step's ``level`` lines) goes back to the best round's file, a tile looser next round,
    the others go on tightening; a failure only on the top level puts every file back and
    stops. -> the best round's number (0: the start) and every round's numbers."""
    from .elaborate import elaborate_file
    cp = cp or CParams()
    folder = os.path.dirname(os.path.abspath(path))
    name = os.path.splitext(os.path.basename(path))[0]
    root = os.path.join(folder, "compact")
    os.makedirs(root, exist_ok=True)
    state_path = os.path.join(root, "state.json")
    state = {"rounds": [], "frozen": []}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as fh:
            state = json.load(fh)
    fkp_path = os.path.join(folder, name + ".fkp")
    outd = os.path.join(folder, "out")

    def numbers():
        if not os.path.exists(fkp_path):
            return {}
        return measure(fkp_path, os.path.join(outd, "report_checks.txt"),
                       os.path.join(outd, "timings.txt"))

    if not state["rounds"]:
        _snapshot(folder, os.path.join(root, "r0"), [name + ".fkp"])
        nums = numbers()
        state["rounds"].append({"round": 0, "pull": 0, "numbers": nums, "ok": True})
        state["best"] = 0
        _snapshot(folder, os.path.join(root, "best"), [name + ".fkp"])
        log(f"round 0 (the start): {json.dumps(nums)}")
        _save(state_path, state)
    every = list(modules or sealed_modules(elaborate_file(path, cat)))
    files = {m: os.path.basename(layout._module_file(path, m) or "") for m in every}
    for level in schedule(cp, rounds):
        k = len(state["rounds"])
        rcp = CParams(**{**cp.__dict__, **level})
        slack = state.setdefault("slack", {})
        best = os.path.join(root, "best")
        active = [m for m in every if m not in state["frozen"]]
        log(f"round {k}: pull {rcp.pull}, gap {rcp.gap}, margin {rcp.margin}; squeezing "
            f"{', '.join(active) or 'nothing'}" + (f"; frozen {', '.join(state['frozen'])}"
                                                   if state["frozen"] else "")
            + (f"; slack {json.dumps(slack)}" if slack else ""))
        todo, tries = list(active), 0
        while todo:
            by = {}
            for m in todo:
                by.setdefault(slack.get(m, 0), []).append(m)
            for s, ms in sorted(by.items()):
                scp = CParams(**{**rcp.__dict__, "gap": rcp.gap + s, "margin": rcp.margin + s})
                compact_file(path, cat, ms, scp, True, log=lambda t: log("  " + t), jobs=scp.jobs)
            tag = f"{k}" + (f"-{tries}" if tries else "")
            gate = alone_gate(path, todo, os.path.join(root, f"alone-r{tag}"), log=log)
            state.setdefault("alone", {})[tag] = gate
            again = []
            for m, got in gate.items():
                if not (got.get("exit") or got.get("unrouted", 1) or got.get("open", 1)):
                    continue
                if files.get(m):          # the best round's file, squeezed again a tile looser
                    shutil.copy2(os.path.join(best, files[m]), os.path.join(folder, files[m]))
                slack[m] = slack.get(m, 0) + 1
                if slack[m] > cp.max_slack:
                    if m not in state["frozen"]:
                        state["frozen"].append(m)
                    log(f"  {m} alone: not routed: back to round {state['best']}'s file, frozen")
                else:
                    again.append(m)
                    log(f"  {m} alone: not routed: again from round {state['best']}'s file, "
                        f"gap and margin {slack[m]} looser")
            _save(state_path, state)
            todo, tries = again, tries + 1
        code = world(path, cat, every, log=lambda s: log("  " + s))
        if code:
            log(f"  the world placer failed ({code}): stop")
            break
        bcode, secs = build(folder, script, os.path.join(root, f"build-r{k}.log"))
        nums = numbers()
        nums["build_s"] = round(secs)  # scan: seconds
        levels = route_levels(os.path.join(outd, "route.txt"))
        ok = bcode == 0 and nums.get("unrouted", 1) == 0 and nums.get("open", 1) == 0
        _snapshot(folder, os.path.join(root, f"r{k}"), [name + ".fkp"])
        rec = {"round": k, **level, "numbers": nums, "ok": ok, "build_exit": bcode,
               "failed": {m: n for m, n in levels.items() if n}}
        state["rounds"].append(rec)
        log(f"round {k}: {'every net routed' if ok else 'NOT routed'}: {json.dumps(nums)}"
            + (f"; failed by level {json.dumps(rec['failed'])}" if rec["failed"] else ""))
        if ok:
            state["best"] = k
            _snapshot(folder, os.path.join(root, "best"), [name + ".fkp"])
            _save(state_path, state)
            continue
        bad = [m for m in every if levels.get(m)]
        best = os.path.join(root, "best")
        if not bad:
            _restore(best, folder)
            log(f"  restored round {state['best']}'s sources (the top level failed): stop")
            _save(state_path, state)
            break
        for m in bad:
            if files.get(m):
                shutil.copy2(os.path.join(best, files[m]), os.path.join(folder, files[m]))
            slack[m] = slack.get(m, 0) + 1
            if slack[m] > cp.max_slack and m not in state["frozen"]:
                state["frozen"].append(m)
        log(f"  {', '.join(bad)}: back to round {state['best']}'s file, a tile looser next "
            f"round (frozen past {cp.max_slack})")
        _save(state_path, state)
    return state.get("best", 0), state["rounds"]


def main(a, cat):
    """``fk compact FILE [MODULE ...] [--pull N] [--gap G] [--margin M] [--rounds R] [--write]
    [--world] [--build FKB --loop N]``."""
    cp = CParams(pull=a.pull, gap=a.gap, margin=a.margin, rounds=a.squeezes, jobs=a.jobs)
    if a.build:
        best, rounds = loop(a.file, cat, a.build, a.loop, a.modules or None, cp)
        print(f"compact: best round {best} of {len(rounds) - 1}")
        return 0
    compact_file(a.file, cat, a.modules or None, cp, a.write, jobs=cp.jobs)
    if a.world:
        if not a.write:
            print("compact: --world needs --write (it places what the squeeze wrote)")
            return 2
        return world(a.file, cat, a.modules or None)
    return 0
