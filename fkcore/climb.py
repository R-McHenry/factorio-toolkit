"""fkcore.climb: the effort ladder past rung 1, as a library script over the steps (SPEC P2, B9,
B13; PLAN-SPEC-RELEASE A8, in its cheap shape).

The router climbs rung 1 (the hands) by itself; the other rungs are tried only when the designer
asks (P2). ``climb`` is one way to ask, for one unit, from a script: judge the unit; where nets
are short, try each rung on a copy of the layout and judge it again; keep a try only when fewer
of the unit's nets are short than before. A unit's nets are the ones ``steps.route_unit``
routes for it: those whose innermost sealed module is the unit ("": those outside every one);
only they are judged, laid again or changed. The rungs, in the order tried:

- ``tier``: the belt tiers of the unit's nets chosen again (``steps.tier``) with faster belts
  allowed (``tier_allow``).
- ``route``: the unit's short nets laid again (``steps.route_unit``) under a raised ladder
  (``ladder``, the words of ``route --ladder``; default lanes, branch and width on). Only the
  toolkit's carriers of those nets are taken up; the designer's pieces and every other net
  stand as ground (S3).

Measured on the 15 examples the default build leaves short (12-08, each routed whole, hands
minimize, yellow belts): allowing red and blue took belt-switch from 45 short nets to 1,
red-chain from 26 to 6 and beacon-cells from 4 to 3; the raised ladder, laying every net again,
moved none of the 15.

The rungs inside the router (lanes, branch, ground, width: ``fkcore.ladder``) stay the router's;
this script only chooses the settings they run under and keeps what judges better. It changes
nothing in place: it returns the layout it chose, which a build script puts in place with
``b.take(layouts={factory: c.layout}, own=False)`` (a toolkit result the script chose between).

    c = climb.climb(b.flats["main"], b.layouts["main"], cat, "line/0")
    b.take(layouts={"main": c.layout}, own=False)
"""
from dataclasses import dataclass, field

from . import route as routemod
from . import rungs, steps

#: the rungs ``climb`` tries, in order
RUNGS = ("tier", "route")
#: the ladder the route rung lays the short nets again under
LADDER = "lanes auto, branch auto, width auto"
#: the belt tiers the tier rung may use
TIERS = ("yellow", "red", "blue")


@dataclass
class Climbed:
    """``climb``'s result: the layout it chose (the one it was given when no rung helped), the
    unit's judgement of it, the short nets before and after, and one report line a rung."""
    layout: object
    judged: object
    before: list
    after: list
    lines: list = field(default_factory=list)


def short_nets(judged):
    """The nets of a ``steps.Judged`` that are not complete, sorted."""
    return sorted(n for n, j in judged.nets.items() if j.status != "complete")


def unit_nets(flat, layout, unit=""):
    """The nets ``steps.route_unit`` routes for ``unit``: those whose innermost sealed module
    placed in ``layout`` is ``unit`` ("": those outside every one), sorted."""
    units = [u for u in routemod.unit_order(flat, layout) if u]

    def inner(net):
        return max((u for u in units if net.startswith(u + "/")), key=len, default="")
    return sorted(n for n in flat.nets if inner(n) == unit)


def _net_of(e):
    return e.owner[1:] if (e.owner or "").startswith("~") else None


def climb(flat, layout, cat, unit="", *, table=None, force=None, rungs_=RUNGS, ladder=LADDER,
          tier_allow=TIERS, keep=(), settings=None):
    """Climb past rung 1 for ``unit`` (a sealed module's path; "" the nets outside every one).
    -> Climbed.

    ``table``: the factory's ask table (``steps.asks``; worked here when not given). ``force``:
    a ``steps.Force`` (the hands the judge, the router and the tiers use). ``rungs_``: which of
    ``RUNGS`` to try, in that order. ``ladder``: the route rung's ladder words. ``tier_allow``:
    the tier rung's belts. ``keep``: nets the route rung never lays again (a held, manual or
    seeded net: what is the designer's lives in the net files, which this does not read; a
    row marked ``patch=`` is kept whatever). ``settings``: more of ``steps.route``'s keywords for the route rung
    (``bounds``, ``store``, ...)."""
    table = table or steps.asks(flat, cat)
    force = force or steps.Force()
    own = set(unit_nets(flat, layout, unit))

    def judge(lay):
        return steps.judge(flat, lay, cat, table, force=force, only=sorted(own))

    best, judged = layout, judge(layout)
    before = short_nets(judged)
    lines = []
    for rung in rungs_:
        short = short_nets(judged)
        if not short:
            break
        if rung == "route":
            gone = {"~" + n for n in short if n not in set(keep)}
            ground = best.copy(entities={k: e for k, e in best.entities.items()
                                         if e.owner not in gone or e.attrs.get("patch")})
            r = steps.route_unit(flat, ground, cat, unit, asks=table, hand_size=force.sizes,
                                 ladders=rungs.resolve(flat, build=rungs.parse(ladder)),
                                 **(settings or {}))
            cand, what = r.layout, f"route ({ladder})"
        elif rung == "tier":
            tiered = steps.tier({"": best}, {"": flat}, cat, allow=tier_allow, hand=force.hand,
                                bulk_hand=force.bulk_hand, tables={"": table}).layouts[""]
            # the unit's nets as the step chose them, every other entity as it stood
            ents = {k: e for k, e in best.entities.items() if _net_of(e) not in own}
            ents.update((k, e) for k, e in tiered.entities.items() if _net_of(e) in own)
            cand = best.copy(entities=ents)
            what = f"tier ({', '.join(tier_allow)})"
        else:
            raise ValueError(f"climb: no rung {rung!r} (the rungs are {', '.join(RUNGS)})")
        got = judge(cand)
        now = short_nets(got)
        taken = len(now) < len(short)
        lines.append(f"climb     {unit or 'the top level'}: {what}: {len(short)} short -> "
                     f"{len(now)}, {'taken' if taken else 'not taken'}")
        if taken:
            best, judged = cand, got
    return Climbed(best, judged, before, short_nets(judged), lines)
