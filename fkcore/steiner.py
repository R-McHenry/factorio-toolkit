"""fkcore.steiner: one belt net as a TREE over mixed steps.

Copied from C:\\fk-lead\\repo\\fkc\\steiner.py (repo d6018d3; the file last changed at 144e783).
fkcore.route wraps it: it builds the Grid per net from a layout and turns trees into keyed .fkp
carriers. Changes since the copy:

- A split is cut only where its feed runs straight into it, the root included. The copy let the
  root turn into its first belt and still split there, but ``split_tiles`` lays a splitter by its
  feed's own heading: the splitter landed beside the turn, fed from its side (no edge, the net cut).
- For a tree laid reversed (a collector), set on its Grid by route.py: ``Grid.keep_clear``, tiles a
  split may not leave its spare output on (reversed, every splitter is a merge facing back, whose
  second output points at the tile beside the split's feed; a foreign belt there would take half
  the merged items, a SPILL); ``Grid.drop_taps``: a tap's inserter drops onto its belt, an
  underground exit included (measured on 2.0.77; v4's B-120 said an exit takes no drop).
- A start state may name the tiles its move takes (a splitter's two, 2.0.77): the goal test picks
  no tap on them. The 10-30 run's Sci0 copper split one tile short of red2, the search planned
  red2's inserter on the splitter's second tile, the attach found it taken and laid no tap, and
  the tree still counted red2 reached ("partly-connected" on every build). ``problems`` now names
  a tap sink with fewer taps than it takes (UNTAPPED).
- A forward branch to a tap sink never ends on an underground exit whose tile ahead is taken
  (2.0.78): a belt's last tile is turned off another net's belt (route._settle_leaves), but an
  exit can't turn, and the 10-30 run's cb5o side-loaded onto the coal belt from one (SPILL).
- A reversed tree's own belts keep off its merges' spare outputs too (2.1, ``Tree.spare``): the
  hourglass 16to16 hub merged two drivers' belts in a splitter and ran a later driver's branch
  through the tile its spare output points at, as a turn; the spare output fed that belt from
  behind, so the game made it straight and the branch side-loaded onto it.
- ``ribbon`` (2.1, PLAN-2.1 "Bus routing: ribbons"): several belts routed as one path, side by
  side and in order. One A* over the ribbon's cross-sections, its footprint as wide as the
  ribbon: straight steps, bus turns (an n x n square, the inner belt turning first) and every
  belt under a crossing together. ``fkcore.ribbons`` turns the result into belts.

The original docstring follows.


``fk.route`` finds ONE belt path between two ports; a net with one source and several consumers is
really a tree, and today every branch point (``BeltSplit``) is hand-declared in source. Here the
search creates the branch points itself: a step from a belt tile may be

    step    a belt onto the next tile (straight, or a 90 degree turn: +turn_cost)
    jump    an underground pair over 2..max_ug tiles (one blocked tile under it, as fk.route)
    split   a splitter across the next tile and one beside it; both outputs continue as branches
    tap     (sinks of kind "tap") an inserter beside the belt picking into a machine: the belt
            itself goes on, so one belt threads past several machines without splitters

States are ``fk.route``'s: (x, y, heading, just_exited_underground), heading 0..3 = N E S W.

Two searches over the same steps (Rory's two directions):

* ``grow`` (forward, many destinations): the tree starts as the source; each round runs one A*
  from EVERY point of the tree at once (dead-end leaves extend for free, a straight belt tile can
  become a splitter at a price) towards ALL unconnected sinks (heuristic: distance to the nearest),
  attaches the cheapest, and repeats. Then rip-up and re-route: each sink's branch is removed and
  re-attached while that lowers the total.
* ``dw`` (reverse, Dreyfus-Wagner): cost[S][state] = cheapest subtree from ``state`` reaching the
  sink set S. Singletons grow backwards from each sink (reverse Dijkstra); larger sets are formed
  where two subtrees meet at a splitter (forwards that is the branch point), then relax backwards
  again. Exact on the state graph except that subtrees do not see each other's tiles; overlaps are
  negotiated PathFinder-style (contested tiles get a growing history cost, then redo).

Pure, stdlib only.
"""
from __future__ import annotations

import heapq
import math
import os
import time

from . import arms as armsmod

__all__ = ["Grid", "Tree", "FixedSink", "TapSink", "grow", "dw", "COSTS", "ribbon"]

DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
INF = float("inf")
COSTS = {"belt": 1.0, "turn": 0.6, "ug": 6.0, "split": 3.0, "tap": 2.0, "long_tap": 2.5, "max_ug": 5,
         # 4.1 (Rory 11-23: inserters are carriers like belts, priced and rated in the search):
         # ``carry`` an inserter that carries the net from one hold tile to the next (a belt, or a
         # chest where that is cheaper: ``chest``), None: the search has no such move.
         # ``carry_rate`` what one of them passes, items/s; a move is laid ``ceil(flow / rate)``
         # wide, ``carry_max`` at most; ``carry_name`` the inserter laid
         "carry": None, "chest": 3.0, "carry_rate": 2.0, "carry_max": 6,
         "carry_name": "fast-inserter", "chest_name": "wooden-chest"}
#: a state's fourth part: 0 a belt, 1 an underground exit, 1 + K a hold tile K carry inserters
#: drop onto (4.1)
_HOLD = 2


def carry_on(costs=None):
    """True when the search may lay carry inserters at these prices."""
    k = COSTS if costs is None else costs
    return k.get("carry") is not None


def _need_of(sink):
    n = getattr(sink, "need", None)
    return float(n) if n and n < INF else 0.0


def _carry_k(k, need):
    """How many carry inserters side by side pass ``need`` items/s; None where more than
    ``carry_max`` would be needed (a belt's work) or the move is off."""
    if k.get("carry") is None:
        return None
    rate = float(k.get("carry_rate") or 0.0)
    n = 1 if not need or rate <= 0 else max(1, math.ceil(need / rate - 1e-9))
    return n if n <= int(k.get("carry_max", 1)) else None
IMPROVE = 8      # grow's rip-up and re-route rounds


def _fdir(h):
    return h * 4


def _hof(direction):
    return {0: 0, 4: 1, 8: 2, 12: 3}[int(direction)]


def _axis(h):
    return h % 2


# -- the ground ---------------------------------------------------------------------------------
class Grid:
    """Blocked tiles, plus the tiles a foreign belt points into (a belt there would get its items
    side-loaded) and the hidden spans of foreign undergrounds per axis (no same-axis tunnel may
    overlap one: fk.route has the same interleave rule in fkc.build._fix_ug_interleave).
    ``soft``: {tile: extra cost} a belt step pays there (empty but in a negotiated route: the
    tiles other nets hold this round; a belt may step onto one, paying; no splitter and no tap
    goes there). ``ug_open``: the searches over this ground tunnel over open ground too
    (``route --cost``; the kernel's copy of the grid is told so). Both come from the route's
    settings (``ladder.RouteCtx``, through ``route._Bounded``)."""

    soft = {}
    ug_open = False

    def __init__(self, blocked, fronts=(), spans=None, soft=None, ug_open=False):
        self.occ = set(blocked)
        self.fronts = set(fronts)
        self.spans = spans or {0: set(), 1: set()}
        self.keep_clear = set()      # no split's spare (reversed) output may point at these
        self.drop_taps = False       # laid reversed: taps drop onto their belt
        if soft:
            self.soft = soft
        if ug_open:
            self.ug_open = True
        # PLAN-LANES phase 2: tile -> lanephys.tile_mask, the carriers a fed tile (a pair's join)
        # may hold; the search puts nothing else there. The mask counts the outside feeds only:
        # exact where a tree starts (nothing of its own behind), as at a join; the tree's own
        # belt into a fed tile mid-path is phase 3's (its lanes in the search state)
        self.lane_ok = {}

    def blocked(self, t):
        return t in self.occ or t in self.fronts

    @classmethod
    def from_entities(cls, cat, entities, extra=()):
        occ, fronts, spans = set(extra), set(), {0: set(), 1: set()}
        ugs = []
        for e in entities:
            name = e.get("name")
            try:
                ts = cat.tiles(name, e["x"], e["y"], e.get("direction"))
            except (KeyError, ValueError):
                continue
            occ |= ts
            d = e.get("direction")
            if d is None or ("belt" not in name and "splitter" not in name):
                continue
            h = _hof(d)
            if name.startswith("underground") or name.endswith("underground-belt"):
                ugs.append((e, h))
                if e.get("belt_to_ground_type") == "input":
                    continue
            for (x, y) in ts:
                fronts.add((x + DX[h], y + DY[h]))
        # pair underground ends: an input and the next output ahead on its line
        outs = {(math.floor(e["x"]), math.floor(e["y"]), h) for e, h in ugs
                if e.get("belt_to_ground_type") == "output"}
        for e, h in ugs:
            if e.get("belt_to_ground_type") != "input":
                continue
            x, y = math.floor(e["x"]), math.floor(e["y"])
            for k in range(1, 12):
                t = (x + DX[h] * k, y + DY[h] * k, h)
                if t in outs:
                    spans[_axis(h)] |= {(x + DX[h] * j, y + DY[h] * j) for j in range(k + 1)}
                    break
        return cls(occ, fronts - occ, spans)


# -- sinks --------------------------------------------------------------------------------------
class FixedSink:
    """A belt must arrive on ``tile`` and leave it flowing ``edir`` (a port's link tile)."""
    terminal = True

    def __init__(self, name, tile, edir):
        self.name, self.tile, self.edir = name, tuple(tile), edir

    def goal(self, state, tree, path=None):
        x, y, d, ex = state
        return (x, y) == self.tile and d != (self.edir + 2) % 4 and (ex != 1 or d == self.edir)

    def h(self, x, y):
        return abs(x - self.tile[0]) + abs(y - self.tile[1])


class TapSink:
    """A machine (tile rectangle) fed by ``k`` inserters picking off the net's belt. ``arms``
    (3.0, ``fkcore.arms.Arms``): the vectors the force may set an inserter to (Bob's adjustable
    inserters), or None (the base game: pickup and drop opposite, a long-handed one reaching 2)."""
    terminal = False

    def __init__(self, name, rect, k=1, inserters=("inserter", "long-handed-inserter"),
                 arms=None):
        self.name, self.rect, self.k, self.inserters = name, rect, k, inserters
        self.arms = arms

    def inside(self, t):
        x0, y0, x1, y1 = self.rect
        return x0 <= t[0] < x1 and y0 <= t[1] < y1

    def taps_at(self, tile, free):
        """(inserter tile, name, direction, arm) taps from a belt on ``tile`` into this machine;
        ``arm`` is None, or (pick, drop) offsets from the inserter's tile (``self.arms``): first
        the plain straight ones, then a short hand with vectors (round a corner, then further
        out), then a long-handed one."""
        out = []
        short = [n for n in self.inserters if armsmod.REACH.get(n, 1) == 1]
        names = self.inserters if self.arms is None else short
        for h in range(4):
            for name in names:
                r = 2 if name == "long-handed-inserter" else 1
                q = (tile[0] + DX[h] * r, tile[1] + DY[h] * r)
                if free(q) and self.inside((q[0] + DX[h] * r, q[1] + DY[h] * r)):
                    out.append((q, name, _fdir((h + 2) % 4), None))
        if self.arms is None:
            return out
        if short:
            for pick, drop in armsmod.pairs(self.arms, straight=False):
                q = (tile[0] - pick[0], tile[1] - pick[1])
                if free(q) and self.inside((q[0] + drop[0], q[1] + drop[1])):
                    out.append((q, short[0], armsmod.heading(pick), (pick, drop)))
        for name in self.inserters:
            if name not in short:
                for h in range(4):
                    q = (tile[0] + DX[h] * 2, tile[1] + DY[h] * 2)
                    if free(q) and self.inside((q[0] + DX[h] * 2, q[1] + DY[h] * 2)):
                        out.append((q, name, _fdir((h + 2) % 4), None))
        return out

    def pick(self, path, tree, taken=()):
        """Taps off the last tiles of ``path`` (one per belt tile, newest first), up to k; none on
        ``taken`` (the tiles the path's start move lays, a splitter's)."""
        on = {(s[0], s[1]) for s in path}
        got = []
        # 3.0: k taps may wrap a belt round the machine (three sides of a 1x1 chest): a longer tail
        for s in reversed(path[-(6 + 4 * (self.k - 1)):]):
            used = {g[0] for g in got}
            for q, name, direction, arm in self.taps_at((s[0], s[1]), lambda q: tree.free(q) and q not in on
                                                        and q not in used and q not in taken):
                got.append((q, name, direction, self.name, arm))
                break
            if len(got) >= self.k:
                break
        return got

    def goal(self, state, tree, path=None, taken=()):
        x, y, d, ex = state
        if ex == 1 and not tree.grid.drop_taps and tree.grid.blocked((x + DX[d], y + DY[d])):
            return False     # an exit can't turn: it would feed what stands ahead (2.0.78)
        return len(self.pick(path or [state], tree, taken)) >= self.k

    def h(self, x, y):
        x0, y0, x1, y1 = self.rect
        dx = max(x0 - x, 0, x - (x1 - 1))
        dy = max(y0 - y, 0, y - (y1 - 1))
        # a long-handed tap reaches 3 tiles from the footprint; with vectors (3.0) any short hand
        # reaches its range twice over
        return max(0, dx + dy - max(3, 2 * self.arms.range - 1 if self.arms else 3))


class DropSink:
    """3.0 (drills in cells): a machine that drops its output on one fixed tile (a drill's or a
    recycler's drop tile), reached by a belt of the net standing on that tile, any heading, an
    underground exit included, no inserter. The tree may run on through it: a through-belt
    passes the drill and takes its ore."""
    terminal = False

    def __init__(self, name, tile):
        self.name, self.tile = name, tuple(tile)

    def goal(self, state, tree, path=None, taken=()):
        return (state[0], state[1]) == self.tile

    def h(self, x, y):
        return abs(x - self.tile[0]) + abs(y - self.tile[1])


# -- the tree -----------------------------------------------------------------------------------
class Tree:
    """Arrival states with their outgoing move: ("step", child), ("jump", child),
    ("split", side, child_straight, child_side); a state with no move is a leaf (a sink or a
    dead end). ``taps`` are inserters picking off the tree into machines."""

    def __init__(self, grid, root, costs=None):
        self.grid, self.root, self.costs = grid, root, dict(COSTS, **(costs or {}))
        self.succ, self.sink_at, self.taps, self.reserved = {}, {}, [], set()
        #: 4.1 carry inserters: (inserter tile, name, direction, the state it picks from, the
        #: state it drops onto, group): a group is the inserters of one move, side by side,
        #: named by the state the move arrives on. ``need``: {sink index: items/s}
        self.hands, self.need = [], {}
        self._tiles = None

    def copy(self):
        t = Tree(self.grid, self.root, self.costs)
        t.succ, t.sink_at = dict(self.succ), dict(self.sink_at)
        t.taps, t.reserved = list(self.taps), set(self.reserved)
        t.hands, t.need = list(self.hands), dict(self.need)
        return t

    def states(self):
        if not self.hands:
            out, stack = [], [self.root]
            while stack:
                s = stack.pop()
                out.append(s)
                mv = self.succ.get(s)
                if mv is None:
                    continue
                stack.extend(mv[2:] if mv[0] == "split" else [mv[1]])
            return out
        carried = {}
        for h in self.hands:
            carried.setdefault(h[3], []).append(h[4])
        out, stack, seen = [], [self.root], set()
        while stack:
            s = stack.pop()
            if s in seen:
                continue
            seen.add(s)
            out.append(s)
            stack.extend(carried.get(s, ()))
            mv = self.succ.get(s)
            if mv is not None:
                stack.extend(mv[2:] if mv[0] == "split" else [mv[1]])
        return out

    # -- 4.1: carry inserters ---------------------------------------------------------------------
    def picked(self, s):
        """True when a carry inserter picks from state ``s``."""
        return any(h[3] == s for h in self.hands)

    def is_chest(self, s, sinks=None):
        """A hold tile laid as a chest: one inserter in, no belt out, at most one inserter out,
        and a chest the cheaper of the two."""
        if s[3] != _HOLD or s in self.succ or s == self.root:
            return False
        if self.costs["chest"] >= self.costs["belt"]:
            return False
        i = self.sink_at.get(s)
        if i is not None and sinks is not None and isinstance(sinks[i], FixedSink):
            return False
        return sum(h[3] == s for h in self.hands) <= 1

    def _up(self):
        """{state: (parent state, group or None)}: the state that feeds it, by a belt move or by
        a carry group (then the parent is the group's first pick)."""
        up, first = {}, {}
        for h in self.hands:
            first.setdefault(h[5], h[3])
        for s, mv in self.succ.items():
            for c in (mv[2:] if mv[0] == "split" else [mv[1]]):
                up[c] = (s, None)
        for h in self.hands:
            up[h[4]] = (first[h[5]], h[5])      # a carried state is fed by its group
        return up

    def room(self):
        """{state: items/s} the carry groups upstream of each state still pass, with the flows of
        the sinks attached (``need``); a state with none upstream is not in it."""
        if not self.hands:
            return {}
        up = self._up()
        cap, flow = {}, {}
        rate = float(self.costs.get("carry_rate") or 0.0)
        for h in self.hands:
            cap[h[5]] = cap.get(h[5], 0.0) + rate
        for end, i in self.sink_at.items():
            n, s, seen = self.need.get(i, 0.0), end, set()
            while s in up and s not in seen:
                seen.add(s)
                s, g = up[s]
                if g is not None:
                    flow[g] = flow.get(g, 0.0) + n
        out = {}
        for s0 in self.states():
            s, seen, r = s0, set(), INF
            while s in up and s not in seen:
                seen.add(s)
                s, g = up[s]
                if g is not None:
                    r = min(r, cap[g] - flow.get(g, 0.0))
            if r < INF:
                out[s0] = r
        return out

    def tiles(self):
        """tile -> list of owners (a state or a splitter half); >1 owner is a conflict."""
        if self._tiles is None:
            own, spare = {}, set()
            for s in self.states():
                own.setdefault((s[0], s[1]), []).append(s)
                mv = self.succ.get(s)
                if mv and mv[0] == "split":
                    n, m = self.split_tiles(s, mv[1])
                    own.setdefault(n, []).append(("splitter", s))
                    own.setdefault(m, []).append(("splitter", s))
                    if self.grid.drop_taps:
                        spare.add(self.spare_tile(s, mv[1]))
            for q, _n, _d, _s, _a in self.taps:
                own.setdefault(q, []).append(("tap", q))
            for h in self.hands:
                own.setdefault(h[0], []).append(("carry", h[0]))
            self._tiles, self._spare = own, spare
        return self._tiles

    def spare(self):
        """Laid reversed, the tiles the merges' spare outputs point at: a belt of the tree there
        would be fed from behind by the merge, so a branch turning there side-loads instead."""
        self.tiles()
        return self._spare

    def touch(self):
        self._tiles = None

    def free(self, t):
        return (not self.grid.blocked(t) and t not in self.tiles() and t not in self.reserved
                and t not in self.spare() and t not in getattr(self.grid, "soft", ()))

    @staticmethod
    def split_tiles(s, side):
        x, y, d, _ex = s
        n = (x + DX[d], y + DY[d])
        sh = (d + side) % 4
        return n, (n[0] + DX[sh], n[1] + DY[sh])

    @staticmethod
    def spare_tile(s, side):
        """The tile beside a split's feed ``s``: laid reversed, its merge's spare output points
        there."""
        sh = (s[2] + side) % 4
        return (s[0] + DX[sh], s[1] + DY[sh])

    def spans(self):
        out = {0: set(), 1: set()}
        for s in self.states():
            mv = self.succ.get(s)
            if mv and mv[0] == "jump":
                c = mv[1]
                k = abs(c[0] - s[0]) + abs(c[1] - s[1])
                out[_axis(c[2])] |= {(s[0] + DX[c[2]] * j, s[1] + DY[c[2]] * j) for j in range(k + 1)}
        return out

    # -- views ------------------------------------------------------------------------------------
    def entities(self, sinks, net="net", reverse=False):
        """Plan entities of the tree. ``reverse``: the same tree with the items flowing the other
        way, from the sinks to the root -- a collector (a block's output net): every belt points back
        at the tile it was reached from, the underground halves swap, a splitter merges its two
        branches, and every tap inserter turns round to pick from the machine and drop on the belt."""
        if reverse:
            return self._entities_reversed(net)
        ents = []
        for s in self.states():
            x, y, d, ex = s
            mv = self.succ.get(s)
            if mv is None:
                i = self.sink_at.get(s)
                out = sinks[i].edir if i is not None and isinstance(sinks[i], FixedSink) else d
            elif mv[0] == "jump":
                ents.append(_ent("underground-belt", x, y, d, net, "input"))
                continue
            elif mv[0] == "split":
                out = d
                n, m = self.split_tiles(s, mv[1])
                ents.append({"name": "splitter", "x": (n[0] + m[0]) / 2 + 0.5, "y": (n[1] + m[1]) / 2 + 0.5,
                             "direction": _fdir(d), "role": "spine", "net": net})
            else:
                out = mv[1][2]
            if ex == 1:
                ents.append(_ent("underground-belt", x, y, d, net, "output"))
            elif self.hands and self.is_chest(s, sinks):
                ents.append(_chest_ent(self.costs["chest_name"], x, y, net))
            else:
                ents.append(_ent("transport-belt", x, y, out, net))
        for q, name, direction, sink, arm in self.taps:
            ents.append(_tap_ent(name, q, direction, arm, f"{net}~{sink}"))
        for q, name, direction, _p, _c, _g in self.hands:
            ents.append(_tap_ent(name, q, direction, None, net))
        return ents

    def _entities_reversed(self, net):
        ents = []
        for s in self.states():
            x, y, d, ex = s
            mv = self.succ.get(s)
            back = (d + 2) % 4               # towards the tile this state was reached from
            if mv is not None and mv[0] == "jump":
                ents.append(_ent("underground-belt", x, y, back, net, "output"))
                continue
            if mv is not None and mv[0] == "split":
                n, m = self.split_tiles(s, mv[1])
                ents.append({"name": "splitter", "x": (n[0] + m[0]) / 2 + 0.5, "y": (n[1] + m[1]) / 2 + 0.5,
                             "direction": _fdir(back), "role": "spine", "net": net})
            if ex == 1:
                ents.append(_ent("underground-belt", x, y, back, net, "input"))
            elif self.hands and self.is_chest(s):
                ents.append(_chest_ent(self.costs["chest_name"], x, y, net))
            else:
                # (a hold tile's belt, laid reversed, ends at the inserter that picks from it)
                ents.append(_ent("transport-belt", x, y, back, net))
        for q, name, direction, sink, arm in self.taps:
            # laid reversed, the tap picks from the machine and drops onto the belt
            ents.append(_tap_ent(name, q, (direction + 8) % 16, arm and (arm[1], arm[0]),
                                 f"{sink}->{net}"))
        for q, name, direction, _p, _c, _g in self.hands:
            ents.append(_tap_ent(name, q, (direction + 8) % 16, None, net))
        return ents

    def counts(self):
        c = {"belts": 0, "turns": 0, "undergrounds": 0, "splitters": 0, "taps": len(self.taps)}
        if self.hands:
            c["carries"], c["chests"] = len(self.hands), 0
        for s in self.states():
            mv = self.succ.get(s)
            if s[3] == 1:
                c["undergrounds"] += 1
            if mv is None:
                if self.hands and self.is_chest(s):
                    c["chests"] += 1
                else:
                    c["belts"] += 0 if s[3] == 1 else 1
                continue
            if mv[0] == "jump":
                c["undergrounds"] += 1
                continue
            if s[3] != 1:
                c["belts"] += 1
            if mv[0] == "split":
                c["splitters"] += 1
            elif mv[1][2] != s[2] and s != self.root:
                c["turns"] += 1
        return c

    def cost(self):
        c, k = self.counts(), self.costs
        return round(c["belts"] * k["belt"] + c["turns"] * k["turn"] + c["undergrounds"] / 2 * k["ug"]
                     + c["splitters"] * k["split"]
                     + sum(k["long_tap"] if n == "long-handed-inserter" else k["tap"] for _q, n, _d, _s, _a in self.taps)
                     + (len(self.hands) * k["carry"] + c["chests"] * k["chest"] if self.hands else 0.0), 3)

    def problems(self, sinks):
        """What would break in the game: shared tiles, blocked tiles, unreached sinks, tunnels
        crossing a same-axis tunnel."""
        out = []
        for t, owners in sorted(self.tiles().items()):
            if len(owners) > 1:
                out.append(f"TILE_SHARED {t}: {len(owners)} pieces")
            if self.grid.blocked(t):
                out.append(f"BLOCKED {t}")
        for t in sorted(self.spare() & set(self.tiles())):
            out.append(f"SPARE_FEEDS {t}: a merge's spare output points at the tree's own belt")
        reached = set(self.sink_at.values())
        for i, s in enumerate(sinks):
            if i not in reached:
                out.append(f"UNREACHED {s.name}")
            elif isinstance(s, TapSink):
                got = sum(t[3] == s.name for t in self.taps)
                if got < s.k:
                    out.append(f"UNTAPPED {s.name}: {got} of {s.k} inserters")
        mine = self.spans()
        for ax in (0, 1):
            if mine[ax] & self.grid.spans[ax]:
                out.append(f"UG_INTERLEAVE axis {ax}: {sorted(mine[ax] & self.grid.spans[ax])[:3]}")
        return out


def _tap_ent(name, q, direction, arm, link):
    """A tap's plan entity; with its own vectors (3.0), ``pick``/``drop`` where they are not its
    direction's own (``fkcore.arms.canon``), and it faces its pickup."""
    e = {"name": name, "x": q[0] + 0.5, "y": q[1] + 0.5, "direction": direction, "role": "ins",
         "link": link}
    if arm:
        e["direction"] = armsmod.heading(arm[0])
        e.update(armsmod.canon(name, e["direction"], arm[0], arm[1]))
    return e


def _chest_ent(name, x, y, net):
    """A hold tile laid as a chest (4.1): the net's items wait in it between two inserters."""
    return {"name": name, "x": x + 0.5, "y": y + 0.5, "direction": 0, "role": "spine", "net": net}


def _ent(name, x, y, h, net, ug=None):
    e = {"name": name, "x": x + 0.5, "y": y + 0.5, "direction": _fdir(h), "role": "spine", "net": net}
    if ug:
        e["belt_to_ground_type"] = ug
    return e


def audit(cat, others, ents, root, sinks, max_ug=5):
    """Check a belt tree from its ENTITIES alone (not the Tree structure): follow the items from
    the source through belts, tunnel pairs (nearest same-axis end, as the game pairs them) and
    splitters; report overlaps, side-loads into or from foreign belts, mispaired tunnels, loops and
    unreached sinks. ``others``: everything else that stands."""
    probs = []
    mine = {}
    for i, e in enumerate(ents):
        for t in cat.tiles(e["name"], e["x"], e["y"], e.get("direction")):
            if t in mine:
                probs.append(f"OVERLAP {t}")
            mine[t] = i
    foreign = {}
    for e in others:
        try:
            for t in cat.tiles(e["name"], e["x"], e["y"], e.get("direction")):
                foreign[t] = e
                if t in mine:
                    probs.append(f"ON_FOREIGN {t} {e['name']}")
        except (KeyError, ValueError):
            pass
    sink_tiles = {s.tile for s in sinks}
    ug_ends = {}
    for e in list(ents) + list(others):
        if e.get("name") == "underground-belt":
            ug_ends[(math.floor(e["x"]), math.floor(e["y"]))] = e

    def fronts(i):
        e = ents[i]
        h = _hof(e["direction"])
        if e["name"] == "underground-belt" and e.get("belt_to_ground_type") == "input":
            x, y = math.floor(e["x"]), math.floor(e["y"])
            for k in range(1, max_ug + 1):
                t = (x + DX[h] * k, y + DY[h] * k)
                u = ug_ends.get(t)
                if u is not None and _axis(_hof(u["direction"])) == _axis(h):
                    if u in ents and u.get("belt_to_ground_type") == "output" and _hof(u["direction"]) == h:
                        return [("ug", t)]
                    probs.append(f"UG_PAIR {(x, y)} meets {u.get('belt_to_ground_type')} at {t}")
                    return []
            probs.append(f"UG_PAIR {(x, y)} has no exit")
            return []
        ts = cat.tiles(e["name"], e["x"], e["y"], e.get("direction"))
        return [("belt", (t[0] + DX[h], t[1] + DY[h])) for t in ts]

    seen, reached, stack = set(), set(), [mine.get((root[0], root[1]))]
    if stack[0] is None:
        return probs + ["NO_SOURCE"]
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.add(i)
        for kind, t in fronts(i):
            if t in mine:
                j = mine[t]
                if kind == "belt" and ents[j]["name"] == "underground-belt" and \
                        ents[j].get("belt_to_ground_type") == "output":
                    probs.append(f"FEEDS_UG_EXIT {t}")
                stack.append(j)
            elif kind == "belt":
                me = ents[i]
                here = (math.floor(me["x"]), math.floor(me["y"]))
                if here in sink_tiles or me["name"] == "splitter" and any(
                        s.tile in cat.tiles(me["name"], me["x"], me["y"], me.get("direction")) for s in sinks):
                    reached.add(here)
                elif t in foreign and ("belt" in foreign[t]["name"] or "splitter" in foreign[t]["name"]):
                    probs.append(f"SIDELOADS_FOREIGN {here} -> {t}")
    for s in sinks:
        if s.tile not in reached:
            probs.append(f"UNREACHED {s.name}")
    if len(seen) != len(ents):
        probs.append(f"ORPHANS {len(ents) - len(seen)}")
    for e in others:   # a foreign belt pointing into the tree side-loads its items onto our net
        n = e.get("name", "")
        if not ("belt" in n or "splitter" in n) or e.get("belt_to_ground_type") == "input":
            continue
        h = _hof(e["direction"])
        try:
            ts = cat.tiles(n, e["x"], e["y"], e.get("direction"))
        except (KeyError, ValueError):
            continue
        for t in ts:
            f = (t[0] + DX[h], t[1] + DY[h])
            if f in mine and f != (root[0], root[1]):
                probs.append(f"FOREIGN_FEEDS {t} -> {f}")
    return probs


# -- forward: grow the tree towards all sinks ---------------------------------------------------
def _carry_run(tree, s, n):
    """The ``n`` belt states from ``s`` on in one straight line (the picks of a carry group), or
    None: a state that is a tunnel end or a chest, a turn, a splitter."""
    run, d = [s], s[2]
    while True:
        c = run[-1]
        mv = tree.succ.get(c)
        if c[3] == 1 or (mv is not None and mv[0] == "jump") or tree.is_chest(c):
            return None
        if len(run) == n:
            return run
        if mv is None or mv[0] != "step" or mv[1][2] != d or c[2] != d:
            return None
        run.append(mv[1])


def _carry_starts(tree, need):
    """4.1: the starts a carry group gives: ``n`` inserters (what ``need`` items/s takes) side by
    side off ``n`` straight belt tiles of the tree onto a new belt beside it, which the branch
    runs on from; one inserter may leave any belt tile any way."""
    k = tree.costs
    n = _carry_k(k, need)
    if n is None:
        return []
    name, hold = k["carry_name"], min(k["belt"], k["chest"])
    out = []
    for s in tree.states():
        run = _carry_run(tree, s, n)
        if run is None:
            continue
        d = s[2]
        for h in range(4):
            if n > 1 and h % 2 == d % 2:
                continue                 # several side by side leave across the belt only
            qs = [(p[0] + DX[h], p[1] + DY[h]) for p in run]
            ts = [(p[0] + 2 * DX[h], p[1] + 2 * DY[h]) for p in run]
            if len(set(qs + ts)) < 2 * n or not all(tree.free(t) for t in qs + ts):
                continue
            if any(t in tree.grid.keep_clear for t in ts):
                continue
            end = (ts[-1][0], ts[-1][1], d if n > 1 else h, _HOLD + n - 1)
            g0 = n * k["carry"] + (n * k["belt"] if n > 1 else hold)
            out.append((end, g0, ("carry", s, n, h, name), tuple(qs + ts[:-1])))
    return out


def _starts(tree, need=0.0):
    """(state, g0, how[, taken]) the next branch may leave the tree from: a dead-end leaf for
    free, or a splitter cut into a straight belt (``taken``: its two tiles). 4.1: or a carry
    group off the tree's belt (``_carry_starts``; ``need``: the flow the branch is for), and no
    start downstream of a carry group that has no room for ``need``."""
    out = _belt_starts(tree)
    if carry_on(tree.costs):
        out += _carry_starts(tree, need)
        if tree.hands and need:
            room = tree.room()
            out = [st for st in out if room.get(st[2][1], INF) >= need - 1e-9]
    return out


def _belt_starts(tree):
    k = tree.costs
    out = []
    for s in tree.states():
        mv = tree.succ.get(s)
        if mv is None and tree.hands and tree.is_chest(s):
            out.append((s, 0.0, ("leaf", s)))   # (the search charges a belt in the chest's place)
        elif mv is None and s not in tree.sink_at:
            out.append((s, 0.0, ("leaf", s)))
        elif mv is None and s in tree.sink_at and not tree.sink_terminal.get(s, True):
            out.append((s, 0.0, ("leaf", s)))
        if mv is None or mv[0] != "step":
            continue
        c = mv[1]
        d = c[2]
        cm = tree.succ.get(c)
        if c[3] or cm is None or cm[0] != "step" or cm[1][2] != d or c in tree.sink_at:
            continue
        if s[2] != d:
            continue  # s turns into c: c is a curve, a splitter needs a straight feed
        for side in (1, 3):
            n, m = Tree.split_tiles(s, side)
            o2 = (m[0] + DX[d], m[1] + DY[d], d, 0)
            sh = (d + side) % 4
            if (s[0] + DX[sh], s[1] + DY[sh]) in tree.grid.keep_clear:
                continue     # laid reversed, this merge's spare output would feed what is there
            if tree.grid.drop_taps and Tree.spare_tile(s, side) in tree.tiles():
                continue     # ... the tree's own belt there, too
            if tree.free(m) and tree.free((o2[0], o2[1])) and _lanes_allow(tree.grid, n, 12 + d) \
                    and _lanes_allow(tree.grid, m, 12 + d):
                out.append((o2, k["split"] - k["belt"], ("split", s, side, c), (n, m)))
    return out


def _lanes_allow(grid, t, bit):
    """PLAN-LANES phase 2: may tile ``t`` hold the carrier of ``bit`` (``lanephys.mask_bit``)?
    Always, unless something feeds it (``Grid.lane_ok``)."""
    lane_ok = getattr(grid, "lane_ok", None)
    m = lane_ok.get(t) if lane_ok else None
    return m is None or bool(m >> bit & 1)


def _lanes_hold(tree, states):
    """Every one of ``states`` (on fed tiles) holds a carrier its lanes allow: a landing an
    underground exit, else a jump's start an entrance, else a belt heading on to its next state
    (a leaf or a split's feed: its own heading)."""
    for s in states:
        if not getattr(tree.grid, "lane_ok", None) or (s[0], s[1]) not in tree.grid.lane_ok:
            continue
        mv = tree.succ.get(s)
        if s[3]:
            bit = 8 + s[2]
        elif mv is not None and mv[0] == "jump":
            bit = 4 + s[2]
        elif mv is not None and mv[0] == "step":
            bit = mv[1][2]
        else:
            bit = s[2]
        if not _lanes_allow(tree.grid, (s[0], s[1]), bit):
            return False
    return True


def _lane_list(grid):
    """``Grid.lane_ok`` for the kernel: [(tile, mask)]."""
    return [(tuple(t), int(m)) for t, m in (getattr(grid, "lane_ok", None) or {}).items()]


# -- the native kernel (optional) ---------------------------------------------------------------
# ``fkroute`` (v5/native/fkroute, Rust) runs _astar step for step with the same tie-breaks, so it
# returns the same path. Without it, or with FK_NATIVE=0, the Python search below runs.
try:
    import fkroute as _native
except ImportError:          # stdlib only: the native kernel is a speed-up, never a dependency
    _native = None

#: the kernel this module drives: an older fkroute (another grow/astar signature, no physics
#: table) is left alone and the Python search runs, as without one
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
    from . import lanephys as _lanephys
    _native.physics(_lanephys.table())

_UNSUPPORTED = object()


def native_on():
    """True when _astar runs in fkroute (installed, and FK_NATIVE is not 0)."""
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


class _Inserters:
    """The inserter kinds a native call names, as the kernel's table: (name, reach, the cost of a
    tap by it). The kernel keeps no inserter name: reach is ``fkcore.arms.REACH``'s, the cost
    ``COSTS``' (a long-handed tap costs ``long_tap``), both looked up here."""

    def __init__(self, costs):
        self.costs, self.rows, self.idx = costs, [], {}

    def of(self, name):
        if name not in self.idx:
            if not isinstance(name, str):
                raise TypeError("an inserter name")
            cost = self.costs["long_tap"] if name == "long-handed-inserter" else self.costs["tap"]
            self.idx[name] = len(self.rows)
            self.rows.append((name, int(armsmod.REACH.get(name, 1)), float(cost)))
        return self.idx[name]


def _arms_spec(arms):
    """A TapSink's arms for the kernel: (range, [(pick dx, dy, drop dx, dy, heading)]) in
    ``taps_at``'s order (``fkcore.arms.pairs`` without the straight range-1 swings), or None."""
    if arms is None:
        return None
    pairs = [(p[0], p[1], d[0], d[1], armsmod.heading(p)) for p, d in armsmod.pairs(arms, straight=False)]
    if any(h is None for *_v, h in pairs):
        raise TypeError("a diagonal arm")       # the router lays cardinal vectors only
    return int(arms.range), pairs


def _sink_spec(s, ins, callback=False):
    """A sink for the kernel, or None for one it does not know: (kind, a, b, c, d, k, inserters,
    arms, lane, avoid); kind 0 a plain FixedSink (x, y, edir), 1 a plain TapSink (its rect, k,
    inserter ids, arms), 2 a TapSink subclass whose goal stays Python's (``callback``: the A*
    calls it back), 3 a plain DropSink (x, y), and (PLAN-4.0 K4) a TapSink subclass the kernel
    mirrors as a kind of its own: it declares ``native_kind`` (m2m's LeftTap 4, _EndTap 5) and
    gives its data as ``native_extra()`` -> (the lane its drop fills or None, the tiles its run
    may not point into or None)."""
    t = type(s)
    if t is FixedSink or (isinstance(s, FixedSink) and t.goal is FixedSink.goal and t.h is FixedSink.h):
        if not s.terminal:
            return None
        return (0, s.tile[0], s.tile[1], int(s.edir), 0, 0, [], None, None, None)
    if t is TapSink:
        if s.terminal:
            return None
        x0, y0, x1, y1 = s.rect
        return (1, x0, y0, x1, y1, int(s.k), [ins.of(n) for n in s.inserters], _arms_spec(s.arms), None, None)
    kind = getattr(t, "native_kind", None)
    if kind is not None and isinstance(s, TapSink) and t.h is TapSink.h and not s.terminal:
        x0, y0, x1, y1 = s.rect
        lane, avoid = s.native_extra()
        return (int(kind), x0, y0, x1, y1, int(s.k), [ins.of(n) for n in s.inserters], _arms_spec(s.arms),
                lane, None if avoid is None else list(avoid))
    if callback and isinstance(s, TapSink) and t.h is TapSink.h and not s.terminal:
        x0, y0, x1, y1 = s.rect
        arms = getattr(s, "arms", None)
        return (2, x0, y0, x1, y1, int(getattr(s, "k", 1)), [],
                (int(arms.range), []) if arms is not None else None, None, None)
    if t is DropSink and not s.terminal:
        return (3, s.tile[0], s.tile[1], 0, 0, 0, [], None, None, None)
    return None


def _astar_native(tree, starts, sinks, targets, limit):
    grid = tree.grid
    if not targets:
        return _UNSUPPORTED
    ng = _native_grid(grid, tree.costs)
    if ng is None:
        return _UNSUPPORTED
    ins = _Inserters(tree.costs)
    spec = []
    for i, s in enumerate(sinks):
        sp = _sink_spec(s, ins, callback=True)
        if sp is None:
            return _UNSUPPORTED
        if sp[0] == 2 and i in targets and sp[5] > 1:
            return _UNSUPPORTED      # k > 1 counts the Python pick in the state: searched in Python
        spec.append(sp)
    k = tree.costs
    tiles, res, spare = tree.tiles(), tree.reserved, tree.spare()
    spans = tree.spans()
    tapped = []
    if grid.drop_taps:
        for q, name, direction, _s, arm in tree.taps:
            r, g0 = (2 if name == "long-handed-inserter" else 1), int(direction) // 4
            tapped.append((q[0] + arm[0][0], q[1] + arm[0][1]) if arm else
                          (q[0] + DX[g0] * r, q[1] + DY[g0] * r))
    st_list, st_spare, st_taken, how_of, taken_of, g_of = [], [], [], {}, {}, {}
    for st, g0, how, *taken in starts:
        st_list.append((st, float(g0)))
        st_spare.append(Tree.spare_tile(how[1], how[2]) if grid.drop_taps and how[0] == "split" else None)
        st_taken.append(list(taken[0]) if taken else [])
        if g0 < g_of.get(st, INF):
            g_of[st] = g0
            how_of[st] = how
            taken_of[st] = frozenset(taken[0]) if taken else frozenset()

    def tap_goal(i, path):
        path = [tuple(p) for p in path]
        return sinks[i].goal(path[-1], tree, path, taken_of[path[0]])

    extra = set(tiles) | set(res) | set(spare)
    got = _native.astar(ng, list(extra), list(spans[0]), list(spans[1]), st_list, st_spare, st_taken,
                        spec, ins.rows, list(targets), tapped, bool(grid.drop_taps), float(k["belt"]),
                        float(k["turn"]), float(k["ug"]), int(k["max_ug"]), int(limit), tap_goal,
                        _lane_list(grid))
    if got is None:
        return None
    path, i, gs = got
    path = [tuple(p) for p in path]
    return path, how_of[path[0]], i, gs


def _astar(tree, starts, sinks, targets, limit=60000):
    """One A* from every start state to the nearest target sink; (path, how, sink, cost) or None.
    A start is (state, g0, how) or (state, g0, how, taken): a tap is never planned on ``taken``.
    Runs in fkroute when it is installed (``native_on``), else in Python (``_astar_py``).
    FK_NATIVE=check runs both and raises if they differ (the parity check)."""
    mode = os.environ.get("FK_NATIVE", "1")
    if carry_on(tree.costs):
        return _astar_py(tree, starts, sinks, targets, limit)    # 4.1: the kernel has no carry
    if _native is not None and mode != "0":
        try:
            got = _astar_native(tree, starts, sinks, targets, limit)
        except (TypeError, OverflowError):     # a non-integer tile: the kernel takes ints only
            got = _UNSUPPORTED
        if got is not _UNSUPPORTED:
            if mode == "check":
                py = _astar_py(tree, starts, sinks, targets, limit)
                if py != got:
                    raise AssertionError(f"fkroute.astar differs from _astar_py: {got!r} != {py!r}")
            return got
    return _astar_py(tree, starts, sinks, targets, limit)


def _astar_py(tree, starts, sinks, targets, limit=60000):
    """The Python search: _astar's original, and its fallback."""
    k = tree.costs
    grid, tiles, res, spare = tree.grid, tree.tiles(), tree.reserved, tree.spare()
    sink_tiles = {s.tile for i, s in enumerate(sinks) if isinstance(s, FixedSink)}
    spans = tree.spans()
    soft = getattr(grid, "soft", None)    # negotiated: a step onto a tile another net holds pays
    # PLAN-LANES phase 2: on a fed tile only the carriers its lanes allow (lanephys.tile_mask):
    # bit d a belt heading d, 4 + d an underground entrance, 8 + d an exit
    lane_ok = getattr(grid, "lane_ok", None) or {}

    def blocked(t):
        return grid.blocked(t) or t in tiles or t in res or t in spare

    def crosses_own_spare(path, first):
        how = how_of[first]
        if not grid.drop_taps or how[0] != "split":
            return False
        return Tree.spare_tile(how[1], how[2]) in {(p[0], p[1]) for p in path}

    def hh(x, y):
        return min(sinks[i].h(x, y) for i in targets)

    # 4.1: carry inserters, as wide as the flow of what is searched for takes
    carry_n = _carry_k(k, max((_need_of(sinks[i]) for i in targets), default=0.0))
    hold = min(k["belt"], k["chest"])
    if carry_n is not None:
        # a hold tile is two tiles nearer per inserter: the heuristic stays a lower bound
        per = min(k["belt"], (k["carry"] + hold) / 2.0, k["ug"] / max(1, int(k["max_ug"])))
        scale = per / k["belt"] if k["belt"] > 0 else 1.0
        if scale < 1.0:
            def hh(x, y, _s=scale):                              # noqa: F811
                return _s * min(sinks[i].h(x, y) for i in targets)

    tapped = set()           # laid reversed, a tapped belt takes a drop: it starts no tunnel
    if grid.drop_taps:
        for q, name, direction, _s, arm in tree.taps:
            r, g0 = (2 if name == "long-handed-inserter" else 1), int(direction) // 4
            tapped.add((q[0] + arm[0][0], q[1] + arm[0][1]) if arm else
                       (q[0] + DX[g0] * r, q[1] + DY[g0] * r))

    # 3.0: a tap sink that wants k > 1 inserters (``RouteCtx.taps``) needs a path that passes k tap
    # tiles, a wrap round a 1x1 chest say, which costs more than the straight path to the same
    # state: near such a sink a state carries how many taps its own path has (up to k), so the
    # costlier path isn't dropped. A search with none of them keeps its four-part states.
    multi = [sinks[i] for i in targets if getattr(sinks[i], "k", 1) > 1]

    def key(x, y, d, ex, prev=None):
        if not multi:
            return (x, y, d, ex)
        if all(s.h(x, y) > 0 for s in multi):
            return (x, y, d, ex, prev[4] if prev else 0)
        path = ([p[:4] for p in _trace(parent, prev)] if prev else []) + [(x, y, d, ex)]
        return (x, y, d, ex, max(min(len(s.pick(path, tree)), s.k) for s in multi))

    heap, g, parent, how_of, taken_of = [], {}, {}, {}, {}
    for st, g0, how, *taken in starts:
        st = key(*st[:4]) if multi else st      # a start has no path behind it
        if g0 < g.get(st, INF):
            g[st] = g0
            parent[st] = None
            how_of[st] = how
            taken_of[st] = frozenset(taken[0]) if taken else frozenset()
            heapq.heappush(heap, (g0 + hh(st[0], st[1]), -g0, st))
    done = set()
    jumps = range(2, int(k["max_ug"]) + 1)
    ug_open = bool(k.get("ug_open"))         # 4.0.17 route --cost: tunnels over open ground too
    while heap:
        _f, ng, st = heapq.heappop(heap)
        gs = -ng
        if st in done or gs > g.get(st, INF):
            continue
        done.add(st)
        if len(done) > limit:
            return None
        path = keys = None
        here = st[:4]
        for i in targets:
            if sinks[i].terminal:
                hit = sinks[i].goal(here, tree)
            elif sinks[i].h(st[0], st[1]) > 0:
                hit = False          # too far for any tap: skip the path trace
            else:
                keys = keys or _trace(parent, st)
                path = path or [p[:4] for p in keys]
                hit = sinks[i].goal(here, tree, path, taken_of[keys[0]])
            if hit and lane_ok and (here[0], here[1]) in lane_ok and \
                    not lane_ok[(here[0], here[1])] >> ((8 if here[3] else 0) + here[2]) & 1:
                hit = False      # the path's end: a belt or an exit its fed tile does not allow
            if hit:
                keys = keys or _trace(parent, st)
                path = path or [p[:4] for p in keys]
                if carry_n is not None and any(p[3] >= _HOLD for p in path):
                    # the tiles its carry groups lay beside the path: none twice, no tap on one
                    laid = _carry_tiles(path, how_of[keys[0]])
                    took = frozenset(taken_of[keys[0]])
                    if laid is None or took & laid or took & {(p[0], p[1]) for p in path}:
                        hit = False
                    elif not sinks[i].terminal and not sinks[i].goal(
                            here, tree, path, frozenset(taken_of[keys[0]]) | laid):
                        hit = False
                if hit and len({(p[0], p[1]) for p in path}) == len(path) and \
                        not crosses_own_spare(path, keys[0]):
                    return path, how_of[keys[0]], i, gs
        x, y, d, ex = here

        if (x, y) in sink_tiles and parent[st] is not None:
            continue   # nothing continues through a port's link tile
        lok = lane_ok.get((x, y)) if lane_ok else None
        if carry_n is not None and ex != 1 and lok is None:
            # 4.1 carry: inserters beside the belt pick from it and drop two tiles on, onto a
            # hold tile the path runs on from. One leaves any way; several side by side take as
            # many straight tiles of this belt and feed a belt beside it
            cn = carry_n
            for h in range(4):
                if cn > 1 and (h % 2 == d % 2 or ex >= _HOLD):
                    continue
                ps = [(x + DX[d] * j, y + DY[d] * j) for j in range(cn)]
                qs = [(p[0] + DX[h], p[1] + DY[h]) for p in ps]
                ts = [(p[0] + 2 * DX[h], p[1] + 2 * DY[h]) for p in ps]
                if any(blocked(t) or t in sink_tiles for t in ps[1:] + qs) or any(blocked(t) for t in ts):
                    continue
                if any(t in grid.keep_clear for t in ts):
                    continue
                if lane_ok and any(t in lane_ok for t in ps + ts):
                    continue
                cost = gs + cn * k["carry"] + ((2 * cn - 1) * k["belt"] if cn > 1 else hold)
                if soft:
                    cost += sum(soft.get(t, 0.0) for t in ps[1:] + qs + ts)
                tx, ty = ts[-1]
                _push(heap, g, parent, key(tx, ty, d if cn > 1 else h, _HOLD + cn - 1, st), st, cost, hh)
        # a chest's place taken by a belt (the path runs on from a hold tile by belt)
        as_belt = max(0.0, k["belt"] - hold) if ex == _HOLD and carry_n is not None else 0.0
        for nd in range(4):
            if ex == 1 and nd != d:
                continue
            if nd == (d + 2) % 4:
                continue
            nx, ny = x + DX[nd], y + DY[nd]
            step = k["belt"] + (k["turn"] if nd != d else 0.0) + as_belt
            if not blocked((nx, ny)) and (lok is None or lok >> ((8 + d) if ex == 1 else nd) & 1):
                cost = gs + step
                if soft:
                    cost += soft.get((nx, ny), 0.0)
                _push(heap, g, parent, key(nx, ny, nd, 0, st), st, cost, hh)
            if ex or nd != d or (x, y) in tapped or (lok is not None and not lok >> (4 + d) & 1):
                continue
            seen_block = False
            for j in jumps:
                mx, my = x + DX[d] * (j - 1), y + DY[d] * (j - 1)
                if (mx, my) in sink_tiles:
                    break
                if blocked((mx, my)):
                    seen_block = True
                tx, ty = x + DX[d] * j, y + DY[d] * j
                span = {(x + DX[d] * q, y + DY[d] * q) for q in range(j + 1)}
                if span & grid.spans[_axis(d)] or span & spans[_axis(d)]:
                    break
                if (seen_block or ug_open) and not blocked((tx, ty)):
                    cost = gs + k["ug"]
                    if soft:
                        cost += soft.get((tx, ty), 0.0)
                    _push(heap, g, parent, key(tx, ty, d, 1, st), st, cost, hh)
    return None


def _push(heap, g, parent, st, prev, cost, hh):
    if cost < g.get(st, INF):
        g[st] = cost
        parent[st] = prev
        heapq.heappush(heap, (cost + hh(st[0], st[1]), -cost, st))


def _trace(parent, st):
    out = [st]
    while parent[out[-1]] is not None:
        out.append(parent[out[-1]])
    out.reverse()
    return out


def _group(a, b):
    """The carry group of the path move ``a`` -> ``b`` (b a hold state): (picks, inserter tiles,
    drops, h) as tiles, in the belt's order; the last drop is b's tile."""
    n = b[3] - _HOLD + 1
    if n == 1:
        h = b[2]
        return [(a[0], a[1])], [(a[0] + DX[h], a[1] + DY[h])], [(b[0], b[1])], h
    d = b[2]
    ps = [(a[0] + DX[d] * j, a[1] + DY[d] * j) for j in range(n)]
    vx, vy = (b[0] - ps[-1][0]) // 2, (b[1] - ps[-1][1]) // 2
    h = DX.index(vx) if vy == 0 else (0 if vy < 0 else 2)
    return ps, [(p[0] + vx, p[1] + vy) for p in ps], [(p[0] + 2 * vx, p[1] + 2 * vy) for p in ps], h


def _carry_tiles(path, how):
    """The tiles the carry groups of ``path`` lay beside it (their inserters, the rest of their
    pick and drop runs), or None where two pieces would share a tile."""
    on = [(p[0], p[1]) for p in path]
    extra = []
    for a, b in zip(path, path[1:]):
        if b[3] >= _HOLD:
            ps, qs, ts, _h = _group(a, b)
            extra += ps[1:] + qs + ts[:-1]
    if len(set(on + extra)) < len(on) + len(extra):
        return None
    return frozenset(extra)


def _lay_group(tree, picks, qs, drops, h, d, name):
    """Lay one carry group on ``tree``: ``picks`` are states, ``drops`` tiles; the drop run is a
    belt heading ``d`` whose last state the group is named by. -> that state."""
    n = len(picks)
    run = [(t[0], t[1], d if n > 1 else h, _HOLD + n - 1) for t in drops]
    for a, b in zip(run, run[1:]):
        tree.succ[a] = ("step", b)
    direction = _fdir((h + 2) % 4)          # an inserter faces the tile it picks from
    for p, q, c in zip(picks, qs, run):
        tree.hands.append((q, name, direction, p, c, run[-1]))
    return run[-1]


def _attach(tree, path, how, sink_i, sinks):
    tree = tree.copy()
    if how[0] == "split":
        _k, s, side, c = how
        nxt = tree.succ.pop(c)
        tree.succ[s] = ("split", side, nxt[1], path[0])
    elif how[0] == "carry":
        _k, s, n, h, name = how
        picks = _carry_run(tree, s, n)
        _lay_group(tree, picks, [(p[0] + DX[h], p[1] + DY[h]) for p in picks],
                   [(p[0] + 2 * DX[h], p[1] + 2 * DY[h]) for p in picks], h, s[2], name)
    for a, b in zip(path, path[1:]):
        if b[3] >= _HOLD:
            ps, qs, ts, h = _group(a, b)
            picks = [a] + [(p[0], p[1], b[2], 0) for p in ps[1:]]
            for u, v in zip(picks, picks[1:]):
                tree.succ[u] = ("step", v)
            _lay_group(tree, picks, qs, ts, h, b[2], tree.costs["carry_name"])
            continue
        tree.succ[a] = ("jump", b) if b[3] == 1 else ("step", b)
    end = path[-1]
    sink = sinks[sink_i]
    if tree.hands:
        tree.need[sink_i] = _need_of(sink)
    if isinstance(sink, TapSink):
        got = sink.pick(path, tree)    # the same choice the goal test made (before the path lands)
        tree.touch()
        tree.taps += got
        tree.reserved |= {g[0] for g in got}
    tree.sink_at[end] = sink_i
    tree.sink_terminal = getattr(tree, "sink_terminal", {})
    tree.sink_terminal[end] = sink.terminal
    tree.touch()
    return tree


def _detach(tree, sink_i, sinks):
    """The tree without sink i's own branch (back to its split point or its dead-end start)."""
    if tree.hands:
        return _detach_carried(tree, sink_i, sinks)
    tree = tree.copy()
    tree.sink_terminal = dict(getattr(tree, "sink_terminal", {}))
    end = next(s for s, i in tree.sink_at.items() if i == sink_i)
    if any(tree.succ.get(end) for _ in [0]):
        return None   # a tap sink the tree runs on through: keep it
    parent = {}
    for s, mv in tree.succ.items():
        for c in (mv[2:] if mv[0] == "split" else [mv[1]]):
            parent[c] = s
    chain, s = [end], end
    while s in parent:
        p = parent[s]
        mv = tree.succ[p]
        if mv[0] == "split" or p in tree.sink_at or p == tree.root:
            break
        chain.append(p)
        s = p
    p = parent.get(s)
    for c in chain:
        tree.succ.pop(c, None)
        tree.sink_at.pop(c, None)
    if p is not None and tree.succ[p][0] == "split":
        _k, side, c1, c2 = tree.succ[p]
        keep = c2 if s == c1 else c1
        n, m = Tree.split_tiles(p, side)
        d = p[2]
        if keep == c1:
            mid = (n[0], n[1], d, 0)
            tree.succ[p] = ("step", mid)
            tree.succ[mid] = ("step", c1)
            laid = (p, mid)
        else:
            sh = (d + side) % 4
            a, b = (n[0], n[1], d, 0), (m[0], m[1], sh, 0)
            tree.succ[p] = ("step", a)
            tree.succ[a] = ("step", b)
            tree.succ[b] = ("step", c2)
            laid = (p, a, b)
        if not _lanes_hold(tree, laid):
            return None   # PLAN-LANES phase 2: the belts in the splitter's place break a fed tile
    elif p is not None:
        tree.succ.pop(p, None)
        if not _lanes_hold(tree, (p,)):
            return None   # ... or a belt left heading its own way as a leaf
    tree.taps = [t for t in tree.taps if t[3] != sinks[sink_i].name]
    tree.reserved = {t[0] for t in tree.taps}
    tree.touch()
    return tree


def _detach_carried(tree, sink_i, sinks):
    """``_detach`` for a tree with carry inserters (4.1): the sink goes, then every piece that
    serves nothing: a state with no move, no inserter picking from it and no sink, the move or
    the inserter that fed it, a splitter left with one output (belts in its place)."""
    tree = tree.copy()
    tree.sink_terminal = dict(getattr(tree, "sink_terminal", {}))
    end = next(s for s, i in tree.sink_at.items() if i == sink_i)
    if tree.succ.get(end) or tree.picked(end):
        return None   # the tree runs on through it: keep it
    tree.sink_at.pop(end)
    tree.sink_terminal.pop(end, None)
    tree.need.pop(sink_i, None)
    tree.taps = [t for t in tree.taps if t[3] != sinks[sink_i].name]
    tree.reserved = {t[0] for t in tree.taps}
    while True:
        tree.touch()
        picked = {h[3] for h in tree.hands}
        dead = [s for s in tree.states() if s != tree.root and s not in tree.succ
                and s not in tree.sink_at and s not in picked]
        if not dead:
            break
        gone = set(dead)
        tree.hands = [h for h in tree.hands if h[4] not in gone]
        for p, mv in list(tree.succ.items()):
            if mv[0] != "split":
                if mv[1] in gone:
                    tree.succ.pop(p)
                continue
            _k, side, c1, c2 = mv
            if c1 not in gone and c2 not in gone:
                continue
            if c1 in gone and c2 in gone:
                tree.succ.pop(p)
                continue
            n, m = Tree.split_tiles(p, side)
            d = p[2]
            if c2 in gone:
                mid = (n[0], n[1], d, 0)
                tree.succ[p] = ("step", mid)
                tree.succ[mid] = ("step", c1)
                laid = (p, mid)
            else:
                sh = (d + side) % 4
                a, b = (n[0], n[1], d, 0), (m[0], m[1], sh, 0)
                tree.succ[p] = ("step", a)
                tree.succ[a] = ("step", b)
                tree.succ[b] = ("step", c2)
                laid = (p, a, b)
            if not _lanes_hold(tree, laid):
                return None
    tree.touch()
    return tree


class _Grown(dict):
    """grow's result: {"cost", "counts", "problems", "seconds", "log", "entities", "reversed",
    "tree"}. A view not built yet is built on first access: the ``Tree`` of a native result
    (the kernel hands back the entities, PLAN-4.0 K5; Python needs a Tree only where it lays the
    hub's forward ground), the two entity views of a Python one."""

    def __init__(self, items, lazy):
        super().__init__(items)
        self._lazy = lazy

    def __missing__(self, key):
        if key not in self._lazy:
            raise KeyError(key)
        self[key] = value = self._lazy.pop(key)()
        return value


def grow(grid, root, sinks, costs=None, improve=IMPROVE, order=None, limit=60000, net="net"):
    """Forward tree search; {"tree", "cost", "counts", "problems", "seconds", "log", "entities",
    "reversed"} (``_Grown``): the plan entities of the tree forward and laid reversed
    (``Tree.entities`` with ``net``), and the Tree itself.
    Runs whole in fkroute when it can (sinks it knows, on a Grid it knows), else in Python
    (``_grow_py``, whose steps still use the native A*). FK_NATIVE=check runs both and raises if
    the trees, the entities, the counts, the problems or the cost differ."""
    mode = os.environ.get("FK_NATIVE", "1")
    if carry_on(dict(COSTS, **(costs or {}))):
        return _grow_py(grid, root, sinks, costs, improve, order, limit, net)   # 4.1: no kernel
    if _native is not None and mode != "0":
        t0 = time.time()
        try:
            got = _grow_native(grid, root, sinks, costs, improve, order, limit, net)
        except (TypeError, OverflowError):     # a non-integer tile: the kernel takes ints only
            got = _UNSUPPORTED
        if got is not _UNSUPPORTED:
            if mode == "check":
                py = _grow_py(grid, root, sinks, costs, improve, order, limit, net)
                a, b = _tree_key(got["tree"]), _tree_key(py["tree"])
                if a != b or got["log"] != py["log"]:
                    raise AssertionError(f"fkroute.grow differs from _grow_py: {a!r} {got['log']} "
                                         f"!= {b!r} {py['log']}")
                for k in ("entities", "reversed", "counts", "problems", "cost"):
                    if got[k] != py[k]:
                        raise AssertionError(f"fkroute.grow's {k} differs from the Tree's: {got[k]!r} "
                                             f"!= {py[k]!r}")
            got["seconds"] = round(time.time() - t0, 2)
            return got
    return _grow_py(grid, root, sinks, costs, improve, order, limit, net)


def _tree_key(t):
    return (list(t.succ.items()), list(t.sink_at.items()), list(t.taps), sorted(t.reserved),
            dict(getattr(t, "sink_terminal", {})))


_MOVES = ("step", "jump", "split")


def _grow_specs(sinks, ins):
    """(specs, names) of ``sinks`` for the kernel's grow, or None where one is not a sink the
    kernel knows (a plain FixedSink / TapSink / DropSink, m2m's LeftTap and _EndTap) with a str
    name (then ``_grow_py``, on the native A*)."""
    if not sinks:
        return None
    spec = [_sink_spec(s, ins) for s in sinks]
    names = [s.name for s in sinks]
    if any(sp is None for sp in spec) or any(not isinstance(n, str) for n in names):
        return None
    return spec, names


def _native_costs(k):
    return (float(k["belt"]), float(k["turn"]), float(k["ug"]), float(k["split"]), int(k["max_ug"]))


def _log_text(sinks, log):
    """The kernel's grow log as grow's text."""
    text = []
    for kind, targets, i, how, a, b in log:
        if kind == 0:
            text.append(f"cannot reach {[sinks[t].name for t in targets]}")
        elif kind == 1:
            text.append(f"+{sinks[i].name} via {('leaf', 'split')[how]} ({a:.1f})")
        else:
            text.append(f"reroute {sinks[i].name}: {a:.1f} -> {b:.1f}")
    return text


def _tree_from_native(grid, root, sinks, costs, out):
    """A Tree from the kernel's (succ, sink_at, taps, reserved, last_end, log), with the log as
    grow's text: -> (tree, log)."""
    succ, sink_at, taps, reserved, last, log = out
    names = [s.name for s in sinks]
    tree = Tree(grid, root, costs)
    for s, (kind, side, c1, c2) in succ:
        tree.succ[tuple(s)] = ("split", side, tuple(c1), tuple(c2)) if kind == 2 else \
            (_MOVES[kind], tuple(c1))
    tree.sink_at = {tuple(s): i for s, i in sink_at}
    tree.taps = [(tuple(q), name, direction, names[si],
                  None if arm is None else (tuple(arm[0]), tuple(arm[1])))
                 for q, name, direction, si, arm in taps]
    tree.reserved = {tuple(t) for t in reserved}
    tree.sink_terminal = {tuple(last[0]): last[1]} if last else {}
    tree.touch()
    return tree, _log_text(sinks, log)


_COUNTS = ("belts", "turns", "undergrounds", "splitters", "taps")


def _grow_native(grid, root, sinks, costs, improve, order, limit, net="net"):
    """grow in the kernel: the plan entities (both views), counts, problems and cost come back
    with the tree (PLAN-4.0 K5); the Tree is built only when asked for."""
    k = dict(COSTS, **(costs or {}))
    ng = _native_grid(grid, k)
    if ng is None:
        return _UNSUPPORTED
    ins = _Inserters(k)
    got = _grow_specs(sinks, ins)
    if got is None:
        return _UNSUPPORTED
    spec, names = got
    out, fwd, rev, counts, problems, cost = _native.grow(
        ng, list(grid.keep_clear), bool(grid.drop_taps), tuple(root), spec, names, ins.rows,
        _native_costs(k), int(improve), None if order is None else [int(i) for i in order], int(limit),
        _lane_list(grid), str(net))
    return _Grown({"cost": cost, "counts": dict(zip(_COUNTS, counts)), "problems": list(problems),
                   "seconds": 0.0, "log": _log_text(sinks, out[5]), "entities": fwd, "reversed": rev},
                  {"tree": lambda: _tree_from_native(grid, root, sinks, costs, out)[0]})


def _grow_py(grid, root, sinks, costs=None, improve=IMPROVE, order=None, limit=60000, net="net"):
    """The Python grow: grow's original, and its fallback."""
    t0 = time.time()
    tree = Tree(grid, root, costs)
    tree.sink_terminal = {}
    left = list(order) if order is not None else list(range(len(sinks)))
    log = []
    while left:
        targets = left if order is None else left[:1]
        if carry_on(tree.costs) and order is None and len({_need_of(sinks[i]) for i in left}) > 1:
            # 4.1: a carry group is as wide as the flow it is for, so one flow a search: the
            # cheapest branch over the flows that are left
            got = None
            for need in sorted({_need_of(sinks[i]) for i in left}):
                same = [i for i in left if _need_of(sinks[i]) == need]
                one = _astar(tree, _starts(tree, need), sinks, same, limit)
                if one is not None and (got is None or one[3] < got[3] - 1e-9):
                    got = one
        else:
            got = _astar(tree, _starts(tree, max((_need_of(sinks[i]) for i in targets),
                                                 default=0.0)), sinks, targets, limit)
        if got is None:
            log.append(f"cannot reach {[sinks[i].name for i in targets]}")
            break
        path, how, i, gcost = got
        tree = _attach(tree, path, how, i, sinks)
        left.remove(i)
        log.append(f"+{sinks[i].name} via {how[0]} ({gcost:.1f})")
    for _round in range(improve):
        better = False
        for i in range(len(sinks)):
            cut = _detach(tree, i, sinks) if i in tree.sink_at.values() else None
            if cut is None:
                continue
            got = _astar(cut, _starts(cut, _need_of(sinks[i])), sinks, [i], limit)
            if got is None:
                continue
            new = _attach(cut, got[0], got[1], i, sinks)
            if not new.problems(sinks) and new.cost() < tree.cost() - 1e-9:
                log.append(f"reroute {sinks[i].name}: {tree.cost():.1f} -> {new.cost():.1f}")
                tree, better = new, True
        if not better:
            break
    return _Grown({"tree": tree, "cost": tree.cost(), "counts": tree.counts(), "problems": tree.problems(sinks),
                   "seconds": round(time.time() - t0, 2), "log": log},
                  {"entities": lambda: tree.entities(sinks, net=net),
                   "reversed": lambda: tree.entities(sinks, net=net, reverse=True)})


# -- reverse: Dreyfus-Wagner over the state graph -----------------------------------------------
def dw(grid, root, sinks, costs=None, margin=6, iters=12, history_inc=3.0):
    """Exact Steiner DP per negotiation round (fixed-tile sinks only)."""
    t0 = time.time()
    k = dict(COSTS, **(costs or {}))
    pts = [(root[0], root[1])] + [s.tile for s in sinks]
    x0, y0 = min(p[0] for p in pts) - margin, min(p[1] for p in pts) - margin
    x1, y1 = max(p[0] for p in pts) + margin, max(p[1] for p in pts) + margin
    W, H = x1 - x0 + 1, y1 - y0 + 1
    nS = len(sinks)
    full = (1 << nS) - 1
    sink_tile = {s.tile: i for i, s in enumerate(sinks)}
    free = [[not grid.blocked((x0 + i, y0 + j)) for i in range(W)] for j in range(H)]

    def sid(x, y, d, ex):
        return (((y - y0) * W + (x - x0)) * 4 + d) * 2 + ex

    def ok(x, y):
        return x0 <= x <= x1 and y0 <= y <= y1 and free[y - y0][x - x0]

    N = W * H * 8
    states = [(x, y, d, ex) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
              for d in range(4) for ex in (0, 1)]
    # reverse moves: for state index s, list of (pred index, cost, tiles-entered-cost-key)
    preds = [[] for _ in range(N)]
    for (x, y, d, ex) in states:
        if not ok(x, y):
            continue
        s = sid(x, y, d, ex)
        if ex == 0:
            px, py = x - DX[d], y - DY[d]
            if ok(px, py) and (px, py) not in sink_tile and ((px, py) != (root[0], root[1])):
                for pd in range(4):
                    if pd == (d + 2) % 4:
                        continue
                    for pex in (0, 1):
                        if pex and pd != d:
                            continue
                        preds[s].append((sid(px, py, pd, pex), k["belt"] + (k["turn"] if pd != d else 0)))
            elif (px, py) == (root[0], root[1]) and d != (root[2] + 2) % 4:
                preds[s].append((sid(*root), k["belt"] + (k["turn"] if root[2] != d else 0)))
        else:
            seen_block = False
            for j in range(1, int(k["max_ug"]) + 1):
                mx, my = x - DX[d] * j, y - DY[d] * j
                if j >= 2 and (seen_block or k.get("ug_open")) and ok(mx, my) \
                        and (mx, my) not in sink_tile:
                    span = {(x - DX[d] * q, y - DY[d] * q) for q in range(j + 1)}
                    if not span & grid.spans[_axis(d)]:
                        preds[s].append((sid(mx, my, d, 0), k["ug"]))
                if (mx, my) in sink_tile:
                    break
                if grid.blocked((mx, my)):
                    seen_block = True
    # splitter moves: (state, side, n, m, o1, o2)
    splits = []
    for (x, y, d, ex) in states:
        if not ok(x, y) or (x, y) in sink_tile:
            continue
        for side in (1, 3):
            n, m = Tree.split_tiles((x, y, d, ex), side)
            o1 = (n[0] + DX[d], n[1] + DY[d])
            o2 = (m[0] + DX[d], m[1] + DY[d])
            if all(ok(*t) for t in (n, m, o1, o2)) and not {n, m} & set(sink_tile):
                splits.append((sid(x, y, d, ex), side, n, m, sid(o1[0], o1[1], d, 0), sid(o2[0], o2[1], d, 0)))
    hist = {}
    best = None
    log = []
    for it in range(iters):
        def pen(t):
            return hist.get(t, 0.0)
        D = [None] * (full + 1)
        how = [None] * (full + 1)
        for S in sorted(range(1, full + 1), key=lambda m: bin(m).count("1")):
            cost = [INF] * N
            arg = [None] * N
            if S & (S - 1) == 0:
                i = S.bit_length() - 1
                sk = sinks[i]
                for d in range(4):
                    for ex in (0, 1):
                        st = (sk.tile[0], sk.tile[1], d, ex)
                        if ok(*sk.tile) and sk.goal(st, None):
                            cost[sid(*st)] = pen(sk.tile)
                            arg[sid(*st)] = ("sink", i)
            else:
                for s, side, n, m, o1, o2 in splits:
                    base = k["split"] + pen(n) + pen(m)
                    sub = (S - 1) & S
                    while sub:      # ordered: o1 runs straight on, o2 leaves to the side
                        a = D[sub][o1]
                        if a < INF:
                            c = base + a + D[S ^ sub][o2]
                            if c < cost[s]:
                                cost[s] = c
                                arg[s] = ("split", side, sub, o1, o2)
                        sub = (sub - 1) & S
            # reverse Dijkstra: relax towards predecessors
            heap = [(c, s) for s, c in enumerate(cost) if c < INF]
            heapq.heapify(heap)
            while heap:
                c, s = heapq.heappop(heap)
                if c > cost[s]:
                    continue
                x, y = states[s][0], states[s][1]
                for p, step in preds[s]:
                    px, py = states[p][0], states[p][1]
                    nc = c + step + pen((px, py))
                    if nc < cost[p]:
                        cost[p] = nc
                        arg[p] = ("move", s)
                        heapq.heappush(heap, (nc, p))
            D[S], how[S] = cost, arg
        rs = sid(*root)
        if D[full][rs] == INF:
            log.append("no tree")
            break
        tree = Tree(grid, root, costs)
        tree.sink_terminal = {}

        def build(S, s):
            a = how[S][s]
            st = states[s]
            if a[0] == "sink":
                tree.sink_at[st] = a[1]
                return
            if a[0] == "move":
                nxt = states[a[1]]
                tree.succ[st] = ("jump", nxt) if nxt[3] else ("step", nxt)
                build(S, a[1])
                return
            _k, side, sub, o1, o2 = a
            tree.succ[st] = ("split", side, states[o1], states[o2])
            build(sub, o1)
            build(S ^ sub, o2)
        build(full, rs)
        tree.touch()
        probs = tree.problems(sinks)
        cost_now = tree.cost()
        log.append(f"round {it + 1}: cost {cost_now:.1f}, {len(probs)} problems")
        if best is None or (len(probs), cost_now) < (len(best[1]), best[0].cost()):
            best = (tree, probs)
        if not probs:
            break
        for t, owners in tree.tiles().items():
            if len(owners) > 1:
                hist[t] = hist.get(t, 0.0) + history_inc
    tree, probs = best
    return {"tree": tree, "cost": tree.cost(), "counts": tree.counts(), "problems": probs,
            "seconds": round(time.time() - t0, 2), "log": log, "region": [W, H]}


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
#:          apart (the reach of the fastest underground the ribbon may lay), clear of every other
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
    """(dx, dy) laid out for heading north, turned to heading ``h``."""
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
    #                         long tunnel is laid only where a yellow one doesn't reach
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
            laid, ok = 0, True
            nh = (h + 1) % 4 if side == 1 else (h + 3) % 4
            for b in live:
                bx, by = _cross(x, y, h, b)
                path = turns[h, side, b]
                for i, (dx, dy) in enumerate(path):
                    t = (bx + dx, by + dy)
                    if taken(t, b, nh) if i == len(path) - 1 else blocked(t):
                        ok = False
                        break
                    laid += 1
                if not ok:
                    break
            if not ok:
                continue
            if side == 1:
                sx, sy, sh = x + n * fx + n * DX[r], y + n * fy + n * DY[r], (h + 1) % 4
            else:
                sx, sy, sh = x + fx - DX[r], y + fy - DY[r], (h + 3) % 4
            push((sx, sy, sh, 0, settle(sx, sy, sh, mask)), st, ("turn", side),
                 gs + laid * c_belt + len(live) * c_turn)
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
