"""fkcore.steiner: what the router's searches share: the ground, the prices, the kernel, ribbons.

Until router 5.0 this file was the tile-state tree router (v4's, copied from
C:\\fk-lead\\repo\\fkc\\steiner.py at d6018d3): ``grow`` (one A* from every point of a tree to
the nearest sink, then rip-up and re-route), its sinks (``FixedSink``, ``TapSink``, ``DropSink``),
its ``Tree`` and the Dreyfus-Wagner ``dw``. The finish (W16) took them out: every belt net is a
lane-state job (``fkcore.lanesearch``, built by ``fkcore.lanejob``), and nothing called the
tree search any more. What is left is what the lane search, the ribbons and the route share:

- ``Grid``: blocked tiles, the tiles a foreign belt points into, the hidden spans of foreign
  undergrounds per axis, and the soft prices of a negotiation round (``route._Bounded`` is the
  subclass every search gets).
- ``COSTS``: the default prices (``route --cost`` places its own over a copy,
  ``routesettings.RouteCtx.costs``); ``carry_on``; ``IMPROVE``, the reroute rounds of a tree.
- ``split_tiles`` and the plan entities ``_ent`` and ``_tap_ent``.
- the native kernel's door (``fkroute``): ``native_on``, ``_native_grid``, ``_kernel_version``,
  ``_UNSUPPORTED``. The kernel's lane leg is driven from ``lanesearch._leg``.
- ``ribbon`` (2.1, PLAN-2.1 "Bus routing: ribbons"): several belts routed as one path, side by
  side and in order. One A* over the ribbon's cross-sections, its footprint as wide as the
  ribbon: straight steps, bus turns (an n x n square, the inner belt turning first) and every
  belt under a crossing together. ``fkcore.ribbons`` turns the result into belts.

States are (x, y, heading, just_exited_underground), heading 0..3 = N E S W.

Pure, stdlib only.
"""
from __future__ import annotations

import heapq
import os
import time

from fk.facts import arms as armsmod
from fk.geom import cells as _cells

__all__ = ["Grid", "COSTS", "ribbon", "split_tiles"]

DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
INF = float("inf")
COSTS = {"belt": 1.0, "turn": 0.6, "ug": 6.0, "split": 3.0, "tap": 2.0, "long_tap": 2.5, "max_ug": 5,
         # 4.1 (Rory 11-23: inserters are carriers like belts, priced and rated in the search):
         # ``carry`` an inserter that carries the net from one hold tile to the next (a belt, or a
         # chest where that is cheaper: ``chest``), None: the search has no such move.
         # ``carry_rate`` what one of them passes, items/s; a move is placed ``ceil(flow / rate)``
         # wide, ``carry_max`` at most; ``carry_name`` the inserter placed
         # 5.2.1 (inserter moves): on by default, at the inserter's own price (``tap``: one
         # inserter item, wherever it stands); ``long_carry`` a long-handed one, which also hops
         # a leg over what lies between (a crossing in an underground pair's place), at 3 belts:
         # a hop places a hand and a belt in place of four belts, so on open ground it is never
         # cheaper at the default prices (``lanesearch.carry_open``), as a tunnel is not;
         # ``long_carry_rate`` / ``long_carry_name`` its rate and item (None: no long hand as a
         # carrier)
         # 5.2.1: no kind is named here. The kinds a carry may be are the compile's allowed
         # hands (``route.route_ctx``: ``carry_kinds`` ((name, items/s), ...) cheapest first,
         # ``long_carry_name`` only where the long hand is allowed); a search handed none places
         # no carry hand. No move of the lane search places a chest, so no chest kind either
         "carry": 2.0, "chest": 3.0, "carry_max": 6, "carry_kinds": (),
         "long_carry": 3.0, "long_carry_rate": 0.0, "long_carry_name": None}

def carry_on(costs=None):
    """True when the search may place carry inserters at these prices."""
    k = COSTS if costs is None else costs
    return k.get("carry") is not None


IMPROVE = 8      # a tree's rip-up and re-route rounds (``lanesearch.LaneJob.rounds``)


def _fdir(h):
    return h * 4


def _axis(h):
    return h % 2


# -- the ground ---------------------------------------------------------------------------------
class Grid:
    """Blocked tiles, plus the tiles a foreign belt points into (a belt there would get its items
    side-loaded) and the hidden spans of foreign undergrounds per axis (no same-axis tunnel may
    overlap one: fk.route has the same interleave rule in fkc.build._fix_ug_interleave).
    ``soft``: {tile: extra cost} a carrier pays there (empty but in a negotiated route: the
    tiles other nets hold this round; a belt, a hand or a splitter's half may stand on one,
    paying). ``ug_open``: the searches over this ground tunnel over open ground too
    (``route --cost``; the kernel's copy of the grid is told so). Both come from the route's
    settings (``routesettings.RouteCtx``, through ``route._Bounded``)."""

    soft = {}
    ug_open = False

    def __init__(self, blocked, fronts=(), spans=None, soft=None, ug_open=False):
        self.occ = set(blocked)
        self.fronts = set(fronts)
        self.spans = spans or {0: set(), 1: set()}
        if soft:
            self.soft = soft
        if ug_open:
            self.ug_open = True

    def blocked(self, t):
        return t in self.occ or t in self.fronts


# -- plan entities ------------------------------------------------------------------------------
def split_tiles(s, side):
    """The two tiles of a splitter cut in after state ``s`` (x, y, heading, ex): the tile ahead
    and the one beside it on ``side`` (1 right, 3 left of the heading)."""
    x, y, d, _ex = s
    n = (x + DX[d], y + DY[d])
    sh = (d + side) % 4
    return n, (n[0] + DX[sh], n[1] + DY[sh])


def split_cell(n, m, h):
    """The origin cell (G11) of a splitter over tiles ``n`` and ``m`` heading ``h`` (0..3): the
    one its other tile lies from as a north-facing splitter's west tile does, turned."""
    ox, oy = _cells.turn(-1, 0, h)
    n, m = tuple(n), tuple(m)
    if (n[0] + ox, n[1] + oy) == m:
        return n
    assert (m[0] + ox, m[1] + oy) == n, (n, m, h)
    return m


def plan_tile(p):
    """The tile under a plan entity's centre, as the router read it before cells: its cell, and
    for a splitter the one of its two tiles east or south of its middle line, whichever way it
    faces."""
    x, y = p["cell"]
    if "splitter" in p["name"]:
        ox, oy = _cells.turn(-1, 0, int(p.get("direction") or 0) // 4)
        return (max(x, x + ox), max(y, y + oy))
    return (x, y)


def plan_centre(cat, p):
    """A plan entity's game centre, as the router keyed it before cells."""
    return cat.centre_of(p["name"], p["cell"], int(p.get("direction") or 0))


def _tap_ent(name, q, direction, arm, link):
    """A tap's plan entity; with its own vectors (3.0), ``pick``/``drop`` where they are not its
    direction's own (``fkcore.arms.canon``), and it faces its pickup."""
    e = {"name": name, "cell": (q[0], q[1]), "direction": direction, "role": "ins",
         "link": link}
    if arm:
        e["direction"] = armsmod.heading(arm[0])
        e.update(armsmod.canon(name, e["direction"], arm[0], arm[1]))
    return e


def _ent(name, x, y, h, net, ug=None):
    e = {"name": name, "cell": (x, y), "direction": _fdir(h), "role": "spine", "net": net}
    if ug:
        e["belt_to_ground_type"] = ug
    return e


# -- the native kernel (optional) ---------------------------------------------------------------
# ``fkroute`` (v5/native/fkroute, Rust) runs the lane leg (``lanesearch._leg``) step for step with
# the same tie-breaks as the Python leg, so it returns the same path, and the walks
# (``route._walk``). Without it, or with FK_NATIVE=0, the Python searches run.
try:
    from . import fkroute as _native
except ImportError:          # stdlib only: the native kernel is a speed-up, never a dependency
    _native = None
#: the fkroute the import found, whatever its version (``_native`` drops one too old to drive):
#: lanesearch names it when it is not the kernel its leg is written for
_found = _native

#: the kernel this module drives: an older fkroute (no physics table) is left alone and the
#: Python search runs, as without one
_NATIVE_NEEDS = (0, 4)


#: 4.0.17: the kernel whose NativeGrid takes ``ug_open`` (route --cost's open-ground tunnels)
_UG_OPEN_NEEDS = (0, 5, 2)
#: the kernel whose grid takes what a tunnel pays under another net's tunnel (the finish, W12)
_SOFT_SPANS_NEED = (0, 5, 7)


def _kernel_version(mod=None):
    """The kernel's version as a tuple of ints, (0,) when unreadable."""
    try:
        return tuple(int(x) for x in str(getattr(mod or _native, "__version__", "0")).split("."))
    except ValueError:
        return (0,)


def _kernel_fits(mod):
    try:
        v = tuple(int(x) for x in str(getattr(mod, "__version__", "0")).split(".")[:2])
    except ValueError:
        return False
    return v >= _NATIVE_NEEDS and hasattr(mod, "physics")


if _native is not None and not _kernel_fits(_native):
    _native = None
if _native is not None:
    # PLAN-4.0 K1: the lane physics reaches the kernel as data, once; nothing in Rust states a
    # lane rule (the carriers' fed verdicts stay Grid.lane_ok's tile_mask bits)
    from fk.physics import lanephys as _lanephys
    _native.physics(_lanephys.table())

_UNSUPPORTED = object()


def native_on():
    """True when the searches run in fkroute (installed, and FK_NATIVE is not 0)."""
    return _native is not None and os.environ.get("FK_NATIVE", "1") != "0"


def _native_grid(grid, costs=None):
    """The grid's fkroute.NativeGrid, built once and cached on it; None for a Grid subclass whose
    blocked() the kernel does not know. ``costs``: the prices of the search that asks (their
    ``ug_open`` is the kernel grid's); none (a walk): the grid's own ``ug_open``."""
    blocked_fn = type(grid).blocked
    if blocked_fn is Grid.blocked:
        box = None
    elif getattr(blocked_fn, "native_bounded", False):    # route._Bounded.blocked: box + occ
        box = tuple(grid.box)
    else:
        return None
    sp = grid.spans
    soft = getattr(grid, "soft", None) or {}
    # 4.0.17: route --cost's open-ground tunnels
    ug_open = bool(costs.get("ug_open") if costs is not None else getattr(grid, "ug_open", False))
    if ug_open and _kernel_version() < _UG_OPEN_NEEDS:
        return None                          # an older kernel: the Python search runs
    # (kernel 0.5.7, the finish's W12) what a tunnel pays under another net's (``Soft.spans``)
    sspans = getattr(soft, "spans", None)
    if sspans is not None and not (sspans[0] or sspans[1]):
        sspans = None
    if sspans is not None and _kernel_version() < _SOFT_SPANS_NEED:
        return None                          # an older kernel: the Python search runs
    key = (box, id(grid.occ), len(grid.occ), id(grid.fronts), len(grid.fronts), len(sp[0]), len(sp[1]),
           id(soft), len(soft), ug_open,
           None if sspans is None else (len(sspans[0]), len(sspans[1])))
    got = grid.__dict__.get("_native")
    if got is not None and got[0] == key:
        return got[1]
    tiles = grid.occ if box is not None else grid.occ | grid.fronts
    ng = _native.NativeGrid(list(tiles), list(sp[0]), list(sp[1]), box,
                            [(t, float(c)) for t, c in soft.items()],
                            **({"ug_open": True} if ug_open else {}),    # 0.5.1 takes no ug_open
                            **({"soft_span0": [(t, float(c)) for t, c in sspans[0].items()],
                                "soft_span1": [(t, float(c)) for t, c in sspans[1].items()]}
                               if sspans is not None else {}))
    grid.__dict__["_native"] = (key, ng)
    return ng


# -- ribbons: several belts as one path (2.1) ------------------------------------------------------
#: A ribbon of n belts is searched by its cross-section: n tiles side by side across its heading,
#: belt k on the k-th tile to the right of belt 0 (looking along the heading), all pointing ahead.
#: A state is (x, y, h, exits, live): belt 0's tile, the heading, the belts whose tile there is an
#: underground exit, and the belts still in the ribbon (a bit each). Moves:
#:
#:   step   every live belt one tile ahead;
#:   turn   a bus turn: the n x n square ahead, each belt running on to its turning row and across;
#:          turning right, belt n-1 (the inner one) turns first, on the square's first row, and
#:          belt 0 last; turning left, belt 0 first. The move ends on the cross-section beyond the
#:          square, so every belt there runs straight again and the order is the same: belt k is
#:          still k tiles right of belt 0;
#:   tunnel the ribbon j tiles on, each belt under what blocks its own line and the rest on the
#:          surface (2.1 ribbon tunnels): belt k's tunnel starts on the free tile before the first
#:          blocked tile of its line and ends on the free tile after the last one, at most max_ug
#:          apart (the reach of the fastest underground the ribbon may place), clear of every other
#:          tunnel on that line (``grid.spans``); its entrance is a fresh tile or the cross-section
#:          it starts from, unless that is its exit. The move starts where some belt's line is
#:          blocked one tile ahead and ends on the last exit, so a crossing that blocks every belt
#:          is every belt under together, side by side and the same length. Straight only: no
#:          belt tunnels through a turn's square.
#:
#: A belt leaves the ribbon at its fixed end (its tile and heading there; it costs nothing and the
#: rest keep their offsets) or, every live belt at once, onto the tiles ahead of them (``walks``:
#: loose belts from there on, at ``loose`` times their walking distance). The ribbon starts on any
#: of ``sources`` (a cross-section and what reaching it costs).


_YELLOW_REACH = 5


def _turn_rel(n):
    """{(side, k): [(dx, dy) per tile]} for heading north, from belt k's own tile: its tiles
    through a turn, the tile on the cross-section beyond the square last."""
    out = {}
    for k in range(n):
        # north: ahead is (0, -1), right is (1, 0); (i, c) = i ahead, c to the right of belt 0
        out[1, k] = [(0, -i) for i in range(1, n - k + 1)] + [(c - k, -(n - k)) for c in
                                                            range(k + 1, n + 1)]
        out[3, k] = [(0, -i) for i in range(1, k + 2)] + [(c - k, -(k + 1))
                                                          for c in range(k - 1, -2, -1)]
    return out


def _rot(dx, dy, h):
    """(dx, dy) placed for heading north, turned to heading ``h``."""
    for _ in range(h):
        dx, dy = -dy, dx
    return dx, dy


def _cross(x, y, h, k):
    r = (h + 1) % 4
    return (x + DX[r] * k, y + DY[r] * k)


def ribbon(grid, n, sources, fixed=None, walks=None, costs=None, loose=2.0, limit=400000,
           own=None):
    """One ribbon of ``n`` belts over ``grid`` (module comment above). ``sources``:
    [((x, y, h), g0)]; ``fixed``: per belt, (tile, heading) where it may end, or None; ``walks``:
    per belt, {tile: steps} from its loose ends, or None (no loose end); ``own``: {tile: (belt,
    heading)}, tiles only that belt may take, and only on a cross-section with that heading (its
    own end: another belt there, or itself turned, would feed or block it). -> {"lines": per belt
    [[tile, kind]] in search order (kind "belt", "in" or "out"), "heads": per belt the heading of
    its last tile, "ends": per belt ("fixed",) or ("loose", tile ahead), "start", "cost",
    "counts", "seconds", "expanded"}, or {"fail": reason}."""
    t0 = time.time()
    k_ = dict(COSTS, **(costs or {}))
    fixed = list(fixed or [None] * n)
    walks = list(walks or [None] * n)
    full = (1 << n) - 1
    max_ug = int(k_["max_ug"])
    c_belt, c_turn, c_ug = k_["belt"], k_["turn"], k_["ug"]
    c_far = 1.5             # a tile of tunnel beyond yellow's reach: a dearer underground, so a
    #                         long tunnel is placed only where a yellow one doesn't reach
    rel = _turn_rel(n)
    turns = {(h, side, b): [_rot(dx, dy, h) for dx, dy in rel[side, b]]
             for h in range(4) for side in (1, 3) for b in range(n)}
    own = dict(own or {})
    gblocked = grid.blocked

    def blocked(t):
        return gblocked(t) or t in own

    def taken(t, b, h):
        """Belt b may not stand on t, heading h, as a cross-section's tile."""
        if t in own:
            return own[t] != (b, h)
        return gblocked(t)

    def settle(x, y, h, mask):
        for b in range(n):
            if mask >> b & 1 and fixed[b] is not None:
                t, fh = fixed[b]
                if fh == h and _cross(x, y, h, b) == tuple(t):
                    mask &= ~(1 << b)
        return mask

    def hh(x, y, h, mask):
        tot = 0
        for b in range(n):
            if not mask >> b & 1:
                continue
            t = _cross(x, y, h, b)
            best = INF
            if fixed[b] is not None:
                ft = fixed[b][0]
                best = abs(t[0] - ft[0]) + abs(t[1] - ft[1])
            if walks[b] is not None:
                w = walks[b].get(t)
                if w is not None and w < best:
                    best = w
            if best == INF:
                return INF
            tot += best
        return tot

    heap, g, parent, count = [], {}, {}, 0
    for (x, y, h), g0 in sources:
        if any(taken(_cross(x, y, h, b), b, h) for b in range(n)):
            continue
        st = (x, y, h, 0, settle(x, y, h, full))
        if g0 < g.get(st, INF):
            f = g0 + hh(x, y, h, st[4])
            if f == INF and st[4]:
                continue
            g[st] = g0
            parent[st] = (None, ("start",))
            count += 1
            heapq.heappush(heap, (f, -g0, count, st))
    if not heap:
        return {"fail": "no free cross-section to start from"}

    def push(st, prev, move, cost):
        nonlocal count
        if cost >= g.get(st, INF):
            return
        f = cost + (hh(st[0], st[1], st[2], st[4]) if st[0] != "fan" and st[4] else 0.0)
        if f == INF:
            return
        g[st] = cost
        parent[st] = (prev, move)
        count += 1
        heapq.heappush(heap, (f, -cost, count, st))

    done, end = set(), None
    while heap:
        _f, ng, _c, st = heapq.heappop(heap)
        gs = -ng
        if st in done or gs > g.get(st, INF):
            continue
        done.add(st)
        if st[0] == "fan" or st[4] == 0:
            end = st
            break
        if len(done) > limit:
            return {"fail": f"the search gave up after {limit} cross-sections"}
        x, y, h, ex, mask = st
        live = [b for b in range(n) if mask >> b & 1]
        fx, fy = DX[h], DY[h]
        # every live belt leaves here, onto the tile ahead of it (loose from there)
        if all(walks[b] is not None for b in live):
            extra = 0.0
            for b in live:
                a = _cross(x + fx, y + fy, h, b)
                w = walks[b].get(a)
                if w is None or blocked(a):
                    break
                extra += loose * (w + 1)
            else:
                push(("fan", st), st, ("fan",), gs + extra)
        # the outermost belt on either side leaves alone (the rest keep their offsets)
        if len(live) > 1:
            for b in {live[0], live[-1]}:
                if walks[b] is None:
                    continue
                a = _cross(x + fx, y + fy, h, b)
                w = walks[b].get(a)
                if w is not None and not blocked(a):
                    push((x, y, h, ex, mask & ~(1 << b)), st, ("drop", b),
                         gs + loose * (w + 1))
        # step
        nx, ny = x + fx, y + fy
        if not any(taken(_cross(nx, ny, h, b), b, h) for b in live):
            push((nx, ny, h, 0, settle(nx, ny, h, mask)), st, ("step",), gs + len(live) * c_belt)
        # bus turns
        r = (h + 1) % 4
        for side in (1, 3):
            placed, ok = 0, True
            nh = (h + 1) % 4 if side == 1 else (h + 3) % 4
            for b in live:
                bx, by = _cross(x, y, h, b)
                path = turns[h, side, b]
                for i, (dx, dy) in enumerate(path):
                    t = (bx + dx, by + dy)
                    if taken(t, b, nh) if i == len(path) - 1 else blocked(t):
                        ok = False
                        break
                    placed += 1
                if not ok:
                    break
            if not ok:
                continue
            if side == 1:
                sx, sy, sh = x + n * fx + n * DX[r], y + n * fy + n * DY[r], (h + 1) % 4
            else:
                sx, sy, sh = x + fx - DX[r], y + fy - DY[r], (h + 3) % 4
            push((sx, sy, sh, 0, settle(sx, sy, sh, mask)), st, ("turn", side),
                 gs + placed * c_belt + len(live) * c_turn)
        # tunnels: each belt under what blocks its own line, the rest on the surface
        if not any(blocked(_cross(nx, ny, h, b)) for b in live):
            continue                    # nothing blocks a belt one tile ahead: a step comes first
        theirs = grid.spans[_axis(h)]
        first, last = {}, {}
        for j in range(1, 2 * max_ug + 2):
            row = [_cross(x + fx * j, y + fy * j, h, b) for b in live]
            if j >= 2 and first and not any(taken(t, b, h) for t, b in zip(row, live)):
                # each belt out just past what blocks it, or every belt that went under out on
                # row j together (its tunnel longer, the tiles under it saved)
                ways = []
                if any(last.get(b) == j - 1 for b in live):
                    ways.append(False)
                if any(last[b] != j - 1 for b in first):
                    ways.append(True)
                for stretch in ways:
                    cost, tun, exits = 0.0, [], 0
                    for b in live:
                        if b not in first:
                            cost += j * c_belt
                            continue
                        a, e = first[b] - 1, j if stretch else last[b] + 1
                        if e - a > max_ug or (a == 0 and ex >> b & 1) or any(
                                _cross(x + fx * i, y + fy * i, h, b) in theirs
                                for i in range(a, e + 1)):
                            break
                        cost += (max(a - 1, 0) + j - e) * c_belt + c_ug + \
                            c_far * max(0, e - a - _YELLOW_REACH)
                        tun.append((b, a, e))
                        if e == j:
                            exits |= 1 << b
                    else:
                        sx, sy = x + fx * j, y + fy * j
                        push((sx, sy, h, exits, settle(sx, sy, h, mask)), st,
                             ("tunnel", j, tuple(tun)), gs + cost)
            for t, b in zip(row, live):
                if blocked(t):
                    first.setdefault(b, j)
                    last[b] = j
            if any(last.get(b) == j and j + 1 - (first[b] - 1) > max_ug for b in live):
                break                   # a belt's tunnel would end beyond its reach
    if end is None:
        return {"fail": "no path for the ribbon"}
    # the path, start first
    chain = []
    s = end
    while s is not None:
        prev, move = parent[s]
        chain.append((s, move))
        s = prev
    chain.reverse()
    fan = chain[-1][0][0] == "fan"
    if fan:
        chain = chain[:-1]
    (x0, y0, h0, _e, _m), _mv = chain[0]
    lines = [[[_cross(x0, y0, h0, b), "belt"]] for b in range(n)]
    heads = [h0] * n
    ends = [("fixed",) if not chain[0][0][4] >> b & 1 else None for b in range(n)]
    counts = {"belts": 0, "undergrounds": 0, "turns": 0, "crossings": 0, "under": 0}
    tunnels = []
    for (prev, _pm), (st, move) in zip(chain, chain[1:]):
        x, y, h, _ex, mask = prev
        live = [b for b in range(n) if mask >> b & 1]
        if move[0] == "drop":
            b = move[1]
            ends[b] = ("loose", _cross(x + DX[h], y + DY[h], h, b))
            heads[b] = h
            continue
        if move[0] == "step":
            for b in live:
                lines[b].append([_cross(st[0], st[1], h, b), "belt"])
        elif move[0] == "turn":
            counts["turns"] += 1
            for b in live:
                bx, by = _cross(x, y, h, b)
                for dx, dy in turns[h, move[1], b]:
                    lines[b].append([(bx + dx, by + dy), "belt"])
        else:
            counts["crossings"] += 1
            _tag, j, tun = move
            under = {b: (a, e) for b, a, e in tun}
            counts["under"] += len(under)
            for b in live:
                a, e = under.get(b, (j + 1, j + 1))
                if a == 0:
                    lines[b][-1][1] = "in"
                for i in range(1, j + 1):
                    t = _cross(x + DX[h] * i, y + DY[h] * i, h, b)
                    if i == a:
                        lines[b].append([t, "in"])
                    elif i == e:
                        lines[b].append([t, "out"])
                    elif not a < i < e:
                        lines[b].append([t, "belt"])
                if b in under:
                    tunnels.append((b, _cross(x + DX[h] * a, y + DY[h] * a, h, b),
                                    _cross(x + DX[h] * e, y + DY[h] * e, h, b), e - a))
        for b in live:
            heads[b] = st[2]
            if not st[4] >> b & 1:
                ends[b] = ("fixed",)
    x, y, h, _ex, mask = chain[-1][0]
    for b in range(n):
        if mask >> b & 1:
            ends[b] = ("loose", _cross(x + DX[h], y + DY[h], h, b))
    for b in range(n):
        for _t, kind in lines[b]:
            if kind == "belt":
                counts["belts"] += 1
            else:
                counts["undergrounds"] += 1
    cost = g[end]
    return {"lines": lines, "heads": heads, "ends": ends, "start": (x0, y0, h0),
            "cost": round(cost, 3), "counts": counts, "tunnels": tunnels,
            "seconds": round(time.time() - t0, 2), "expanded": len(done)}
