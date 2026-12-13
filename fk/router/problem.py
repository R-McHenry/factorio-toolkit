"""The router's problem form: what the search reads for one call (``carried/__init__``
section 2).

``_Flat`` is the netlist of a call: its ends as machines (``_Machine``), its nets with their
lanes, widths and figures (``_FNet``), the instances the ends belong to (``_Inst``), lane pairs,
holds and leftovers. ``Carried`` is one call's inputs with what is needed to read its answer.
They are made by ``crossing.to_carried`` and read by the search (``route.jobs``, ``rates``,
``lanejob``) and by ``answer.from_carried``.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class Stopped(Exception):
    """The stop request answered true between nets (B6)."""


class _Machine:
    """One end of a net as the carried router reads it (``carried/__init__`` section 2)."""

    def __init__(self, key, inst, prototype, recipe=None):
        self.key, self.inst, self.kind = key, inst, "Literal"
        self.prototype, self.recipe = prototype, recipe
        self.needs, self.makes = {}, {}
        self.takes, self.sink, self.drain, self.source, self.duty = None, False, None, False, 1.0
        self.extra = {}

    def accepts(self, item):
        return self.takes is None or item in self.takes


class _FNet:
    def __init__(self, name):
        self.name = name
        self.items, self.drivers, self.consumers = [], [], []
        self.width, self.lane = 1, None
        self.line, self.declared, self.scope = 0, True, ""
        self.stated, self.intermittent = {}, set()
        self.any, self.mode, self.level, self.straight = False, None, None, False
        self.when, self.group, self.chain, self.hold = None, None, None, False
        self.lane_cap = None            # the lane a wide net is dealt out at (P2), None: the lowest tier

    @property
    def sushi(self):
        return len(self.items) > 1


class _Inst:
    def __init__(self, path, box):
        self.path, self.kind, self.params, self.kparams, self.core = path, "Literal", {}, {}, None
        self.hints, self.machines, self.module, self.scope = {}, [], None, None
        self.box, self.shape = None, None
        self.literal = ((), tuple(box), "")
        self.auto, self.when, self.line = False, None, 0


class _Flat:
    def __init__(self, name):
        self.name, self.path = name, None
        self.machines, self.nets, self.insts, self.scopes, self.ports = {}, {}, {}, {}, {}
        self.sealed, self.port_tiles, self.port_records = set(), {}, {}
        self.pairs, self.lane_of, self._in_hold, self._out_hold = {}, {}, {}, {}
        self.leftovers = {}     # {net: items another lane of its belt passes on to its ends}
        self.each, self.bundles, self.chain, self.stacks, self.dnp = {}, {}, set(), {}, set()
        self.buffers, self.literal_names, self.asserts = {}, {}, []
        self.circuit, self.ladders, self.net_ladders = None, {}, {}

    def is_dnp(self, key):
        return False

    def resolve_ref(self, ref, scope=""):
        return None, []


@dataclass
class Carried:
    """The carried router's inputs for one call, with what is needed to read its answer."""
    flat: object
    layout: object                      # carried fkp.Layout
    cat: object
    asks: object
    bounds: tuple
    blocked: frozenset
    net_settings: dict
    limit: int
    ug: str
    costs: dict
    hands_allow: list | None
    seeds: dict                         # {net: [fkp.Entity]}
    patch: dict
    keep: tuple
    node: object                        # the project layout's node
    source: object                      # the project layout the call started from
    groups: dict                        # {name: standing.Group} given to the router
    fresh: tuple                        # nets laid with nothing standing
    standing_ends: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)      # {net: why}: not given to the router
    chosen: dict = field(default_factory=dict)      # {net: ((port, Edge), ...)}
    stand_ins: frozenset = frozenset()  # keys of stand-in entities
    originals: dict = field(default_factory=dict)   # {net: [project Entity]} player's pieces
    stale: dict = field(default_factory=dict)       # {net: why}: the judge says it falls short
    no_ground: frozenset = frozenset()  # nets whose effort does not allow going underground (P2)
    joined: set = field(default_factory=set)        # nets the player's own pieces already join
    lane_names: dict = field(default_factory=dict)  # {group: {carried lane net or pair: the layout's name}}
    parts: dict = field(default_factory=dict)       # {carried net of a cut group: the group} (_split)
    notes: dict = field(default_factory=dict)       # {group: text}: added to its reason if it fails
    kept_seeds: dict = field(default_factory=dict)  # {net: the player's pieces in its patch} (S4)
