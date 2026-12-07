"""fkcore.ladder: the settings one route runs with, as one object (router 5.0, PLAN-ROUTER
step 7; the survey behind it is docs/notes-50-globals.md).

``RouteCtx`` is what ``route.route_layout`` used to write into module globals before it
searched and put back afterwards: the hands, the sizing, the prices, the ribbon tiers, the soft
ground of a negotiated round. ``route_layout`` makes one and every router function is handed it
(``ctx``, keyword only). Nothing is saved and restored: a derived context (other prices for one
search, the soft ground of one round, one net's sizing taken out) is a copy made by ``priced``,
``softened`` or ``without_taps``, and the caller's own stays as it was.

``Ladder`` holds the choices the effort ladder will climb for one scope: ``hands`` (a
``handopts.Settings``: each inserter type, the far row, the count), and one ``Choice`` each for
``lanes``, ``branch``, ``ground``, ``width``, ``tier`` and ``share``, plus ``effort`` (climbs
per unit). ``RouteCtx.ladders`` keys them by scope: ``""`` the build, a module path, or a net
name; ``ladder_of(net)`` resolves build < module < net. Only the defaults exist: nothing
climbs yet. ``hands`` is read by the search, and ``ground`` by the unit loop ("off": the unit,
or the one net, does not negotiate; its ``weight`` scales what the net pays for ground another
net holds, ``fkcore.unitroute``).

Pure, stdlib only.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import lanesearch as _ls
from . import steiner as _steiner
from .handopts import Choice, Settings

__all__ = ["Choice", "Settings", "Ladder", "RouteCtx", "HANDS", "UG_TIERS"]

#: direct insertion: fast inserters (Rory's rule) unless only a long-handed one can reach; the
#: route step's ``--hand`` picks another short hand (1.1, from the 0534 player's own patch: plain
#: inserters while fast ones were short and locked). The hand passes a link is laid with: the
#: short hand, then the short-or-long pair
HANDS = (("fast-inserter",), ("fast-inserter", "long-handed-inserter"))
#: the underground tiers a ribbon may lay, slowest first (``ribbons.ug_tiers``): yellow's 5 tiles
UG_TIERS = (("underground-belt", 5),)


def _hands_default():
    # 5.0 step 2.3: the far row's mode is "last": a leg is searched with the short hands first
    # and takes a long one only where no short one routes (Rory's rule, "fast ones";
    # ``LaneJob.far_last``). "auto" prices both in one search (``long_tap`` against ``tap``),
    # "off" lays no long hand
    return Settings(far=Choice("last"))


@dataclass
class Ladder:
    """The choices of one scope (the build, a module or a net), each a ``Choice`` (a mode, a
    weight, ``accept``). ``hands``: the options stage's settings (``handopts.Settings``).
    ``lanes``: both lanes of a belt used; ``branch``: a parallel tap, an output priority, a
    second splitter; ``ground``: other nets' ground asked for (the negotiation: "off" lays each
    net once, in order, on what the nets before it left); ``width``: a second belt (off:
    the designer's choice); ``tier``: a faster belt (off, the same); ``share``: riding other
    nets' carriers. ``effort``: how many climbs a unit gets."""
    hands: Settings = field(default_factory=_hands_default)
    lanes: Choice = field(default_factory=Choice)
    branch: Choice = field(default_factory=Choice)
    ground: Choice = field(default_factory=Choice)
    width: Choice = field(default_factory=lambda: Choice("off"))
    tier: Choice = field(default_factory=lambda: Choice("off"))
    share: Choice = field(default_factory=Choice)
    effort: int = 3


@dataclass
class RouteCtx:
    """The settings of one ``route_layout``, handed down to every search.

    - ``hands``: the hand passes a link is laid with (``HANDS``; ``route --hand`` names another
      short hand); ``pinned``: the hand the design pinned, or None; ``hand_size``: the force's
      (hand, bulk hand) sizes; ``arms``: Bob's adjustable-inserter vectors, or None.
    - the sizing, from the design's model (``route._sizing``): ``taps`` {(net, machine): the
      inserters a link wants}, ``need`` {(net, machine, "in" | "out"): items/s}, ``hand_rate``
      what one sizing hand carries.
    - ``costs``: the tree search's prices (``steiner.COSTS`` with ``route --cost`` laid over,
      ``ug_open``, the carry hand); ``lane_costs``: the lane search's copy (plus ``ride`` and
      ``hand``).
    - ``ug_tiers``: the underground tiers a ribbon may lay, slowest first.
    - ``m2m``: ``route --m2m``: False, True or "left".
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
    taps: dict = field(default_factory=dict)
    need: dict = field(default_factory=dict)
    hand_rate: float = 0.0
    costs: dict = field(default_factory=lambda: dict(_steiner.COSTS))
    lane_costs: dict = field(default_factory=lambda: dict(_ls.COSTS))
    ug_tiers: tuple = UG_TIERS
    m2m: object = False
    soft: object = None
    pipe: tuple = ("pipe", "pipe-to-ground")
    standing_pipes: tuple = ((), ())
    ladders: dict = field(default_factory=lambda: {"": Ladder()})
    #: the finish, W11: what one search may ride (``fkcore.unitroute.HostView``: the other
    #: nets' carriers and the unit's standing belts on the ground it is searched on), or None:
    #: a net alone. Set for one search by ``hosted``; no part of a key
    hosts: object = None

    # -- the ladder of a net or a unit ---------------------------------------------------------
    def ladder_of(self, net=None) -> Ladder:
        """The ladder ``net`` is routed under: its own, else that of the innermost module it
        stands in (the longest path that is a prefix of its name), else the build's."""
        if net is not None and len(self.ladders) > 1:
            net = str(net)
            got = self.ladders.get(net)
            if got is not None:
                return got
            best = ""
            for path in self.ladders:
                if path and len(path) > len(best) and net.startswith(path + "/"):
                    best = path
            return self.ladders[best] if best else self.ladders.get("", _DEFAULT)
        return self.ladders.get("", _DEFAULT)

    def key_part(self, unit="") -> tuple:
        """What a compile-store key says of the ladders unit ``unit`` is routed under
        (``route.unit_parts``): ((scope, the ladder's text), ...) of every ladder that is not
        the default and that reaches the unit (the build's, a module's the unit stands in, one
        of a module or net inside it). () at the defaults, so a key from before the ladder
        stands."""
        unit = str(unit or "")
        out = []
        for scope in sorted(self.ladders):
            lad = self.ladders[scope]
            if lad == _DEFAULT:
                continue
            if scope and unit and not (scope == unit or scope.startswith(unit + "/")
                                       or unit.startswith(scope + "/")):
                continue
            out.append((scope, repr(lad)))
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

    def without_taps(self, net) -> "RouteCtx":
        """This context with no inserter counts for ``net`` (``m2m``'s hub search sizes its
        own)."""
        return replace(self, taps={k: v for k, v in self.taps.items() if k[0] != net})

    def sized(self, taps, need, hand_rate, arms) -> "RouteCtx":
        """This context with the build's sizing and inserter vectors."""
        return replace(self, taps=taps, need=need, hand_rate=hand_rate, arms=arms)

    def with_ladder(self, ladder, scope="") -> "RouteCtx":
        """This context with ``ladder`` for ``scope`` (the build's by default)."""
        return replace(self, ladders=dict(self.ladders, **{scope: ladder}))


_DEFAULT = Ladder()
