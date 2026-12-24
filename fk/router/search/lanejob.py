"""fkcore.lanejob: the one builder of lane jobs (router 5.0, the finish: W4).

Every belt net the lane search routes reaches it through ``build``: a ``route.NetJob`` in, the
``lanesearch.LaneJob`` variants to try out, and ``run`` searches them and returns the cheapest
one that routes (and that the caller's ``accept`` takes). There is one builder for every kind
of net, and the kinds differ only in what their ends ask:

- **plain**: one id; a belt end takes the net on any lane.
- **pair** (``lanes A | B``, ``NetJob.parts``): ids 1 (left) and 2 (right); an end asks A on
  the left lane and B on the right. Routed in both orders, with and without a meet point
  (``lanesearch.Way``, from ``pairs.joins``).
- **paired**: a pair whose two nets come in on one belt already (a paired port); one id that
  stands for both, every belt end asks it on both lanes, no machine-to-machine link.
- **wide** (``width 2``, or a flow above one lane with two or more drivers): one id, every end
  asks it on both lanes (need (1, 1)), the drivers' ``rates`` and the lane's ``cap`` spread
  them over the lanes.
- **pin** (``lane L`` / ``lane R``): one id, an end asks it on that lane and the other empty.

Every machine end of every kind goes in with its hand options (5.0 step 2.3, ``Tap`` and
``Put``; ``route._end_options``): a pair's tap is sized by what both nets bring the machine.

Variants come in tiers (``Variant.tier``): ``run`` tries a tier's variants, takes the
cheapest that routes and is accepted, and goes on to the next tier only when none is. The
tiers are: the consumers the machine-to-machine hands leave apart (the hands standing) before
the whole job; an end of one net alone on the lane a drop gives it before the other lane; a
wide net's or a pin's lanes before the same net on any lane (``build``'s ``relax``;
``Variant.note`` says so in the report).

``delta`` (``Delta``) is what a second search of the same job changes: an end's one option
forced, the far row priced with the near one. The
the first place's far-row retries are more of the same.

Pure, stdlib only.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from . import lanesearch as ls
from . import pairs as pairsmod
from . import route as routemod
from . import steiner as steinermod

__all__ = ["kind", "flat", "Delta", "Variant", "Variants", "build", "run", "lacks", "thru_of"]

A_, B_ = 1, 2        # the ids of a pair's nets in its LaneJob (left, right)
MEETS = 4            # meet points tried per order of a pair, from ``pairs.joins``


def kind(job) -> str:
    """plain | pair | paired | wide | pin: what ``job``'s ends ask of the lanes."""
    if job.parts:
        left, right, pair = job.parts
        if list(pair.starts) or [s for s in left.starts if s in right.starts]:
            return "paired"
        return "pair"
    if job.wide:
        return "wide"
    if job.pin:
        return "pin"
    return "plain"


def _once(rows, key):
    seen, out = set(), []
    for r in rows:
        k = key(r)
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def flat(job):
    """A paired pair's job (``kind`` "paired") as one net from where its two lanes come in: its
    first paired start, every end of the pair and of its two nets once (5.0, PLAN-ROUTER step
    1: "a paired port is a start holding (A, B)"). Any other job: itself."""
    if kind(job) != "paired":
        return job
    left, right, pair = job.parts
    start = (list(pair.starts) or [s for s in left.starts if s in right.starts])[:1]
    return routemod.NetJob(
        job.net, starts=start,
        goals=_once(list(pair.goals) + list(left.goals) + list(right.goals),
                    lambda g: (tuple(g[0]), g[1])),
        taps=_once(list(pair.taps) + list(left.taps) + list(right.taps), lambda t: t[0]),
        sources=_once(list(left.sources) + list(right.sources), lambda s: s[0]),
        drops={**left.drops, **right.drops}, owners=list(job.owners),
        anchors=dict(job.anchors), straight=job.straight, shared=dict(job.shared),
        items=job.items)


@dataclass
class Delta:
    """What one more search of a job changes. ``forced`` {machine key: Option}: that end's
    one option (the others are still named in the report); ``far_last``: None the net's
    setting, False both rows of hands priced in one search. (The finish, W10: ``leave``, the
    ring tiles kept for the nets placed later on the same machine, is gone with the reserve: a
    ring tile is ground the negotiation prices.)

    What one search of a job changes (the first place's retries in ``route._route_one``): ``forced``
    (a consumer's or a driver's one option) and ``far_last``. (12-08: ``spread``, ``branch`` and
    ``legs``, which only the router's climb set, went with it; ``LaneJob`` keeps them at their
    defaults.)"""
    forced: dict = field(default_factory=dict)
    far_last: object = None

    def __bool__(self):
        return bool(self.forced or self.far_last is not None)


class Variant:
    """One LaneJob to search. ``job`` the LaneJob (None: nothing to search, the ``links`` are
    the route); ``orders`` the id orders to try (None: the search's own); ``tier``; ``sub``
    the NetJob it was built from (the job itself, or what its machine-to-machine hands leave);
    ``links`` those hands (plan entities) and ``ridden`` the (driver, consumer) pairs another
    net's hand carries; ``taken`` the tiles the hands stand on; ``meet`` a pair's meet point
    (tile, heading) or None; ``note``: what the report adds; ``options`` {machine key: every
    option of the end} where ``Delta.forced`` left it one; ``before``: why the tiers before this one placed nothing (``run`` writes it)."""

    def __init__(self, job, orders=None, tier=0, sub=None, links=(), ridden=(), taken=(),
                 meet=None, flip=False, note="", options=None):
        self.job, self.orders, self.tier, self.sub = job, orders, tier, sub
        self.links, self.ridden, self.taken = list(links), list(ridden), frozenset(taken)
        self.meet, self.flip, self.note = meet, flip, note
        self.options = dict(options or {})
        self.before = ""


Variant.port_lanes = True     # ``_lanes``: the one-item in-ports on their pair lane (or both)


class Variants(list):
    """``build``'s result: the variants, and ``why`` where there is none."""
    why = ""


def _over(grid, taken):
    """``grid`` with ``taken`` blocked too (a copy)."""
    if not taken:
        return grid
    g = copy.copy(grid)
    g.__dict__.pop("_native", None)
    g.occ = set(grid.occ) | set(taken)
    return g


# -- the ends -------------------------------------------------------------------------------------
def _tap(cat, net, key, rect, ids, need, ctx, delta, hands, options):
    """A consumer machine's Tap with its hand options (``route._end_options``: a pair's by what
    both nets bring it)."""
    opts, rates, prices, flow = routemod._end_options(cat, net, key, "in", rect, ctx=ctx)
    every = list(opts)
    if key in delta.forced:
        opts = [delta.forced[key]]
        options[key] = every
    names = tuple(sorted(rates, key=lambda n: routemod._REACH.get(n, 1))) or hands
    tap = ls.Tap(key, rect, ids, inserters=names, need=need, options=opts, prices=prices,
                 rates=rates, flow=flow)
    tap.options_all = every
    tap.own_rates = _own_rates(cat, False, ctx)
    over = getattr(ctx, "over", None) or {}
    tap.over = sum(over.get((n, key), 0.0) for n in routemod.fkpmod.net_names(net) or [net])
    return tap


def _put(cat, net, key, rect, ctx, delta):
    opts, rates, prices, flow = routemod._end_options(cat, net, key, "out", rect, ctx=ctx)
    if key in delta.forced:
        opts = [delta.forced[key]]
    put = ls.Put(opts, prices, rates, flow)
    put.own_rates = _own_rates(cat, True, ctx)
    return put


#: every hand type a standing inserter may be (``_own_rates``)
_HAND_TYPES = ("burner-inserter", "inserter", "fast-inserter", "bulk-inserter", "stack-inserter",
               "long-handed-inserter")


def _own_rates(cat, onto_belt, ctx):
    """{hand name: items/s} of every inserter type at the force's hand sizes: what a standing
    hand of a type the options left out carries (``lanesearch.Tap.own_rates``; 5.0.26)."""
    from . import lanes as lanesmod
    hsize, bsize = ctx.hand_size
    got = {}
    for n in _HAND_TYPES:
        if cat.has_entity(n):
            r = lanesmod.inserter_rate(n, hsize, bsize, onto_belt=onto_belt, cat=cat)
            if r:
                got[n] = r
    return got


def thru_of(cat, job, ctx):
    """``LaneJob.thru`` of a plain NetJob (the finish's target 2): the items/s its one belt
    end brings in through a sealed unit's port (``RouteCtx.thru``) where the net's machines
    put more on, the two together are more than one lane carries and each alone is not; else
    None. A stack's cells pass one belt through each other and every cell is placed alone: the
    through flow may lie on either lane, so a cell that drops onto the lane it happens to lie
    on overfills it (plastic-cell: four cells' 2/s all on one lane, 8/s asked of 7.5). The
    lane search keeps the two apart (``lanesearch.LaneJob.thru``)."""
    if kind(job) != "plain" or len(job.starts) != 1 or not job.sources:
        return None
    if mines(job):
        return None        # drills drop where they stand: their row is one belt, as it was
    thru = (getattr(ctx, "thru", None) or {}).get(job.net)
    if not thru:
        return None
    own = sum(ctx.need.get((job.net, key, "out"), 0.0) for key in dict(job.sources))
    cap = routemod._lane_cap(cat, job.net, ctx)
    eps = 1e-9
    if not own or thru + own <= cap + eps or thru > cap + eps or own > cap + eps:
        return None
    return float(thru)


def mines(job):
    """``LaneJob.mines`` of a NetJob: {machine key: (drop tile, the heading 0-3 from the machine
    to it, a hand may empty it instead)} for the drivers that put their output down on a tile
    themselves (``NetJob.drops``: a drill, a recycler). The heading is the entity's own
    (``route._Drop.m``), or read off where the tile lies beside the machine."""
    rects = dict(job.sources)
    out = {}
    for key, t in job.drops.items():
        if key not in rects:
            continue
        m = getattr(t, "m", None)
        if m is None:
            x0, y0, x1, y1 = rects[key]
            m = 0 if t[1] < y0 else 2 if t[1] >= y1 else 1 if t[0] >= x1 else 3
        out[key] = ((t[0], t[1]), int(m), bool(getattr(t, "hand", False)))
    return out


def _hands(job, ctx):
    """The hands the net's settings allow (a type or the far row turned off is not placed)."""
    hset = ctx.settings_of(job.net).hands
    return tuple(h for h in ctx.hands[-1] if hset.allowed(h)) or ctx.hands[-1]


def _far_last(job, ctx, delta):
    if delta.far_last is not None:
        return bool(delta.far_last)
    return ctx.settings_of(job.net).hands.far.mode == "last"


# -- one id on any lane, or a paired pair on both -------------------------------------------------
def _plain(cat, job, ctx, standing, delta, straight, both=False, tier=0, note="", sub=None,
           needs=None, tap_need=None, tap_net=None, direct=None, stubs=False, start_lane=None):
    """``needs`` (tile, heading) -> a belt end's lanes, ``tap_need`` a machine consumer's,
    ``tap_net`` the net its hand options are sized by, ``direct`` False: no machine-to-machine
    hands (the finish, W9: one net of a lane pair grown over what stands, ``member``)."""
    net, me = job.net, 1
    hands = _hands(job, ctx)
    # the machine-to-machine links: each pair's count and the kinds its hands may be, by the
    # net's settings and the link's flow (``route._link_hands``)
    links_of = routemod._link_plans(cat, job, ctx=ctx)
    sources = list({key: (key, rect) for key, rect in job.sources}.values())
    need = (me, me) if both else (ls.ANY, ls.ANY)
    options = {}
    mined = mines(job)
    # a drill has no hand to choose; a recycler has (where no belt can lie on its tile)
    puts = {key: _put(cat, net, key, rect, ctx, delta) for key, rect in sources
            if key not in mined or mined[key][2]}
    goals = [ls.Fixed(f"g{i}", t, h, needs(t, h) if needs else need, nets={me})
             for i, (t, h) in enumerate(job.goals)]
    goals += [_tap(cat, tap_net or net, key, rect, {me}, tap_need, ctx, delta, hands, options)
              for key, rect in job.taps]
    # 5.0.2: a start on a paired belt whose other lane is another net's: that lane goes no
    # further than here (its own net's last end), so it is FOREIGN, and no end of this net
    # takes a belt that still holds it (``PENDING``: the net or nothing)
    start_lane = start_lane or {}
    side_lanes = {"L": (me, ls.FOREIGN), "R": (ls.FOREIGN, me)}
    lj = ls.LaneJob([net], {me: [(t, h, side_lanes[start_lane[(tuple(t), h)]]
                                  if (tuple(t), h) in start_lane
                                  else start_lanes(job, t, h, me))
                                 for t, h in job.starts]}, {me: sources},
                    goals, hands=hands, no_stub=not stubs, straight=straight,
                    rounds=steinermod.IMPROVE, arms=ctx.arms,
                    link_k={p: k for p, (k, _n) in links_of.items()}, shared=set(job.shared),
                    direct=not both if direct is None else direct,
                    standing={me: standing} if standing else None,
                    puts=puts, cap=routemod._lane_cap(cat, net, ctx),
                    far_last=_far_last(job, ctx, delta),
                    mines=mined,
                    flow=routemod._net_flow(net, ctx=ctx) if ls.carry_on(ctx.lane_costs) else None)
    lj.any_ids = frozenset({me}) if getattr(job, "any", False) else frozenset()
    lj.link_hands = {p: n for p, (_k, n) in links_of.items() if n}
    lj.end_flow = dict(getattr(job, "goal_flow", None) or {})
    if start_lane:
        lj.ug_side = True            # the search may place the connector that stops that lane
    if not both and standing is None and needs is None and tap_need is None \
            and (sub is None or sub is job):
        if straight:
            # a straight run holds both on the lane a hand reaches: the report says so (a
            # stack cell's net was searched the other way first, ``route._route_net``)
            lj.mixed = thru_of(cat, job, ctx)
        else:
            lj.thru = thru_of(cat, job, ctx)
    out = [Variant(lj, None, tier, sub or job, note=note, options=options)]
    if lj.thru:
        # the same job as any plain net's (the belt end first), for where the machines' tree
        # leaves the belt end no way onto a lane of its own: a tier of its own, tried when
        # the other does not keep the two apart (``run``)
        lj0 = lj.with_goals(lj.goals)
        lj0.thru, lj0.mixed = None, lj.thru
        out.append(Variant(lj0, None, tier + 0.5, sub or job, note=note, options=options))
    # the finish, W6: a source small enough to tunnel under whose cheapest hands are two or
    # more: the same job with its first hand dropping onto a tunnel under it, so the second
    # drops onto the exit (``lanesearch._under_starts``); ``run`` keeps the cheaper of the two
    span = int(ctx.lane_costs.get("max_ug", 5)) - 4      # entrance, hand, machine, hand, exit
    under = [key for key, (_k, rect) in ((s[0], s) for s in sources)
             if key in puts and puts[key].options and puts[key].options[0].count >= 2
             and min(rect[2] - rect[0], rect[3] - rect[1]) <= span + 1]
    if under and not straight and not both and standing is None:
        lj2 = lj.with_goals(lj.goals)
        lj2.under = frozenset(under)
        out.append(Variant(lj2, None, tier, sub or job, options=options, note=note))
    return out


# -- one net of a lane pair, grown over what stands (the finish, W9) ------------------------------
def member_job(job, i):
    """Member ``i`` (0 the left net, 1 the right) of a lane pair's job as a net of its own: its
    drivers, and the pair's consumers it has a part in (every machine, every belt end of both,
    its own alone ends)."""
    left, right, pair = job.parts
    part = (left, right)[i]
    other = "r" if i == 0 else "l"
    alone = job.alone or {}
    goals = [g for g in pair.goals if alone.get((tuple(g[0]), g[1])) != other]
    return routemod.NetJob(part.net, starts=list(part.starts), sources=list(part.sources),
                           drops=dict(part.drops), goals=goals, taps=list(pair.taps),
                           owners=list(job.owners), anchors=dict(job.anchors),
                           items=part.items or job.items)


def _member(cat, job, i, ctx, standing, delta, straight):
    """The variant of one net of a lane pair over what stands of the pair (``Standing`` with
    ``lanes``: the other net is ``FOREIGN`` on the belts they share). The net is id 1 on its
    own lane (the left net on L); an end of both wants the other net beside it, an end of its
    own alone wants no other. No machine-to-machine hand: one would bring a consumer of both
    this net alone."""
    left, right, _pair = job.parts
    part = (left, right)[i]
    sub = member_job(job, i)
    me = 1
    both = (me, ls.FOREIGN) if i == 0 else (ls.FOREIGN, me)
    alone = job.alone or {}

    def needs(t, h):
        if alone.get((tuple(t), h)) is None:
            return both
        ln = job.alone_lane.get((tuple(t), h))
        if ln is not None:
            return (me, ls.EMPTY) if ln == "L" else (ls.EMPTY, me)
        return (me, me) if part.starts else (me, ls.EMPTY)
    return _plain(cat, sub, ctx, standing, delta, straight, sub=sub, needs=needs,
                  tap_need=both, tap_net=job.net, direct=False)


# -- lanes asked: a pair, a wide net, a pin -------------------------------------------------------
def _members(job):
    """[(id, the NetJob of that id's drivers)] and the NetJob of the consumers."""
    if job.parts:
        left, right, pair = job.parts
        return [(A_, left), (B_, right)], pair
    return [(A_, job)], job


def links(cat, job, grid, ctx):
    """The machine-to-machine hands of a pair, a wide net or a pin whose drivers are all
    machines and that has no belt end: one inserter from each driver into each consumer it
    stands beside (``lanesearch.hand_link``, the search's one inserter move). -> (plan,
    ridden, rest) or None when no consumer is joined so. ``ridden``: the (driver, consumer)
    pairs another net's hand already joins (``NetJob.shared``, Rory 11-11); ``rest``: the job
    of the consumers left (some driver hands to them by no inserter), or None.

    A machine that drives both nets of a pair is one driver (one hand into a consumer carries
    both), and a consumer joined to every driver by a hand takes nothing from the belt: only
    the rest go to the search. Decided for the pair as one, before its two ids are searched:
    ``lanesearch._direct_links`` links one id at a time, and a consumer only one net of the
    pair reaches by hand still needs the belt to bring both."""
    members, cons = _members(job)
    if any(p.starts for _i, p in members) or cons.goals or not cons.taps:
        return None
    if any(p.drops for _i, p in members):
        return None                # a drill hands to nothing: its belt is the search's
    shared = getattr(job, "shared", None) or {}
    sources = list({k: (k, r) for _i, p in members for k, r in p.sources}.values())
    hands, ridden, apart, taken = [], [], set(), set(job.ends())
    for sk, src in sources:
        for tk, dst in cons.taps:
            if (sk, tk) in shared:
                ridden.append((sk, tk))
                continue
            # the kinds the net's settings allow (P2), the one its flow asks first
            _k, names = routemod._link_hands(cat, job.net, sk, tk, ctx=ctx)
            got = (routemod._hand_link(src, dst, grid, taken, names=names, ctx=ctx)
                   or [None])[0]
            if got is None:
                apart.add(tk)
                continue
            taken.add(steinermod.plan_tile(got))
            hands.append((tk, got))
    rest = [t for t in cons.taps if t[0] in apart]
    if len(rest) == len(cons.taps):
        return None
    plan = [h for tk, h in hands if tk not in apart]
    ridden = [p for p in ridden if p[1] not in apart]
    if not rest:
        return plan, ridden, None
    if job.parts:
        left, right, pair = job.parts
        part = routemod._replace(pair, taps=rest)
        sub = routemod._replace(job, taps=list(left.taps) + list(right.taps) + rest,
                                parts=(left, right, part), shared={})
    else:
        sub = routemod._replace(job, taps=rest, shared={})
    return plan, ridden, sub


def start_lanes(part, t, h, me, port_lanes=True):
    """The lanes (L, R) a belt start of ``part`` holds as it comes in, for its tree's id ``me``:
    what the lane trace of the sealed unit behind it puts there (``NetJob.feeds``, the trace the
    judge reads in ``pairs._lanes_hold``), its items as ``me``, an empty lane ``EMPTY``, another
    net's items ``FOREIGN``. A start no unit traced carries the net on both lanes, as before.

    exp10 (P5-NOTES item 14): phase 1's coal port puts its coal on the right lane alone; taken
    as coal on both, the coal could not run straight into the pair's belt with the ore
    side-loaded onto the free left lane (the search saw coal on the ore's lane), and the pair
    was placed round the whole miner stack.

    A start at an in-port of one item whose lane the port gives (``NetJob.start_lane``,
    ``route._shared_port_lane``) holds the net on that lane alone, the other empty."""
    lane = (getattr(part, "start_lane", None) or {}).get((tuple(t), h)) if port_lanes else None
    if lane in ("L", "R"):
        return (me, ls.EMPTY) if lane == "L" else (ls.EMPTY, me)
    back = (int(t[0]) - routemod._DX[h], int(t[1]) - routemod._DY[h])
    feed = (getattr(part, "feeds", None) or {}).get(back)
    if not feed:
        return (me, me)
    items = set(part.items or ())

    def tok(got):
        got = set(got)
        if not got:
            return ls.EMPTY
        return me if items and got <= items else ls.FOREIGN
    lanes = (tok(feed.get("L", ())), tok(feed.get("R", ())))
    if me not in lanes:
        return (me, me)       # the trace finds nothing of the net here: as a start no unit traced
    return lanes


def _paired_starts(job):
    """The starts a paired pair's two nets come in on together (a paired port)."""
    left, right, pair = job.parts
    return list(pair.starts) or [s for s in left.starts if s in right.starts]


def _asked(cat, job, ctx, delta, flip, standing=None, straight=False, port_lanes=True):
    """A pair's, a wide net's or a pin's LaneJob: its ids' belt ends carrying themselves on
    both lanes, their machine drivers (a ``Put`` each), the consumers as goals in lanes. An
    end of a pair that takes one net's item alone (``NetJob.alone``) wants that net and
    nothing else: on both lanes where the net comes in on a belt, else on the lane a drop
    gives it (``flip``: the other one). -> (LaneJob, {machine key: every option}).

    5.0.1 (exp10): a paired pair with makers is two ids too. The left net's tree starts at the
    paired port holding (A, B), so every belt of it carries the right net on its right lane, and
    the right net's makers drop onto it as a host where that lane holds B: each maker's drop
    lands on its own net's lane, as the lane trace has it (one id for both let a maker on the
    wrong side drop onto the other net's lane)."""
    members, cons = _members(job)
    k = kind(job)
    paired = k == "paired"
    together = _paired_starts(job) if paired else []
    hands = _hands(job, ctx)
    drives = {}
    for i, part in members:
        for key, _rect in part.sources:
            drives.setdefault(key, set()).add(i)
    starts, sources, puts, hands_of = {}, {}, {}, {}
    mined = {}
    for _i, part in members:
        mined.update(mines(part))
    from . import lanes as lanesmod
    long_rate = lanesmod.inserter_rate("long-handed-inserter", onto_belt=True, cat=cat) or 0.0
    for i, part in members:
        net = job.net if k not in ("pair", "paired") else part.net
        if paired:
            own = [s for s in part.starts if s not in together]
            starts[i] = ([(t, h, (A_, B_)) for t, h in together] if i == A_ else []) \
                + [(t, h, start_lanes(part, t, h, i, port_lanes)) for t, h in own]
        else:
            starts[i] = [(t, h, start_lanes(part, t, h, i, port_lanes)) for t, h in part.starts]
        rows = []
        for key, rect in part.sources:
            if key in mined and not mined[key][2]:
                rows.append((key, rect))       # a drill: its drop tile, no hand
                continue
            # a source whose flow a long hand carries too may use one at once, at its price
            # (else the short hands first: a long hand moves less than the flow asks)
            flow = ctx.need.get((net, key, "out"))
            if flow is not None and long_rate and flow <= long_rate + 1e-9:
                hands_of[key] = ctx.hands[-1]
            if len(drives[key]) > 1:
                # a machine that drives both nets of the pair: ``LaneJob.puts`` is by machine,
                # and its two nets' flows differ, so it is listed once per hand its flow asks
                # (``route._link_k``), as before the options
                rows += [(key, rect)] * routemod._link_k(net, src=key, ctx=ctx)
            elif key not in puts:
                puts[key] = _put(cat, net, key, rect, ctx, delta)
                rows.append((key, rect))
        sources[i] = rows
    if k == "pair":
        left, right = members[0][1], members[1][1]
        need = (A_ if left.drivers() else ls.EMPTY, B_ if right.drivers() else ls.EMPTY)
        nets = [left.net, right.net]
        ids = {i for i, n in ((A_, need[0]), (B_, need[1])) if n != ls.EMPTY}
        alone = getattr(job, "alone", None) or {}
    elif paired:
        left, right = members[0][1], members[1][1]
        need, nets, ids = (A_, B_), [left.net, right.net], {A_, B_}
        puts_on = [bool(p.sources or [s for s in p.starts if s not in together])
                   for p in (left, right)]
        if puts_on[0] and not puts_on[1]:
            # the right net puts nothing on (only its consumers and the port): no tree of its
            # own; it rides on the left net's tree from the paired start, its id the right
            # lane's token there
            nets, ids = [left.net], {A_}
            starts.pop(B_, None)
            sources.pop(B_, None)
        elif puts_on[1] and not puts_on[0]:
            # only the right net's makers put items on: its tree holds the paired start (id 1,
            # the left net the token 2 on the left lane), so a maker's drop roots on it at the
            # lane that holds its net, as one net's drivers join one tree
            right_rows = sources.get(B_, [])
            nets, ids, need = [right.net], {A_}, (B_, A_)
            starts = {A_: [(t, h, (B_, A_)) for t, h in together]
                      + [(t, h, (A_, A_)) for t, h in right.starts if (t, h) not in together]}
            sources = {A_: right_rows}
        alone = getattr(job, "alone", None) or {}
        cons = routemod._replace(
            cons, goals=_once(list(cons.goals) + list(left.goals) + list(right.goals),
                              lambda g: (tuple(g[0]), g[1])),
            taps=_once(list(cons.taps) + list(left.taps) + list(right.taps), lambda t: t[0]))
    else:
        need = (A_, A_) if k == "wide" else (A_, ls.EMPTY) if job.pin == "L" else (ls.EMPTY, A_)
        nets, ids, alone = [job.net], {A_}, {}

    def need_of(t, h):
        side = alone.get((tuple(t), h))
        if side is None:
            return need
        me, part = members[0] if side == "l" else members[1]
        ln = job.alone_lane.get((tuple(t), h))
        if ln is not None:
            return (me, ls.EMPTY) if ln == "L" else (ls.EMPTY, me)
        if part.starts:
            return (me, me)
        return (ls.EMPTY, me) if flip else (me, ls.EMPTY)
    options = {}
    goals = [ls.Fixed(f"g{i}", t, h, need_of(t, h)) for i, (t, h) in enumerate(cons.goals)]
    def takes(key):
        """(ids, need) of a consumer machine: a pair's machine that takes one net's item alone
        (by the sizing's asks, ``ctx.need``) is that net's end only, its hand picking that lane,
        the other lane free for the other net to pass it (exp10: IronStart's gear makers take
        plates off the trunk that carries their gears on the other lane; as ends of both they
        asked the gears to reach their own makers, and the gears were placed a belt of their own)."""
        if k != "pair" or len(ids) < 2:
            return ids, need
        asked = {i for i, part in members
                 if (ctx.need or {}).get((part.net, key, "in")) is not None}
        if not asked or asked == ids:
            return ids, need
        return asked, tuple(n if n in asked else ls.ANY for n in need)
    goals += [_tap(cat, job.net, key, rect, *takes(key), ctx, delta, hands, options)
              for key, rect in cons.taps]
    if not goals:
        return None, options
    rates = dict(job.rates)
    lj = ls.LaneJob(nets, starts, sources, goals, hands=hands, hands_of=hands_of, rates=rates,
                    cap=routemod._lane_cap(cat, job.net, ctx) if rates else None,
                    arms=ctx.arms, puts=puts,
                    far_last=_far_last(job, ctx, delta), mines=mined, straight=straight,
                    standing={A_: standing} if standing is not None and k != "pair" else None)
    # exp10: the ids whose net is `any` (each driver reaches a consumer, not every one)
    lj.any_ids = frozenset(i for i, part in members if getattr(part, "any", False)) \
        if k in ("pair", "paired") else frozenset({A_}) if getattr(job, "any", False) \
        else frozenset()
    return lj, options


@dataclass
class PairSeed:
    """What stands of a lane pair that is no route of it yet (a seed, SPEC S4: pieces of one
    net's own belt, of the trunk, or both), for the pair searched whole (both ids, both orders):
    ``first`` {id: Standing} the tree of the id searched first, its own pieces and the trunk's;
    ``second`` {id: Standing} the other id's own pieces alone (it joins the first id's tree as
    any second net of a pair does). A pair grown a net at a time (``_member``) stands on a trunk
    both nets ride already; this is the pair when no trunk stands."""
    first: dict = field(default_factory=dict)
    second: dict = field(default_factory=dict)


def _lanes(cat, job, ctx, grid, delta, tier0=0, links_=(), ridden=(), taken=(), standing=None,
           straight=False):
    """The variants of a pair, a wide net or a pin on ``grid``: per lane an alone end's drop
    gives it (a tier each), per order of the ids, with no meet point and with each of
    ``pairs.joins``' best. -> (variants, why)."""
    members, cons = _members(job)
    k = kind(job)
    one = k not in ("pair", "paired")
    meets = [None]
    if grid is not None and k == "pair" and all(p.drivers() for _i, p in members):
        left, right, pair = job.parts
        meets += pairsmod.joins(grid, left, right, pair, job.ends())[:MEETS]
    # an end of one net alone whose net comes from machines wants it on the lane their drops
    # give it: the one lane first, the other where that routes nothing
    dropped = not one and any(not (members[0][1] if s == "l" else members[1][1]).starts
                              for s in (job.alone or {}).values())
    seeded = standing if isinstance(standing, PairSeed) else None
    if seeded is not None:
        standing = None
    # an in-port of one item into a net of the pair (``route._shared_port_lane``): its item
    # taken on the pair's lane for that net alone first (the other net may share the belt from
    # the port on), then on both lanes as before, where the first routes nothing
    ported = k == "pair" and any((getattr(p, "start_lane", None) or {}) for _i, p in members)
    out = []
    for m, port_lanes in enumerate((True, False) if ported else (True,)):
        for n, flip in enumerate((False, True) if dropped else (False,)):
            lj, options = _asked(cat, job, ctx, delta, flip, standing, straight=straight,
                                 port_lanes=port_lanes)
            if lj is None:
                return [], "no belt goal or tap"
            # a paired pair's left net holds the port: it goes first, the right one's makers drop
            # onto its tree
            for order in ([(A_,)] if one or len(lj.nets) == 1 else [(A_, B_)] if k == "paired"
                          else [(A_, B_), (B_, A_)]):
                for hub in meets:
                    goals = list(lj.goals)
                    if hub is not None:
                        goals.append(ls.Way("meet", hub[0], (A_, B_), nets={order[0]},
                                            edir=hub[1]))
                    v_lj = lj.with_goals(goals) if hub is not None or seeded is not None else lj
                    if seeded is not None:
                        v_lj.standing = seeded.of(order)
                    v = Variant(v_lj, [order], tier0 + n + 2 * m, job, links_, ridden, taken,
                                hub, flip, options=options)
                    v.port_lanes = port_lanes
                    out.append(v)
    return out, ""


def build(cat, job, ctx, standing=None, hosts=(), delta=None, straight=False, grid=None,
          relax=True, member=None):
    """The LaneJob variants of ``job`` (``route.NetJob``), in tiers: -> ``Variants`` (a list
    of ``Variant``; empty, with ``why``, for a net that is no lane job).

    ``ctx``: the route's settings (``routesettings.RouteCtx``); ``standing`` (``lanesearch.Standing``):
    what stands of a plain net, its tree's seed (5.0 step 3); ``hosts``: not read here, ``run``
    is handed them; ``delta`` (``Delta``): what this search changes; ``straight``: no turn
    (``LaneJob.straight``); ``grid``: the ground, for a pair's meet points and the
    machine-to-machine hands of a job with lanes asked (none: neither is offered); ``relax``
    False: a wide net or a pin is not offered on any lane (the caller has a wider box to
    search its lanes in first).

    The finish, W9: ``standing`` seeds every kind. A wide net's or a pin's tree is its one
    id's, seeded as a plain net's is; a pair that comes in paired is one net on both lanes; a
    pair is grown a net at a time (``member`` 0 or 1: that net's variant over what stands of
    the pair, ``_member``), the other net's items a passenger on the belts they share."""
    delta = delta or Delta()
    out = _build(cat, job, ctx, standing, delta, straight, grid, relax, member)
    for v in out:
        if v.job is not None:
            # a balance net (NetJob.even) places no splitter
            if getattr(job, "even", False):
                v.job.branch = False
    return out


def _build(cat, job, ctx, standing, delta, straight, grid, relax, member):
    out = Variants()
    k = kind(job)
    if member is not None:
        out += _member(cat, job, member, ctx, standing, delta, straight)
        return out
    if k == "plain":
        gl = getattr(job, "goal_lane", None) or {}
        sl = getattr(job, "start_lane", None) or {}
        if sl:
            # 5.0.2 (Rory 12-08: a net's items go only from its own drivers to its own
            # consumers): a start on a paired belt whose other lane belongs to another net;
            # every end takes only the net's own lane (a connector, a side-load into an
            # underground entrance, stops the other)
            pend = (ls.PENDING, ls.PENDING)
            asks = {"L": (1, ls.EMPTY), "R": (ls.EMPTY, 1)}
            out += _plain(cat, job, ctx, standing, delta, straight,
                          needs=lambda t, h: asks[gl[(tuple(t), h)]]
                          if (tuple(t), h) in gl else pend,
                          tap_need=pend, stubs=bool(gl), start_lane=sl)
            return out
        soft = getattr(job, "goal_lane_soft", None) or {}
        if soft:
            # an in-port of one item into a lane pair's net (``route._shared_port_lane``): its
            # lane is asked only where the pair's route took the item on it alone (the pair's
            # other net then shares the belt from the port on); else the net on any lane
            gl = {g: ln for g, ln in gl.items()
                  if g not in soft or getattr(soft[g], "port_lanes", False)}
        if gl:
            # 5.0.2: an end at a paired port asks the lane the port declares its items on,
            # the other empty (a side-load, a drop or a belt placed along it puts them there)
            # (a stub, the search's side-load onto a belt nothing feeds from behind, squeezes a
            # belt that holds the net on both lanes onto the near one)
            asks = {"L": (1, ls.EMPTY), "R": (ls.EMPTY, 1)}
            # pass 38 (F1, H1): an end whose belt another net's lane shares: the other lane
            # is that net's or empty, never this net's
            shared = {"L": (1, ls.FOREIGN), "R": (ls.FOREIGN, 1)}
            sg = getattr(job, "shared_goals", None) or set()
            out += _plain(cat, job, ctx, standing, delta, straight,
                          needs=lambda t, h: (shared if (tuple(t), h) in sg else asks)[
                              gl[(tuple(t), h)]]
                          if (tuple(t), h) in gl else (ls.ANY, ls.ANY), stubs=True)
            if out and all((tuple(t), h) in soft for (t, h) in gl):
                # an in-port of one item into a lane pair's net only (``route.
                # _shared_port_lane``): where its lane routes nothing, the net on any lane, as
                # before (exp10: phase 2's plates come up the furnace column on one lane, which
                # the column's own unit trace cannot know; the whole layout's trace does)
                out += _plain(cat, job, ctx, standing, delta, straight,
                              tier=1 + max(v.tier for v in out))
            return out
        out += _plain(cat, job, ctx, standing, delta, straight)
        return out
    if k == "paired":
        # no machine-to-machine links: the job holds both nets' ends as one, and a link from a
        # left driver into a right-only consumer would carry the wrong item
        left, right, _pair = job.parts
        if left.sources or right.sources:
            # 5.0.1 (exp10; Rory 12-08: "put nets where they go"): makers put each net onto its
            # own lane, two ids (``_asked``), and nothing else: one id for both would let a
            # maker drop onto the other net's lane. Grown anew, never over what stands as one id
            vs, why = _lanes(cat, job, ctx, grid, delta, 0, straight=straight)
            out += vs
            if not vs:
                out.why = why
            return out
        # a pass-through (no maker): the port's two lanes as one id on both; every belt end
        # asks both, and the route judge refuses a layout whose lane gets a foreign item
        out += _plain(cat, flat(job), ctx, standing, delta, straight, both=True)
        return out
    tier = 0
    # (over what stands no hand is placed before the search: the tree has them)
    got = links(cat, job, grid, ctx) if grid is not None and standing is None else None
    if got is not None:
        plan, ridden, rest = got
        if rest is None:
            out.append(Variant(None, None, 0, job, plan, ridden))
            return out
        # the consumers left by the lane goal, the direct hands standing; when they find no
        # way the whole job is searched (the hands may have taken its way out)
        taken = routemod._tiles_of(plan)
        vs, _why = _lanes(cat, rest, ctx, _over(grid, taken), delta, 0, plan, ridden, taken)
        out += vs
        tier = 1 + max([v.tier for v in vs] or [0])
    vs, why = _lanes(cat, job, ctx, grid, delta, tier, standing=standing)
    out += vs
    if not vs and not out:
        out.why = why
        return out
    if k in ("wide", "pin") and vs and relax and standing is None:
        # no join for its lanes routes: the net on any lane, as it went before it asked
        # (2.0.54), and the report says so
        what = "both lanes" if k == "wide" else f"lane {job.pin}"
        any_lane = routemod._replace(job, wide=False, pin=None, rates={})
        out += _plain(cat, any_lane, ctx, None, delta, straight,
                      tier=1 + max(v.tier for v in out),
                      note=f"one lane: no join for {what} routes", sub=any_lane)
    return out


# -- the search -----------------------------------------------------------------------------------
def whole(v, res):
    """Did ``res`` route variant ``v``: no problem, and every id's goals met."""
    if res is None:
        return True
    return not res.problems and all(set(v.job.goals_of(me)) <= res.trees[me].met()
                                    for me in res.trees)


def lacks(v, res):
    """(ends left short, the items/s they lack) of a variant that routed."""
    n, gap = 0, 0.0
    for tree in (res.trees.values() if res is not None else ()):
        for k, info in tree.short.items():
            end = v.job.goals[k] if isinstance(k, int) else v.job.puts.get(k)
            n += 1
            gap += max(0.0, (getattr(end, "flow", None) or 0.0) - info.get("carried", 0.0))
    return n, round(gap, 6)


def run(grid, variants, ctx, limit=60000, hosts=(), accept=None):
    """Search ``variants`` on ``grid``, a tier at a time: the cheapest of a tier's variants
    that routes whole (``whole``) and that ``accept(variant, result)`` takes, else the next
    tier's. ``accept`` -> (what the caller places, "") or (None, why); none: every routed
    variant is taken. ``hosts``: the standing carriers (``lanesearch.route``).
    -> (variant, result, what ``accept`` gave) or (None, None, why). A variant with no LaneJob
    (its hands are the whole route) has no result."""
    why = judged = ""
    for tier in sorted({v.tier for v in variants}):
        done = []
        for n, v in enumerate(v for v in variants if v.tier == tier):
            if v.job is None:
                done.append((0.0, n, v, None))
                continue
            res = ls.route(_over(grid, v.taken), v.job, hosts, costs=ctx.lane_costs,
                           limit=limit, orders=v.orders)
            if not whole(v, res):
                met = sum(len(t.met()) for t in res.trees.values())
                why = why or "; ".join(res.problems[:3]) or \
                    f"{len(v.job.goals) - met} consumers not reached"
                continue
            if v.job.thru and not all(ls.thru_apart(t, v.job) for t in res.trees.values()):
                # a through belt its machines' drops were to be kept apart from
                # (``thru_of``) that found no lane of its own: the net as any plain net
                continue
            done.append((res.cost, n, v, res))
        for _cost, _n, v, res in sorted(done, key=lambda r: r[:2]):
            if accept is None:
                v.before = why
                return v, res, None
            v.before = judged or why
            got, bad = accept(v, res)
            if got is not None:
                return v, res, got
            judged = judged or bad
    return None, None, judged or why or getattr(variants, "why", "") or "no variant routes"
