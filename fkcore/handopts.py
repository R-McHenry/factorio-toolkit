"""fkcore.handopts: the inserter options of a machine end (5.0 step 2.3, PLAN-ROUTER "inserter
options, searched", Rory 12-06).

Pure arithmetic, no geometry, stdlib only. For one machine end of a net, the flow it asks
(items/s), the inserter types the force has, and what one hand of each carries: every set of
hands, as a ``{type: count}`` multiset, whose summed rate meets the flow. Only minimal sets are
kept: taking any one hand out drops a set below the flow, so no set contains another. Each set
has a price (the sum of its hands' prices, times each choice's weight). The router's search then
chooses among them: a machine end is met when any one option is laid.

A machine has two rows of tiles to stand hands on: the near ring (a short hand reaches over one
tile) and the far ring (a long-handed one reaches over two). ``room`` bounds the counts by the
edge cells the two rows share (``room_of``, ``fits``), so a 3x3 assembler can come out as 12
near hands in a ring, or as near plus long-handed rows on each side, whichever the rates call
for, and a 1x1 chest as four hands in all.

The settings (``Settings``) hold one ``Choice`` per decision the step 5 ladder will climb: each
inserter type, the far row, and the count. Each has a mode (``auto``: the router may use it;
``off``; or a fixed value), a weight (its price in the search) and ``accept`` (a shortfall there
is the designer's choice). Only the defaults exist now; nothing here climbs.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

__all__ = ["REACH", "Choice", "Settings", "Option", "options", "room_of", "fits", "rates_of"]

#: how far each hand reaches over the machine's edge: 1 the near ring, 2 the far ring
REACH = {"long-handed-inserter": 2}
#: the most options one end lists (cheapest first); the search tries them in that order
MOST = 24
#: the rungs, lowest first: of two types of one reach that move and cost the same, the lower
#: rung is kept (a bulk inserter at a bulk hand of 1 moves what a fast one does)
RUNGS = ("burner-inserter", "inserter", "fast-inserter", "bulk-inserter", "stack-inserter")


@dataclass(frozen=True)
class Choice:
    """One setting: ``mode`` "auto" | "off" | a fixed value; ``weight`` multiplies the price of
    what it governs; ``accept``: a bottleneck here is the designer's choice. The far row also
    takes "last" (the router's default, ``ladder.Ladder.hands``): the options list long hands as
    under "auto", and the search lays one only where no short hand routes."""
    mode: object = "auto"
    weight: float = 1.0
    accept: bool = False


@dataclass
class Settings:
    """The choices the options stage reads. ``types`` {inserter name: Choice} (a type not named
    is auto at weight 1); ``far`` the far row (long-handed hands); ``count`` the number of hands
    (a fixed int lists the sets of that many hands, whether or not they meet the flow)."""
    types: dict = field(default_factory=dict)
    far: Choice = field(default_factory=Choice)
    count: Choice = field(default_factory=Choice)

    def type_choice(self, name):
        return self.types.get(name, Choice())

    def allowed(self, name):
        """May the options use hands of ``name``: its own mode is not off, the far row is not
        off for a long hand, and no other type is fixed."""
        fixed = [n for n, c in self.types.items() if c.mode not in ("auto", "off")]
        if fixed and name not in fixed:
            return False
        if self.type_choice(name).mode == "off":
            return False
        return not (REACH.get(name, 1) == 2 and self.far.mode == "off")

    def weight(self, name):
        w = self.type_choice(name).weight
        return w * self.far.weight if REACH.get(name, 1) == 2 else w


@dataclass(frozen=True)
class Option:
    """A set of hands that carries the flow: ``hands`` ((type, count), ...) sorted, ``rate`` what
    they carry together, ``price``."""
    hands: tuple
    rate: float
    price: float

    @property
    def count(self):
        return sum(n for _t, n in self.hands)

    def as_dict(self):
        return dict(self.hands)

    def near(self):
        return sum(n for t, n in self.hands if REACH.get(t, 1) == 1)

    def far(self):
        return sum(n for t, n in self.hands if REACH.get(t, 1) == 2)


def room_of(w, h):
    """The room round a w x h machine for hands that swing straight: {1: the most short hands,
    2: the most long hands, "edge": its edge cells, "deep": the edge cells with two tiles or
    more of the machine behind them}.

    Each edge cell has one near tile and one far tile. A short hand stands on the near tile and
    its belt lies on the far one. A long hand stands on the far tile (its belt two further
    out), and where the machine is two tiles deep behind the cell it may stand on the near tile
    too (it drops two tiles in; its belt three out). So the two rows are not counted apart
    (the finish, W5): a short hand takes its cell's far tile with its belt, and a 1x1 chest,
    one tile deep, has four cells for four hands of either kind, not four and four
    (``fits``). A 3x3: 12 short hands, or up to 24 long ones in two rows, or a mix."""
    edge = 2 * (w + h)
    deep = (2 * w if h >= 2 else 0) + (2 * h if w >= 2 else 0)
    return {1: edge, 2: edge + deep, "edge": edge, "deep": deep}


def fits(room, short, long_):
    """Do ``short`` short hands and ``long_`` long ones fit ``room`` (``room_of``; a room with
    only the two counts bounds each alone; None: no bound)? The short hands are stood on the
    shallow cells first; a long hand takes a far tile no short hand's belt lies on, or a near
    tile of a deep cell no short hand stands on."""
    if not room:
        return True
    if short > room.get(1, math.inf) or long_ > room.get(2, math.inf):
        return False
    if "edge" not in room:
        return True
    edge, deep = room["edge"], room.get("deep", 0)
    free = edge - short
    near = deep - max(0, short - (edge - deep))
    return long_ <= free + max(0, min(near, free))


def rates_of(cat, names, hand=1, bulk_hand=1, onto_belt=False):
    """{name: items/s one hand moves} at the force's hand sizes (``lanes.inserter_rate``), for
    the names the catalog knows a rate of."""
    from .lanes import inserter_rate
    out = {}
    for n in names:
        r = inserter_rate(n, hand, bulk_hand, onto_belt=onto_belt, cat=cat)
        if r:
            out[n] = r
    return out


def options(flow, rates, prices=None, room=None, settings=None, most=MOST):
    """The minimal hand sets that carry ``flow`` items/s, cheapest first: [Option].

    ``rates`` {inserter name: items/s one hand moves} (the types the force has); ``prices``
    {name: price} (default 1 each); ``room`` the machine's room for hands (``room_of``: the
    most of each reach, and the edge cells the two share; None: no bound); ``settings`` a ``Settings`` (None: the defaults). A flow that
    is unknown or zero asks for one hand: every allowed type alone is an option. No set meets
    the flow within ``room``: [] (the caller lays what fits and reports it). A fixed count
    (``settings.count``) lists the sets of exactly that many hands instead (``_fixed``)."""
    s = settings or Settings()
    prices = prices or {}
    types = sorted((n for n, r in rates.items() if r and r > 0 and s.allowed(n)),
                   key=lambda n: (-rates[n], n))
    def price(n):
        return float(prices.get(n, 1.0)) * s.weight(n)

    def rung(n):
        return RUNGS.index(n) if n in RUNGS else len(RUNGS)

    def beats(a, b):          # a type of the same reach that moves at least as much for no more
        if a == b or REACH.get(a, 1) != REACH.get(b, 1):
            return False
        ra, rb, pa, pb = rates[a], rates[b], price(a), price(b)
        if ra >= rb - 1e-9 and pa <= pb + 1e-9:
            return ra > rb + 1e-9 or pa < pb - 1e-9 or rung(a) < rung(b)
        return False
    types = [n for n in types if not any(beats(m, n) for m in types)]
    if not types:
        return []
    if not flow or flow <= 0 or flow == math.inf:
        out = [Option(((n, 1),), rates[n], round(price(n), 6)) for n in types]
        return sorted(out, key=lambda o: (o.price, -o.rate, o.hands))[:most]
    room = dict(room) if room else {1: math.inf, 2: math.inf}
    eps = 1e-9
    if s.count.mode not in ("auto", "off"):
        return _fixed(int(s.count.mode), flow, types, rates, price, room, most)
    out = []

    def walk(i, counts, rate, used):
        if rate + eps >= flow:
            hands = tuple(sorted((n, c) for n, c in counts.items() if c))
            # minimal: taking out any one hand drops below the flow
            if all(rate - rates[n] + eps < flow for n, _c in hands):
                out.append(Option(hands, round(rate, 6),
                                  round(sum(price(n) * c for n, c in hands), 6)))
            return
        if i == len(types):
            return
        n = types[i]
        reach = REACH.get(n, 1)
        top = min(math.ceil((flow - rate) / rates[n] - eps), room.get(reach, math.inf) - used[reach])
        for c in range(int(max(0, top)), -1, -1):
            u = dict(used)
            u[reach] += c
            if not fits(room, u[1], u[2]):
                continue                  # the two rows share the machine's edge cells
            counts[n] = c
            walk(i + 1, counts, rate + c * rates[n], u)
        counts.pop(n, None)
    walk(0, {}, 0.0, {1: 0, 2: 0})
    out.sort(key=lambda o: (o.price, o.count, -o.rate, o.hands))
    return out[:most]


def _fixed(n, flow, types, rates, price, room, most):
    """The sets of exactly ``n`` hands (a fixed count) that fit ``room``: those that carry
    ``flow`` first, cheapest first, then the rest, most carried first (the count is the
    designer's, so a set too few for the flow is laid whole and reads short, and a set more
    than the flow needs is laid whole too). Where no set of ``n`` fits the room, the largest
    count that fits."""
    top = max(room.get(1, math.inf), room.get(2, math.inf))
    for k in range(int(min(max(1, n), top)), 0, -1):
        out = []
        for combo in itertools.combinations_with_replacement(types, k):
            near = sum(1 for t in combo if REACH.get(t, 1) == 1)
            if not fits(room, near, k - near):
                continue
            counts = {}
            for t in combo:
                counts[t] = counts.get(t, 0) + 1
            hands = tuple(sorted(counts.items()))
            rate = sum(rates[t] for t in combo)
            out.append(Option(hands, round(rate, 6), round(sum(price(t) for t in combo), 6)))
        if out:
            out.sort(key=lambda o: (0, o.price, -o.rate, o.hands) if o.rate + 1e-9 >= flow
                     else (1, -o.rate, o.price, o.hands))
            return out[:most]
    return []
