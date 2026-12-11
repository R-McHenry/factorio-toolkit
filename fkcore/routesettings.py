"""fkcore.routesettings: the settings one route runs with (router 5.0; the survey behind it is
docs/notes-50-globals.md; the climb that once ran over them was taken out on 12-08, Rory: "we
really dont need the ladder at all, just a router that accepts settings under plain names").

``RouteCtx`` is what ``route.route_layout`` used to write into module globals before it searched
and put back afterwards: the hands, the sizing, the prices, the ribbon tiers, the soft ground of
a negotiated round. ``route_layout`` makes one and every router function is handed it (``ctx``,
keyword only). Nothing is saved and restored: a derived context (other prices for one search,
the soft ground of one round) is a copy made by ``priced`` or ``softened``, and the caller's own
stays as it was.

``NetSettings`` holds the designer's settings for one scope (the build, a module path or a net),
each a ``Choice`` (a mode, a weight, ``accept``), read by the router as it lays:

- ``hands`` (a ``handopts.Settings``): each inserter type (``auto``, ``off``, ``only``), the far
  row of long-handed hands (``last``: only where no short hand routes, the default; ``auto``;
  ``off``) and the count of hands at an end;
- ``ground``: ``negotiate`` (the default: a unit's nets negotiate for the ground as they are
  laid) or ``off`` (each net laid once, in order); its weight scales what a net pays for ground
  another net holds;
- ``share``: riding other nets' carriers (``off`` turns it off).

``accept`` on any of them says a shortfall there is the designer's choice: the judge reads it as
limited by setting, "accepted". Nothing escalates on its own: a route is laid under exactly what
is set. ``RouteCtx.net_settings`` keys them by scope; ``settings_of(net)`` resolves build <
module < net. The words are ``fkcore.settingwords``.

Pure, stdlib only.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import lanesearch as _ls
from . import steiner as _steiner
from .handopts import Choice, Settings

__all__ = ["Choice", "Settings", "NetSettings", "RouteCtx", "HANDS", "UG_TIERS", "NEGOTIATE"]

#: direct insertion: fast inserters (Rory's rule) unless only a long-handed one can reach; the
#: route step's ``--hand`` picks another short hand (1.1, from the 0534 player's own patch: plain
#: inserters while fast ones were short and locked). The hand passes a link is laid with: the
#: short hand, then the short-or-long pair
HANDS = (("fast-inserter",), ("fast-inserter", "long-handed-inserter"))
#: the underground tiers a ribbon may lay, slowest first (``ribbons.ug_tiers``): yellow's 5 tiles
UG_TIERS = (("underground-belt", 5),)


#: the ground setting's default: the nets negotiate as they are laid ("off" lays each net once,
#: in order)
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
class NetSettings:
    """The settings of one scope (the build, a module or a net), each a ``Choice`` (a mode, a
    weight, ``accept``): ``hands`` (``handopts.Settings``), ``ground`` and ``share``."""
    hands: Settings = field(default_factory=_hands_default)
    ground: Choice = field(default_factory=lambda: Choice(NEGOTIATE))
    share: Choice = field(default_factory=Choice)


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
    - ``net_settings``: {"" | module path | net: NetSettings}.
    """
    hands: tuple = HANDS
    pinned: object = None
    hand_size: tuple = (1, 1)
    arms: object = None
    need: dict = field(default_factory=dict)
    hand_rate: float = 0.0
    #: the design's own rate model (``rates.solve``), then what the router asks of every
    #: machine (the ask table as ``route._table_model`` shapes it), and so a part of the
    #: compile key (``route._asks_part``)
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
    net_settings: dict = field(default_factory=lambda: {"": NetSettings()})
    #: the finish, W11: what one search may ride (``fkcore.unitroute.HostView``: the other
    #: nets' carriers and the unit's standing belts on the ground it is searched on), or None:
    #: a net alone. Set for one search by ``hosted``; no part of a key
    hosts: object = None
    # -- the settings of a net or a unit ------------------------------------------------------
    def settings_of(self, net=None) -> NetSettings:
        """The settings ``net`` is routed under: its own, else that of the innermost module it
        stands in (the longest path that is a prefix of its name), else the build's."""
        if net is not None and len(self.net_settings) > 1:
            net = str(net)
            got = self.net_settings.get(net)
            if got is not None:
                return got
            # up the path, so a design with settings on every other net costs its depth
            path = net
            while "/" in path:
                path = path.rsplit("/", 1)[0]
                got = self.net_settings.get(path)
                if got is not None:
                    return got
            return self.net_settings.get("", _DEFAULT)
        return self.net_settings.get("", _DEFAULT)

    def key_part(self, unit="") -> tuple:
        """What a compile-store key says of the settings unit ``unit`` is routed under
        (``route.unit_parts``): ((scope, the settings' text), ...). ``"."`` is the unit's own
        (its module's, an outer module's or the build's, whichever reaches it), named
        only when it is not the default; every scope inside the unit (a module instance, a
        net) follows under its name from the unit, as the key names the unit's nets. So two
        instances of one module under one setting key alike (twins), a setting outside the unit
        is no part of its key, and at the defaults the part is (): a key from before the
        settings stands."""
        unit = str(unit or "")
        base = self.settings_of(unit) if unit else self.net_settings.get("", _DEFAULT)
        out = [] if base == _DEFAULT else [(".", repr(base))]
        pre = unit + "/" if unit else ""
        for scope in sorted(self.net_settings):
            if scope and scope != unit and scope.startswith(pre):
                out.append((scope[len(pre):], repr(self.net_settings[scope])))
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

    def sized(self, need, hand_rate, arms) -> "RouteCtx":
        """This context with the build's sizing and inserter vectors."""
        return replace(self, need=need, hand_rate=hand_rate, arms=arms)

    def with_settings(self, settings, scope="") -> "RouteCtx":
        """This context with ``settings`` for ``scope`` (the build's by default)."""
        return replace(self, net_settings=dict(self.net_settings, **{scope: settings}))


_DEFAULT = NetSettings()


