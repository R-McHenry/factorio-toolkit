"""When each technology opens, and how long each step lasts: a first order found from the goal, the
lengths found by small moves, and a search for a better order.

A technology gets a step of its own in the first order, sorted by how long the longest chain of what it
needs would take to research. Since the lengths of the steps are free, only the order matters; two that
should open together end up seconds apart. ``shorten`` then moves the lengths: it asks the program with
free lengths where to go, checks the answer with the lengths held, and trusts it more or less as it turned
out. ``search`` tries other orders, and technologies the goal does not need, one question each.
"""
from __future__ import annotations

import math
import random
import time

import numpy as np

from .program import GaveUp, Program
from .world import packs


def weights(w) -> dict:
    """{technology: how far down its longest chain ends}: each link counts by its cost, tamely."""
    out = {}

    def far(k):
        if k not in out:
            many = w.units[k] * sum(packs(w.f, k).values())
            out[k] = 0.6 if not many else 0.5 + 0.35 * math.log10(1 + many)
            out[k] += max([far(p) for p in w.before[k]] or [0.0])
        return out[k]
    for k in w.techs:
        far(k)
    return out


def gap(w, k) -> int:
    """Steps between a technology and one before it: two where a machine must first dig something."""
    return 2 if k in w.dug else 1


def first(w, chosen) -> dict:
    """The first order: {technology: the step it opens in}, one a step."""
    far, T, t = weights(w), {}, 0
    for k in sorted(chosen, key=lambda k: (far[k], k)):
        t = max([t + 1, w.soonest] + [T[p] + gap(w, k) for p in w.before[k] if p in T])
        T[k] = t
    return T


def mend(w, T, n, moved=None):
    """The order made right after a move: what a technology needs opens before it. ``moved`` is the one
    that keeps its step where it can: what it needs is pulled forward. None where it does not fit: a
    technology opens with a step to go, or at the very end where technologies are all there is to do."""
    T = dict(T)
    if moved in T:
        todo = [moved]
        while todo:
            k = todo.pop()
            for p in w.before[k]:
                if p in T and T[p] > T[k] - gap(w, k):
                    T[p] = T[k] - gap(w, k)
                    todo.append(p)
    T = {k: max(w.soonest, t) for k, t in T.items()}
    changed = True
    while changed:
        changed = False
        for k in T:
            for p in w.before[k]:
                if p not in T:
                    return None
                if T[p] + gap(w, k) > T[k]:
                    T[k], changed = T[p] + gap(w, k), True
    return T if max(T.values(), default=0) <= (n - 1 if w.goal else n) else None


class Clock:
    """Time left of so many seconds."""

    def __init__(self, seconds):
        self.start, self.end = time.time(), time.time() + seconds

    @property
    def left(self) -> float:
        return self.end - time.time()

    @property
    def spent(self) -> float:
        return time.time() - self.start


#: times in all a plan may ask for more than it was solved with (longer ways, stronger attacks) before ``shorten`` leaves it: one that
#: brings on itself more biters than it can stop never settles
SWINGS = 12


def shorten(P: Program, T, p, clock, *, reach=0.5, near=0.05, twice=True, say=None):
    """Better lengths by small moves from ``p``, a solved plan with its lengths held: ask the program
    with free lengths, hold the lengths it chose, and where that leaves a debt ask once more close by to
    put it right. Stops when a move saves under ``near`` minutes, or with ``twice`` two in a row. The
    best plan by merit."""
    flat = swings = 0
    while clock.left > 0 and reach > 0.01:
        try:
            grown = P.spread(p)                         # its factory asks for longer ways: ``p`` no longer counts
            hoped = P.solve(T, p.dt, p.N, reach)
            if P.price(hoped):                          # ways with modules that would pay
                hoped = P.solve(T, p.dt, p.N, reach)
            got = P.solve(T, hoped.dt)
            if got.merit - hoped.merit > 0.02 * hoped.minutes:
                right = P.solve(T, P.solve(T, hoped.dt, hoped.N, 0.35 * reach).dt)
                got = min(got, right, key=lambda x: x.merit)
        except GaveUp:
            reach *= 0.4
            continue
        want, have = p.merit - hoped.merit, p.merit - got.merit
        if grown:
            if say:
                say(f"    {clock.spent:5.1f} s: longer ways: hoped {hoped.merit:.2f}, got {got.merit:.2f} ({got.minutes:.1f} min, "
                    f"{got.owed:.3f} owed, {got.done:.3f} of the goal), reach {reach:.2f}")
            reach = min(0.5, reach * (1.0 if got.merit - hoped.merit < 0.05 * hoped.minutes else 0.7))
            p, swings = got, swings + 1
            if swings >= SWINGS:
                break
            continue
        if say:
            say(f"    {clock.spent:5.1f} s: {p.merit:.2f} min, hoped {hoped.merit:.2f}, got {got.merit:.2f} "
                f"({got.minutes:.1f} min, {got.owed:.3f} owed, {got.done:.3f} of the goal), reach {reach:.2f}")
        if have > 1e-3:
            p = got
            flat = flat + 1 if have < near else 0
            share = have / max(1e-9, want)
            reach = min(0.5, reach * (1.6 if share > 0.7 else 1.0 if share > 0.4 else 0.7))
        else:
            reach *= 0.4
        if flat >= 1 + twice or want < near / 3:
            break
    return p


def cut_long(P: Program, T, p, steps):
    """Finer steps: the longest is cut in two until there are ``steps``. (T, lengths, what stands)."""
    T, dt, N = dict(T), list(p.dt), list(p.N)
    while len(dt) < steps:
        t = int(np.argmax(dt))
        dt[t] /= 2
        dt.insert(t, dt[t])
        N.insert(t, N[t])
        P.cut(t)
        T = {k: v + (v > t) for k, v in T.items()}
    return T, np.array(dt), np.array(N)


def settle(P: Program, p, sound=lambda q: True):
    """The plan with every debt paid: its lengths stretched as little as it takes, with nothing done that
    need not be, and ``sound(plan)``: what the audit says of it. None where three times as long does not do; one that
    holds here and is not sound is given back all the same, for the audit to name what is wrong."""
    grow, q, held = 1.0005, None, None
    while grow < 3.0:
        try:
            P.spread(q or p, more=True)
            q = P.solve(p.T, p.dt * grow, neat=q or p)
            if q.holds and P.far_enough(q):
                held = q
                if sound(q):
                    return q
        except GaveUp:
            pass
        grow = 1 + (grow - 1) * 1.8
    return held


def moves(w, T, n, rng, options):
    """Other orders one step away: (words, order), in random turn."""
    out, end = [], max(T.values(), default=0)
    for k in T:
        if T[k] == end and not w.goal:
            continue                            # the last one, at which the plan ends
        for d in (-1, 1, -2, 2, 3, -4):
            if w.soonest <= T[k] + d <= n - 1:
                out.append((k, d))
    for k in options:
        out += [(k, None)] * 3
    rng.shuffle(out)
    for k, d in out:
        if d is None and k in T:                # learn it no more, nor what only it needed
            U = without(w, T, k, options)
            if U is None:
                continue
            yield f"without {k}", U
        elif d is None:
            U, todo = dict(T), [k]
            while todo:
                x = todo.pop()
                todo += [p for p in w.before[x] if p not in U and p not in todo]
                U.setdefault(x, 0)
            low = max([T[p] for x in U if x not in T for p in w.before[x] if p in T] or [0]) + 1
            at = rng.randint(low, max(low, n - 4))
            for x in U:
                if x not in T:
                    U[x] = at
            U = mend(w, U, n)
            if U is not None:
                yield f"with {k} at step {U[k]}", U
        else:
            U = mend(w, dict(T, **{k: T[k] + d}), n, k if d < 0 else None)
            if U is not None and U != T:
                yield f"{k} {'earlier' if d < 0 else 'later'} ({T[k]} to {U[k]})", U


def ask(P: Program, T, p, reach):
    """What the program with free lengths hopes for with the order ``T`` near the plan ``p``. Where a
    module or a beacon opens that did not before, its ways are priced first and it is asked again."""
    q = P.solve(T, p.dt, p.N, reach)
    new = {r for t in T if t not in p.T for r in P.w.f.techs[t].unlocks}
    if new & {*P.w.modules, *P.w.beacons} and P.price(q):
        q = P.solve(T, p.dt, p.N, reach)
    return q


def without(w, T, k, keep=()):
    """The order without ``k``, what needs it, and what was learned for it alone (``keep`` stay)."""
    gone = {k}
    while True:
        more = {x for x in T if x not in gone and any(p in gone for p in w.before[x])}
        if not more:
            break
        gone |= more
    if gone & w.must:
        return None
    U = {x: t for x, t in T.items() if x not in gone}
    while True:
        idle = [x for x in U if x not in w.must and x not in keep and not any(x in w.before[y] for y in U)]
        if not idle:
            return U
        for x in idle:
            del U[x]


def prune(P: Program, p, helpers, clock, *, say=None):
    """The plan without the technologies the goal does not need that do not pay: each is left out once,
    the dearest first, and stays out where the program hopes for no more minutes without it."""
    w, reach = P.w, 0.12
    price = lambda k: w.units[k] * sum(packs(w.f, k).values())
    try:
        for _ in range(3):
            base = P.solve(p.T, p.dt, p.N, reach)
            if not P.price(base):
                break
    except GaveUp:
        return p
    for k in sorted((x for x in p.T if x in helpers and x not in w.must), key=price, reverse=True):
        if clock.left <= 0:
            break
        T = without(w, p.T, k, helpers) if k in p.T else None
        if T is None:
            continue
        try:
            q = P.solve(T, p.dt, p.N, reach)
        except GaveUp:
            continue
        if say:
            say(f"    {k} is worth {q.merit - base.merit:+.2f} min" + ("" if q.merit > base.merit
                                                                       else ": left out"))
        if q.merit <= base.merit:
            p.T, base = T, q
    return p


def search(P: Program, p, clock, *, options=(), seed=1, say=None):
    """Other orders, each asked of the program with free lengths in one question; one that promises to be
    faster is followed up and kept if it is. Returns the best plan and how many were asked."""
    w, rng, asked, better, reach = P.w, random.Random(seed), 0, 0, 0.12
    while clock.left > 0:
        try:
            base = P.solve(p.T, p.dt, p.N, reach).merit
        except GaveUp:
            return p, asked, better
        found = False
        for words, T in moves(w, p.T, P.n, rng, options):
            if clock.left <= 0:
                break
            asked += 1
            try:
                q = ask(P, T, p, reach)
                if q.merit > base - 0.03:
                    continue
                r = shorten(P, T, P.solve(T, q.dt), Clock(min(12.0, clock.left)), reach=0.1, near=0.1)
            except GaveUp:
                continue
            if r.merit < p.merit - 0.01:
                if say:
                    say(f"    {clock.spent:5.1f} s: {words}: {p.merit:.2f} to {r.merit:.2f} min")
                p, found, better = r, True, better + 1
                break
        if not found and clock.left > 0:
            break                               # every order one step away was asked
    return p, asked, better
