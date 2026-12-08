"""fkcore.ladder: the settings one route runs with, as one object (router 5.0, PLAN-ROUTER
step 7; the survey behind it is docs/notes-50-globals.md).

``RouteCtx`` is what ``route.route_layout`` used to write into module globals before it
searched and put back afterwards: the hands, the sizing, the prices, the ribbon tiers, the soft
ground of a negotiated round. ``route_layout`` makes one and every router function is handed it
(``ctx``, keyword only). Nothing is saved and restored: a derived context (other prices for one
search, the soft ground of one round) is a copy made by ``priced`` or ``softened``, and the
caller's own stays as it was.

``Ladder`` holds the choices the effort ladder will climb for one scope: ``hands`` (a
``handopts.Settings``: each inserter type, the far row, the count), and one ``Choice`` each for
``lanes``, ``branch``, ``ground``, ``width``, ``tier`` and ``share``, plus ``effort`` (climbs
per unit). ``RouteCtx.ladders`` keys them by scope: ``""`` the build, a module path, or a net
name; ``ladder_of(net)`` resolves build < module < net. ``hands`` is read by the search, and
``ground`` by the unit loop ("off": the unit, or the one net, does not negotiate; its
``weight`` scales what the net pays for ground another net holds, ``fkcore.unitroute``).

The climb (the finish, W13; design section 2.3). After a unit's nets are laid, ``climb`` asks
the unit judge (``fkcore.flowcut.judge_unit``) what is short. A root shortfall the judge calls
router-bound names an element (``flowcut.cut``: a hand, a lane, a splitter, a belt); the
element's kind picks the rungs that could widen it (``PATH``), and the net's ladder says which
of them may be tried (``next_rung``):

==== ========== ===================================================================
rung the choice what one try is (``route._route_layout``'s ``acts``)
==== ========== ===================================================================
1    hands      the hold's ask raised to what the judge requires of its hands: the net
                grown over what stands with both rows of hands priced, then laid again
                with one option forced (``lanejob.Delta.forced``)
2    lanes      the net laid again with every driver's drops kept off a lane that has
                no room (``Delta.spread``)
3    branch     a splitter's thin branch to more hands laid and judged
                (``Delta.branch`` True); an output priority on the net's splitter; the
                net laid again with no splitter (``Delta.branch`` False)
4    ground     the ring tiles of the hold priced for the nets that stand on them;
                they and the net negotiate again (``unitroute.negotiate``)
5    width      a second belt: runs added from the source side of what
                binds to its sink side while the net's own measure rises
                (``fkcore.m2m.augment``, the lane search's ``_augment``); a number is
                the most belts across the net's narrowest cut
6    tier       a faster belt: the slowest tier that carries what the
                design asks, on the net's carriers that are asked more than theirs
                carries (``fkcore.tiers.ask``); a tier name is the fastest allowed
==== ========== ===================================================================

Rung 1 is the only rung climbed by default (PLAN-ROUTER, "Added 12-07 (Rory): concessions to
finish sooner"): rungs 2 to 6 are off until the designer turns them on (``auto`` or a fixed
value: ``route --ladder``, a ``.fk`` ``ladder`` line, a net file's ``# ladder:`` line;
``fkcore.rungs``). The ground rung's default is ``negotiate``: the unit's nets negotiate for the
ground as they are laid, and the climb does not negotiate them again ("off": no negotiation).

A try is kept only when the judge's rate for the net rises and no other net of the unit falls
below its ask (``better``); else it is undone. A unit gets ``Ladder.effort`` tries that lay
something. Every row left short gets a reason: ``design`` (a bound under the ask, an element
the design laid, a net kept as laid, or the next rung is off: the designer's choice, with
``would`` "rung 5 (width) is off" and the element that binds), ``accepted`` (the next rung's
choice says ``accept``), or ``router`` (gave up at rung N, with what each rung tried; a net
that rides another net's belt, or is ridden, is not climbed and says so). What an off rung
would buy (the rung laid, judged and undone: "width 4 fits and would meet it") is worked out
only on request (``Ladder.would``, the ladder word ``would``), never in an ordinary build. A
fixed hand count is kept by the options (``handopts.options``), so rung 1 finds no larger set
there.

Pure, stdlib only (``flowcut`` is imported where the climb runs).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import lanesearch as _ls
from . import steiner as _steiner
from .handopts import Choice, Settings

__all__ = ["Choice", "Settings", "Ladder", "RouteCtx", "HANDS", "UG_TIERS", "RUNGS", "PATH",
           "BUILT", "choice_of", "next_rung", "better", "climb", "Try"]

#: direct insertion: fast inserters (Rory's rule) unless only a long-handed one can reach; the
#: route step's ``--hand`` picks another short hand (1.1, from the 0534 player's own patch: plain
#: inserters while fast ones were short and locked). The hand passes a link is laid with: the
#: short hand, then the short-or-long pair
HANDS = (("fast-inserter",), ("fast-inserter", "long-handed-inserter"))
#: the underground tiers a ribbon may lay, slowest first (``ribbons.ug_tiers``): yellow's 5 tiles
UG_TIERS = (("underground-belt", 5),)


#: the ground rung's default mode: the nets negotiate as they are laid, and the climb (rung 4)
#: does not negotiate them again (a new special case: the one rung whose mode also governs
#: something besides the climb; "off" lays each net once, in order)
NEGOTIATE = "negotiate"


def _hands_default():
    # 5.0 step 2.3: the far row's mode is "last": a leg is searched with the short hands first
    # and takes a long one only where no short one routes (Rory's rule, "fast ones";
    # ``LaneJob.far_last``). "auto" prices both in one search (``long_tap`` against ``tap``),
    # "off" lays no long hand. In "last" too, a machine one long hand serves (its flow at
    # most a long hand's rate, or no rate asked of it) has both priced in one search
    # (``lanesearch.Tap.far_now``): short first is for the machine a long hand leaves short.
    # A driver machine's set of long hands that carries its flow is priced the same way
    # (``lanesearch.Put.far_now``), and laid whole or not started
    return Settings(far=Choice("last"))


@dataclass
class Ladder:
    """The choices of one scope (the build, a module or a net), each a ``Choice`` (a mode, a
    weight, ``accept``). ``hands``: the options stage's settings (``handopts.Settings``).
    ``lanes``: both lanes of a belt used; ``branch``: a parallel tap, an output priority, a
    second splitter; ``ground``: other nets' ground asked for (the negotiation: "off" lays each
    net once, in order, on what the nets before it left); ``width``: a second belt (off:
    the designer's choice); ``tier``: a faster belt (off, the same); ``share``: riding other
    nets' carriers. ``effort``: how many climbs a unit gets; ``would``: an off rung's row says
    what the rung would buy (tried, judged, undone: as costly as a climb, so only on request).

    Rungs 2 to 6 are off by default (Rory 12-07: rung 1 is the only automatic rung); ``ground``
    is ``negotiate``: the nets negotiate as they are laid, the climb does not renegotiate."""
    hands: Settings = field(default_factory=_hands_default)
    lanes: Choice = field(default_factory=lambda: Choice("off"))
    branch: Choice = field(default_factory=lambda: Choice("off"))
    ground: Choice = field(default_factory=lambda: Choice(NEGOTIATE))
    width: Choice = field(default_factory=lambda: Choice("off"))
    tier: Choice = field(default_factory=lambda: Choice("off"))
    share: Choice = field(default_factory=Choice)
    effort: int = 3
    would: bool = False


@dataclass
class RouteCtx:
    """The settings of one ``route_layout``, handed down to every search.

    - ``hands``: the hand passes a link is laid with (``HANDS``; ``route --hand`` names another
      short hand); ``pinned``: the hand the design pinned, or None; ``hand_size``: the force's
      (hand, bulk hand) sizes; ``arms``: Bob's adjustable-inserter vectors, or None.
    - the sizing, from the design's model (``route._sizing``): ``need`` {(net, machine, "in" |
      "out"): items/s}, ``hand_rate`` what one sizing hand carries. (The finish, W16: ``taps``,
      the old engines' hand count per machine, is gone; a machine end's hands are its options,
      ``route._end_options``.)
      ``thru``: what a through belt brings into a net a machine also drives.
    - ``costs``: the prices as ``route --cost`` names them (``steiner.COSTS`` with the flag
      laid over, ``ug_open``, the carry hand): the hand options, the ribbons and the keys read
      them; ``lane_costs``: the lane search's copy (plus ``ride`` and ``hand``).
    - ``ug_tiers``: the underground tiers a ribbon may lay, slowest first.
    - ``soft``: {tile: extra cost} the ground other nets hold this negotiation round, or None.
    - ``pipe``: the (pipe, pipe-to-ground) names the fluid router lays (``route --pipe``);
      ``standing_pipes``: the standing fluid carriers that are no entity of the layout
      (``fluid_route.Pass``'s ``standing``).
    - ``ladders``: {"" | module path | net: Ladder}.
    """
    hands: tuple = HANDS
    pinned: object = None
    hand_size: tuple = (1, 1)
    arms: object = None
    need: dict = field(default_factory=dict)
    hand_rate: float = 0.0
    #: the design's own rate model (``rates.solve``): what the climb's judge asks of every
    #: machine (``flowcut.judge_unit``), and so a part of the compile key (``route._asks_part``)
    model: object = None
    #: {(net, machine): items/s} what a consumer end can take above the model's ask of it
    #: (``route._over_asks``): the lane search taps the ends that take least above it first
    over: dict = field(default_factory=dict)
    #: the finish's target 2: {net: items/s} what comes in by a net's belt ends through a
    #: sealed unit's ports as the design asks (``route._thru``), for the nets with a machine
    #: driver beside them: a through belt a cell adds to (``lanejob.thru_of``)
    thru: dict = field(default_factory=dict)
    costs: dict = field(default_factory=lambda: dict(_steiner.COSTS))
    lane_costs: dict = field(default_factory=lambda: dict(_ls.COSTS))
    ug_tiers: tuple = UG_TIERS
    soft: object = None
    pipe: tuple = ("pipe", "pipe-to-ground")
    standing_pipes: tuple = ((), ())
    ladders: dict = field(default_factory=lambda: {"": Ladder()})
    #: the finish, W11: what one search may ride (``fkcore.unitroute.HostView``: the other
    #: nets' carriers and the unit's standing belts on the ground it is searched on), or None:
    #: a net alone. Set for one search by ``hosted``; no part of a key
    hosts: object = None
    #: the finish, W13: what a climb's search changes (``lanejob.Delta``), or None. Set for
    #: one search by ``climbing``; no part of a key (a climb is a function of the unit's
    #: inputs, its ladders, the force's hand sizes and the rate model's asks of its machines,
    #: which are: ``route.unit_parts``)
    delta: object = None

    # -- the ladder of a net or a unit ---------------------------------------------------------
    def ladder_of(self, net=None) -> Ladder:
        """The ladder ``net`` is routed under: its own, else that of the innermost module it
        stands in (the longest path that is a prefix of its name), else the build's."""
        if net is not None and len(self.ladders) > 1:
            net = str(net)
            got = self.ladders.get(net)
            if got is not None:
                return got
            # up the path, so a design with a ladder on every other net costs its depth
            path = net
            while "/" in path:
                path = path.rsplit("/", 1)[0]
                got = self.ladders.get(path)
                if got is not None:
                    return got
            return self.ladders.get("", _DEFAULT)
        return self.ladders.get("", _DEFAULT)

    def key_part(self, unit="") -> tuple:
        """What a compile-store key says of the ladders unit ``unit`` is routed under
        (``route.unit_parts``): ((scope, the ladder's text), ...). ``"."`` is the unit's own
        ladder (its module's, an outer module's or the build's, whichever reaches it), named
        only when it is not the default; every scope inside the unit (a module instance, a
        net) follows under its name from the unit, as the key names the unit's nets. So two
        instances of one module under one ladder key alike (twins), a ladder outside the unit
        is no part of its key, and at the defaults the part is (): a key from before the
        ladder stands."""
        unit = str(unit or "")
        base = self.ladder_of(unit) if unit else self.ladders.get("", _DEFAULT)
        out = [] if base == _DEFAULT else [(".", repr(base))]
        pre = unit + "/" if unit else ""
        for scope in sorted(self.ladders):
            if scope and scope != unit and scope.startswith(pre):
                out.append((scope[len(pre):], repr(self.ladders[scope])))
        return tuple(out)

    # -- derived contexts: a copy for one search, the caller's own untouched -------------------
    def priced(self, **set_) -> "RouteCtx":
        """This context at other prices (``priced(ug_open=False, belt=1.0)``), for both
        searches; a ``tap`` price is the lane search's driver hand's too."""
        lane = dict(self.lane_costs, **set_)
        if "tap" in set_:
            lane["hand"] = set_["tap"]
        return replace(self, costs=dict(self.costs, **set_), lane_costs=lane)

    def softened(self, soft) -> "RouteCtx":
        """This context over a negotiation round's soft ground ({tile: extra cost}): a grid
        made with it (``route._Bounded``) lets a belt step onto such a tile at that cost; no
        splitter and no tap goes there."""
        return replace(self, soft=(soft or None))

    def hosted(self, hosts) -> "RouteCtx":
        """This context for one search over ``hosts`` (a ``unitroute.HostView``, or None)."""
        return replace(self, hosts=hosts)

    def climbing(self, delta) -> "RouteCtx":
        """This context for one search of a climb: ``delta`` (``lanejob.Delta``) is what the
        lane job is built with (``route._lane_job``)."""
        return replace(self, delta=delta)

    def asking(self, need) -> "RouteCtx":
        """This context with the asks of ``need`` ({(net, machine, "in" | "out"): items/s})
        laid over the sizing's: a hold's ask raised to what the judge requires of it (the
        ladder's rung 1). The options, a link's count and the report read it as they read
        the sizing."""
        if not need:
            return self
        both = dict(self.need)
        both.update(need)
        return replace(self, need=both)

    def sized(self, need, hand_rate, arms) -> "RouteCtx":
        """This context with the build's sizing and inserter vectors."""
        return replace(self, need=need, hand_rate=hand_rate, arms=arms)

    def with_ladder(self, ladder, scope="") -> "RouteCtx":
        """This context with ``ladder`` for ``scope`` (the build's by default)."""
        return replace(self, ladders=dict(self.ladders, **{scope: ladder}))


_DEFAULT = Ladder()


# -- the climb (the finish, W13) ------------------------------------------------------------------
#: rung -> (the ``Ladder`` choice that governs it, what it is in a report line)
RUNGS = {1: ("hands", "more hands at the hold"), 2: ("lanes", "both lanes"),
         3: ("branch", "a parallel branch"), 4: ("ground", "other nets' ground"),
         5: ("width", "a second belt"), 6: ("tier", "a faster belt")}
#: the kind of element a cut names (``flowcut.CutEl.kind``) -> the rungs that could widen it,
#: lowest first (design section 2.3's table)
PATH = {"hand": (1, 3, 4), "lane": (2, 3, 5, 6), "splitter": (3, 5, 6), "belt": (5, 6)}
#: the highest rung this build has a move for (a rung above it that is not off stops the
#: climb as "router: no move yet"; every rung has one since the finish's W14)
BUILT = 6
#: the rungs whose "off" is answered, on request (``Ladder.would``), with what they would do
#: (tried, judged, undone)
WOULD = (5, 6)
_EPS = 1e-6


def choice_of(ladder, rung) -> Choice:
    """The ``Choice`` that governs ``rung`` under ``ladder``: rung 1 is the hands' count (a
    fixed count is the designer's: no climb adds a hand; "off": the climb adds none either)."""
    name = RUNGS[rung][0]
    return ladder.hands.count if name == "hands" else getattr(ladder, name)


def next_rung(kind, ladder, tried=()):
    """The next rung for an element of ``kind`` under ``ladder``, the rungs of ``tried`` left
    out: -> (rung, word). word "go": try it; "accept": the rung's choice is ``accept``, the
    shortfall is the designer's; "off": every rung left is off, ``rung`` the lowest of them
    (what would be next); "fixed": the hand count is fixed (rung 1 is the designer's);
    "unbuilt": the rung is allowed and this build has no move for it; (None, "none"): no rung
    is left."""
    off = []
    for rung in PATH.get(kind, ()):
        if rung in tried:
            continue
        ch = choice_of(ladder, rung)
        if ch.accept:
            return rung, "accept"
        if ch.mode in ("off", NEGOTIATE):
            off.append(rung)
            continue
        if rung == 1 and ch.mode != "auto":
            return rung, "fixed"
        if rung > BUILT:
            return rung, "unbuilt"
        return rung, "go"
    return (off[0], "off") if off else (None, "none")


def _short(asked, got):
    from . import flowcut
    return flowcut.is_short(asked, got)


def better(before, after, key):
    """Is the unit as ``after`` judges it (``flowcut.UnitJudge``) a climb to keep over
    ``before``, for the row ``key`` (net, item): -> (kept, why not). The row's rate rises, and
    no other net of the unit, and no port out of it, that met its ask falls below it."""
    was, now = before.got.get(key, 0.0), after.got.get(key, 0.0)
    if now <= was + _EPS * max(1.0, was):
        return False, f"the judge's rate did not rise ({was:.2f} -> {now:.2f}/s)"
    for k, ask in before.asks.items():
        if k == key or k not in after.got:
            continue
        if not _short(ask, before.got[k]) and _short(after.asks.get(k, ask), after.got[k]):
            return False, (f"{k[0]} fell below its ask ({before.got[k]:.2f} -> "
                           f"{after.got[k]:.2f} of {ask:.2f}/s)")
        if _short(ask, before.got[k]) and after.got[k] < before.got[k] - _EPS \
                and now - was < before.got[k] - after.got[k]:
            return False, (f"{k[0]}, short already, lost more than this net gained "
                           f"({before.got[k]:.2f} -> {after.got[k]:.2f}/s)")
    for port, items in before.ports.items():
        for item, (way, ask, got) in items.items():
            now_p = after.ports.get(port, {}).get(item)
            if way == "out" and now_p is not None and not _short(ask, got) \
                    and _short(now_p[1], now_p[2]):
                return False, f"port {port} fell below its ask"
    return True, ""


@dataclass
class Try:
    """One try of a rung: ``net`` the net it lays again or grows, ``what`` it is in words,
    ``do()`` lays it and answers a callable that undoes it, or a str: why it laid nothing.
    ``label()``: what was laid in a word or two, asked after ``do`` ("width 4", "tier red")."""
    net: str
    what: str
    do: object
    label: object = None


def _el_text(el):
    at = f" @({el.tile[0]},{el.tile[1]})" if el.tile else ""
    lane = f".{el.node[1]}" if el.node[1] else ""
    return f"{el.kind} {el.node[0]}{lane}{at}"


def _off(rung):
    return f"rung {rung} ({RUNGS[rung][0]}) is off"


def climb(judge, acts, ladder_of, effort=3, keep=None, log=None, cut=None, would=False,
          frozen=None):
    """Climb one unit (the module's doc): -> (the last ``flowcut.UnitJudge``, its ``Short``
    rows with the ladder's reason, ``rung``, ``would`` and ``why`` filled in, the tries kept
    [(net, rung, what)]).

    ``judge() -> UnitJudge`` of the unit as it is laid now. ``acts(J, short, el, rung) ->
    [Try] | str``: the tries of ``rung`` for the element ``el`` (``flowcut.CutEl``) that binds
    ``short``, or why the rung has nothing to do there. ``ladder_of(net) -> Ladder``.
    ``effort``: the tries that lay something this unit gets. ``keep(net, rung, what)``: told
    of every try kept. ``log``: a list for one line a decision. ``cut(judge, net, item) -> [CutEl]``: ``flowcut.cut``
    (a test hands its own). ``would`` (the unit's, or the row's net's ``Ladder.would``): a row
    stopped by an off rung says what the off rungs left would buy (each laid, judged and
    undone; at most ``effort`` such dry runs); else it says only which rung is off. ``frozen(short, el) -> (reason, why) | None``: a row whose net
    the climb leaves as it is (it rides or is ridden, it is kept as laid), stopped with that
    reason and why, nothing tried.

    One judge a unit that is not short or only design-bound; one more for every try that lays
    something. No clock: the same unit climbs the same way every run."""
    if cut is None:
        from .flowcut import cut
    log = [] if log is None else log
    J = judge()
    stops, tried, said, kept = {}, {}, {}, []
    used = dry = 0

    def would_do(J, s, el, rung):
        """What ``rung``, which is off, would do for row ``s``: its tries laid, judged and
        undone -> (words, would it meet the ask, would it raise the rate)."""
        key = (s.net, s.item)
        tries = acts(J, s, el, rung)
        if isinstance(tries, str) or not tries:
            return f"it has no move here ({tries or 'nothing to try'})", False, False
        words, helps = "it lays nothing", False
        for t in tries:
            undo = t.do()
            if not callable(undo):
                words = f"it lays nothing ({undo})"
                continue
            label = t.label() if t.label is not None else RUNGS[rung][0]
            J2 = judge()
            undo()
            ok, why = better(J, J2, key)
            was, now = J.got.get(key, 0.0), J2.got.get(key, 0.0)
            ask = J2.asks.get(key, s.asked)
            if ok and not _short(ask, now):
                return f"{label} fits and would meet it ({was:.2f} -> {now:.2f}/s)", True, True
            helps = helps or ok
            words = (f"{label} fits and would carry {now:.2f} of {ask:.2f}/s" if ok
                     else f"{label} fits and would not help ({why})")
        return words, False, helps

    def stop(s, reason, rung=None, would=None, why=None, el=None):
        key = (s.net, s.item)
        notes = "; ".join(said.get(key, []))
        words = "; ".join(w for w in (why, notes) if w)
        if el is not None:
            words = f"{_el_text(el)}" + (f": {words}" if words else "")
        stops[key] = (reason, rung, would, words or None, el)
        log.append(f"climb: {s.net}:{s.item} {s.got:.2f}/{s.asked:.2f} stops: {reason}"
                   + (f", rung {rung}" if rung is not None else "")
                   + (f"; {words}" if words else ""))

    while True:
        roots = [s for s in J.roots() if s.reason == "router" and (s.net, s.item) not in stops]
        if not roots:
            break
        s = roots[0]
        key = (s.net, s.item)
        lad = ladder_of(s.net)
        els = cut(J, s.net, s.item)
        el = next((e for e in els if e.own == "router" and e.kind in PATH), None)
        if el is None:
            if els and all(e.own == "design" for e in els):
                stop(s, "design", why="the element that binds is the design's own", el=els[0])
            else:
                stop(s, "router", why="the judge names no carrier of the route that binds "
                     "(the items stop upstream of what the router laid)",
                     el=els[0] if els else None)
            continue
        got = frozen(s, el) if frozen is not None else None
        if got:
            stop(s, got[0], why=got[1], el=el)
            continue
        if s.by == "taken upstream":
            # a hand under its capacity that takes what its machine holds: nothing a rung
            # widens (the items are short before the route)
            stop(s, "router", why="it is not at capacity: the items are short upstream of the "
                 "route, no rung widens that (none tried)", el=el)
            continue
        done = tried.setdefault((key, el.node), set())
        rung, word = next_rung(el.kind, lad, done)
        if word == "accept":
            stop(s, "accepted", rung, why=f"{RUNGS[rung][0]} is accept", el=el)
            continue
        if word == "off":
            # the next rung is off: the designer's choice. On request (``would``) the off
            # rungs left are tried, judged and undone, so the row says what they would buy
            # (as many such tries a unit as it has climbs); where every rung left was dry-run
            # and none raised the rate, turning them on buys nothing: the row stays the router's
            if not (would or lad.would):
                stop(s, "design", rung, would=_off(rung), el=el)
                continue
            text = _off(rung)
            left = [r for r in PATH.get(el.kind, ()) if r >= rung and r not in done]
            offs = [r for r in left if r in WOULD and choice_of(lad, r).mode == "off"]
            asked, helps = 0, False
            for i, r in enumerate(offs):
                if dry >= effort:
                    break
                dry += 1
                asked += 1
                words, meets, raised = would_do(J, s, el, r)
                helps = helps or raised
                text += (": " if i == 0 and r == rung else f"; {_off(r)}: ") + words
                if meets:
                    break
            if not helps and asked == len(offs) == len(left):
                stop(s, "router", rung, why=f"no rung left would raise it ({text})", el=el)
            else:
                stop(s, "design", rung, would=text, el=el)
            continue
        if word == "fixed":
            stop(s, "design", rung, would=f"rung 1 (hands): the hand count is fixed at "
                 f"{choice_of(lad, rung).mode} (more hands at the hold is the next rung)", el=el)
            continue
        if word == "unbuilt":
            stop(s, "router", rung, why=f"{RUNGS[rung][0]} is on and this build has no move "
                 "for it yet", el=el)
            continue
        if word == "none":
            stop(s, "router", max(done) if done else None, el=el)
            continue
        if used >= effort:
            stop(s, "router", max(done) if done else None,
                 why=f"the unit's {effort} climbs are used (rung {rung} not tried)", el=el)
            continue
        done.add(rung)
        tries = acts(J, s, el, rung)
        if isinstance(tries, str) or not tries:
            said.setdefault(key, []).append(f"rung {rung}: {tries or 'nothing to try'}")
            continue
        won = False
        for t in tries:
            if used >= effort:
                said.setdefault(key, []).append(
                    f"rung {rung}: {t.what}: not tried (the unit's {effort} climbs are used)")
                break
            undo = t.do()
            if not callable(undo):
                said.setdefault(key, []).append(f"rung {rung}: {t.what}: {undo}")
                continue
            used += 1
            J2 = judge()
            ok, why = better(J, J2, key)
            if ok:
                log.append(f"climb: {s.net}:{s.item} rung {rung}: {t.what}: kept "
                           f"({J.got.get(key, 0.0):.2f} -> {J2.got.get(key, 0.0):.2f}/s)")
                kept.append((t.net, rung, t.what))
                if keep is not None:
                    keep(t.net, rung, t.what)
                J, won = J2, True
                said.pop(key, None)
                break
            undo()
            said.setdefault(key, []).append(f"rung {rung}: {t.what}: {why}")
        if won:
            done.discard(rung)        # the same rung again where the same element still binds
            # (bounded by ``effort``)
    shorts = []
    for s in J.shorts:
        got = stops.get((s.net, s.item))
        if got is not None and not s.follows and not s.via:
            s.reason, s.rung, s.would, s.why, el = got
            if el is not None and s.element is None:
                s.element, s.at = el, el.tile
        shorts.append(s)
    return J, shorts, kept
