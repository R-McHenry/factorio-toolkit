"""Finding a plan: from a goal to a timetable in the time given (``find``). Needs the solver."""
from __future__ import annotations

import numpy as np

from fk.api import Misuse

from .order import Clock, cut_long, first, prune, search as _search, settle, shorten
from .program import GaveUp, Program
from .world import World

#: a technology the goal does not need is in the first plan where it costs under this share of it all,
#: and is tried by the search under the second
CHEAP, DEAR = 0.02, 0.5
TAIL = 6                        # steps after the last technology
FINER = (1.3, 1.6)              # the steps are cut to so many times their first number


def find(goal, learn, state, *, need, share, extras, allow, without, place, carry, well, seconds, search,
         seed, say):
    """(the timetable as plain data, orders asked, orders kept)."""
    say = say or (lambda line: None)
    clock = Clock(seconds)
    f_techs = need[1]
    if extras is None:
        chosen = {t for t, s in share.items() if s <= CHEAP}
        options = {t for t, s in share.items() if s <= DEAR}
    else:
        chosen = options = set(extras)
        for t in extras:
            if t not in f_techs:
                raise Misuse(f"{t} cannot be researched here")
    w = World(goal, learn, state=state, allow=allow, without=without, extras=chosen | options, well=well,
              need=need)
    start = set(w.must)
    for t in chosen:
        start |= f_techs[t] - w.known
    T = first(w, start)
    n = max(max(T.values(), default=0) + (TAIL if goal else 0), TAIL + 2)
    if not goal:                            # the plan ends when the last technology opens
        T[max(T, key=T.get)] = n
    P = Program(w, n, place=place, carry=carry, limit=max(20.0, seconds / 3))
    say(f"  {len(w.items)} items, {len(w.recipes)} recipes, {len(T)} technologies, {P.n} steps"
        + (f"; beside what the goal needs: {', '.join(sorted(start - w.must))}" if start - w.must else ""))
    p = _begin(P, T, clock, say)
    p = shorten(P, T, p, clock, near=0.02 * min(p.minutes, 60 + p.minutes / 4), twice=False, say=say)
    if start - w.must and p.owed < 0.5 and p.done > 0.9:
        p = prune(P, p, options, clock, say=say)
        try:
            p = shorten(P, p.T, P.solve(p.T, p.dt), clock, reach=0.2, near=0.01 * p.minutes, twice=False,
                        say=say)
        except GaveUp:
            pass
    asked = better = 0
    for times in FINER:
        if search > 0 and times == FINER[-1]:       # a question costs less before the last cut
            say(f"  {p.minutes:.1f} min; looking for a better order")
            p, asked, better = _search(P, p, Clock(search), options=sorted(options - w.must), seed=seed,
                                       say=say)
            clock = Clock(0.4 * seconds)
        elif clock.left < 0.2 * seconds and p.holds:
            break
        T, dt, N = cut_long(P, p.T, p, int(n * times))
        try:
            p = shorten(P, T, P.solve(T, dt), clock, reach=0.3, near=0.003 * p.minutes, say=say)
        except GaveUp:
            break
    q = settle(P, p)
    if q is None:
        raise Misuse("no plan that holds was found in the time given: give it more (seconds=)")
    return P.timetable(q), asked, better


def _begin(P, T, clock, say):
    """A first solved plan: equal lengths, longer until most of the goal is in reach."""
    minutes, p = 60.0, None
    for _ in range(12):
        try:
            p = P.solve(T, np.full(P.n, minutes * 60 / P.n))
            if P.spread(p):                             # now with belts for the way across
                p = P.solve(T, p.dt)
            say(f"    in {minutes:.0f} min: {p.done:.2f} of the goal, {p.owed:.1f} technologies owed")
            if p.done > 0.6 and p.owed < 0.25 * max(4, len(T)):
                return p
        except GaveUp as e:
            say(f"    in {minutes:.0f} min: the solver gave up ({e})")
        minutes *= 1.6
        if clock.left < 0:
            break
    if p is None:
        raise Misuse("the solver found no plan at all: fewer things allowed make a smaller program")
    P.fine = max(P.fine[0], minutes), max(P.fine[1], 5 * minutes)
    return p
