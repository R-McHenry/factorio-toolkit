"""fkcore.steps: each step of a build as a function from named data to named data (SPEC B7, B8,
B16). ``docs/STEP-DATA.md`` writes every shape down, field by field.

    netlist   = steps.elaborate(modules, cat, previous)
    sizing    = steps.size(netlist.flats, modules, cat, previous, surface=surface)
    table     = steps.asks(flat, cat)                       # one factory's ask table
    placement = steps.place(sizing.flats, modules, cat, previous)
    routed    = steps.route(flat, layout, cat, hand="inserter")     # one factory
    laid      = steps.hands(layouts, flats, cat, allow=[...]) ; steps.tier(..., allow=[...])
    laid      = steps.cover_robots(...) ; steps.cover_power(...)
    plan      = steps.floorplan(surface, layouts, flats, cat)
    found     = steps.checks(layouts, flats, cat, composed=plan.composed)
    written   = steps.write_layout(layouts, modules, cat, root=folder)

The rules every function here keeps:

- **Data in, data out.** A step reads only its arguments and returns a result object. It holds no
  build context, prints nothing, and writes no file, with two exceptions that are the step
  itself or are written down as known side effects: ``write_layout`` writes the ``.fkp`` files
  it is asked to, and ``route`` hands ``route.route_layout`` whatever store and callbacks the
  caller passes (the router's own writes, see ``route``).
- **Arguments are not changed**, with one exception written down at ``place`` (a renamed
  instance moves its port records inside the ``Flat`` it was given). A step that lays something
  returns new layouts; the dicts it was handed are as they were.
- **Findings are data** (SPEC B16). What a step finds wrong with the design is a row of
  ``result.checks`` (``fkcore.elaborate.Check``: code, where, msg, line). A step raises
  ``StepError`` only for a misuse of the call (an option it does not have, a pole kind that is
  no pole), and whatever a broken invariant inside the toolkit raises.
- **The report is data too.** ``result.lines`` is the step's report as the build has always
  written it to ``out/<step>.txt``; nothing reads it back. The steps a build script calls
  (``fkcore.build``) take the step data, call these, and return new step data with ``lines``
  and ``checks``; the run context (``fkcore.buildrun``) writes them.

The steps that need a game (``diff``, ``apply``) are not here (SPEC B2, B3).
"""
from __future__ import annotations

import copy
import dataclasses
import os
import re
import time
from dataclasses import dataclass, field

from . import avail as availmod
from . import cells, centres, tolerances
from . import compose, connect, expand, fkp, rates, rekey
from .catalog import MINING_RADIUS
from . import lanes as lanesmod
from . import throughput as tp
from . import pack as packmod
from . import platform as platmod
from . import route as routemod
from . import surface as surfacemod
from . import terrain as terrainmod
from .elaborate import Check, ElabError, elaborate_file
from .lang import FkSyntaxError

__all__ = ["StepError", "Module", "modules_of", "Netlist", "Sized", "AskRow", "AskNet",
           "AskTable", "ASK_TOLERANCE", "ASK_BASES", "Force", "SurfaceRead", "Ground", "Rates",
           "Bom", "DEFAULT_CHECKS", "read_surface", "read_terrain", "report_rates", "report_bom",
           "Placement", "Laid", "Floorplan",
           "Checked", "Written", "elaborate",
           "size", "asks", "need_of", "judge", "Judged", "JudgeRow", "JudgeNet", "Verdict",
           "JUDGE_CLASSES", "place", "route", "route_unit", "route_net", "hands", "tier",
           "cover_power", "cover_robots", "cover_beacons",
           "floorplan", "checks", "write_layout", "STEPS"]

#: the steps of this module, in the order a default build runs them
STEPS = ("read_surface", "read_terrain", "elaborate", "size", "asks", "report_rates", "place",
         "route", "hands", "tier", "judge", "cover_robots", "cover_power", "floorplan", "checks",
         "report_bom", "write_layout")


class StepError(ValueError):
    """A step was called wrongly: an option it does not have, a value out of range. Never a
    finding about the design (those are ``result.checks``)."""


# -- the data ----------------------------------------------------------------------------------
@dataclass(frozen=True)
class Module:
    """One factory of a build: the name it is placed under, its module (the ``.fk`` file's
    name), the file, and its plot (a ``surface.Place``) when a surface file places it."""
    factory: str
    module: str
    path: str
    place: object = None


def modules_of(surface, root):
    """The ``Module`` of every plot of a surface file that is not retired, in its order."""
    return [Module(p.factory, p.module, os.path.join(root, f"{p.module}.fk"), p)
            for p in surface.places.values() if p.lifecycle != "retired"]


@dataclass
class SurfaceRead:
    """``read_surface``'s result. ``surface``: the ``surface.SurfaceFile``. ``modules``: the
    build's factories (``Module``), the surface's plots that are not retired. ``previous``:
    factory -> the committed layout (``<module>.fkp`` beside the source), {} for a fresh
    build."""
    surface: object
    modules: list
    previous: dict
    lines: list
    checks: list


@dataclass
class Ground:
    """``read_terrain``'s result. ``terrain``: the ``terrain.Terrain``, or None on paper (and
    where the file is missing: a ``no-terrain`` finding). ``blocked``: its blocked tiles."""
    terrain: object
    blocked: set
    lines: list
    checks: list


@dataclass
class Rates:
    """``report_rates``' result. ``models``: factory -> the nominal rates model
    (``rates.solve``). ``routed``: factory -> the routed rates (``routed.solve``) of each
    factory that has a layout. ``made`` / ``routed_made``: item -> items a second the design
    makes in each model (``routed_made`` None with no layout)."""
    models: dict
    routed: dict
    made: dict
    routed_made: dict | None
    lines: list
    checks: list


@dataclass
class Bom:
    """``report_bom``'s result. ``need``: prototype -> how many the layouts hold (DNP ones
    apart). ``unmade``: the items among them that nothing built in the design makes."""
    need: dict
    unmade: list
    lines: list
    checks: list


@dataclass
class Netlist:
    """``elaborate``'s result. ``flats``: factory -> ``elaborate.Flat`` (the netlist: instances,
    machines, nets, ports). ``failed``: the factory whose source did not elaborate, or None; the
    factories after it were not read."""
    flats: dict
    lines: list
    checks: list
    failed: str | None = None


@dataclass
class Sized:
    """``size``'s result. ``flats``: every factory's netlist at the counts (the ones given, with
    the sized ones replaced). ``sizing``: the ``size.Sizing`` (rows, wants, picks), or None when
    the design has no ``n=auto`` row and no choice."""
    flats: dict
    sizing: object
    lines: list
    checks: list


@dataclass(frozen=True)
class Force:
    """The force's hands, as a value: an inserter's hand, a bulk inserter's, and how high a belt
    stacks. They change the route and whether an ask can be met, so they are an input of the
    build, not a file a step reads. ``hands`` and ``tier`` take ``hand`` and ``bulk_hand`` and
    ``route`` takes ``hand_size`` (``sizes``): the caller gives each from one ``Force``.
    A build with no ``Force`` given reads ``out/force.json``, else the hands are 1
    (``build.Draft.force_now``); a step's own option goes over it. Nothing reads
    ``belt_stack``."""
    hand: int = 1
    bulk_hand: int = 1
    belt_stack: int = 1
    note: str = ""

    @property
    def sizes(self):
        return (self.hand, self.bulk_hand)


#: the one tolerance (SPEC A7): a connection is met when it gets this share of its figure. It stands
#: beside the table; a judge reads it from here and has none of its own.
ASK_TOLERANCE = tolerances.ASK
#: decimals a figure of the table is rounded to (items a second)
ASK_DIGITS = 9

#: ``AskRow.basis``: where a connection's figure comes from.
#:   stated    the designer wrote ``rate=``: on the connection in the net's line, on the port, or on
#:             the chest, lab or pump
#:   recipe    the machine's need or make at full speed with its modules and beacons, times duty=
#:   net       a connection with no bound of its own: the net's supply (a consumer) or need (a driver)
#: and for an intermittent connection, owed connection only (``ASK_IDLE``; ``rate`` None, ``intermittent`` true):
#:   intermittent  the designer wrote the word on the connection, or on the port
#:   unrated   an unrated consumer that shares its net with other consumers (SPEC A9)
#:   idle      nothing to be owed: duty 0, or nothing across the net is owed a rate
ASK_BASES = ("stated", "recipe", "net", "intermittent", "unrated", "idle")
ASK_IDLE = ("intermittent", "unrated", "idle")


@dataclass(frozen=True)
class AskRow:
    """One connection of a net, one item, and what the connection must be able to carry.

    ``connection`` is the netlist's connection key: a chest's or machine's entity key
    (``c3/c0``), a port's ``flat.ports`` key (``bay_redbay/out_a``); ``kind`` says which (``holder`` | ``port``).
    ``role`` is ``driver`` or ``consumer``. ``rate`` is items per second, what the connection
    must be able to carry; None exactly where ``intermittent`` is set. ``own`` is the connection's own figure
    before the net capped it (None: no bound of its own, or intermittent); ``rate < own`` says
    the net's other side is the smaller. ``stated`` is true where the designer wrote the figure
    or the word, false where it is derived. ``intermittent``: the connection is joined and owed no
    rate, the other connections' figures worked as if it does not draw (``basis`` says whether the
    designer wrote it or a policy did). ``lane`` is the lane the connection's net must arrive on
    (``L`` | ``R``), None where either will do."""
    net: str
    connection: str
    role: str
    item: str
    rate: float | None
    stated: bool = False
    intermittent: bool = False
    lane: str | None = None
    basis: str = "recipe"
    kind: str = "holder"
    why: str = ""
    own: float | None = None


@dataclass(frozen=True)
class AskNet:
    """A net's total: what its drivers put on it (``supply``), what its consumers take
    (``demand``), each the sum of its connections' figures or None with none known, and ``total``, the
    lesser of the known ones (None with neither). ``items``: {item: (supply, demand)}, the same
    sums for each item the net carries (a net of two items: a driver of one is graded against
    its own item's demand, never the other's)."""
    net: str
    supply: float | None
    demand: float | None
    total: float | None
    items: dict = field(default_factory=dict)


@dataclass
class AskTable:
    """``asks``' result: a row for each connection and a total for each net (SPEC A3's shape).
    ``basis`` names the computation the figures come from."""
    rows: list
    nets: dict
    basis: str
    lines: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    def connection(self, net, connection, role, item=None):
        """The row of one connection (its first item's, or ``item``'s), or None. ``connection``
        is the connection key, or the name of an instance that owns one holder on that net in that role."""
        got = [r for r in self.rows if (r.net, r.role) == (net, role)
               and (item is None or r.item == item)]
        for r in got:
            if r.connection == connection:
                return r
        under = [r for r in got if r.kind == "holder" and r.connection.startswith(connection + "/")]
        return under[0] if len({r.connection for r in under}) == 1 else None

    def of(self, net):
        """A net's rows, drivers first."""
        return [r for r in self.rows if r.net == net]


@dataclass
class Placement:
    """``place``'s result. ``layouts``: factory -> ``fkp.Layout`` with every instance placed and
    no route. ``previous``: the committed layouts as this build reads them from here on (a
    renamed instance's are re-keyed); ``renames``: factory -> {old path: new path}."""
    layouts: dict
    previous: dict
    renames: dict
    lines: list
    checks: list
    flats: dict = field(default_factory=dict)


@dataclass
class Laid:
    """The result of a step that changes layouts (``hands``, ``tier``, ``cover_power``,
    ``cover_robots``): ``layouts`` holds every factory's layout after the step, changed or
    not. ``changed``: factory -> {entity key: (old prototype, new prototype)} where the step
    says (hands, tier)."""
    layouts: dict
    lines: list
    checks: list
    changed: dict = field(default_factory=dict)


@dataclass
class Floorplan:
    """``floorplan``'s result. ``layouts``: the factory layouts with their circuits laid.
    ``surface_layout``: the surface's own ``fkp.Layout`` (plots, claims, shared infrastructure:
    the pole bridge). ``composed``: the ``compose.Surface`` (every entity in surface tiles).
    ``domains``: power domain -> [[x, y]] of its poles on the surface ({} with none)."""
    layouts: dict
    surface_layout: object
    composed: object
    domains: dict
    lines: list
    checks: list


@dataclass
class Checked:
    """``checks``' result. ``reports``: factory -> ``connect.Report`` (each net's status, the
    leaks, the graph; the graph is the router's, a node's ``x``, ``y`` its game centre:
    ``connect_layout``). ``checks`` holds only this step's findings; ``lines`` also lists the
    ``prior`` ones it was given."""
    reports: dict
    lines: list
    checks: list


@dataclass
class Written:
    """``write_layout``'s result. ``files``: [(path, "factory" | "surface", entity or plot
    count)] of the files written, in order."""
    files: list
    lines: list
    checks: list


def _trim(o, step):
    """``--trim on|off`` of a cover step (91-stage-cover) -> bool; on when not given."""
    v = o.get("trim", True) if isinstance(o, dict) else o
    if v is None or v is True or str(v).lower() in ("on", "yes", "true", "1"):
        return True
    if v is False or str(v).lower() in ("off", "no", "false", "0"):
        return False
    raise StepError(f"{step} --trim {v}: on (the default: what only DNP pieces need is laid out "
                    "with dnp=1, not built) or off (everything laid is built)")


def _model(models, factory, flat):
    """The factory's nominal rate model: the caller's, else solved here."""
    got = models.get(factory) if models is not None else None
    return got if got is not None else rates.solve(flat)


# -- helpers (their build context is an argument) ----------------------------------------------
def _invariant_checks(where, problems, code="invariant"):
    """The problems of a layout's invariants (``fkp.invariants``) as findings. ``invariant``
    as a step finds them; ``malformed`` where the writer refuses the layout (SPEC I1, J6)."""
    return [Check(code, where, p) for p in problems]


def _classify(new, prev):
    """unchanged | trivial | stale | new per instance, plus orphans, against the committed .fkp."""
    out = {}
    for path, r in new.insts.items():
        p = prev.insts.get(path) if prev is not None else None
        if p is None:
            out[path] = "new"
        elif (p.kind, p.sig, p.x, p.y, p.rot) != (r.kind, r.sig, r.x, r.y, r.rot):
            out[path] = "stale"
        elif p.params != r.params:
            out[path] = "trivial"
        else:
            out[path] = "unchanged"
    for path in (prev.insts if prev is not None else {}):
        if path not in new.insts:
            out[path] = "orphan"
    return out


#: a cover's own: the steps' poles p<k>, roboports r<k>, storage s<k>; the tools' poles pole<k>
#: (``power.poles``) and roboports port<k> (``robots.ports``)
_OWN_POLE = re.compile(r"(?:[prs]|pole|port)\d+")


def _pinned_covers(new, prev, cat):
    """Carry over a cover's pinned entities (a merged factory's poles, hand-placed ones: every
    entity under a cover that is not the cover's own ``p<k>``) from the committed .fkp.

    exp10 finding 20: the tools' own poles and roboports (``power/pole<k>``, ``robots/port<k>``)
    were carried over too, as if the designer had placed them, so the next build routed round
    the last build's grid and ``power.poles`` kept it: what the toolkit laid last build was an
    input of the next. They are laid again each build, from this build's layout alone; a pole
    the designer adds under another key is still carried.

    5.0.17 (exp10, the same class): the circuits step's poles (``circuit-poles/...``: long-wire
    hops and 5.0.13's wire-port poles) are laid again from the source every build
    (``circuits.lay`` takes the last build's out first). Carried over, the routes stood round the
    last build's port pole and the next pole went elsewhere: 1033.5,1084.5 one build, 1033.5,1093.5
    the next. That cover is never carried."""
    if prev is None:
        return 0
    from .circuits import POLE_OWNER
    taken = set()
    for e in new.entities.values():
        taken |= new.cells(cat, e)
    kept = 0
    for name, c in prev.covers.items():
        if name == POLE_OWNER:
            continue
        new.covers.setdefault(name, fkp.Cover(c.name, c.kind, dict(c.params)))
        for e in prev.entities.values():
            local = e.key[len(name) + 1:]
            if e.owner != name or _OWN_POLE.fullmatch(local):
                continue
            tiles = prev.cells(cat, e)
            if tiles & taken or e.key in new.entities:
                continue
            taken |= tiles
            new.put(e.key, e.name, *prev.xy(e), prev.dir(e), dict(e.attrs))
            kept += 1
    return kept


def _shared_text(box, n):
    x0, y0, x1, y1 = box
    w, h = cells.box_size(box)
    # 41-hull: the shared tiles' count and box; a box overlap reads as before
    what = f"{w}x{h} tiles" if n == w * h else f"{n} tiles in {w}x{h}"
    return f"{what} at {x0},{y0}..{x1},{y1}"


def _clashes(flat, lay, cat, a, b):
    """[(tile, a's key, b's key)]: the tiles where an entity of sealed module ``a`` and one of
    ``b`` both stand."""
    at = {}
    for k, e in lay.entities.items():
        if k.startswith(a + "/") and cat.has_entity(e.name):
            for t in lay.cells(cat, e):
                at[t] = k
    out = []
    for k, e in sorted(lay.entities.items(), key=lambda kv: fkp.natural_key(kv[0])):
        if k.startswith(b + "/") and cat.has_entity(e.name):
            for t in sorted(lay.cells(cat, e)):
                if t in at:
                    out.append((t, at[t], k))
    return out


#: how many tiles of an allowed overlap's clash the checks name one by one
_SHOW_CLASH = 6


def _overlap_report(factory, flat, lay, cat, allowed=()):
    """(lines, checks). ``overlap`` (2.0.75, warn): two sealed modules whose frames share tiles.
    Both route there, the first laid in the way of the next; only two entities on one tile stop
    the build. 3.4 (Rory 11-11: "Overlapping frames should be a warning, and placement in modules
    needs a way to be aware of overlapped stuff ... best for the build script to define it case by
    case"): two declared frames that share tiles warn too while their hulls don't yet (Blue1 on
    Sci's top rows, FRICTION 11-11); a pair the script names (``place --overlap a+b``) overlaps on
    purpose, for compaction: a line in place of the warning, and ``overlap-clash`` names each
    tile where both modules' entities stand."""
    out, lines = [], []
    pairs = expand.frame_overlaps(flat, lay, cat)
    hull = {frozenset((a, b)) for a, b, _box, _n in pairs}
    declared = [q for q in expand.frame_overlaps(flat, lay, cat, claims=True)
                if frozenset(q[:2]) not in hull]
    named = {frozenset(q[:2]) for q in pairs + declared}
    for pair in sorted(allowed, key=sorted):
        if pair not in named:
            lines.append(f"  place --overlap {'+'.join(sorted(pair))}: "
                         + ("no such pair of placed sealed modules"
                            if not pair <= set(flat.sealed) else "their frames do not overlap"))
    if not pairs and not declared:
        return lines, out
    try:
        edges = expand.port_edges(flat, lay, cat)
    except Exception:                           # the router reports a port it can't place
        edges = {}
    for a, b, box, n in declared:
        if frozenset((a, b)) in allowed:
            lines.append(f"  {a} and {b} overlap by the script's leave (place --overlap): their "
                         f"declared frames share {_shared_text(box, n)}")
            continue
        out.append(Check("overlap", f"{factory} {a}",
                         f"its declared frame and {b}'s share {_shared_text(box, n)}; their "
                         "built hulls don't yet, so what either grows there meets the other "
                         f"(`place --overlap {a}+{b}` when it is meant)"))
    for a, b, box, n in pairs:
        if frozenset((a, b)) in allowed:
            clash = _clashes(flat, lay, cat, a, b)
            lines.append(f"  {a} and {b} overlap by the script's leave (place --overlap): "
                         f"{_shared_text(box, n)}, routed by both, each in the other's way; "
                         f"{len(clash)} tiles where both lay an entity")
            for t, ka, kb in clash[:_SHOW_CLASH]:
                out.append(Check("overlap-clash", f"{factory} {t[0]},{t[1]}",
                                 f"{ka} and {kb} both stand on it: move one module, or its "
                                 "entity inside its source"))
            if len(clash) > _SHOW_CLASH:
                out.append(Check("overlap-clash", f"{factory} {a}+{b}",
                                 f"... and {len(clash) - _SHOW_CLASH} more tiles"))
        else:
            out.append(Check("overlap", f"{factory} {a}",
                             f"its frame and {b}'s share {_shared_text(box, n)}: both modules' "
                             "routes may use them, and each is in the way of the other's "
                             f"(`place --overlap {a}+{b}` when it is meant)"))
        for mine, other in ((a, b), (b, a)):
            ob = expand.frame_shape_of(flat, lay, other, cat)
            for key, pe in sorted(edges.items()):
                tx, ty = pe.outside
                if key.rsplit("/", 1)[0] == mine and (tx, ty) in ob:
                    out.append(Check("overlap", f"{factory} {mine}",
                                     f"port {key.rsplit('/', 1)[-1]} opens at {tx},{ty}, inside "
                                     f"{other}'s frame: a net from outside both can't reach it"))
    return lines, out


def _overlap_checks(factory, flat, lay, cat, allowed=()):
    """The checks of :func:`_overlap_report` alone."""
    return _overlap_report(factory, flat, lay, cat, allowed)[1]


def _power_units(flat, lay, cat):
    """2.1.35: the sealed modules of ``factory`` as cover units, innermost first:
    [(path, frame, (kind, rot))], each frame its first and last cells; [] for a layout without
    them."""
    if flat is None or not getattr(flat, "sealed", None):
        return []
    from .expand import frame_shape_of
    out = []
    for path in flat.sealed:
        rec = lay.insts.get(path)
        if rec is None or path not in flat.insts:
            continue
        try:
            box = tuple(int(v) for v in frame_shape_of(flat, lay, path, cat).box)
        except Exception:            # a frame the fragment can't size: the last pass covers it
            continue
        out.append((path, box, (rec.kind, int(rec.rot or 0) % 4)))
    out.sort(key=lambda u: (-u[0].count("/"), u[0]))
    return out


def _empty_slots(flat, lay, cat):
    """2.1.34: the tiles of every sealed module that holds nothing (a slot a paste will fill, as
    the megabase grid's bay slots are): cover power keeps its poles out of them, so the paste
    finds its frame empty. -> frozenset of tiles."""
    if flat is None or not getattr(flat, "sealed", None):
        return frozenset()
    from .expand import frame_shape_of
    full = {e.key.split("/")[:-1] and "/".join(e.key.split("/")[:-1]) for e in lay.entities.values()}
    tiles = set()
    for path in flat.sealed:
        if path not in lay.insts or path not in flat.insts:
            continue
        if any(o == path or o.startswith(path + "/") for o in full if o):
            continue
        try:
            tiles |= frame_shape_of(flat, lay, path, cat).tiles()  # scan: a Frame's cells
        except Exception:            # a frame the fragment can't size: leave it to the poles
            continue
    return frozenset(tiles)


def _need(layouts, previous, cat, kind):
    """How many entities of ``kind`` the design holds (its committed layout when this build has
    none yet): what a family choice must be able to build, at least. A tier the network holds one
    or two of is no better than none for forty, and this keeps ``any`` from choosing it."""
    lays = list(layouts.values()) or list(previous.values())
    n = sum(1 for lay in lays for e in lay.entities.values()
            if cat.has_entity(e.name) and cat.kind(e.name) == kind)
    return max(n, 1)


def _fixed_hands(flats, layouts, hand_requested):
    """The keys of the inserters the design names itself: a row whose ``inserter=`` is a prototype
    (not a family word), every tap when the route step was given a concrete hand, and every
    ``Literal``'s entities (a Literal is pinned as it is: ``fkcore.tiers`` pins them too). The
    ``hands`` step leaves them alone."""
    fixed = set()
    for factory, flat in flats.items():
        lay = layouts.get(factory)
        if lay is None:
            continue
        for path, inst in flat.insts.items():
            if inst.kind == "Literal":
                fixed |= {k for k, e in lay.entities.items() if e.owner == path}
                continue
            want = (getattr(inst, "kparams", None) or inst.params).get("inserter")
            if want is None or availmod.is_any(want):
                continue
            fixed |= {k for k, e in lay.entities.items() if e.owner == path}
    if hand_requested and not availmod.is_any(hand_requested):
        for lay in layouts.values():
            fixed |= {k for k, e in lay.entities.items() if e.owner.startswith("~")}
    return fixed


def _own(prev, owner, prefix, lay):
    """The committed .fkp's own entities of cover ``owner`` keyed ``<owner>/<prefix><k>``, as
    entities of ``lay`` (the layout the cover is laid on): the same cells, in its node."""
    if prev is None:
        return []
    pat = re.compile(re.escape(prefix) + r"\d+")
    return [lay.entity(*e.row(prev.node)) for e in prev.entities.values()
            if e.owner == owner and pat.fullmatch(e.key[len(owner) + 1:])]


_BRIDGE_POLE = re.compile(r"bridge/p\d+")      # the bridge's own poles (cover bridge power)


def _bridge_in_plots(ents, sf, cat):
    """The bridge's own poles that stand in a plot of the surface file: -> (the entities without
    them, their keys). A plot laid over an old bridge takes its poles, and ``--bridge-power``
    lays the bridge again around the plots (1.2: the 0534 run's new plot stopped the build with
    malformed shared infrastructure)."""
    boxes = [p.box() for p in sf.places.values() if p.lifecycle != "retired"]
    keep, gone = {}, []
    for key, e in ents.items():
        if _BRIDGE_POLE.fullmatch(key) and cat.has_entity(e.name) \
                and cat.kind(e.name) == "electric-pole" \
                and any(cells.in_box(b, t) for b in boxes
                        for t in fkp.cells_of(cat, e, e.node)):
            gone.append(key)
            continue
        keep[key] = e
    return keep, sorted(gone, key=fkp.natural_key)


def landfill_tiles(entities, t, cat):
    """The water tiles under ``entities`` (composed ones: ``compose.Placed``, its ``x``, ``y``
    the origin cell) that take landfill: each entity's own tiles, except an offshore pump's
    water side (the tiles it pumps from stay water)."""
    out = set()
    for e in entities:
        tiles = set(e.tiles) & t.water
        if tiles and cat.has_entity(e.name):
            tiles -= cat.water_cells(e.name, (e.x, e.y), e.dir)  # scan: a composed entity's origin cell
        out |= tiles
    return out


def _on_terrain(t, s, cat):
    """``on-water-or-cliff``: a composed entity on blocked ground (water, cliff); ``no-ore``: a drill
    with no ore of its resource in its mining area (the game would not place it); ``no-water``
    (1.4.2): an offshore pump whose water tiles are dry ground (the lead world's kickoff plant
    stood where world 3 had a lake: no water, no power, and every look said ok). -> (report
    lines, checks); checks, never gates."""
    lines, checks, hits = [], [], 0
    # a pack with landfill (Sea Block): water is ground that costs landfill, so it is no check
    wet = frozenset() if packmod.landfill() else t.water
    for key in sorted(s.entities, key=fkp.natural_key):
        e = s.entities[key]
        tiles = set(e.tiles)
        if (e.attrs or {}).get("role") == "void":
            # 4.2.0: a Void belongs on lava (the terrain's other blocked ground), never built
            if not tiles <= t.other:
                checks.append(Check("void-ground", key, (
                    f"a Void at {fkp.fmt(e.x)},{fkp.fmt(e.y)} stands on "  # scan: a composed entity's origin cell
                    + ("water or a cliff" if tiles & (wet | t.cliff_tiles) else "plain ground")
                    + ": its hand drops items there and stops, as on any ground. A Void is "
                    "for lava, or empty space off a platform's edge")))
            continue
        parts = [(len(tiles & wet), "water"), (len(tiles & t.cliff_tiles), "cliff"),
                 (len(tiles & t.other), "other blocked")]
        if not any(n for n, _k in parts):
            continue
        hits += 1
        first = min(tiles & (wet | t.cliff_tiles | t.other), key=lambda q: (q[1], q[0]))
        what = ", ".join(f"{n} {k}" for n, k in parts if n)
        blast = "" if t.cliffs_block or not parts[1][0] else "; cliffs ignore: blast it first"
        checks.append(Check("on-water-or-cliff", key,
                            f"{e.name} at {fkp.fmt(e.x)},{fkp.fmt(e.y)} stands on {what} "  # scan: a composed entity's origin cell
                            f"tile{'s' if sum(n for n, _k in parts) != 1 else ''} (first "
                            f"{first[0]},{first[1]}){blast}"))
    if packmod.landfill():
        n = len(landfill_tiles(s.entities.values(), t, cat))
        if n:
            lines.append(f"  landfill: {n} entity tiles stand on water; the paste lays "
                         f"{packmod.landfill()} under them")
    unknown = {tuple(c) for c in t.ungenerated}
    # 2.1.19 (the live run, ~4245k): the terrain stopped at x480 and cu2p was routed on to x498,
    # over cliffs it had never read, and nothing said so. An entity on ground the terrain does not
    # hold is a no-terrain line, with the area to read
    def unread(q):
        return not cells.in_box(t.area, q) or (q[0] // 32, q[1] // 32) in unknown
    blind = sorted((k for k, e in s.entities.items() if any(unread(q) for q in e.tiles)),
                   key=fkp.natural_key)
    if blind:
        qs = [q for k in blind for q in s.entities[k].tiles if unread(q)]
        bx0, by0 = min(q[0] for q in qs), min(q[1] for q in qs)
        bx1, by1 = max(q[0] for q in qs), max(q[1] for q in qs)
        checks.append(Check("no-terrain", f"{len(blind)} entities",
                            f"stand on ground the terrain has not read ({bx0},{by0} to {bx1},{by1}; "
                            f"first {', '.join(blind[:4])}): cliffs and water there are not "
                            f"checked. fk read-terrain --area {bx0 - 8},{by0 - 8},{bx1 + 8},"
                            f"{by1 + 8}, then build again"))
    for key in sorted(s.entities, key=fkp.natural_key):
        e = s.entities[key]
        wet = cat.water_cells(e.name, (e.x, e.y), e.dir) if cat.has_entity(e.name) else set()  # scan: a composed entity's origin cell
        seen = {q for q in wet if not unread(q)}
        dry = sorted(seen - t.water, key=lambda q: (q[1], q[0]))
        if dry:
            checks.append(Check("no-water", key,
                                f"{e.name} at {fkp.fmt(e.x)},{fkp.fmt(e.y)}: {len(dry)} of the "  # scan: a composed entity's origin cell
                                f"{len(wet)} tiles it pumps from are not water (first "
                                f"{dry[0][0]},{dry[0][1]}): it gives no water"))
    drills = sorted((e for e in s.entities.values() if e.attrs.get("resource")
                     and cat.has_entity(e.name) and cat.kind(e.name) == "mining-drill"),
                    key=lambda e: fkp.natural_key(e.key))
    full = under = amount = 0
    for e in drills:
        ore = t.resources.get(e.attrs["resource"], {})
        body = [ore[q] for q in e.tiles if q in ore]
        full += len(body) == len(e.tiles)
        under += len(body)
        amount += sum(body)
        # 3.0 (U11): a pumpjack stands on its well, so its own tiles are where the crude is (its
        # mining area is not; every pumpjack on a field read no-ore)
        area = e.tiles if e.name == "pumpjack" else _mining_cells(cat, e.name, (e.x, e.y), e.dir)  # scan: a composed entity's origin cell
        if not any(q in ore for q in area):
            checks.append(Check("no-ore", e.key,
                                f"{e.name} at {fkp.fmt(e.x)},{fkp.fmt(e.y)}: no "  # scan: a composed entity's origin cell
                                f"{e.attrs['resource']} in its mining area"))
    lines.append(f"terrain: {hits} of {len(s.entities)} entities on blocked ground; "
                 + (f"{full}/{len(drills)} drills with ore under every tile, {under} ore tiles "
                    f"under them ({terrainmod.fmt_amount(amount)})" if drills else "no drills"))
    return lines, checks


def _mining_cells(cat, name, cell, d):
    """The cells a drill of ``name`` at origin ``cell`` mines (``catalog.MINING_RADIUS`` each way
    from its middle): worked in doubled whole numbers, a cell's middle against the drill's."""
    reach2 = 2 * MINING_RADIUS.get(name, 2.49)
    cx2, cy2 = cells.centre2(cell, cat.size(name), d)
    span = int(reach2) + 2
    return frozenset((i, j) for i in range((cx2 - span) // 2, (cx2 + span) // 2 + 1)  # scan: doubled whole numbers back to cells
                     for j in range((cy2 - span) // 2, (cy2 + span) // 2 + 1)  # scan: doubled whole numbers back to cells
                     if abs(2 * i + 1 - cx2) <= reach2 and abs(2 * j + 1 - cy2) <= reach2)


def _bootstrap_checks(cat, factory, flat, lay):
    """bootstrap (2.0.4, the live run's mall): a net whose own route needs a building item (a
    belt, an underground, a splitter, an inserter ...: a carrier whose name is also an item) that
    only makers fed from that same net make. Then the route cannot be built before its makers,
    and its makers cannot run before the route is built.

    For each net: the items of the carriers on it (``e.attrs["net"]``, lanes included), the
    machines that make each item, and whether every one of them takes an item from this net. One
    line per net, and none when there is no maker in the factory (the item comes from outside, a
    raw resource or stock) or a maker independent of the net (a second row, a requester chest)."""
    on_net = {}
    for e in lay.entities.values():
        for name in fkp.net_names(e.attrs.get("net")):
            on_net.setdefault(name, []).append(e)
    out = []
    for net in flat.nets.values():
        ents = on_net.get(net.name)
        if not ents:
            continue
        counts = {}
        for e in ents:
            counts[e.name] = counts.get(e.name, 0) + 1
        fed_by = {key for key, _item in net.consumers}
        rows = []
        for item in sorted(counts, key=lambda i: (-counts[i], i)):
            if not cat.is_item(item):
                continue                    # not a building item (a carrier that is no item)
            makers = [m for m in flat.machines.values() if item in m.makes]
            if not makers:                  # it comes from outside: stock, a raw resource
                continue
            if not all(m.key in fed_by for m in makers):
                continue                    # a maker that does not depend on this net
            keys = {m.key for m in makers}
            takes = sorted({i for key, i in net.consumers if key in keys})
            rows.append((item, counts[item], makers, takes))
        if not rows:
            continue
        clauses = []
        for item, _count, makers, takes in rows:
            insts = sorted({f"{factory}/{m.inst}" for m in makers})
            only = f"the only maker ({insts[0]})" if len(insts) == 1 \
                else f"the only makers ({', '.join(insts)})"
            clauses.append(f"{only} {'takes' if len(insts) == 1 else 'take'} "
                           f"{', '.join(takes)} from this same net")
        if len(rows) == 1:
            msg = (f"its route needs {rows[0][1]} {rows[0][0]}, and {clauses[0]}: stock the "
                   f"{rows[0][0]} first, or build that maker first")
        else:
            needs = " and ".join(f"{count} {item}" for item, count, _m, _t in rows)
            detail = "; ".join(f"{item}: {clause}" for (item, _n, _m, _t), clause
                               in zip(rows, clauses))
            msg = (f"its route needs {needs}: {detail}: stock what the route needs first, or "
                   "build those makers first")
        if getattr(net, "chain", None):
            msg += f" ({net.name} is a stretch of chain {net.chain})"
        out.append(Check("bootstrap", f"net {factory}/{net.name}", msg))
    return out


#: the machines that make something for a net (2.0.12, NO_SINK)
_MAKERS = ("assembling-machine", "furnace", "mining-drill")


def _sinks(cat, factory, flat, rep):
    """2.0.12: does each maker's product reach a sink? One report line, and ``no-destination`` for a
    maker whose product reaches none of the consumers of a net it drives while the net's other
    pairs connect (a net none of whose pairs connect has its no-route line). The solo run's Mall4
    went out with its products belt unrouted and its makers had no output (2026-10-23 23:23)."""
    def maker(m):
        try:
            return bool(m.makes) and not m.source and cat.kind(m.prototype) in _MAKERS
        except KeyError:
            return False
    makers = {k for k, m in flat.machines.items() if maker(m)}
    feeding = {d for r in rep.nets.values() if r.consumers for d in r.drivers if d in makers}
    if not feeding:
        return [], []
    cut = connect.cut_off(rep, makers)
    keys = sorted({k for k, _n, _c in cut}, key=fkp.natural_key)
    line = (f"  sinks     {len(feeding) - len(keys)} of {len(feeding)} makers on a net reach a sink "
            "with what they make")
    if cut:
        line += ("; none reached: " + ", ".join(f"{k} (net {n})" for k, n, _c in cut[:4])
                 + (f" ... {len(cut) - 4} more" if len(cut) > 4 else ""))
    checks = [Check("no-destination", f"{factory} {k}",
                    f"what it makes reaches none of the {c} consumer{'s' if c != 1 else ''} of net "
                    f"{n}: it has nowhere to go")
              for k, n, c in cut if rep.nets[n].reached]
    return [line], checks


def _domains(layouts, flats, s, cat):
    """2.1: each power domain's poles where they stand on the composed surface ``s``:
    {domain: [[x, y], ...]} ({} when no factory has domains). The game boundary: the file is
    matched against the poles the game reports (``runstats.load_domains``), so each pole is
    written at its game position."""
    from . import domains as dommod
    got = {}
    for factory in sorted(layouts):
        doms = dommod.active(flats.get(factory))
        if not doms:
            continue
        owners = {d.owner: d.name for d in doms}
        for k in sorted(s.entities, key=fkp.natural_key):
            head = f"{s.name}:{factory}/"
            if not k.startswith(head):
                continue
            e = s.entities[k]
            owner = k[len(head):].rsplit("/", 1)[0]
            name = owners.get(owner) or e.attrs.get("domain")
            if name and cat.has_entity(e.name) and cat.kind(e.name) == "electric-pole":
                got.setdefault(name, []).append(
                    list(cat.centre_of(e.name, (e.x, e.y), e.dir)))  # scan: a composed entity's origin cell
    return got


#: how many earlier copies of a .fkp ``write_layout`` keeps in its history folder
KEEP_PRIOR = 8


def keep_prior(path, text, folder, keep=None):
    """Before ``path`` is written with ``text``: its current content, when different, copied to
    ``folder``/<name>.<stamp>.fkp, the newest ``keep`` (``KEEP_PRIOR``) kept (2.0.73, live 10-30:
    a paste that tore the mains up had overwritten world.fkp, with no way back). The stamp is the
    file's own modification time."""
    try:
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    except OSError:
        return
    if old == text:
        return
    os.makedirs(folder, exist_ok=True)
    base = os.path.basename(path)[:-len(".fkp")]
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(os.path.getmtime(path)))
    with open(os.path.join(folder, f"{base}.{stamp}.fkp"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(old)
    mine = sorted(f for f in os.listdir(folder)
                  if f.startswith(base + ".") and f.endswith(".fkp")
                  and re.fullmatch(r"\d{8}-\d{6}", f[len(base) + 1:-4]))
    for f in mine[:-(KEEP_PRIOR if keep is None else keep)]:
        os.remove(os.path.join(folder, f))


def check_hands(cat, mode, allow):
    """``hands``' arguments, or StepError: ``allow`` names short-handed inserters, ``mode`` is
    minimize or maximize."""
    for name in allow:
        if not cat.has_entity(name) or cat.kind(name) != "inserter":
            raise StepError(f"hands(allow=[..., {name!r}]): not an inserter prototype")
        if connect.REACH.get(name, 1) != 1:
            raise StepError(f"hands(allow=[..., {name!r}]): not a short hand (a long-handed inserter "
                            "reaches 2 tiles, which is the router's geometry, not a hand's speed)")
    if mode not in ("minimize", "maximize") or not allow:
        raise StepError("hands(d, \"minimize\"|\"maximize\", allow=[\"inserter\", ...], downgrade=False) "
                        "[--hand N] [--bulk-hand N]")


def hands_allow_missing(mode):
    """The error for a ``hands`` step with no allow list (no default; no mode names a kind, so
    every mode needs one: ``maximize`` takes the top of the list)."""
    from . import hands as handsmod
    return StepError(f"hands {mode}: allow= is required: the inserter kinds this build may lay as "
                     f"short hands, from {', '.join(handsmod.HANDS)} (e.g. "
                     f"hands(d, allow=[\"inserter\", \"fast-inserter\"]) in a build script)")


def tier_allow_missing(mode):
    """The error for a ``tier`` step with no allow list (5.0.29: no default; mode ``yellow``
    says its tier outright and needs none)."""
    from . import tiers
    return StepError(f"tier {mode}: allow= is required: the belt tiers this build may use, "
                     f"from {', '.join(tiers.TIERS)} (e.g. tier(d, allow=[\"yellow\", \"red\"]) "
                     f"in a build script; or mode yellow, which needs none)")


def check_tier(mode, allow):
    """``tier``'s arguments, or StepError. ``allow`` None: not given, an error unless mode
    ``yellow``."""
    from . import tiers
    if allow is None:
        if mode in ("minimize", "maximize"):
            raise tier_allow_missing(mode)
        allow = ["yellow"]
    unknown = sorted(set(allow) - set(tiers.TIERS))
    if unknown or not allow or mode not in ("minimize", "maximize", "yellow"):
        raise StepError("tier(d, \"minimize\"|\"maximize\"|\"yellow\", allow=[\"yellow\", \"red\", "
                        "\"blue\", \"turbo\"], red=N, blue=N, turbo=N, downgrade=False)"
                        + (f": unknown tier {', '.join(unknown)}" if unknown else ""))


# -- the router's door ---------------------------------------------------------------------------
# The router and the judge code it calls (``centres.ROUTER_SIDE``) hold an entity by its game
# centre and a box with its last column and row left out. A layout, an entity or a box that goes
# to them or comes back crosses in the functions of this section, in ``route``, ``hands`` and
# ``tier`` below, and nowhere else: a step, a build, a command or a tool calls these and
# never hands a router-side function a layout of its own. What a result keeps in the router's
# form is said at the function that returns it. A tile (a blocked tile, a port's edge tiles, a
# job's ends, a pipe run's box) is the same pair of whole numbers on both sides and does not
# convert.
__all__ += ["route_jobs", "region_ground", "try_route", "tag_dnp", "connect_layout",
            "one_inserter", "lane_graph", "foreign_connections", "routed_rates", "routed_connections",
            "net_flow", "table_required"]


def _in(lay, cat, flat=None):
    """A layout as the router's side holds it (``centres.enter``); None stays None. ``flat``:
    the layout's design, which gives the router the corner of a turned instance's frame."""
    return None if lay is None else centres.enter(lay, cat, flat)


def _rows_in(cat, ents):
    """Entities of any record in the factory's frame (the committed layout's, a net file's, a
    seed's) -> the router's rows, each read in its own node."""
    return [centres.entity_in(cat, e, e.node) for e in ents]


def _rows_out(cat, rows, node):
    """The router's rows -> entities in ``node``."""
    return [centres.entity_out(cat, e, node) for e in rows]


def _nets_in(cat, table):
    """{net: entities} -> {net: the router's rows}."""
    return {net: _rows_in(cat, ents) for net, ents in (table or {}).items()}


def _box_in(box):
    """A box (its first and last cells) -> the router's, its last column and row left out."""
    return centres.box_in(box)


def route_jobs(flat, layout, cat):
    """``route.jobs``: {net: ``route.NetJob``} of every placed instance's attach points. The
    jobs are the router's own records (their attach points are its centres); this side reads
    their tiles (``ends()``), ``owners``, ``fluid``, ``signature()`` and ``moved_ends()``."""
    return routemod.jobs(flat, _in(layout, cat, flat), cat)


def region_ground(flat, jobs, regions):
    """``route._region_ground``: -> region_of(net), the tiles the route footprints keep ``net``
    off. ``jobs``: ``route_jobs``' result; ``regions``: [(mode, Frame, label, patterns)], each
    frame the cell side's (``centres.regions_in`` on the way in)."""
    return routemod._region_ground(flat, jobs, centres.regions_in(regions))


def try_route(flat, layout, cat, a, b, *, blocked=()):
    """``route.try_route``: how a belt would run from tile ``a`` to tile ``b`` on ``layout`` as
    it stands. -> (carriers, entities in the layout's node and not added to it, or None; the
    report text)."""
    got, how = routemod.try_route(flat, _in(layout, cat, flat), cat, a, b, blocked=blocked)
    return (None if got is None else _rows_out(cat, got, layout.node)), how


def tag_dnp(flat, layout, cat):
    """``route.tag_dnp``: ``dnp`` marked on what the build lays and never pastes, on
    ``layout``'s own entities (their ``attrs`` are changed in place). -> how many."""
    clay = _in(layout, cat)
    n = routemod.tag_dnp(flat, clay, cat)
    for key, row in clay.entities.items():
        attrs = layout.entities[key].attrs
        attrs.pop("dnp", None)
        if "dnp" in row.attrs:
            attrs["dnp"] = row.attrs["dnp"]
    return n


def connect_layout(layout, cat, connections=None, ports=None):
    """``connect.connect``: every net's connectivity and leaks. ``connections``: ``connect.endpoints``
    of the netlist, or the netlist. ``ports``: ``expand.port_edges``. -> ``connect.Report``;
    its ``graph`` is the router's (a node's ``x``, ``y`` its game centre), and so is any
    position in its check texts. ``connect.pipe_runs`` gives boxes of tiles, both ends
    included."""
    return connect.connect(_in(layout, cat), cat, connections, ports)


def one_inserter(layout, cat, nets):
    """``connect.one_inserter``: the nets of ``nets`` laid as one inserter from source to sink."""
    return connect.one_inserter(_in(layout, cat), cat, nets)


def lane_graph(layout, cat, *, hand=1, bulk_hand=1):
    """``lanes.build``: the layout's lane graph. Its nodes are keyed by entity key and lane; the
    ``connect.Graph`` under it (``.graph``) is the router's."""
    return lanesmod.build(_in(layout, cat), cat, hand=hand, bulk_hand=bulk_hand)


def foreign_connections(layout, cat, flat, ports=None, nets=None):
    """``lanes.foreign_connections``: {(net, connection, role): (lane node, foreign items,
    owners)} of each connection whose lane carries an item its net does not. Keys and lane nodes
    only: no position."""
    return lanesmod.foreign_connections(_in(layout, cat, flat), cat, flat, ports, nets=nets)


def routed_rates(flat, layout, cat, model=None, *, hand=1, bulk_hand=1, **more):
    """``routed.solve``: the netlist on its layout through the flow solver. -> ``routed.Routed``;
    its ``lay`` and ``lg`` are the router's, read by ``routed.report``."""
    from . import routed
    ents = more.get("ents")
    if ents is not None:                 # entities laid over the layout's: any record's
        more["ents"] = _rows_in(cat, ents.values() if hasattr(ents, "values") else ents)
    return routed.solve(flat, _in(layout, cat, flat), cat, model, hand=hand, bulk_hand=bulk_hand,
                        **more)


def routed_connections(flat, layout, cat, model, lg, nominal=False):
    """``routed._ends``: (machines, supply, demand, base) of the netlist's machines the layout
    holds, by key. ``lg``: :func:`lane_graph`'s."""
    from . import routed
    return routed._ends(flat, _in(layout, cat, flat), cat, model, lg, nominal)


def net_flow(flat, layout, cat, net, *, unbounded=False, lanes=False):
    """``maxflow.of_net``: the max-flow of ``net`` as laid in the layout. A cut element's tile is
    a cell."""
    from . import maxflow
    return maxflow.of_net(flat, _in(layout, cat, flat), cat, net, unbounded=unbounded, lanes=lanes)


# -- the steps ---------------------------------------------------------------------------------
def read_surface(root, name, *, fresh=False) -> SurfaceRead:
    """The surface file ``<root>/<name>.surface`` read, with the committed layout of each of its
    factories (``<root>/<module>.fkp``). ``fresh``: no committed layout is read (a build as if
    none were there). Findings: ``design``."""
    sf = surfacemod.load(os.path.join(root, f"{name}.surface"))
    lines = [f"surface {sf.name}: {'free, ' if sf.free else ''}force {sf.force_name}, terrain "
             f"{sf.terrain}, catalog {sf.catalog}, notify {sf.notify_mode}, watch plots "
             f"{sf.watch['plots']} / sanctioned {sf.watch['sanctioned']}"]
    lines += [f"  note: {n}" for n in sf.notes]
    if sf.design:
        lines.append(f"design {sf.design}: {len(sf.places)} plots from its top-level sealed "
                     f"instances" + (f" (the {len(sf.lines_places)} place lines are not read "
                                     "while a design is present)" if sf.lines_places else ""))
    for p in sf.places.values():
        lines.append(f"  place {p.factory} = {p.module} origin {p.x},{p.y} rot {p.rot} "
                     f"size {p.w}x{p.h}"
                     + (f" gap {p.gap}" if p.gap else "")
                     + (f" patch {p.patch}" if p.patch else "")
                     + f" ({p.lifecycle})")
    for item, r in sf.targets.items():
        lines.append(f"  target {item} {r * 60:g}/min")
    found = [Check("design", f"{sf.name} plot {note.split(':', 1)[0]}",
                   note.split(": ", 1)[-1]) for note in sf.design_notes]
    previous = {}
    for p in sf.places.values():
        prev = os.path.join(root, f"{p.module}.fkp")
        if os.path.exists(prev) and not fresh:
            previous[p.factory] = fkp.load(prev)
    return SurfaceRead(sf, modules_of(sf, root), previous, lines, found)


def _reach_mask(t, cat, lines, checks):
    """``read_terrain <name> --reach`` (3.4): the terrain with every tile of its area outside the
    construction areas of the roboports that stood with power at the last ``read-terrain
    --entities`` blocked, and every tile under a tree or rock whose box reaches out of them (no
    robot may fly to it, so its deconstruction never runs). Routes, poles and placements then stay
    where robots build. The bootstrap's S6 laid 94 rows north of Sci where no roboport reached,
    and Test 3's S6 belts under two trees past the area's edge (FRICTION 11-11; its
    reachmask.py). The design's own new roboports do not widen it: lay those first, read again.
    -> (terrain, tiles added)."""
    from . import robots
    rows = terrainmod.roboports(t)
    if rows is None:
        checks.append(Check("no-terrain", "--reach", "the terrain has no roboports read: "
                            "`fk read-terrain ... --entities` records them; nothing blocked"))
        return t, 0
    # a standing roboport is a game read: its position and radius are the game's own numbers
    ports = [(p.x, p.y, p.cr) for p in robots.standing_rows(rows, cat) if p.powered]

    def inside(x, y):
        return any(abs(x - px) <= r and abs(y - py) <= r for px, py, r in ports)

    def cell_inside(c):
        # the cell's middle, in doubled whole numbers against the roboport's doubled position
        return any(abs(2 * c[0] + 1 - 2 * px) <= 2 * r and abs(2 * c[1] + 1 - 2 * py) <= 2 * r
                   for px, py, r in ports)
    far = {c for c in cells.box_cells(t.area) if not cell_inside(c)}
    trees = set()
    for r in t.removable.values():
        for tx, ty in r["at"]:
            # a tree or a rock stands at the game's own position, its box half this wide
            h = 1.0 if r["type"] == "rock" else 0.5  # scan: a tree's game position, at the game boundary
            if all(inside(tx + sx * h, ty + sy * h) for sx in (-1, 1) for sy in (-1, 1)):
                continue
            trees |= {c for c in cells.box_cells(cells.box(*cells.cell_of(tx - h, ty - h),
                                                           *cells.cell_of(tx + h, ty + h)))
                      if cells.in_box(t.area, c)}
    add = (far | trees) - set(t.entities)
    t = terrainmod.with_entities(t, set(t.entities) | add, t.entities_read)
    lines.append(f"  --reach: {len(far)} tiles outside the construction areas of {len(ports)} "
                 f"powered roboports, {len(trees - far)} more under trees and rocks that reach "
                 "out of them: blocked")
    return t, len(add)



def read_terrain(root, name="none", cat=None, *, reach=False, surface=None) -> Ground:
    """The terrain file ``<root>/<name>.terrain.json`` read (``none``: a paper surface, no
    ground). ``reach``: the tiles outside the standing roboports' construction areas are blocked
    too (``_reach_mask``; needs ``cat``). ``surface``: the ``surface.SurfaceFile``; with it,
    one line per plot of what the ground holds there. Findings: ``no-terrain``."""
    if name == "none":
        return Ground(None, set(), ["terrain none: no ore, water or cliffs constrain the layout "
                                    "(a paper surface)"], [])
    path = os.path.join(root, f"{name}.terrain.json")
    if not os.path.exists(path):
        return Ground(None, set(), [f"terrain {name}: no {name}.terrain.json in the game codebase"],
                      [Check("no-terrain", name, "no terrain file; the layout is not checked "
                                                 "against the ground")])
    t = terrainmod.load(path)
    if surface is not None and surface.cliffs == "ignore":
        t = dataclasses.replace(t, cliffs_block=False)
    lines, found = terrainmod.summary(t, name), []
    if not t.cliffs_block:
        lines.append(f"  cliffs ignore: {len(t.cliff_tiles)} cliff tiles are open to routes and "
                     "rows; the floorplan lists the cliffs a design crosses, to blast")
    if reach:
        t, _more = _reach_mask(t, cat, lines, found)
    if surface is None:
        return Ground(t, set(t.blocked), lines, found)
    if t.surface != surface.name:
        found.append(Check("no-terrain", name, f"read from surface {t.surface}; this surface is "
                                               f"{surface.name}"))
    x0, y0, x1, y1 = t.area
    for p in surface.places.values():
        if p.lifecycle == "retired":
            continue
        px0, py0, px1, py1 = p.box()
        outside = p.w * p.h - (max(0, min(x1, px1) - max(x0, px0) + 1)
                               * max(0, min(y1, py1) - max(y0, py0) + 1))
        lines.append("  " + _plot_ground(t, p))
        if outside:
            found.append(Check("no-terrain", f"{name} plot {p.factory}",
                               f"{outside} of its {p.w * p.h} tiles are outside the terrain's "
                               "area: unknown ground"))
    return Ground(t, set(t.blocked), lines, found)


def _plot_ground(t, p):
    """One line: what the terrain holds inside a plot (blocked ground, ore by patch)."""
    box = p.box()

    def inside(tile):
        return cells.in_box(box, tile)

    parts = [f"{sum(1 for b in t.water if inside(b))} water",
             f"{sum(1 for b in t.cliff_tiles if inside(b))} cliff",
             f"{sum(1 for b in t.other if inside(b))} other blocked tiles"]
    if t.entities_read is not None:
        parts.append(f"{sum(1 for b in t.entities if inside(b))} standing-entity tiles "
                     "(read-terrain --entities)")
    for res, ps in sorted(t.patches.items()):
        held = [(pt.n, sum(1 for tile in pt.tiles if inside(tile))) for pt in ps]
        held = [(n, k) for n, k in held if k]
        if held:
            parts.append(f"{res} " + ", ".join(f"#{n} {k} tiles" for n, k in held))
    return (f"plot {p.factory} origin {p.x},{p.y} rot {p.rot} size {p.w}x{p.h}: "
            + "; ".join(parts))


def _dnp_lines(flat, factory):
    """2.0.63: the DNP instances (do not populate: laid out and routed, never built, nothing in
    the model), the topmost of each, and what their machines would make at full speed."""
    tops = sorted(p for p in getattr(flat, "dnp", ()) if not any(
        p.startswith(q + "/") for q in flat.dnp))
    if not tops:
        return []
    would, n = {}, 0
    for key, m in flat.machines.items():
        if not m.extra.get("dnp") or m.source or m.sink:
            continue
        n += 1
        for item, rate in m.makes.items():
            would[item] = would.get(item, 0.0) + rate
    made = ", ".join(f"{item} {rate * 60:.1f}/min" for item, rate in
                     sorted(would.items(), key=lambda kv: -kv[1])[:6])
    return [f"dnp {factory}: {', '.join(tops)}: laid out and routed, not built ({n} machine"
            f"{'s' if n != 1 else ''}" + (f"; at full speed they'd make {made}" if made else "")
            + ")", ""]


def report_rates(flats, cat, *, models=None, layouts=None, surface=None, sizing=None,
                 force=None, again=False, tables=None) -> Rates:
    """The nominal rate model of each factory and, for each that has a layout, its routed rates
    (``fkcore.routed``: the lanes and inserters as laid, a prediction of flow; its notes, such
    as ``too-thin`` where a carrier binds, are report lines and no findings: SPEC A1, the judge
    grades the asks).

    ``models``: {factory: rates model} or anything with ``get``; a factory without one is
    solved here. ``layouts``: factory -> Layout, or None before ``place``. ``surface``: the
    ``surface.SurfaceFile`` whose targets are judged. ``sizing``: the size step's
    ``size.Sizing`` (its belts are checked against the routed rates). ``force``: the ``Force``
    the routed rates are read with (needed with a layout). ``again``: a second report of the
    build: it reports in full and finds only what is new (a ``target-not-met`` the nominal
    rates met and the routed ones do not). ``tables``: factory ->
    its stored ask table (``asks``; SPEC A3), the one the routed rates are read against; a
    factory without one has it worked here.

    Findings: ``rate-not-met``, ``short-feed``, ``feed-rides-on``, ``target-not-met``, the
    sizing's belts."""
    from . import circuits
    layouts = layouts or {}
    lines, found, made, routed_made = [], [], {}, None
    solved, laid = {}, {}
    for factory, flat in flats.items():
        model = models.get(factory) if models is not None else None
        if model is None:
            model = rates.solve(flat)
        solved[factory] = model
        lines += rates.report(model, factory).splitlines() + [""]
        lim = circuits.limit_lines(flat)
        lines += [f"limits {factory}:"] + [f"  {ln}" for ln in lim] + [""] if lim else []
        lines += _dnp_lines(flat, factory)
        for text, ok, value, target, op in model.asserts:
            if not ok and not again:
                found.append(Check("rate-not-met", factory, f"{text}: {value * 60:.3f}/min"))
        for net, item, can, want in ([] if again else rates.underfed(model)):
            found.append(Check(
                "short-feed", f"{factory} net {net}",
                f"{item}: its drivers make {can * 60:.1f}/min at most, its consumers would take "
                f"{want * 60:.1f}/min, so they run at about {can / want:.0%} for it; "
                f"`fk plan {item} {want * 60:.0f}/min` sizes the drivers"))
        for net, feed, product, sink, takers in ([] if again else rates.carryover(model)):
            who = takers[0] + (f" and {len(takers) - 1} more" if len(takers) > 1 else "")
            found.append(Check(
                "feed-rides-on", f"{factory} net {net}",
                f"{feed} rides the belt into {sink} with {product}: what {who} upstream don't take "
                f"of it fills {sink}, and the belt stops for {product} too. Give {product} a belt "
                f"of its own, or end the {feed} lane before the sink"))
        for key, m in flat.machines.items():
            for item, r in m.makes.items():
                made[item] = made.get(item, 0.0) + r * model.util[key]
        lay = layouts.get(factory)
        if lay is not None:
            from . import routed
            if force is None:
                raise StepError("report_rates: a layout's routed rates need the force's hands "
                                "(force=steps.Force(...))")
            r_ = laid[factory] = routed_rates(flat, lay, cat, model, hand=force.hand,
                                              bulk_hand=force.bulk_hand)
            # 5.0.26: the ask table reads a module port's row off the belt at its edge, and
            # gives a net whose consumers ask nothing as routed the design's figure
            table = (tables or {}).get(factory) or asks(flat, cat)
            rlines, _none = routed.report(r_, factory, table, cat)
            lines += rlines + [""]
            if sizing is not None:
                from . import size as sizemod
                found += sizemod.belts(sizing, factory, r_)
            routed_made = routed_made if routed_made is not None else {}
            for key, m in flat.machines.items():
                u = r_.util(key)
                for item, rate in m.makes.items():
                    if u is not None and rate != float("inf"):
                        routed_made[item] = routed_made.get(item, 0.0) + rate * u
    if surface is not None:
        for item, want in surface.targets.items():
            got = made.get(item, 0.0)
            nominal_ok = ok = got >= want - 1e-9
            text = f"{got * 60:.3f}/min nominal"
            if routed_made is not None:
                rgot = routed_made.get(item, 0.0)
                ok = ok and rgot >= want - 1e-9
                text += f", {rgot * 60:.3f}/min routed"
            lines.append(f"target {item} {want * 60:g}/min: {'met' if ok else 'NOT met'}, {text}")
            if not ok and not (again and not nominal_ok):
                found.append(Check("target-not-met", item, f"{text}, target {want * 60:g}/min"))
    if laid:
        lines.append(force.note)
    return Rates(solved, laid, made, routed_made, lines, found)


def report_bom(layouts, flats, cat, *, composed=None, stock=None, stock_name="none") -> Bom:
    """The bill: how many of each prototype the layouts hold (``composed``'s entities when the
    floorplan is laid, else the factory layouts'; DNP ones apart), and which of them nothing
    built in the design makes. ``stock``: {prototype: count on hand} or None; ``stock_name``
    says where it came from. Findings: ``short-stock``."""
    need = {}
    ents = (composed.entities.values() if composed is not None
            else [e for lay in layouts.values() for e in lay.entities.values()])
    for e in ents:
        if not e.attrs.get("dnp"):                   # 2.0.63: never built
            need[e.name] = need.get(e.name, 0) + 1
    lines = [f"stock from {stock_name}"] if stock is not None else ["stock none: needs only"]
    # FRICTION 11-11 (the bootstrap's S5): the stages ran on the kit's long-handed inserters until
    # they ran out, and two hands stood as ghosts (one the refinery maker's): the bill now says
    # which items nothing built in the design makes
    made = set()
    for flat in flats.values():
        is_dnp = getattr(flat, "is_dnp", lambda _k: False)
        for m in flat.machines.values():
            if not is_dnp(m.inst):
                made |= set(m.makes)
    found, unmade = [], []
    for name in sorted(need, key=lambda n: (-need[n], n)):
        have = None if stock is None else int(stock.get(name, 0))
        maker = name in made or not cat.is_item(name)
        if not maker:
            unmade.append(name)
        lines.append(f"  {name:<28} {need[name]:>5}" + ("" if have is None else f"  have {have}")
                     + ("" if maker else "  no maker"))
        if have is not None and have < need[name]:
            found.append(Check("short-stock", name, f"need {need[name]}, have {have}"
                               + ("" if maker else ", and nothing built in the design makes it")))
    lines.append(f"  {'total':<28} {sum(need.values()):>5}")
    if unmade:
        lines.append(f"  no maker: {len(unmade)} of the {len(need)} items come only from stock or "
                     "the network (nothing built in the design makes them)")
    return Bom(need, unmade, lines, found)


def elaborate(modules, cat, previous=None, sized=True) -> Netlist:
    """Each module's source as a netlist (``elaborate.elaborate_file``).

    ``modules``: [Module]. ``previous``: factory -> the committed ``fkp.Layout``, which gives an
    ``n=auto`` row its last count and a module its recorded port tiles. ``sized``: whether a
    ``size`` step follows (without one, ``n=auto`` rows are a ``size`` finding).

    A source that does not parse or elaborate is a ``malformed`` finding, the only one returned
    then, and ``Netlist.failed`` names the factory; the ones before it are in ``flats``."""
    previous = previous or {}
    flats, lines, checks = {}, [], []
    for m in modules:
        try:
            flat = elaborate_file(m.path, cat, name=m.module, layout=previous.get(m.factory))
        except (FkSyntaxError, ElabError, OSError) as exc:
            return Netlist(flats, lines, [Check("malformed", m.factory, f"no netlist: {exc}")],
                           failed=m.factory)
        flats[m.factory] = flat
        sushi = sum(n.sushi for n in flat.nets.values())
        autos = [path for path, inst in flat.insts.items() if inst.auto]
        lines.append(f"{m.factory}: {len(flat.insts)} instances, {len(flat.machines)} machines, "
                     f"{len(flat.nets)} nets ({sushi} sushi), {len(flat.checks)} check lines"
                     + (f"; {len(autos)} n=auto rows (at the count their .fkp laid out, or their "
                        "low bound, until the size step counts them)" if autos else ""))
        checks += [Check(c.code, f"{m.factory} {c.where}", c.msg, c.line) for c in flat.checks]
        if autos and not sized:
            checks.append(Check("size", m.factory, f"n=auto rows ({', '.join(autos)}) and no size "
                                "step in the build script: each keeps the count its .fkp laid "
                                "out last, else its low bound"))
    return Netlist(flats, lines, checks)


def size(flats, modules, cat, previous=None, surface=None, ground=None, payback=0.0) -> Sized:
    """The counts of the ``n=auto`` rows (``fkcore.size``): the fewest machines that meet the
    surface's targets, the factories' asserts and what each row's consumers ask, every factory
    together.

    ``flats``: factory -> Flat, from ``elaborate`` (a module with no entry is left out).
    ``surface``: the ``surface.SurfaceFile`` (its ``targets`` and plots), or None. ``ground``:
    the ``terrain.Terrain``, or None on paper: an ``@patch`` row takes its count from its patch.
    ``payback``: seconds of the design's draw counted into its cost.

    A constraint no count can meet is a ``size`` finding; a sized row that runs past its plot or
    into another instance is ``does-not-fit``."""
    from . import size as sizemod
    previous = previous or {}
    makers, prev = {}, {}
    for m in modules:
        if m.factory not in flats:
            continue
        makers[m.factory] = sizemod.maker(m.path, cat, m.module, previous.get(m.factory))
        if m.factory in previous:
            prev[m.factory] = previous[m.factory]
    # 3.1 (PLAN-ORGANIC M2): an n=auto row pinned by @patch takes its count from its patch, the
    # terrain as the plot sees it (the same ground place reads)
    grounds = {}
    if ground is not None:
        for m in modules:
            if m.factory in makers:
                grounds[m.factory] = terrainmod.frame_ground(ground, m.place,
                                                             terrainmod.frame_size(m.place),
                                                             patch=m.place.patch)
    sz = sizemod.size(makers, surface.targets if surface is not None else None, prev,
                      cat=cat, payback=payback, grounds=grounds or None)
    lines, checks = sizemod.report(sz, cat)
    if not sz.rows and not sz.picks:
        return Sized(dict(flats), None, lines, checks)
    out = dict(flats)
    out.update(sz.flats)
    patch = [r for r in sz.rows if "patch" in sz.flats[r.factory].insts[r.path].hints
             and "at" not in sz.flats[r.factory].insts[r.path].hints]
    if patch:
        lines += ["", "  on their ore by place (@patch): " + ", ".join(
            f"{r.path} n={r.n}" + (" (what the patch holds)" if r.covered else "")
            for r in patch) + "; place says when that many drills don't fit"]
    return Sized(out, sz, lines,
                 checks + sizemod.fit(sz, surface.places if surface else {}, cat))


#: what ``AskTable.basis`` says of the figures ``asks`` returns
ASKS_BASIS = ("SPEC part 5: a connection's own figure is its rate= (on the connection, the port or the chest) "
              "or the machine's need or make at full speed with its modules and beacons, times "
              "duty=; P1 caps a consumer at what the net's drivers supply and a driver at what "
              "the net's consumers need; a connection marked intermittent and an unrated consumer that "
              "shares its net are owed connection only")


def _own_figure(flat, net, role, key, item, roles=None):
    """One connection's own figure before the net caps it. -> (rate, basis, stated, why):
    ``rate`` a number, ``INF`` for a connection with no bound of its own (an unrated source, port
    or chest), or None for a connection owed connection only (``basis`` then says why:
    ``ASK_IDLE``)."""
    inf = routemod.INF_RATE
    m = flat.machines.get(key)
    port = flat.ports.get(key)
    if (role, key, item) in net.intermittent:
        return None, "intermittent", True, "written on the connection"
    if (role, key, item) in net.stated:
        return net.stated[(role, key, item)], "stated", True, ""
    if m is None:
        return None, "idle", False, "no machine of that key"
    if port is not None:
        if getattr(port, "intermittent", False):
            return None, "intermittent", True, "written on the port"
        if getattr(port, "rate", None) is not None:
            return port.rate, "stated", True, ""
        # a port of an instance inside another with no net on its outer side joins nothing:
        # nothing comes in by it and nothing is owed out of it. A top-level instance's is the
        # factory's boundary, with no bound of its own.
        outer = {"in": "consumer", "out": "driver"}.get(port.dir)
        if (roles is not None and outer and "/" in port.scope
                and outer not in roles.get(key, ())):
            return 0.0, "net", False, ""
        return inf, "net", False, ""
    if role == "consumer":
        if m.drain is not None:
            return m.drain, "stated", True, ""
        r = m.needs.get(item, 0.0)
        if 0 < r < inf:
            if m.duty <= 0:
                return None, "idle", False, "duty 0: not built"
            return r * m.duty, "recipe", False, ""
        return inf, "net", False, ""
    r = m.makes.get(item, 0.0)
    if m.source or r >= inf or r <= 0:
        return inf, "net", False, ""
    if m.duty <= 0:
        return None, "idle", False, "duty 0: not built"
    stated = bool(m.extra.get("role"))               # a chest's rate= (a requester's, a buffer's)
    return r * m.duty, "stated" if stated else "recipe", stated, ""


def asks(flat, cat, model=None) -> AskTable:
    """One factory's ask table (SPEC part 5): a row for each connection of each net and each item it
    carries there, and a total for each net. Port connections and fluid connections are rows like any other.
    ``model`` is not read: the figures are at nominal speed, so no solved rate model enters
    (the argument is the one the 5.0 router's sizing passes).

    There is no mall rule (Rory 12-07): a mall's chest is a chest, and a designer who wants its
    links owed no rate writes ``intermittent`` on them.

    **A connection's own figure** (``AskRow.own``): what the designer wrote, ``REF rate=`` on the
    net's line, else ``rate=`` on the port, else the chest's, lab's or pump's ``rate=``
    (``basis`` ``stated``); else the machine's need or make of the item at full speed with its
    modules and beacons, times ``duty=`` (``recipe``, SPEC A2: no utilisation, so a machine
    whose supply is short or missing is asked as if it ran). A connection with neither (a chest or a
    source with no rate, a port with none) has no bound of its own.

    **P1** then gives ``rate``: a consumer's is the lesser of its own figure and what the net's
    drivers supply; a driver's the lesser of its own and what the net's consumers need. A connection
    with no bound of its own takes the net's figure (``basis`` ``net``): a consumer alone on its
    net is owed the supply, a source supplies the need. The net's total is the lesser of supply
    and need. There is no split between consumers or between drivers.

    **Owed connection only** (``intermittent`` true, ``rate`` None; ``basis`` says which):
    ``intermittent`` the designer wrote the word on the connection; ``unrated`` a consumer with no figure that shares its net with
    other consumers (SPEC A9, found as ``unrated-connection``); ``idle`` a connection with nothing to be owed
    (duty 0, or every connection across the net from it is owed connection only, or neither side of the
    net has a bound: ``unrated-net``). The other connections' figures are worked with it not drawing.

    Findings: ``unrated-connection`` (A9), ``unrated-net``."""
    inf = routemod.INF_RATE
    connections, found = [], []      # a connection: [net, role, key, item, own, basis, stated, why]
    roles = {}
    for net in flat.nets.values():
        for role, keys in (("driver", net.drivers), ("consumer", net.consumers)):
            for key, _item in keys:
                roles.setdefault(key, set()).add(role)
    for name, net in flat.nets.items():
        for role, keys in (("driver", net.drivers), ("consumer", net.consumers)):
            for key, item in keys:
                connections.append([name, role, key, item,
                             *_own_figure(flat, net, role, key, item, roles)])
    # a conduit: a connection with no bound of its own whose holder takes the item on one net and
    # puts it on another (a port, a Buffer, a bus piece). What it can put on is what its other
    # net supplies it, and what it needs is what its other net needs of it.
    sides = {}
    for e in connections:
        if e[5] == "net":
            sides.setdefault((e[2], e[3]), {}).setdefault(e[1], []).append(e)
    conduits = {k: v for k, v in sides.items() if len(v) == 2}

    def totals():
        """{(net, item): [supply, need]} over the connections that are owed a rate."""
        got = {}
        for name, role, _key, item, own, *_rest in connections:
            t = got.setdefault((name, item), [0.0, 0.0])
            if own is not None:
                k = 0 if role == "driver" else 1
                t[k] = inf if own >= inf or t[k] >= inf else t[k] + own
        return got

    def settle():
        for v in conduits.values():
            for e in v["driver"] + v["consumer"]:
                if e[5] == "net":
                    e[4] = inf
        for _turn in range(len(conduits) + 2):
            tot, moved = totals(), False
            for v in conduits.values():
                live = [e for e in v["driver"] + v["consumer"] if e[5] == "net"]
                if len(live) < len(v["driver"]) + len(v["consumer"]):
                    continue                              # a connection of it is owed connection only
                up = [tot[(e[0], e[3])][0] for e in v["consumer"]]
                down = [tot[(e[0], e[3])][1] for e in v["driver"]]
                up = inf if any(x >= inf for x in up) else sum(up)
                down = inf if any(x >= inf for x in down) else sum(down)
                for e, val in [(e, up) for e in v["driver"]] + [(e, down) for e in v["consumer"]]:
                    if e[4] != val:
                        e[4], moved = val, True
            if not moved:
                break
        return totals()

    while True:
        tot = settle()
        # A9: an unrated consumer that shares its net is reported and owed connection only;
        # the connections that pass nothing on first, since a conduit's need may come from them
        shared = [e for e in connections if e[1] == "consumer" and e[4] is not None and e[4] >= inf
                  and sum(1 for o in connections if (o[0], o[1], o[3]) == (e[0], e[1], e[3])
                          and o[4] is not None) > 1]
        last = [e for e in shared if (e[2], e[3]) not in conduits]
        for e in last or shared:
            e[4:] = [None, "unrated", False, "no rate, and it shares the net with other consumers"]
            found.append(Check(
                "unrated-connection", f"net {e[0]}",
                f"{e[2]} takes {e[3]} with no rate and shares the net with other consumers: "
                f"write rate= or intermittent on it (treated as intermittent)",
                flat.nets[e[0]].line))
        if not shared:
            break
    rows = []
    for name, net in flat.nets.items():
        for item in dict.fromkeys(e[3] for e in connections if e[0] == name):
            supply, need = tot[(name, item)]
            mine = [e for e in connections if (e[0], e[3]) == (name, item)]
            why = ""
            if supply >= inf and need >= inf:
                why = "neither side of the net states a rate"
                found.append(Check(
                    "unrated-net", f"net {name}",
                    f"{item}: no driver and no consumer has a rate, so no connection has a figure: "
                    f"write rate= on a connection (its connections are treated as intermittent)", net.line))
            elif not supply or not need:
                why = ("no driver of the net is owed a rate" if not supply else
                       "no consumer of the net is owed a rate")
            for _n, role, key, _i, own, basis, stated, w in mine:
                port = flat.ports.get(key)
                kind = "port" if port is not None else "holder"
                lane = net.lane or (port.lane if port is not None else None)
                if own is not None and (why or not own):
                    own, basis, stated = None, "idle", False
                    w = why or ("nothing reaches it" if role == "driver" else
                                "nothing beyond it is owed a rate")
                if own is None:
                    rows.append(AskRow(name, key, role, item, None, stated, True, lane, basis,
                                       kind, w, None))
                    continue
                # P1 is the policy for a connection with no stated rate; a stated figure stands
                rate = own if stated else min(own, supply if role == "consumer" else need)
                # figures are rounded at the table's edge: a conduit's is a sum of float shares
                # (10.00000000003638), and reports, hashes and comparisons read the table
                rows.append(AskRow(name, key, role, item, round(rate, ASK_DIGITS), stated, False,  # scan: a rate
                                   lane, basis, kind, w,
                                   None if own >= inf else round(own, ASK_DIGITS)))  # scan: a rate
    found += _port_figures(flat, rows, tot, conduits)
    nets, by_net = {}, {}
    for r in rows:
        by_net.setdefault(r.net, []).append(r)
    for name in flat.nets:
        put = [r.rate for r in rows if r.net == name and r.role == "driver"
               and r.rate is not None]
        take = [r.rate for r in rows if r.net == name and r.role == "consumer"
                and r.rate is not None]
        supply = round(sum(put), ASK_DIGITS) if put else None  # scan: a rate
        demand = round(sum(take), ASK_DIGITS) if take else None  # scan: a rate
        known = [v for v in (supply, demand) if v is not None]
        per = {}
        for r in by_net.get(name, ()):
            s = per.setdefault(r.item, [None, None])
            if r.rate is not None:
                i = 0 if r.role == "driver" else 1
                s[i] = (s[i] or 0.0) + r.rate
        per = {item: tuple(None if v is None else round(v, ASK_DIGITS) for v in s)  # scan: a rate
               for item, s in per.items()}
        nets[name] = AskNet(name, supply, demand, min(known) if known else None, per)
    lines = [f"{len(rows)} connections on {len(nets)} nets; "
             f"{sum(1 for r in rows if r.intermittent)} owed connection only"]
    for name, t in nets.items():
        lines.append(f"  net {name}: total "
                     + ("connection only" if t.total is None else f"{t.total:g}/s"))
        lines += [f"    {r.role:<8} {r.connection} {r.item}: "
                  + (f"connection only ({r.why})" if r.rate is None else f"{r.rate:g}/s")
                  + f" ({r.basis})" + (f" lane {r.lane}" if r.lane else "")
                  for r in rows if r.net == name]
    return AskTable(rows, nets, ASKS_BASIS, lines, found)


def _port_figures(flat, rows, tot, conduits):
    """SPEC A8: ``unrated-port`` findings. An unrated port's figure has one derivation, P1 over
    both its nets: alone (its module the top level, nothing beyond the port) the outer side has
    no bound and the figure is what the module's own net needs of it (an ``in`` port) or
    supplies through it (an ``out`` port); in place the outer net's supply (or need) caps it
    too. Where the outer side is the smaller, the two figures differ, and the finding advises
    writing ``rate=`` on the port so the module is graded on one figure alone and in place."""
    inf = routemod.INF_RATE
    out = []
    for key in sorted(flat.ports, key=fkp.natural_key):
        port = flat.ports[key]
        inner = {"in": "driver", "out": "consumer"}.get(port.dir)
        if inner is None or getattr(port, "rate", None) is not None \
                or getattr(port, "intermittent", False):
            continue
        for item in dict.fromkeys(r.item for r in rows if r.connection == key):
            if (key, item) not in conduits:
                continue
            mine = [r for r in rows if r.connection == key and r.item == item and r.role == inner]
            if not mine or any(r.rate is None or r.stated for r in mine):
                continue
            k = 1 if inner == "driver" else 0
            alone = [tot[(r.net, item)][k] for r in mine]
            if any(a >= inf for a in alone):
                continue
            alone, here = sum(alone), sum(r.rate for r in mine)
            if abs(alone - here) <= 1e-6 * max(1.0, alone):
                continue
            side = "supplies" if port.dir == "in" else "takes"
            out.append(Check(
                "unrated-port", f"port {key}",
                f"{item}: no rate=, so its figure is {here:g}/s in place (what the net outside "
                f"{side}) and {alone:g}/s with its module judged alone (what the net inside "
                f"{'needs' if port.dir == 'in' else 'supplies'}): write rate= on the port so "
                "both are graded on one figure (SPEC A8)", getattr(port, "line", None)))
    return out


def need_of(table):
    """An ask table as the router's sizing reads it: {(net, connection, "in" | "out"): items/s}, a
    connection's items summed, the rows with no figure left out."""
    need = {}
    for r in table.rows:
        if r.rate is not None:
            k = (r.net, r.connection, "out" if r.role == "driver" else "in")
            need[k] = need.get(k, 0.0) + r.rate
    return {k: round(v, ASK_DIGITS) for k, v in need.items()}  # scan: a rate


#: the classes of a shortfall (SPEC J3), and of a net the judge has nothing against
JUDGE_CLASSES = ("design-bound", "limited-by-setting", "unresolved")

#: the reason of a row with a figure that no lane node of the layout carries (SPEC J1, E1):
#: graded as carrying nothing, so not met
_NOT_ON_ROUTE = "the connection was not found on the route"


@dataclass(frozen=True)
class JudgeRow:
    """One row of the ask table as the layout carries it. ``asked`` is the row's ``rate`` (None:
    owed connection only), ``got`` what the connection carries with every connection of its net at its
    figure (None: the judge has no figure for it, ``why`` says which case), ``met`` whether
    ``got`` is ``ASK_TOLERANCE`` of ``asked`` (None where there is nothing to compare)."""
    net: str
    connection: str
    role: str
    item: str
    asked: float | None
    got: float | None
    met: bool | None
    why: str = ""


@dataclass(frozen=True)
class JudgeNet:
    """A net's grade. ``status``: ``complete`` | ``not-routed`` | ``short`` | ``leaking``.
    ``cls``: for a short net one of ``JUDGE_CLASSES``, else None. ``why``: the reason, with its
    figures. ``asked`` / ``got``: the net's total and what its consumers carry together."""
    net: str
    status: str
    cls: str | None
    why: str
    asked: float | None
    got: float | None


@dataclass(frozen=True)
class Verdict:
    """A build's verdict (SPEC J5). ``complete``: every net connected, nothing leaking, every
    ask met. The counts are nets. ``line`` is the one line."""
    complete: bool
    nets: int
    not_routed: int
    design_bound: int
    limited: int
    unresolved: int
    leaking: int
    line: str

    @classmethod
    def of(cls, nets):
        """The verdict over ``nets`` [JudgeNet] (one factory's, or every factory's)."""
        nets = list(nets)
        n = {k: sum(1 for x in nets if x.status == k) for k in ("not-routed", "leaking")}
        c = {k: sum(1 for x in nets if x.cls == k) for k in JUDGE_CLASSES}
        complete = all(x.status == "complete" for x in nets)
        if complete:
            line = (f"verdict: complete ({len(nets)} nets: every net connected, nothing "
                    "leaking, every ask met)")
        else:
            line = (f"verdict: short ({len(nets)} nets: {n['not-routed']} not routed, "
                    f"{c['design-bound']} design-bound, {c['limited-by-setting']} limited by "
                    f"setting, {c['unresolved']} unresolved"
                    + (f"; {n['leaking']} leaking" if n["leaking"] else "") + ")")
        return cls(complete, len(nets), n["not-routed"], c["design-bound"],
                   c["limited-by-setting"], c["unresolved"], n["leaking"], line)


@dataclass
class Judged:
    """``judge``'s result: a row for each row of the ask table, a grade for each net, the
    verdict over them, and the findings (one for each net that is not complete)."""
    rows: list
    nets: dict
    verdict: Verdict
    lines: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    def of(self, net):
        return [r for r in self.rows if r.net == net]


def _connection_nodes(flat, lay, cat, lg, table):
    """Behind the router's door: ``lay`` is the router's layout (``centres.Layout``), as the
    judge here and ``routed._port_nodes`` hold it.

    {(net, connection, role, item): [lane-graph node]} where each row of the table meets the
    layout: a holder its own node. A port is no entity: its row is put on the net's own belt
    at the edge, the last tile before it for a consumer row (``PortEdge.src``) and the first
    after it for a driver row (``PortEdge.dst``). A net between two ports whose frames touch
    has no belt of its own, only the crossing: its driver row is on the tile before the edge
    and its consumer row on the tile after. Of the belt, the port's pinned lane, the item's
    lane of a pair ``A | B``, else the lanes that carry the net, else both. Absent: the layout
    has nothing there (and a fluid port: pipes are not in the lane graph)."""
    from . import routed as routedmod
    edges = expand.port_edges(flat, lay, cat) if flat.ports else {}
    if edges:
        flat._port_edges = edges
    at = {}
    for e in lay.entities.values():
        at.setdefault(cells.cell_of(e.x, e.y), e.key)  # scan: the router's layout holds centres
    carried = routedmod.lane_nets(lay, lg) if edges else None
    crossing = {}
    for r in table.rows:
        pe = edges.get(r.connection) if r.kind == "port" else None
        if pe is not None:
            crossing.setdefault((r.net, tuple(pe.src), tuple(pe.dst)), set()).add(r.role)
    out = {}
    for r in table.rows:
        k = (r.net, r.connection, r.role, r.item)
        if r.kind != "port":
            if (r.connection, "") in lg.nodes:
                out[k] = [(r.connection, "")]
            else:
                # a holder that is a belt (a bus's load or tap): its lanes, those that carry
                # the net if any do (5.0 found bus connections had no node and were graded 0/s)
                nodes = [(r.connection, ln) for ln in ("L", "R") if (r.connection, ln) in lg.nodes]
                if nodes:
                    if carried is None:
                        carried = routedmod.lane_nets(lay, lg)
                    out[k] = [n for n in nodes if r.net in carried.get(n, ())] or nodes
            continue
        pe = edges.get(r.connection)
        if pe is None or pe.fluid:
            continue
        port = flat.ports[r.connection]
        lanes = [ln for ln in ("L", "R") if not port.lane or port.lane == ln]
        if port.right is not None:
            lanes = [ln for ln, items in (("L", port.items), ("R", port.right))
                     if r.item in items]
        own = pe.src if r.role == "consumer" else pe.dst
        if len(crossing[(r.net, tuple(pe.src), tuple(pe.dst))]) == 2:
            own = pe.dst if r.role == "consumer" else pe.src      # the net is the crossing
        ent = at.get(tuple(own))
        nodes = [(ent, ln) for ln in lanes if (ent, ln) in lg.nodes]
        mine = [n for n in nodes if r.net in carried.get(n, ())]
        if mine or nodes:
            out[k] = mine or nodes
    return out


def _port_lanes(lg, nodes, live):
    """{row key: {lane node: share}} of each port driver row on two lanes whose items come over
    the edge from the layout's own belts: the share of its figure each lane gets as the build
    carries it. Worked from one solve of the whole table with no capacities in which a port
    that is both connections of a crossing (one net's consumer row, the next net's driver row) is no
    connection at all, so the items cross it on the lanes the belts, side-loads and hands upstream put
    them on. A port the solve sends nothing over (an outer port, fed from outside the layout)
    is absent: its lane is free and it keeps the equal parts."""
    drives = {r.connection for r in live if r.kind == "port" and r.role == "driver"}
    takes = {r.connection for r in live if r.kind == "port" and r.role == "consumer"}
    crossing = drives & takes
    asked = [r for r in live if r.kind == "port" and r.role == "driver" and r.connection in crossing
             and len(nodes[(r.net, r.connection, r.role, r.item)]) > 1]
    if not asked:
        return {}
    rows = [r for r in live if not (r.kind == "port" and r.connection in crossing)]
    _got, res = _ask_run(lg, nodes, rows, joint=False)
    out = {}
    for r in asked:
        k = (r.net, r.connection, r.role, r.item)
        on = {n: res.required.get(n, {}).get(r.item, 0.0) for n in nodes[k]}
        tot = sum(on.values())
        if tot > 1e-9:
            out[k] = {n: v / tot for n, v in on.items()}
    return out


#: the key of the sink ``_ask_run`` adds for a consumer row on more than one lane node
_JOINT = "~ask"


def _joint_graph(lg, joints):
    """``lg`` with one sink node per consumer row of ``joints`` ({row key: [lane node]}): a
    machine node each of the row's lanes hands to (a ``pickup`` edge, served before the belt
    runs on, as a demand on the lane is). The graph ``lg`` is not changed; the copy shares its
    nodes and edges. -> (graph, {row key: sink node})."""
    g = lanesmod.LaneGraph(dict(lg.nodes), {v: list(es) for v, es in lg.out.items()},
                           {v: list(es) for v, es in lg.inn.items()}, lg.graph, lg.problems,
                           lg.closed)
    sinks = {}
    for k, at in joints.items():
        sid = ("/".join((_JOINT,) + tuple(str(p) for p in k)), "")
        g.nodes[sid] = lanesmod.Node(sid, "machine", sid[0], "", float("inf"))
        for nid in at:
            g.add(nid, sid, "pickup")
        sinks[k] = sid
    return g, sinks


def _ask_run(lg, nodes, rows, lanes=None, joint=True):
    """The lane graph solved with ``rows`` of an ask table at their figures -> ({row key: what
    the connection carries}, the ``throughput.Result``). ``lanes``: ``_port_lanes``.

    A driver offers its figure over its lanes as the belts before it carry it
    (``_port_lanes``), else in equal parts. A consumer takes its figure: on one node there; on
    two lanes (a port, a bus's belt) at one sink both lanes hand to (``_joint_graph``), so the
    lanes together draw at most the figure (SPEC A4, C5: a two-lane port that drew its figure on
    each lane took twice its share of what passes, and the ports after it on the belt went
    short). The Result's ``delivered`` holds such a row at its sink. ``joint`` False: each
    lane of such a row takes the whole figure (``_port_lanes``' own solve, which reads where
    the items cross)."""
    supply, demand, joints = {}, {}, {}
    for r in rows:
        k = (r.net, r.connection, r.role, r.item)
        at = nodes[k]
        if joint and r.role != "driver" and len(at) > 1:
            joints[k] = at
            continue
        tab = supply if r.role == "driver" else demand
        share = (lanes or {}).get(k) if r.role == "driver" else None
        for nid in at:
            part = r.rate if r.role != "driver" else (
                r.rate * share[nid] if share else r.rate / len(at))
            if part <= 0.0 and share:
                continue
            t = tab.setdefault(nid, {})
            t[r.item] = t.get(r.item, 0.0) + part
    g, sinks = _joint_graph(lg, joints) if joints else (lg, {})
    for k, sid in sinks.items():
        t = demand.setdefault(sid, {})
        rate = next(r.rate for r in rows if (r.net, r.connection, r.role, r.item) == k)
        t[k[3]] = t.get(k[3], 0.0) + rate
    res = tp.solve(g, supply=supply, demand=demand, machines={})
    got = {}
    for r in rows:
        k = (r.net, r.connection, r.role, r.item)
        t = res.supplied if r.role == "driver" else res.delivered
        at = [sinks[k]] if k in sinks else nodes[k]
        v = sum(t.get(n, {}).get(r.item, 0.0) for n in at)
        if r.role == "driver":
            # a net of one tile: what its consumer takes there never leaves the tile
            v += sum(res.delivered.get(n, {}).get(r.item, 0.0) for n in at if n in demand)
        got[k] = min(v, r.rate)
    return got, res


def _ask_plan(table, live):
    """How the rows of a table are run (``judge``, and the sizing of ``hands`` and ``tier``):
    -> (colour {net: k}, turns {net: [rows]}, apart [(rows of one run, the rows it tests)]).

    Nets that share a connection are run apart (a port's two nets meet on the same belt): the nets of
    one colour run together. Where a side's figures sum to more than the net's total, each connection
    of that side is also run alone against the other side (``turns``, ``apart``)."""
    colour, by_connection = {}, {}
    for r in live:
        by_connection.setdefault(r.connection, set()).add(r.net)
    for name in table.nets:
        near = set()
        for r in live:
            if r.net == name:
                near |= by_connection[r.connection]
        used = {colour[n] for n in near if n in colour}
        colour[name] = next(c for c in range(len(used) + 1) if c not in used)
    turns = {}
    for name, tot in table.nets.items():
        if tot.total is None:
            continue
        for role in ("consumer", "driver"):
            side = [r for r in live if r.net == name and r.role == role]
            if len(side) > 1 and sum(r.rate for r in side) > tot.total * (1 + 1e-6):
                turns.setdefault(name, []).extend(side)
    apart = []
    for c in sorted({colour[n] for n in turns}):
        mine = {n: v for n, v in turns.items() if colour[n] == c}
        for k in range(max(len(v) for v in mine.values())):
            rows, tested = [], []
            for name, side in mine.items():
                if k >= len(side):
                    continue
                one = side[k]
                tested.append(one)
                rows += [one] + [r for r in live if r.net == name and r.role != one.role]
            apart.append((rows, tested))
    return colour, turns, apart


def table_required(flat, layout, cat, table, *, hand=1, bulk_hand=1):
    """What an ask table asks of every connector of a layout: the flows with every connection at its
    figure and no capacities, the most any run of the table puts through each (the nets
    together, and each connection alone where the judge tests it alone). -> (lane graph, a
    ``throughput.Result`` whose ``required`` and ``required_edge`` are those). It is what
    ``hands`` and ``tier`` size by, so the least hand or belt is the least that carries the
    figure the judge grades (SPEC A3, A8)."""
    return _table_required(flat, _in(layout, cat, flat), cat, table, hand=hand, bulk_hand=bulk_hand)


def _table_required(flat, layout, cat, table, *, hand=1, bulk_hand=1):
    """``table_required`` behind the router's door: ``layout`` is the router's."""
    lg = lanesmod.build(layout, cat, hand=hand, bulk_hand=bulk_hand)
    nodes = _connection_nodes(flat, layout, cat, lg, table)
    live = [r for r in table.rows if r.rate is not None and not cat.is_fluid(r.item)
            and (r.net, r.connection, r.role, r.item) in nodes]
    colour, _turns, apart = _ask_plan(table, live)
    lanes = _port_lanes(lg, nodes, live)
    runs = [[r for r in live if colour[r.net] == c] for c in sorted(set(colour.values()))]
    runs += [rows for rows, _tested in apart]
    first, need, edge = None, {}, {}
    for rows in runs or [[]]:
        _got, res = _ask_run(lg, nodes, rows, lanes, joint=True)
        first = first or res
        for into, src in ((need, res.required), (edge, res.required_edge or {})):
            for nid, items in src.items():
                t = into.setdefault(nid, {})
                for item, v in items.items():
                    if v > t.get(item, 0.0):
                        t[item] = v
    return lg, dataclasses.replace(first, required=need, required_edge=edge)


def _inst_of(flat, key):
    """The instance path an entity key belongs to (a machine's ``inst``, else the longest
    instance path the key starts with), or None (a route piece, a cover's pole)."""
    m = flat.machines.get(key)
    if m is not None and getattr(m, "inst", None) in flat.insts:
        return m.inst
    parts = key.split("/")
    for n in range(len(parts), 0, -1):
        p = "/".join(parts[:n])
        if p in flat.insts:
            return p
    return None


def _pinned(flat, key):
    """Whether the player pinned the entity ``key`` stands by: it belongs to an instance that,
    with every instance it sits in, has a written ``@(x, y)`` (``hints["at"]``, which only the
    source gives; a ``@patch`` placement and a placement kept from an earlier layout are the
    toolkit's)."""
    path = _inst_of(flat, key)
    if path is None:
        return False
    parts = path.split("/")
    for n in range(1, len(parts) + 1):
        inst = flat.insts.get("/".join(parts[:n]))
        if inst is None:
            continue
        hints = inst.hints or {}
        if hints.get("at") is None or hints.get("patch"):
            return False
    return True


def _boxed_in(flat, layout, cat, name):
    """SPEC J3 (5.0.1, fuzz z3_43): why net ``name`` cannot be routed by the design's own
    placement -> (why, keys), or ("", ()). A hand works a holder from a tile beside it (or one
    further, a long hand) and puts on or takes from the tile across: a pair of the net's connections is
    joined only by a hand from one into the other, or by a belt both reach from a tile no placed
    entity holds and that lies in the factory's frame (nothing is built left of or above its
    corner, 0,0; room is assumed past its other edges, so the claim never rests on the router's
    margin). A pair the net owes (each driver every consumer; an ``any`` net, each connection some connection
    of the other side) with neither is boxed in. ``keys``: the connections shut in and the entities
    that hold the tiles round them; the judge reads the net design-bound only when the player
    pinned every one of them (``_pinned``). Ends inside a sealed unit are not looked at."""
    net = flat.nets.get(name)
    if net is None or getattr(net, "mode", None) == "balance":
        return "", ()
    occ = {}
    for k, e in layout.entities.items():
        if not k.startswith("~"):
            for t in layout.cells(cat, e):
                occ[t] = k
    seen, closing = {}, {}

    def ways(k):
        # (a free tile a hand can put on or take from, {holders a hand reaches straight})
        if k not in seen:
            e = layout.entities.get(k)
            if e is None or any(k.startswith(p + "/") for p in flat.sealed):
                seen[k] = None
                return None
            mine = set(layout.cells(cat, e))
            free, direct, by = False, set(), set()
            for (x, y) in mine:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    for r in (1, 2):
                        h = (x + dx * r, y + dy * r)
                        f = (h[0] + dx * r, h[1] + dy * r)
                        if h in occ and h not in mine:
                            by.add(occ[h])
                        if h in mine or h in occ or min(h) < 0 or f in mine or min(f) < 0:
                            continue
                        if f in occ:
                            direct.add(occ[f])
                            by.add(occ[f])
                        else:
                            free = True
            seen[k] = (free, direct)
            closing[k] = by
        return seen[k]

    drivers = list(dict.fromkeys(k for k, _i in net.drivers))
    consumers = list(dict.fromkeys(k for k, _i in net.consumers))

    def joined(d, c):
        wd, wc = ways(d), ways(c)
        if wd is None or wc is None:
            return True
        return (wd[0] and wc[0]) or c in wd[1]
    if getattr(net, "any", False):
        apart = [d for d in drivers if not any(joined(d, c) for c in consumers)] + \
            [c for c in consumers if not any(joined(d, c) for d in drivers)]
        pairs = [(k, None) for k in apart]
    else:
        pairs = [(d, c) for d in drivers for c in consumers if d != c and not joined(d, c)]
    if not pairs:
        return "", ()
    shut = sorted({k for pr in pairs for k in pr if k is not None and not ways(k)[0]})
    if not shut:
        return "", ()
    d, c = pairs[0]
    what = f"{d} to {c}" if c is not None else d
    keys = tuple(sorted(set(shut).union(*(closing[k] for k in shut)), key=fkp.natural_key))
    return (f"boxed in by its placement: {', '.join(shut)} has no tile beside it from which a "
            f"hand reaches a belt (the placed machines and the frame's edge at 0,0 close it in), "
            f"so nothing joins {what}"), keys


#: the longest straight hop a route piece makes over cells it does not stand on, in cells (an
#: underground pair of any tier, a long hand): the seed proof lets every path take it
_HOP = 12
#: the most seed cells away from a connection the seed proof tries one by one
_SEED_TRIES = 64


def _seed_in_way(flat, layout, cat, name, pairs, seeds):
    """SPEC J3: why net ``name`` is held apart by a seed in the way, or "". ``pairs``: the
    driver-consumer pairs the route does not join; ``seeds``: the layout keys of the player's
    route pieces.

    The proof is strict. Walls are the cells of entities the player pinned (``_pinned``); every
    other cell is free ground, the toolkit's own route pieces included, and the ground past the
    layout's extent is open on every side. A route crosses free ground cell by cell or in one
    straight hop of up to ``_HOP`` cells (an underground of any tier, a long hand). A hand works
    a connection from a free tile beside it (or one further) onto the free tile across. A pair is
    held apart by a seed when it is joined over the free ground with every seed piece lifted,
    and one seed cell, laid back alone, parts it: every path of the pair needs that cell (a cut
    cell between the two, or the only cell at a connection). Seed pieces of the net itself are
    its own route and part nothing. A pair a hand joins straight, or that the walls alone part,
    or that only two seed cells together part, proves nothing."""
    net = flat.nets.get(name)
    if net is None or not seeds or not pairs:
        return ""
    if any(cat.is_fluid(i) for _k, i in list(net.drivers) + list(net.consumers) if i):
        return ""
    wall, seed_at = set(), {}
    xs, ys = [], []
    for k, e in layout.entities.items():
        cs = list(layout.cells(cat, e))
        for (x, y) in cs:
            xs.append(x)
            ys.append(y)
        if k in seeds:
            if name not in fkp.net_names(e.attrs.get("net") or ""):
                for t in cs:
                    seed_at[t] = k
        elif not k.startswith("~") and _pinned(flat, k):
            wall.update(cs)
    if not seed_at or not xs:
        return ""
    x0, y0, x1, y1 = min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1
    ring = [(x, y) for x in range(x0, x1 + 1) for y in (y0, y1)] + \
        [(x, y) for y in range(y0 + 1, y1) for x in (x0, x1)]

    def inside(t):
        return x0 <= t[0] <= x1 and y0 <= t[1] <= y1

    def access(k, blocked):
        # (the free tiles a hand of connection k puts on or takes from, the keys it reaches straight)
        e = layout.entities.get(k)
        if e is None or any(k.startswith(p + "/") for p in flat.sealed):
            return None
        mine = set(layout.cells(cat, e))
        out, direct = set(), set()
        for (x, y) in mine:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for r in (1, 2):
                    h = (x + dx * r, y + dy * r)
                    f = (h[0] + dx * r, h[1] + dy * r)
                    if h in mine or f in mine or h in wall or h in blocked:
                        continue
                    if f in at_key:
                        direct.add(at_key[f])
                    if f not in wall and f not in blocked:
                        out.add(f)
        return out, direct

    at_key = {}
    for k, e in layout.entities.items():
        if not k.startswith("~"):
            for t in layout.cells(cat, e):
                at_key[t] = k

    def joined(a, b, blocked):
        ga, gb = access(a, blocked), access(b, blocked)
        if ga is None or gb is None:
            return True
        if b in ga[1] or a in gb[1]:
            return True
        goal = gb[0]
        if not goal:
            return False
        todo = [t for t in ga[0]]
        seen = set(todo)
        opened = False
        while todo:
            t = todo.pop()
            if t in goal:
                return True
            if not inside(t) or t[0] in (x0, x1) or t[1] in (y0, y1):
                if not opened:
                    opened = True
                    for q in ring:
                        if q not in seen and q not in blocked:
                            seen.add(q)
                            todo.append(q)
                if not inside(t):
                    continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for r in range(1, _HOP + 1):
                    q = (t[0] + dx * r, t[1] + dy * r)
                    if not inside(q):
                        break
                    if q in seen or q in wall or q in blocked:
                        continue
                    seen.add(q)
                    todo.append(q)
        return False

    lifted = frozenset()
    every = frozenset(seed_at)
    for d, c in pairs:
        if d == c or not joined(d, c, lifted) or joined(d, c, every):
            continue
        near = set()
        for k in (d, c):
            e = layout.entities.get(k)
            for (x, y) in (layout.cells(cat, e) if e is not None else ()):
                near.update((x + dx * r, y + dy * r) for dx, dy in ((1, 0), (-1, 0), (0, 1),
                                                                    (0, -1)) for r in (1, 2, 3, 4))
        first = sorted(t for t in seed_at if t in near)
        rest = sorted(t for t in seed_at if t not in near)
        tries = first + (rest if len(rest) <= _SEED_TRIES else [])
        for t in tries:
            if not joined(d, c, frozenset([t])):
                return (f"a seed in the way: {seed_at[t]} stands on {t[0]},{t[1]}, a cell every "
                        f"path from {d} to {c} needs (with the seeds lifted the ground joins "
                        f"them, and that piece alone parts them)")
    return ""


def judge(flat, layout, cat, table, *, force=None, failed=None, capped=(), only=None,
          settings=None, seeds=None) -> Judged:
    """One factory's routes graded (SPEC part 6): the one judge.

    ``table``: the factory's ask table (``asks``). ``force``: the hands (``Force``; None: 1, 1).
    ``only``: net names and unit (instance) paths; the result is of those nets alone (a unit's
    are the nets inside it, ``unit/...``), judged as they stand in the whole layout (SPEC B9,
    the judge's half).
    ``failed``: {net: why} the route step could not route (``Routed.failed``). ``capped``: the
    settings that cap the toolkit's effort in this build: the build's own steps' as ``Cap``
    values (``Cap("route", ("inserter",))``), and words for the report; with any, a shortfall
    no stated bound proves is ``limited-by-setting``. A ``tier`` cap counts only on a net one
    of whose lanes is full, a ``hands`` cap only where one of its hands is (``ALLOW_CAPS``).
    ``settings``: {net: words} what the designer's settings cap for that net (a setting turned
    off or fixed, ``accepted: NAME`` for one set to accept: ``settingwords.limits``); read as
    ``capped`` is, for that net only (SPEC P2, J3: 12-08, nothing climbs, so a shortfall behind
    a setting is the setting's, never the design's).
    ``seeds``: the layout keys of the player's route pieces that stand in ``layout`` (SPEC S1:
    a net file's ``seed`` pieces, every piece of a ``held`` or ``manual`` file, a patched
    piece; ``design.owners``); None or empty: no seed is looked at.

    **Connected** is ``connect.connect``'s: every driver reaches every consumer. **The reach
    mode** (SPEC N3) is its findings over the lane graph (``unreached``, ``unbalanced``,
    ``one-lane``, ``fkcore.balance``): a connected net one of them names is short, with a class
    (``_mode_class``), and its reason says which mode failed.

    **Leaking** (SPEC J1): an item of one net reaches another's connection (``connect.connect``'s
    leaks), or a lane at one of the net's connections carries an item the net does not carry, put
    there by the lane trace (``lanes.foreign_connections``): the lane carries items the player did not
    put together. A leaking net counts as leaking in the verdict line.

    **Asks** (SPEC A1, A4, A7, A8): a capacity test of each net by itself. The flow solver
    (``fkcore.throughput``) runs over the layout's lane graph with every driver offering its
    row's figure and every consumer taking up to its; no machine ties a net to another, and a
    port is a connection of the net on each of its sides (it takes on the tile the items leave by
    and offers on the tile they arrive on), so a net is graded the same whatever stands beyond
    its connections, alone or in place. An intermittent connection offers and takes nothing.

    A net's asks are met (A4) when its consumers together carry its total and each connection carries
    its figure. Where the consumers' figures sum to the total (and the drivers' likewise) one
    run shows both. Where a side's figures sum to more (P1 has no split: two consumers may each
    be owed the whole supply), each connection of that side is run alone against the whole other side.
    A connection is met at ``ASK_TOLERANCE`` of its figure. Fluid connections are graded by their pipes. A
    row with a figure that the layout has no lane node for (a holder not in it, a port with no
    belt at its edge, a machine ``connect.connect`` leaves out at place) carries nothing and is
    not met: "the connection was not found on the route" (SPEC J1, E1).

    **Classes** (SPEC J3, J4) of a net that is short: ``design-bound`` only on a stated bound,
    which is here: a consumer asked more than the net's drivers supply by their own figures, or
    a port whose lanes carry less than its figure even at the top belt tier (one they would carry
    at a tier the ``tier`` cap of ``capped`` leaves out is limited by that setting,
    5.0.28), or a fluid net with a pipe segment
    too long to move fluid without a pump ("needs a pump", SPEC N5). A net that does not
    connect is design-bound when the player's placement boxes a connection of it in and the player
    pinned every instance that does (``_boxed_in``, ``_pinned``; boxed in by what the toolkit
    placed, it is unresolved), or when a seed is in the way (``_seed_in_way``: a seed piece on
    a cell every path of a pair needs); else it is not routed. Else ``limited-by-setting`` when
    ``capped`` names any, else ``unresolved``. ``capped`` is read only after the stated bounds,
    so no setting makes a shortfall design-bound.

    Findings, one for each net not complete: ``not-routed``, ``leak``, ``design-bound``,
    ``limited-by-setting``, ``unresolved``; and ``left-out`` for each net with connections
    ``connect.connect`` leaves out (a machine of a standing instance with no entity)."""
    hand, bulk = (force.hand, force.bulk_hand) if force is not None else (1, 1)
    failed = dict(failed or {})
    ports_at = expand.port_edges(flat, layout, cat) if flat.ports else None
    # the router's door: the judge code below reads the layout as the router holds it; what
    # comes back is keys, lane nodes, figures and tile boxes
    clay = _in(layout, cat)
    rep = connect.connect(clay, cat, connect.endpoints(flat), ports_at)
    lg = lanesmod.build(clay, cat, hand=hand, bulk_hand=bulk)
    nodes = _connection_nodes(flat, clay, cat, lg, table)
    tol = ASK_TOLERANCE
    live = [r for r in table.rows if r.rate is not None and not cat.is_fluid(r.item)
            and (r.net, r.connection, r.role, r.item) in nodes]

    colour, turns, apart = _ask_plan(table, live)
    lanes = _port_lanes(lg, nodes, live)
    together, res, runs = {}, None, []
    for c in sorted(set(colour.values())):
        got, res_c = _ask_run(lg, nodes, [r for r in live if colour[r.net] == c], lanes)
        together.update(got)
        res = res or res_c
        runs.append(res_c)
    alone = {}
    for some, tested in apart:
        got, res_a = _ask_run(lg, nodes, some, lanes)
        runs.append(res_a)
        for one in tested:
            alone[(one.net, one.connection, one.role, one.item)] = got[(one.net, one.connection,
                                                                one.role, one.item)]
    # SPEC N4: a fluid connection is graded by its pipes: a net whose pipes join its connections carries its
    # figure (a 2.0 pipe segment moves far more than any machine asks), one with a segment past
    # PIPE_EXTENT moves nothing (N5: it needs a pump), one not joined carries nothing
    too_long = {n for _keys, (x0, y0, x1, y1), ns in connect.pipe_runs(rep.graph)
                if max(x1 - x0 + 1, y1 - y0 + 1) > connect.PIPE_EXTENT for n in ns}
    # the connections connect.connect leaves out: a machine of an instance that stands, with no
    # entity of its own (left out at place)
    left = {n: set(x.left_out) for n, x in rep.nets.items() if getattr(x, "left_out", None)}
    rows = []
    for r in table.rows:
        k = (r.net, r.connection, r.role, r.item)
        got, why = None, ""
        if cat.is_fluid(r.item):
            nr = rep.nets.get(r.net)
            if r.rate is not None:
                got = 0.0 if (nr is None or not nr.connected or r.net in too_long) \
                    else float(r.rate)
            why = "a fluid: needs a pump" if r.net in too_long else "a fluid: by its pipes"
        elif k not in nodes:
            why = ("the layout has no belt at the port" if r.kind == "port"
                   else "left out at place" if r.connection in left.get(r.net, ())
                   else "the layout does not hold it")
            if r.rate is not None:
                # SPEC J1, E1: a figure owed at a connection the route does not reach is not
                # met; it carries nothing
                got, why = 0.0, f"{_NOT_ON_ROUTE}: {why}"
        elif r.rate is not None:
            got = alone.get(k, together.get(k))
        met = None
        if r.rate is not None and got is not None:
            bar = r.rate
            tn = table.nets[r.net]
            need = tn.items[r.item][1] if r.item in tn.items else tn.demand
            if r.role == "driver" and need is not None:
                # a driver shows no more than its net takes of its item: a stated 9/s into
                # 4/s of need (5.0.26: of its own item; a two-item net's other item is not its)
                bar = min(bar, need)
            met = got >= bar * tol - 1e-9
            if not met and r.role == "driver" and k not in alone and r.net in turns \
                    and k in nodes:
                met = None              # the consumers' side was run connection by connection, not this one
        rows.append(JudgeRow(r.net, r.connection, r.role, r.item, r.rate, got, met,
                             why or ("alone" if k in alone else "")))
    nets, found = {}, []
    carried = {}                # _caps_that_bind's lane_nets, worked once when asked
    leaks = {}
    for lk in rep.leaks:
        leaks.setdefault(lk.net, []).append(lk.text)
    # SPEC J1: each connection graded on what the lane trace (the physics, never a net= label) puts on
    # the lanes it uses: a lane holding an item its net does not carry is a leak of that net (a
    # route the router did not lay: held, manual, seeded or patched; the router lays none)
    mixed = {}
    for (n, connection, role), (node, extra, _via) in sorted(lanesmod.foreign_connections(
            clay, cat, flat, ports_at, nets=list(table.nets)).items()):
        mixed.setdefault(n, "a lane carries items the player did not put together: "
                         + lanesmod.foreign_text(n, connection, role, node, extra))
    modes = _mode_findings(flat, rep.checks, table.nets)
    # SPEC N5: a pipe segment past the game's 320-tile extent moves no fluid; the designer places
    # pumps, so the net is design-bound, "needs a pump"
    pump = {}
    for _keys, (x0, y0, x1, y1), on in connect.pipe_runs(rep.graph):
        span = max(x1 - x0, y1 - y0) + 1
        if span > connect.PIPE_EXTENT:
            need = -(-span // connect.PIPE_EXTENT) - 1
            for n in on:
                pump.setdefault(n, (f"needs a pump: one pipe segment spans {span} tiles, past "
                                    f"the game's {connect.PIPE_EXTENT}; at least {need} pump"
                                    f"{'s' if need != 1 else ''} in it"))
    for name, tot in table.nets.items():
        mine = [x for x in rows if x.net == name]
        cons = [r for r in live if r.net == name and r.role == "consumer"]
        got = (sum(together[(r.net, r.connection, r.role, r.item)] for r in cons) if cons else None)
        graded = sum(1 for r in table.of(name) if r.role == "consumer" and r.rate is not None)
        nr = rep.nets.get(name)
        status, cls, why = "complete", None, ""
        parted = name in failed or nr is None or not nr.connected
        boxed, boxers = _boxed_in(flat, layout, cat, name) if parted else ("", ())
        wedged = _seed_in_way(flat, layout, cat, name, list(nr.unreached), set(seeds)) \
            if parted and seeds and nr is not None and not (boxed and all(
                _pinned(flat, k) for k in boxers)) else ""
        if boxed and all(_pinned(flat, k) for k in boxers):
            # SPEC J3: the placement the player pinned proves it (5.0.1, fuzz z3_43)
            status, cls, why = "short", "design-bound", boxed
        elif wedged:
            # SPEC J3: a seed piece on a cell every path of the net needs
            status, cls, why = "short", "design-bound", wedged
        elif boxed:
            # SPEC J3: the toolkit placed some of what boxes it in, so no stated bound proves it
            placed = [k for k in boxers if not _pinned(flat, k)]
            status, cls, why = "short", "unresolved", (
                f"{boxed}; not pinned by the player: {', '.join(placed[:4])}"
                + (f" and {len(placed) - 4} more" if len(placed) > 4 else ""))
        elif parted:
            status = "not-routed"
            why = failed.get(name) or ("no route" if nr is None or not nr.reached else
                                       f"{nr.reached} of {nr.pairs} driver-consumer pairs "
                                       "connected")
        elif leaks.get(name):
            status, why = "leaking", leaks[name][0]
        elif name in mixed:
            # SPEC J1: a lane carrying items the player did not put together is a leak
            status, why = "leaking", mixed[name]
        elif name in pump:
            status, cls, why = "short", "design-bound", pump[name]
        else:
            short = [x for x in mine if x.met is False]
            total_short = (tot.total is not None and got is not None
                           and len(cons) == graded and got < tot.total * tol - 1e-9)
            if short and all(cat.is_fluid(x.item) for x in short):
                status, cls = "short", "design-bound"
                why = (f"needs a pump: a pipe segment of the net spans past "
                       f"{connect.PIPE_EXTENT} tiles, and the game moves no fluid through it")
            elif short or total_short:
                status = "short"
                worst = min(short, key=lambda x: x.got / x.asked) if short else None
                what = (f"{worst.connection} {'gets' if worst.role == 'consumer' else 'puts on'} "
                        f"{worst.got:.3g}/s of {worst.asked:.3g}/s {worst.item}"
                        + (" run alone" if worst.why == "alone" else "")
                        + (f" ({worst.why})" if worst.why.startswith(_NOT_ON_ROUTE) else "")
                        + (f" ({len(short)} connections short)" if len(short) > 1 else "")
                        if worst else
                        f"its consumers carry {got:.3g}/s of {tot.total:.3g}/s together")
                cls, why = _shortfall_class(tot, short, nodes, res, _caps_that_bind(
                    capped, name, clay, lg, runs, carried) + tuple(
                    (settings or {}).get(name, ())), what, lg, cat, capped)
            if name in modes:
                # SPEC J1, N3: the net's reach mode fails: short, with a class. With its asks
                # short too, a stated bound stays design-bound, and a setting is the class only
                # when it explains both
                mcls, mwhy = _mode_class(flat, name, modes[name], capped,
                                         (settings or {}).get(name, ()))
                if cls is None:
                    status, cls, why = "short", mcls, mwhy
                elif cls == "design-bound":
                    why = f"{why}; and {mwhy}"
                else:
                    cls = "unresolved" if "unresolved" in (cls, mcls) else cls
                    why = f"{mwhy}; and {why}"
        nets[name] = JudgeNet(name, status, cls, why, tot.total, got)
        if status != "complete":
            code = {"not-routed": "not-routed", "leaking": "leak"}.get(status, cls)
            found.append(Check(code, f"net {name}", why, flat.nets[name].line))
        if left.get(name):
            gone = sorted(left[name])
            found.append(Check("left-out", f"net {name}",
                               f"{', '.join(gone)} {'is' if len(gone) == 1 else 'are'} left out "
                               "at place: a connection of the net with no entity in the layout, its "
                               "instance standing; the route does not reach it",
                               flat.nets[name].line))
    verdict = Verdict.of(nets.values())
    lines = [verdict.line]
    for name, n in nets.items():
        if n.status != "complete":
            lines.append(f"  net {name}: {n.cls or n.status}: {n.why}")
    capped_by = sum(1 for r in table.rows if r.own is not None and r.rate is not None
                    and r.rate < r.own * tol)
    if capped_by:
        lines.append(f"  {capped_by} connection{'s are' if capped_by != 1 else ' is'} asked less than "
                     "its own figure: the other side of its net is the smaller (P1)")
    if only is not None:
        only = [only] if isinstance(only, str) else list(only)
        keep = {n for n in nets if any(n == u or n.startswith(u + "/") for u in only)}
        rows = [r for r in rows if r.net in keep]
        nets = {n: v for n, v in nets.items() if n in keep}
        found = [c for c in found if c.where[len("net "):] in keep]
        verdict = Verdict.of(nets.values())
        lines = [verdict.line] + [f"  net {name}: {n.cls or n.status}: {n.why}"
                                  for name, n in nets.items() if n.status != "complete"]
    return Judged(rows, nets, verdict, lines, found)


__all__ += ["ends", "Ends", "EndRow"]


@dataclass(frozen=True)
class EndRow:
    """One cell of a layout that an inserter takes from into a machine (SPEC E1).

    ``end`` true: the cell is an end (SPEC part 1): at least one inserter takes from it into a
    machine and nothing else leaves it but inserters dropping into a machine. ``end`` false:
    inserters take from it into a machine but something else leaves too (``leaves``: a belt it
    runs on into, an underground's tunnel, an inserter dropping onto a carrier).

    ``cell``: (x, y), the cell the inserters take from (a splitter's: the half they take from).
    ``key`` and ``name``: the carrier on it (a belt, an underground end, a splitter, or a route's
    own hold chest). ``lanes``: the lanes of it whose items the inserters take (L, R: a lane
    that carries an item a taker moves, by the lane trace, so a filtered taker takes only its
    items' lanes; a hold chest has none, ``()``). ``takers``: the keys of the inserters that
    take from it into a machine; ``machines``: the key of the machine each drops into, in the
    takers' order. ``nets``: the nets whose items arrive there, on either lane (the ``net=`` of
    every laid carrier whose items the lane physics bring to the cell, kept where the net
    carries an item that arrives). ``fed``: ((key, how), ...) what feeds it: ``straight`` | ``turn``
    (a belt behind it), ``side`` | ``ug_side`` (a belt into its side), ``tunnel`` (its
    underground entrance: the cell is an exit), ``drop`` (an inserter), ``mine`` (a drill).
    ``leaves``: ((key, how), ...) what else leaves it, the same words, ``pickup`` for an
    inserter that takes from it onto a carrier; () for an end."""
    cell: tuple
    key: str
    name: str
    lanes: tuple
    takers: tuple
    machines: tuple
    nets: tuple
    fed: tuple
    end: bool = True
    leaves: tuple = ()


@dataclass
class Ends:
    """``ends``' result: ``rows`` [EndRow], the ends first (``end`` true), then the cells an
    inserter takes from into a machine that are not ends, each group in cell order."""
    rows: list
    lines: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    @property
    def ends(self):
        return [r for r in self.rows if r.end]


def ends(flat, layout, cat) -> Ends:
    """Every end of a laid-out factory (SPEC E1), from its lane graph. ``layout`` is the cell
    layout and ``flat`` its netlist; the rows hold cells and keys.

    An end (SPEC part 1) is a cell that at least one inserter takes from into a machine, and
    that nothing else leaves except inserters dropping into a machine. What feeds it does not
    matter: a belt, an underground exit, an inserter. Read on the lane graph (``lanes.build``):
    a carrier (a belt, an underground end, a splitter, a route's own hold chest ``~net/c0``)
    with a ``pickup`` edge into an inserter whose every drop is into a machine node. A machine
    or a chest of the netlist is a connection, not an end, though an inserter takes from it.
    A cell an inserter takes from into a machine that something else also leaves is a row with
    ``end`` false. A splitter's lane node stands for both of its halves: what leaves either
    half leaves it.

    The lanes taken from are the lanes whose items the takers move, by the netlist's physics
    (``lanes.traced``): an inserter picks from both lanes, so a lane nothing arrives on gives it
    nothing, and a filtered one takes only its items' lanes. The nets are the laid carriers' ``net=`` carried along the lane graph
    (``lanes.reach``), so a net that leaks onto the end is named there too."""
    from . import routed as routedmod
    clay = _in(layout, cat, flat)
    lg = lanesmod.build(clay, cat)
    g = lg.graph
    ports = expand.port_edges(flat, layout, cat) if flat.ports else None
    _lg, have = lanesmod.traced(clay, cat, flat, ports, lg)
    labels = routedmod.lane_nets(clay, lg)
    arrive = lanesmod.reach(lg, [(n, net) for n, nets in labels.items() for net in nets])
    by_key = {}
    for nid, n in lg.nodes.items():
        if n.kind in ("lane", "splitter", "hold"):
            by_key.setdefault(n.key, []).append(nid)
    rows = []
    for key, nids in by_key.items():
        takers, leaves = {}, []
        for nid in nids:
            for e in lg.out.get(nid, ()):
                dst = lg.nodes[e.dst]
                if e.via == "pickup" and dst.kind == "inserter":
                    drops = lg.out.get(e.dst, ())
                    into = [d.dst[0] for d in drops if lg.nodes[d.dst].kind == "machine"]
                    if drops and len(into) == len(drops):
                        takers.setdefault(dst.key, into[0])
                    elif drops and (dst.key, "pickup") not in leaves:
                        leaves.append((dst.key, "pickup"))
                    # an inserter that drops nowhere moves nothing
                elif (e.dst[0], e.via) not in leaves:
                    leaves.append((e.dst[0], e.via))
        if not takers:
            continue
        fed = []
        for nid in nids:
            for e in lg.inn.get(nid, ()):
                if e.via != "pickup" and (e.src[0], e.via) not in fed:
                    fed.append((e.src[0], e.via))
        took = set().union(*(have.get((i, ""), ()) for i in takers))
        lanes = tuple(nid[1] for nid in nids if nid[1] and set(have.get(nid, ())) & took)
        items = set().union(*(have.get(nid, ()) for nid in nids))
        nets = set().union(*(arrive.get(nid, ()) for nid in nids))
        nets = sorted(n for n in nets if n not in flat.nets or not items
                      or items & set(flat.nets[n].items))
        cells_of = {}
        for ins in takers:
            hand = g.inserter_tiles(ins)
            tile = tuple(hand[0]) if hand is not None and g.at.get(tuple(hand[0])) == key \
                else layout.xy(layout.entities[key])
            cells_of.setdefault(tile, []).append(ins)
        for cell, mine in sorted(cells_of.items(), key=lambda t: (t[0][1], t[0][0])):
            rows.append(EndRow(cell, key, g.nodes[key].name, lanes, tuple(mine),
                               tuple(takers[i] for i in mine), tuple(nets),
                               tuple(fed), not leaves, tuple(leaves)))
    rows.sort(key=lambda r: (not r.end, r.cell[1], r.cell[0]))
    n_end = sum(1 for r in rows if r.end)
    lines = [f"{n_end} end{'' if n_end == 1 else 's'}; {len(rows) - n_end} cell"
             f"{'' if len(rows) - n_end == 1 else 's'} an inserter takes from into a machine "
             "that something else also leaves"]
    for r in rows:
        x, y = r.cell
        lines.append(
            f"  {'end' if r.end else 'not an end'} ({x}, {y}) {r.key} {r.name}"
            + (f" lanes {','.join(r.lanes)}" if r.lanes else "")
            + ": taken by " + ", ".join(f"{i} into {m}" for i, m in zip(r.takers, r.machines))
            + "; fed by " + (", ".join(f"{k} ({how})" for k, how in r.fed) or "nothing")
            + "; nets " + (", ".join(r.nets) or "none")
            + ("" if r.end else "; also leaves to "
               + ", ".join(f"{k} ({how})" for k, how in r.leaves)))
    return Ends(rows, lines, [])


#: what a layout's entity is to a net (``search``'s ``role``)
SEARCH_ROLES = ("driver", "consumer", "carrier")
__all__ += ["search", "SEARCH_ROLES"]      # said here: the list above is the router branch's too


def search(data, cat=None, *, flat=None, net=None, role=None, kind=None, area=None):
    """Step data searched by net, role, kind and area (SPEC B11). -> a list, in the data's order.

    ``data`` is a layout (``fkp.Layout``: its entities are searched) or a table of rows (an
    ``AskTable``, a ``Judged``, an ``Ends``, or a list of rows).

    - ``net``: a net's name. An entity is on a net when it is a carrier of it (its ``net``
      attribute) or, with ``flat`` (the factory's netlist), a connection of it.
    - ``role``: ``driver`` | ``consumer`` (a connection; of entities, with ``flat``) | ``carrier`` (a
      route piece: an entity laid for a net).
    - ``kind``: of an entity, its name or its catalog kind (``inserter``, ``transport-belt``;
      ``cat``); of a row, its ``kind`` (``holder`` | ``port``).
    - ``area``: a box (x0, y0, x1, y1), its first and last cells: an entity's origin cell
      inside it. Of an ``Ends``' rows (``EndRow``), its cell inside it; a ``net`` is one of its
      ``nets``. Other rows have no place: ``area`` with them is a ValueError."""
    if role is not None and role not in SEARCH_ROLES:
        raise ValueError(f"search: role is one of {', '.join(SEARCH_ROLES)}, not {role!r}")
    ents = getattr(data, "entities", None)
    if ents is None:
        rows = list(getattr(data, "rows", data))
        placed = isinstance(data, Ends) or bool(rows) and all(hasattr(r, "cell") for r in rows)
        if area is not None and not placed:
            raise ValueError("search: rows have no place; area searches a layout")
        if role == "carrier":
            return []
        return [r for r in rows
                if (net is None or getattr(r, "net", None) == net or net in getattr(r, "nets", ()))
                and (role is None or getattr(r, "role", None) == role)
                and (kind is None or getattr(r, "kind", None) == kind)
                and (area is None or cells.in_box(cells.box(*area), r.cell))]
    connections = {}                            # entity key -> {(net, role)}
    if flat is not None:
        for name, n in flat.nets.items():
            for r, side in (("driver", n.drivers), ("consumer", n.consumers)):
                for key, _item in side:
                    connections.setdefault(key, set()).add((name, r))
    out = []
    for e in ents.values():
        on = e.attrs.get("net")
        mine = set(connections.get(e.key, ()))
        if on is not None:
            mine.add((on, "carrier"))
        if net is not None or role is not None:
            if not any((net is None or n == net) and (role is None or r == role)
                       for n, r in mine):
                continue
        if kind is not None and kind != e.name and not (
                cat is not None and cat.has_entity(e.name) and cat.kind(e.name) == kind):
            continue
        if area is not None and not cells.in_box(cells.box(*area), data.xy(e)):
            continue
        out.append(e)
    return out


#: the words of a step's --allow list in ``judge``'s ``capped`` (5.0.26): each counts only on a
#: net where a connector of its kind is full (``_caps_that_bind``)
ALLOW_CAPS = {"tier": "lane", "hands": "hand"}
__all__ += ["Cap", "ALLOW_CAPS"]


@dataclasses.dataclass(frozen=True)
class Cap:
    """A setting of the build's own steps that caps the toolkit's effort, as the judge's
    ``capped`` takes it: ``step`` (``route``: the one hand it was given; ``hands``, ``tier``:
    the kinds or tiers their ``allow`` list leaves in) and ``allow``. ``str``: how the verdict
    names it (``tier(allow=['yellow'])``)."""
    step: str
    allow: tuple = ()

    def __str__(self):
        if self.step == "route":
            return f"route(hand={self.allow[0]!r})"
        return f"{self.step}(allow={list(self.allow)!r})"


def _caps_that_bind(capped, net, lay, lg, runs, carried):
    """The words of ``capped`` that cap ``net``: every word, but a ``tier`` cap only where one
    of the net's lanes is full in a run of the judge (a faster belt was the setting's to give),
    a ``hands`` cap only where one of its hands is (5.0.26: a cap the designer chose that binds
    is limited by setting, not unresolved). ``carried``: {} the first time, filled here with
    ``routed.lane_nets``. ``lay``: the router's layout."""
    kinds = {w: ALLOW_CAPS[w.step] for w in capped
             if isinstance(w, Cap) and w.step in ALLOW_CAPS}
    if not kinds:
        return tuple(capped)
    if not carried:
        from . import routed as routedmod
        carried.update(routedmod.lane_nets(lay, lg))
        carried.setdefault(None, ())            # worked: never again, even when empty
    full = set()
    for nid, nets in carried.items():
        if nid is not None and net in nets and any(rs.load(nid) >= 1 - 1e-6 for rs in runs):
            full.add("hand" if lg.nodes[nid].kind == "inserter" else "lane")
    return tuple(w for w in capped if w not in kinds or kinds[w] in full)


def _port_cap_at(res, lg, cat, at, tier):
    """Items/s the lane nodes ``at`` of a port carry with their belts at ``tier`` (one of
    ``tiers.TIERS``; None: as laid). A node whose belt is no tier of ``tiers.FAMILY`` (a modded
    belt) keeps its own figure."""
    from . import tiers as tiersmod
    cap = 0.0
    for n in at:
        c = res.cap.get(n, float("inf"))
        node = lg.nodes.get(n) if lg is not None else None
        name = node.tier if node is not None else ""
        if tier is not None and name in tiersmod._INDEX and cat is not None:
            kind, _i = tiersmod._INDEX[name]
            c *= (lanesmod.lane_rate(cat, tiersmod.FAMILY[kind][tiersmod.TIERS.index(tier)])
                  / lanesmod.lane_rate(cat, name))
        cap += c
    return cap


def _tier_allowed(words):
    """(the ``tier`` cap of ``words``, the tiers it allows) or (None, every tier)."""
    from . import tiers as tiersmod
    for w in words:
        if isinstance(w, Cap) and w.step == "tier":
            return w, [t for t in tiersmod.TIERS if t in w.allow] or ["yellow"]
    return None, list(tiersmod.TIERS)


#: the codes of ``connect.connect``'s reach-mode findings (``balance.checks``)
MODE_CODES = ("unreached", "unbalanced", "one-lane")
#: capped setting words no reach mode turns on (a ``Cap``, which caps hands or belt tiers,
#: neither)
_NOT_MODE_CAPS = ("far", "count", "accepted: far", "accepted: count")


def _mode_findings(flat, found, nets):
    """{net: [(code, msg)]}: the reach-mode findings among ``found`` (``connect.connect``'s
    checks: ``unreached``, ``unbalanced``, ``one-lane``), each on the net it names, or on every
    segment of the chain it names."""
    out = {}
    for c in found:
        if c.code not in MODE_CODES or not c.where.startswith("net "):
            continue
        flow = c.where[len("net "):]
        on = [flow] if flow in nets else [n for n in nets
                                          if getattr(flat.nets.get(n), "chain", None) == flow]
        for n in on:
            out.setdefault(n, []).append((c.code, c.msg))
    return out


def _mode_class(flat, name, found, capped, settings):
    """(class, why) of net ``name`` failing its reach mode (SPEC J1, J3, N3): ``found`` its
    ``_mode_findings``. Limited by setting where the player capped the effort that would fix
    it: a ``one-lane`` finding on a net of one lane (``width 1``, or one net of a lane pair
    ``lanes A | B``), or a routing setting of the build or the net (``capped``, ``settings``;
    the words that cap hands and belt tiers do not count); else unresolved. No reach mode is
    design-bound: no stated bound proves one."""
    net = flat.nets.get(name)
    mode = getattr(net, "mode", None) or "reach"
    level = getattr(net, "level", None) or "belt"
    codes = list(dict.fromkeys(code for code, _m in found))
    why = (f"its reach mode {mode} {level} fails ({', '.join(codes)}): {found[0][1]}"
           + (f" ({len(found) - 1} more finding{'s' if len(found) > 2 else ''})"
              if len(found) > 1 else ""))
    words = []
    if "one-lane" in codes:
        pair = next((f"lanes {' | '.join(m)}" for m in
                     (getattr(flat, "pairs", None) or {}).values() if name in m), None)
        if pair:
            words.append(pair)
        elif getattr(net, "width", 1) == 1:
            words.append("width 1")
    words += [w for w in tuple(capped) + tuple(settings)
              if not isinstance(w, Cap)
              and not any(w == p or w.startswith(p + " ") for p in _NOT_MODE_CAPS)
              and w not in words]
    if words:
        return "limited-by-setting", f"{why}; the settings cap it: {', '.join(words)}"
    return "unresolved", why


def _shortfall_class(tot, short, nodes, res, capped, what, lg=None, cat=None, allow=()):
    """(class, why) of a short net (SPEC J3): the stated bounds first, the settings after.

    A port is a stated bound by its lanes (their count, the port's pinned lane or pair) at the
    top belt tier: one whose lanes would carry its figure at a tier the ``tier`` cap of
    ``allow`` (the judge's settings, every word) leaves out is limited by that setting (5.0.28:
    it read design-bound at the tier its belt was laid with). ``lg``, ``cat``: the lane graph and
    catalog the tiers are read with; without them the port is read as laid."""
    from . import tiers as tiersmod
    tol = ASK_TOLERANCE
    for x in short:
        sup = tot.items[x.item][0] if x.item in tot.items else tot.supply
        if x.role == "consumer" and sup is not None and sup < x.asked * tol - 1e-9:
            return "design-bound", (f"{what}: the net's drivers supply {sup:.3g}/s "
                                    f"{x.item} and {x.connection} asks {x.asked:.3g}/s")
    word, allowed = _tier_allowed(allow)
    # the top tier the catalog has (a catalog without Space Age has no turbo belt)
    top = next((t for i, t in reversed(list(enumerate(tiersmod.TIERS)))
                if cat.has_entity(tiersmod.FAMILY["transport-belt"][i])), None) \
        if lg is not None and cat is not None else None
    by_tier = []
    for x in short:
        at = nodes.get((x.net, x.connection, x.role, x.item), [])
        if not at or at[0][1] not in ("L", "R"):
            continue
        cap = _port_cap_at(res, lg, cat, at, None)
        if cap >= x.asked * tol - 1e-9:
            continue
        lanes = f"{len(at)} lane{'s' if len(at) != 1 else ''}"
        most = _port_cap_at(res, lg, cat, at, top) if top else cap
        if most < x.asked * tol - 1e-9:
            return "design-bound", (f"{what}: port {x.connection} carries {cap:.3g}/s as laid "
                                    f"({lanes}" + (f", {most:.3g}/s at {top}" if top else "")
                                    + f") and is asked {x.asked:.3g}/s")
        need = next(t for t in tiersmod.TIERS[:tiersmod.TIERS.index(top) + 1]
                    if _port_cap_at(res, lg, cat, at, t) >= x.asked * tol - 1e-9)
        if word is not None and need not in allowed:
            by_tier.append(f"port {x.connection} carries {cap:.3g}/s as laid ({lanes}) and is asked "
                           f"{x.asked:.3g}/s, which its lanes carry at {need}")
    if by_tier:
        words = [word] + [c for c in capped if c != word]
        return "limited-by-setting", (f"{what}: {by_tier[0]}; the settings cap it: "
                                      f"{', '.join(map(str, words))}")
    if capped:
        if all(isinstance(c, str) and c.startswith("accepted: ") for c in capped):
            return "limited-by-setting", f"{what}; {', '.join(capped)}"
        return "limited-by-setting", (f"{what}; the settings cap it: "
                                      f"{', '.join(map(str, capped))}")
    return "unresolved", what


def place(flats, modules, cat, previous=None, ground=None, allowed=()) -> Placement:
    """Every instance placed by its hints (``expand.expand_factory``), no route laid.

    ``flats``: factory -> Flat (``size``'s, or ``elaborate``'s). ``previous``: factory -> the
    committed layout (it gives unhinted instances their place, pins Literals, and carries a
    cover's pinned entities over). ``ground``: the ``terrain.Terrain`` or None; each ``@patch``
    row goes on its ore inside its plot. ``allowed``: {frozenset({a, b})}, the pairs of sealed
    modules the build lets overlap.

    Findings: ``no-position``, the placer's mixed-patch codes, ``overlap``, ``malformed``.

    **Changes an argument:** when an instance was renamed in the source (``rekey.find``), the
    factory's ``Flat`` has its ``port_records`` and ``port_tiles`` re-keyed in place, so the
    netlist handed in is the netlist under the new names afterwards. ``previous`` is not
    changed; the re-keyed layouts are in the result."""
    previous = dict(previous or {})
    layouts, renames, lines, checks = {}, {}, [], []
    flats_out = dict(flats)
    for m in modules:
        flat = flats[m.factory]
        fground, placed, mixed = None, [], []
        if ground is not None:
            # a quarter-turned plot's frame depends on the factory's size, not known before it
            # is laid out: the placer takes the frame to be the plot's own extent
            fground = terrainmod.frame_ground(ground, m.place, terrainmod.frame_size(m.place),
                                              patch=m.place.patch)
        # the netlist's port tables are written as it is laid out (a renamed instance below, a
        # port's tile the first time it is asked for: expand.port_tile): this placement's own
        flat = flats_out[m.factory] = copy.copy(flat)
        flat.port_records, flat.port_tiles = dict(flat.port_records), dict(flat.port_tiles)
        lay, notes = expand.expand_factory(flat, cat, previous.get(m.factory), fground,
                                           placed, mixed)
        # 67-router-keep R1: an instance renamed in the source is the same instance; the
        # committed layout is read under the new names and the factory laid out again with its
        # port tiles (rekey.find: same spot, parent, kind and insides, one candidate each)
        ren = rekey.find(previous.get(m.factory), lay)
        if ren:
            prev = previous[m.factory] = rekey.layout(previous[m.factory], ren)
            renames[m.factory] = ren
            for k in [k for k in flat.port_records if rekey.path(k, ren) != k]:
                del flat.port_records[k]
            for rec in prev.ports.values():
                flat.port_records[fkp.port_key(rec.key)] = rec
            for k in [k for k in flat.port_tiles if any(
                    k.startswith(q + "/") for q in ren.values())]:
                del flat.port_tiles[k]
            placed, mixed = [], []
            lay, notes = expand.expand_factory(flat, cat, prev, fground, placed, mixed)
            lines += [f"{m.factory}: renamed  {a} -> {b}: the same instance under a new name "
                      "(its routes and port tiles carry over)" for a, b in sorted(ren.items())]
        lay.name = m.factory
        pinned = _pinned_covers(lay, previous.get(m.factory), cat)
        if pinned:
            notes = list(notes)
            lines.append(f"{m.factory}: {pinned} pinned cover entities kept from the committed .fkp")
        layouts[m.factory] = lay
        cls = _classify(lay, previous.get(m.factory))
        count = {}
        for c in cls.values():
            count[c] = count.get(c, 0) + 1
        lines.append(f"{m.factory}: {len(lay.insts)} instances placed by their hints, "
                     f"{len(lay.entities)} entities, {lay.size[0]}x{lay.size[1]}; "
                     + ", ".join(f"{n} {c}" for c, n in sorted(count.items())))
        lines += [f"  {path}: {c}" for path, c in sorted(cls.items()) if c != "unchanged"]
        lines += [f"  placed {line}" for line in placed]
        checks += [Check("no-position", m.factory, n) for n in notes]
        checks += [Check(code, f"{m.factory} {path}", msg) for code, path, msg in mixed]
        olines, ochecks = _overlap_report(m.factory, flat, lay, cat, allowed)
        lines += olines
        checks += ochecks
        checks += _invariant_checks(m.factory, fkp.invariants(lay, cat))
    return Placement(layouts, previous, renames, lines, checks, flats_out)


def route(flat, layout, cat, *, bounds=None, margin=4, retries=None, limit=60000, blocked=(),
          hand=None, patch=None, ug=None, group_budget=None,
          first=(), skip=(), memo=None, again=(), on_net=None, on_reach=None, seeds=None,
          retry="changed", pipe=None, store=None, keep=(), stale=None, regions=(),
          pinned_hand=None, hand_size=None, costs=None, standing=None, manual=(),
          net_settings=None, asks=None, only=None, kept_seeds=None, hands_allow=None,
          units=None):
    """One factory's nets routed: ``route.route_layout`` as it is, behind the step's name.
    -> ``route.Routed`` (``layout`` with the carriers added, ``routed``, ``failed`` {net: why},
    ``kept``, ``patched``, ``again``, ``memo``, ``compiled``, ``passthrough``,
    ``levels``, ``sizing``, ``lines``). Every keyword is ``route_layout``'s, with its meaning.

    **The router's door.** The router holds game centres; this call is where a build's layout
    goes in and comes out:

    - in: ``layout`` (``centres.enter``); ``patch``, ``seeds`` and ``kept_seeds`` ({net:
      entities}, each entity read in its own node); ``bounds`` (a box, its first and last
      cells); what ``on_reach`` answers (entities).
    - out: ``Routed.layout``, a layout in ``layout``'s node (``centres.leave``); the carriers
      ``on_net`` is told, entities in that node.
      ``regions`` ([(mode, Frame, label, patterns)], each frame the cell side's;
      ``centres.regions_in``).
    - the same on both sides: ``blocked`` and ``standing`` (tiles), ``Routed.pressure`` (tiles in a unit's own frame), and everything that
      holds no place (``routed``, ``failed``, ``kept``, ``patched``, ``again``,
      ``memo``, ``compiled``, ``passthrough``, ``levels``, ``sizing``, ``rides``, ``left``,
      ``lines``). ``lines`` is the router's own text.
    - the router's alone, in its form: the entries of ``store`` on disk (``compiled.Store``).

    A net that cannot be routed is a row of ``Routed.failed``, never an error (SPEC J2).

    **Known side effects (against SPEC U2 and B17), all the router's own and left as they are
    until the router lands behind this step:**

    - ``store`` (a ``compiled.Store``): sealed units are read from and written to its folder
      (``out/compiled``) during the call.
    - ``on_net`` / ``on_reach``: the caller's callbacks, which the build's route step uses to
      write each net's file under ``out/design`` the moment it lands. The step itself writes
      nothing.
    - ``route.PROGRESS`` (the progress line's callable) and its clock are module state: two
      calls that interleave mix their progress lines, nothing else (the settings of a call are
      one ``RouteCtx`` since router 5.0, no module global is set).
    - The process's availability snapshot (``fkcore.avail``) and the environment (``FK_NATIVE``)
      are read.
    - (No clock decides a route since router 5.0, SPEC U4: a failed fluid net's passes in other
      orders are counted in net searches, ``group_budget`` x ``fluid_route.SEARCHES_A_SECOND``
      a failed net; the belt nets have no group retry.)

    ``asks`` (SPEC A3): this factory's ask table (``asks``' result), which the router sizes
    every connection to; None: the router makes it with the same function. ``only`` (SPEC B9):
    ``("unit", path)`` or ``("net", names)``, as ``route_unit`` and ``route_net`` pass it.

    ``net_settings`` {scope: ``routesettings.NetSettings``}: the settings each net is routed
    under (``settingwords.resolve``); None: the ones the source writes (SPEC P2: nothing
    escalates on its own). ``m2m`` and ``group_max`` went with router 5.0.

    ``hands_allow`` (5.2.1): the build's allowed short hand kinds (the ``hands`` step's
    ``--allow``), the kinds a carry hand may be; None: the route's own rungs."""
    node = layout.node

    def told(net, status, carriers, why, took):
        return on_net(net, status, _rows_out(cat, carriers, node), why, took)

    def asked(net, which, k, n):
        mine = on_reach(net, which, k, n)
        return None if mine is None else _rows_in(cat, mine)
    res = routemod.route_layout(
        flat, _in(layout, cat, flat), cat, bounds=_box_in(bounds), margin=margin, retries=retries,
        limit=limit, blocked=blocked, hand=hand,
        patch=None if patch is None else _nets_in(cat, patch), ug=ug,
        group_budget=group_budget, first=first, skip=skip, memo=memo, again=again,
        on_net=None if on_net is None else told,
        on_reach=None if on_reach is None else asked,
        seeds=None if seeds is None else _nets_in(cat, seeds), retry=retry,
        pipe=pipe, store=store, keep=keep,
        stale=stale, regions=centres.regions_in(regions), pinned_hand=pinned_hand,
        hand_size=hand_size, costs=costs,
        standing=standing, manual=manual, net_settings=net_settings, asks=asks, only=only,
        kept_seeds=None if kept_seeds is None else _nets_in(cat, kept_seeds),
        hands_allow=hands_allow, units=units)
    res.layout = centres.leave(res.layout, cat, node)
    return res


def route_unit(flat, layout, cat, unit, **settings):
    """SPEC B9, the router for one unit: the nets of ``unit`` (a sealed module's path; "" the
    nets outside every sealed module) that have no carriers in ``layout`` are routed as a whole
    build routes them; every route that stands in ``layout`` is ground; every other net with
    nothing laid is left (``Routed.left``). ``settings``: ``route``'s keywords. A whole
    build's routes are this call for each unit of ``route.unit_order(flat, layout)`` in turn,
    each on the layout the one before returned, with ``units`` the ``Routed.compiled`` rows of
    the calls before (the children's keys and hulls; ``route.route_layout``). -> ``route.Routed``."""
    return route(flat, layout, cat, only=("unit", unit), **settings)


def route_net(flat, layout, cat, net, **settings):
    """SPEC B9, the router for one net (a name, or names and patterns) on the ground as it
    stands in ``layout``. The nets of a unit routed together negotiate for their ground; a net
    routed by this call takes the ground the others left, so a unit routed net by net is not
    the unit routed whole. -> ``route.Routed``."""
    return route(flat, layout, cat, only=("net", net), **settings)


def hands(layouts, flats, cat, *, mode="minimize", allow=None, hand=1, bulk_hand=1,
          downgrade=False, previous=None, models=None, route_hand=None, buildable=None,
          note=None, tables=None, research=None, net_settings=None) -> Laid:
    """Every short hand by what its connector carries (``hands.assign``): the lowest rung of
    ``allow`` that passes the flow, raised only where the ask table's figures need it (SPEC A5).

    ``mode``: ``minimize`` or ``maximize``. ``allow``: inserter prototypes, short hands only,
    required (StepError without it; ``hands.HANDS`` lists the rungs). ``hand`` / ``bulk_hand``: the force's hand sizes. ``downgrade``:
    a hand may go below the one in ``previous`` (the committed layouts). ``models``: factory ->
    its ``rates.solve`` (solved here when not given). ``route_hand``: the hand the route step
    was given, as written; a concrete one pins every tap. ``buildable(name, n)``: whether the
    force can build ``n`` of a prototype now, or None when nothing was read (no rung skipped).
    ``note``: a last report line (where the hand sizes came from).
    ``tables``: factory -> its ask table (``asks``; worked here when not given). The need of each
    hand is what the table asks through it (``table_required``): ``minimize`` is the least hand
    that carries the figure the judge grades.

    ``research`` (5.0.23): None when the caller knows the force's research (what robots can
    build: an availability read), else one sentence saying what it lacks. Then a hand the
    committed layout has keeps its rung (``hands.assign``'s ``hold``), and a factory whose
    hands take the flow's rung unjudged gets a ``research-unknown`` finding (exp10 12-09: a copy
    of a game folder without ``out/avail.json`` built 5 fast hands its original built plain).

    ``net_settings``: factory -> {scope: ``routesettings.NetSettings``}, the settings the route
    step laid each net under (``settingwords.resolve`` of the flat when not given). A net's own
    hand setting (``settings NET: inserter only``) caps the rungs of ``allow`` its hands take,
    as it caps the router.

    The report lines name each net whose inserters top out below their link's need (``too
    thin``): a prediction, no finding (SPEC A1). Findings: ``research-unknown``;
    ``malformed``."""
    from . import hands as handsmod
    from . import routesettings as rsmod
    from . import settingwords as wordsmod
    if allow is None:
        raise hands_allow_missing(mode)
    allow = list(allow)
    check_hands(cat, mode, allow)
    previous = previous or {}
    fixed = _fixed_hands(flats, layouts, route_hand)
    out, lines, checks, changed = dict(layouts), [], [], {}
    for factory, lay in list(layouts.items()):
        flat = flats[factory]
        table = (tables or {}).get(factory) or asks(flat, cat)
        lay, named, nlines, nchecks = _named_machine_hands(factory, flat, lay, cat)
        fixed |= set(named)
        checks += nchecks
        prev = previous.get(factory)
        # the router's door: ``hands.assign`` takes the layout and the committed one as the
        # router holds them, and its layout comes back in this one's node
        clay = _in(lay, cat)
        sctx = rsmod.RouteCtx(net_settings=dict(
            (net_settings or {}).get(factory) or wordsmod.resolve(flat)))
        net_allows = (lambda net, name, s=sctx: s.settings_of(net).hands.allowed(name)) \
            if len(sctx.net_settings) > 1 or sctx.net_settings.get("") != rsmod.NetSettings() \
            else None
        cnew, hlines, ch = handsmod.assign(clay, flat, cat, _in(prev, cat), mode,
                                           allow, hand, bulk_hand, downgrade, fixed, buildable,
                                           model=_model(models, factory, flat),
                                           required=_table_required(flat, clay, cat, table,
                                                                    hand=hand,
                                                                    bulk_hand=bulk_hand),
                                           hold=research is not None, net_allows=net_allows)
        new = centres.leave(cnew, cat, lay.node)
        out[factory] = new
        changed[factory] = {**named, **ch}
        if research is not None:
            free = _flow_rungs(new, prev, ch, allow)
            if free:
                checks.append(Check("research-unknown", factory, (
                    f"{research}: {sum(free.values())} hands the committed layout lacks take the "
                    "flow's rung (" + ", ".join(f"{n} {k}" for k, n in sorted(free.items()))
                    + "); whether robots can build them was not judged")))
        lines += [f"{factory}: {hlines[0]}"] + hlines[1:] + nlines
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines + ([note] if note is not None else []), checks, changed)


def _flow_rungs(new, prev, changed, allow):
    """{prototype: count} of the short hands of ``new`` (the ones of ``allow``) that ``prev`` (the
    committed layout, whose hands are held) lacks, the router's or this step's: the ones a
    research read would have judged."""
    out = {}
    for key, e in new.entities.items():
        if e.name not in allow:
            continue
        if prev is not None and key in prev.entities:
            continue
        if not e.owner.startswith("~") and key not in changed:
            continue
        out[e.name] = out.get(e.name, 0) + 1
    return out


def _named_machine_hands(factory, flat, lay, cat):
    """SPEC R4 for a single machine: ``inserter=`` on a machine that is not a row names the
    hand at each of its connections. Its hands are taps the router lays; each short one becomes the
    named inserter and is the design's from then on (the ``hands`` step leaves it). A long-handed
    one is the router's geometry (it reaches two tiles; renamed, it would reach nothing) and stays,
    with a ``named-hand`` finding. -> (layout, {key: (old, new)}, report lines, checks)."""
    want = {}
    for path, inst in flat.insts.items():
        name = (getattr(inst, "kparams", None) or inst.params).get("inserter")
        if name is None or availmod.is_any(name) or inst.kind == "Literal" \
                or path not in lay.insts and not any(e.owner == path for e in lay.entities.values()):
            continue
        own = {k for k, e in lay.entities.items() if e.owner == path}
        if any(cat.kind(lay.entities[k].name) == "inserter" for k in own if cat.has_entity(
                lay.entities[k].name)):
            continue                    # a row lays its own hands (``_fixed_hands`` keeps them)
        want[path] = (name, own)
    if not want:
        return lay, {}, [], []
    g = lane_graph(lay, cat).graph              # read for its keys and edges alone
    near = {}
    for k, node in g.nodes.items():
        if node.kind != "inserter" or not k.startswith("~"):
            continue
        ends = {d for d, _v in g.succ.get(k, ())} | {a for a, outs in g.succ.items()
                                              for b, _v in outs if b == k}
        for path, (name, own) in want.items():
            if ends & own:
                near[k] = (path, name)
    new, named, lines, checks = lay.copy(), {}, [], []
    for k, (path, name) in sorted(near.items()):
        e = lay.entities[k]
        if e.name == name:
            named[k] = (e.name, e.name)
            continue
        if _reach_of(e.name) != _reach_of(name):
            checks.append(Check("named-hand", f"{factory} {path}",
                                f"{path} names {name}; its hand {k} is a {e.name}, the router's "
                                f"geometry (it reaches {_reach_of(e.name)} tiles), and "
                                "stays"))
            continue
        new.entities[k] = dataclasses.replace(e, name=name)
        named[k] = (e.name, name)
    if named:
        lines.append(f"  {len(named)} hands at machines that name theirs (inserter=): "
                     + ", ".join(f"{k} {v[1]}" for k, v in sorted(named.items())))
    return new, named, lines, checks


def _reach_of(name):
    """The tiles an inserter reaches: 2 for a long-handed one, else 1."""
    return 2 if "long-handed" in name else 1


def tier(layouts, flats, cat, *, mode="minimize", allow=None, budgets=None, hand=1,
         bulk_hand=1, downgrade=False, every=False, models=None, note=None,
         tables=None) -> Laid:
    """Belt tiers per connector (``tiers.assign``).

    ``mode``: ``minimize``, ``maximize`` or ``yellow``. ``allow``: the tiers it may use
    (``tiers.TIERS``), required (StepError without it) unless mode ``yellow``. ``budgets``:
    {tier: at most this many entities gain it}. ``downgrade``: a belt may go below the tier it
    has. ``every``: ``tier --all``. ``hand``, ``bulk_hand``, ``models``, ``note``, ``tables``: as
    for ``hands``; a lane's need is what the ask table puts through it. Findings: ``malformed``."""
    from . import tiers
    check_tier(mode, allow)
    allow = list(allow) if allow is not None else ["yellow"]
    out, lines, checks, changed = dict(layouts), [], [], {}
    for factory, lay in list(layouts.items()):
        flat = flats[factory]
        table = (tables or {}).get(factory) or asks(flat, cat)
        # the router's door: ``tiers.assign`` takes the layout as the router holds it, and its
        # layout comes back in this one's node
        clay = _in(lay, cat)
        cnew, tlines, ch = tiers.assign(flat, clay, cat, mode, allow, budgets or {},
                                        hand=hand, bulk_hand=bulk_hand, downgrade=downgrade,
                                        model=_model(models, factory, flat),
                                        every=every,
                                        required=_table_required(flat, clay, cat, table,
                                                                 hand=hand, bulk_hand=bulk_hand))
        new = centres.leave(cnew, cat, lay.node)
        out[factory] = new
        changed[factory] = ch
        lines += [f"{factory}: {tlines[0]}"] + tlines[1:]
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines + ([note] if note is not None else []), checks, changed)


def cover_power(layouts, flats, cat, *, pole="medium-electric-pole", robust=None, seed=None,
                area=None, trim=True, flat=False, check=False, surface=None,
                ground=None, blocked=None) -> Laid:
    """Poles for every electric entity (``fkcore.cover``, ``fkcore.domains``).

    ``pole``: a comma list of the pole kinds allowed, first preferred (``any``: the
    availability snapshot's pick). ``robust`` / ``seed`` / ``area``: ``robust.parse``'s words
    (``1``, ``2``, ``x%``; ``X,Y`` or True for the ``power grid`` pole). ``trim``: poles that
    power nothing built are laid ``dnp=1`` (a bool, or the option's word). ``flat``: one pass, not unit by unit. ``check``: lay nothing and
    judge the design's own poles. ``surface``: the ``surface.SurfaceFile`` (plots, for the
    world grid's roots). ``ground``: the ``terrain.Terrain`` (its grid read) or None.
    ``blocked``: factory -> tiles in its frame nothing may be laid on (terrain, keep-outs).

    SPEC Q3 (5.8): the poles are laid from the layout alone; nothing of the committed layout is
    read or kept. The design's own poles stand, power and join (Q6: two poles join when the
    straight-line distance between them is within the lesser wire reach).

    Findings: ``NO_POWER``, ``power-split``, ``power-fragile``, the wire cap's, ``malformed``."""
    from . import cover, domains
    from . import power as powermod
    from . import robust as robustmod
    blocked = {} if blocked is None else blocked
    try:
        kinds = powermod.parse_kinds(pole, cat, need=_need(layouts, {}, cat, "electric-pole"),
                                     flag="cover_power(pole=...)")
        spec = robustmod.parse(robust, seed, area)
    except ValueError as exc:
        raise StepError(str(exc)) from None
    pole = kinds[0]
    trim = _trim(trim, "cover power")
    out, lines, checks = dict(layouts), [], []
    grid = terrainmod.grid(ground)
    for factory, lay in list(layouts.items()):
        keep_out = blocked.get(factory, frozenset()) | _empty_slots(flats.get(factory), lay, cat)
        roots = ()
        if grid is not None and surface is not None and factory in surface.places:
            p = surface.places[factory]
            roots = powermod.grid_roots(grid, p, fkp.extent(lay) or terrainmod.frame_size(p), cat,
                                        kinds)
        prob = powermod.PowerProblem(kinds, roots, frozenset(keep_out), grid)
        if platmod.is_platform(lay.entities.values()):
            # 4.0.26: a space platform is one grid with no poles: none laid, the cover's own out
            new = cover.apply_cover(lay, cat, pole=pole, poles=[], more=prob.more)
            out[factory] = new
            lines.append(f"{factory}: a space platform (it has a {platmod.HUB}) is one grid "
                         "with no poles: none laid")
            continue
        fspec = spec
        if spec.seed == "grid":
            # the ``power grid X,Y`` pole, in this factory's frame
            at = (grid or {}).get("at")
            if not at or surface is None or factory not in surface.places:
                raise StepError("cover_power(seed=True) takes the `power grid X,Y` pole of a "
                                "grid read (read-terrain --entities); give seed=(x, y)")
            p = surface.places[factory]
            # the grid read gives the pole's game position: the cell under it (the game boundary)
            fspec = robustmod.Spec(spec.tier, spec.budget, powermod.point_to_frame(
                *cells.cell_of(at[0], at[1]), p), spec.area)
        if grid is not None:
            lines.append(f"{factory}: {powermod.grid_text(grid)}: {len(roots)} of its poles "
                         "in reach of the plot, the cover's roots")
        doms = domains.active(flats.get(factory))
        if doms is not None:
            # 2.1: two power lines or more are domains, each its own network (fkcore.domains)
            new, dlines, dchecks = domains.cover_domains(
                flats[factory], lay, cat, doms, pole, keep_out=keep_out,
                pinned_of=lambda owner: [],
                more=prob.more, roots=prob.roots)
            out[factory] = new
            lines += [f"{factory}: {ln}" for ln in dlines]
            if fspec:
                lines.append(f"{factory}: --robust/--seed: power domains are not judged yet")
            checks += [Check(c.code, f"{factory} {c.where}", c.msg) for c in dchecks]
            checks += _invariant_checks(factory, fkp.invariants(new, cat))
            continue
        if check:
            # 91: the design plans its own power; the step only judges it and lays nothing
            new = cover.apply_cover(lay, cat, pole=pole, poles=[], more=prob.more)
            out[factory] = new
            clines, cchecks = cover.check_power(new, cat, roots=prob.roots)
            lines += [f"{factory}: {ln}" for ln in clines]
            checks += [Check(c.code, f"{factory} {c.where}", c.msg) for c in cchecks]
            checks += _invariant_checks(factory, fkp.invariants(new, cat))
            continue
        pinned = []
        units = [] if flat else _power_units(flats.get(factory), lay, cat)
        if units:
            # 2.1.35 (Rory 11-07): poles in the hierarchy, as the routes are: each sealed module
            # its own, alike modules alike, then one pass joins them. Laid fresh each build (a
            # unit's poles depend only on what stands in it); ``--flat`` for the one-pass cover
            top, pinned = pinned, []
            poles, rep = cover.cover_power_units(lay, cat, units, pole=pole,
                                                 keep_out=keep_out, more=prob.more,
                                                 roots=prob.roots, pinned=top, robust=fspec or None,
                                                 trim=trim)
        else:
            poles, rep = cover.cover_power(lay, cat, pole=pole, keep_out=keep_out,
                                           pinned=pinned, more=prob.more, roots=prob.roots,
                                           robust=fspec or None, trim=trim)
        # 2.1.26: the poles just laid, not a second cover_power (the live world's took ~30 s each)
        new = cover.apply_cover(lay, cat, pole=pole, keep_out=keep_out, pinned=pinned,
                                poles=poles, more=prob.more)
        out[factory] = new
        # (the summary first: a build's step line shows the first line only)
        summary = (f"{factory}: {rep.summary()}"
                   + (f"; {len(keep_out)} terrain tiles kept out" if ground is not None else ""))
        by_unit = (f"{factory}: by unit: {rep.units[0]} sealed modules laid, "
                   f"{rep.units[1]} took a twin's poles") if units else None
        # the report has carried the summary and the by-unit line twice each since the 2.1.35
        # merge; kept as written, the reports are compared line for line
        lines.append(summary)
        lines += [by_unit, by_unit] if units else []
        lines.append(summary)
        lines += [f"{factory}: {ln}" for ln in rep.robust_lines]
        # P7 (Rory 11-12): the one place wires touch the layout, a pole's copper wire cap
        wlines, wchecks = cover.wire_cap(new, cat)
        lines += [f"{factory}: {ln}" for ln in wlines]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg) for c in wchecks]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg) for c in rep.checks]
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines, checks)


def _gates(flat, lay, cat, keep_out):
    """The keys of a factory's entities that will carry a logistic condition (``set ...:
    logistic=``): its circuits laid on a copy of the layout as it stands, since the floorplan
    lays them for good after the cover steps (90-keep). None without a source."""
    from . import circuits
    if flat is None:
        return None
    probe, _lines, _checks = circuits.lay(flat, lay, cat, keep_out=keep_out)
    return {k for k, e in probe.entities.items() if e.attrs.get("logistic")}


def cover_beacons(layouts, flats, cat, *, beacon="beacon", blocked=None) -> Laid:
    """Beacons for each factory by ``beacons.cover`` (SPEC part 16): every built machine whose
    source asks for beacons (``beacons=N``, ``beacon=MODULE``: ``beacons.wants``, the counts the
    rate model takes) is put in the effect area of that many. Laid again each build from the
    layout alone (Q3): the cover's own ``beacons/beacon<k>`` are taken out first. The design's
    placed beacons count. No connection rule (Q8). Run it after ``place`` and before ``route``:
    beacons take cells the routes then go round.

    ``beacon``: the prototype laid. ``blocked``: as for ``cover_power``.

    Findings (Q10): ``beacons-short`` for a machine left short of its count."""
    from . import beacons
    if not cat.has_entity(beacon) or cat.kind(beacon) != "beacon":
        raise StepError(f"cover beacons --beacon {beacon}: not a beacon")
    blocked = {} if blocked is None else blocked
    out, lines, checks = dict(layouts), [], []
    for factory, lay in list(layouts.items()):
        mine = [k for k, e in lay.entities.items()
                if e.owner == "beacons" and re.fullmatch(r"beacon\d+", k[len("beacons/"):])]
        lay = lay.with_([], without=mine)
        flat = flats.get(factory)
        want = {k: v for k, v in (beacons.wants(flat) if flat is not None else {}).items()
                if k in lay.entities and not lay.entities[k].attrs.get("dnp")}
        if not want:
            if not any(e.owner == "beacons" for e in lay.entities.values()):
                lay.covers.pop("beacons", None)
            out[factory] = lay
            continue
        got = beacons.cover(lay, cat, wants=want, kinds=(beacon,),
                            keep_out=blocked.get(factory, frozenset()))
        new = lay.with_(got)
        if not any(e.owner == "beacons" for e in new.entities.values()):
            new.covers.pop("beacons", None)
        out[factory] = new
        n = got.counts
        lines.append(f"{factory}: cover beacons: {len(got.new)} beacons laid; {n['served']}/"
                     f"{n['machines']} machines reach their count")
        checks += [Check("beacons-short", f"{factory} {key}", why) for key, why in got.missed]
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines, checks)


def cover_robots(layouts, flats, cat, *, mode=None, roboport="roboport", surface=None, infra=(),
                 blocked=None) -> Laid:
    """Roboports for each factory by ``robots.ports`` (SPEC part 16): ``mode`` ``logistic``
    (every built logistic chest and ``logistic=`` gate in a logistic area) or ``build`` (every
    built entity in a construction area); no mode is an error naming both (Q5). Laid again
    each build from the layout alone (Q3): the cover's own roboports (``robots/port<k>``, and
    the ``r<k>``/``s<k>`` of builds before 5.7) are taken out first, and nothing of the committed
    layout is read. The player's roboports stand, serve and join; so does the surface's network
    reaching the factory (``robots.served``). The roboports are joined into one logistic network
    where free spots allow (Q7).

    ``roboport``: the prototype laid. ``surface``: the ``surface.SurfaceFile`` (a free surface
    gets none). ``infra``: the entities of the surface's own layout as last written (the kit's
    roboport). ``blocked``: as for ``cover_power``.

    Findings (Q10): ``no-robots`` (a target no roboport reaches; ``logistic-out-of-range`` for a
    gate), ``robots-split`` (the roboports are more than one network), ``robots-idle`` (a
    player's roboport that serves no target and joins none that does)."""
    from . import robots
    try:
        robots.check_mode(mode, "cover robots")
    except ValueError as exc:
        raise StepError(str(exc)) from None
    area = "logistic" if mode == "logistic" else "construction"
    blocked = {} if blocked is None else blocked
    if surface is not None and surface.free:
        return Laid(dict(layouts), [
            "cover robots: a free surface revives its ghosts, no robots build here; nothing "
            "placed (a logistic chest or a logistic= gate needs a Roboport of the design: "
            "floorplan's logistic-out-of-range lines name the gates outside every one)"], [])
    places = surface.places if surface is not None else {}
    out, lines, checks = dict(layouts), [], []
    for factory, lay in list(layouts.items()):
        mine = [k for k, e in lay.entities.items()
                if e.owner == "robots" and _OWN_POLE.fullmatch(k[len("robots") + 1:])]
        lay = lay.with_([], without=mine)
        near = robots.served(places, infra, out, factory, cat)
        keep_out = blocked.get(factory, frozenset())        # no roboport on water
        ents = lay.entities
        live = [e for e in ents.values() if not e.attrs.get("dnp")]
        if mode == "logistic":
            gates = _gates(flats.get(factory), lay, cat, keep_out)
            targets = [e.key for e in live if not robots._is_port(cat, e.name) and (
                e.name in robots.LOGISTIC_CHESTS
                or (bool(e.attrs.get("logistic")) if gates is None else e.key in gates))]
        else:
            gates = set()
            targets = [e.key for e in live]
        keep = [e.key for e in live if robots._is_port(cat, e.name)]
        got = robots.ports(lay, cat, mode=mode, kinds=(roboport,), targets=targets, keep=keep,
                           network=near, keep_out=keep_out)
        new = lay.with_(got.new)
        if got.new:
            new.covers["robots"] = fkp.Cover("robots", "robots", {"roboport": roboport,
                                                                  "mode": mode})
        elif not any(e.owner == "robots" for e in new.entities.values()):
            new.covers.pop("robots", None)      # a merged factory's robots/... rows keep theirs
        out[factory] = new
        n = got.counts
        lines.append(f"{factory}: cover robots {mode}: {len(got.new)} roboports laid, "
                     f"{len(keep)} of the design's stand; {n['covered']}/{n['targets']} targets "
                     f"in a {area} area" + (f" ({len(near)} of the surface network's roboports "
                                           "reach the frame)" if near else "")
                     + (f"; {n['networks']} networks, not one" if got.split else ""))
        gate_keys = set(gates or ())
        for key, why in got.uncovered:
            if key in gate_keys or (gates is None and ents[key].attrs.get("logistic")):
                checks.append(Check(robots.OUT_OF_RANGE, f"{factory} {key}",
                                    f"{robots.LOUD}: its logistic condition reads no network, so "
                                    f"it never fires; {why}"))
            else:
                checks.append(Check("no-robots", f"{factory} {key}", why))
        if got.split:
            parts = "; ".join(", ".join(p[:4]) + (" ..." if len(p) > 4 else "")
                              for p in got.split)
            checks.append(Check("robots-split", factory,
                                f"the roboports are {len(got.split)} logistic networks (no free "
                                f"spot joins them): {parts}"))
        for key in got.idle:
            checks.append(Check("robots-idle", f"{factory} {key}",
                                f"reaches no target with its {area} area and joins none that "
                                "does"))
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    return Laid(out, lines, checks)


def floorplan(surface, layouts, flats, cat, *, bridge_power=None, infra=None, ground=None,
              previous=None, blocked=None) -> Floorplan:
    """The factories composed on the surface: each factory's circuits laid from its source
    (``circuits.lay``), the surface's own layout (``surface.floorplan``: plots, claims, marks,
    shared infrastructure), the pole bridge, and the composed surface (``compose.compose``)
    with its power and robot checks.

    ``surface``: the ``surface.SurfaceFile``. ``bridge_power``: None, True (medium poles) or a
    pole word: the networks are joined by a pole bridge. ``infra``: the surface's own
    ``fkp.Layout`` as last written (its covers, marks and entities are kept), or None.
    ``ground``: the ``terrain.Terrain`` or None. ``previous``: the committed layouts (only to
    count poles for ``any``). ``blocked``: factory -> tiles kept clear in its frame.

    Findings: the circuits', ``on-water-or-cliff``, ``no-ore``, ``NO_POWER``, the grid's
    ``power-short``, the robots' reach checks, ``malformed`` (two entities on a tile)."""
    from . import circuits, cover, robots
    from . import power as powermod
    sf = surface
    blocked = {} if blocked is None else blocked
    out, lines, checks = dict(layouts), [], []
    # 2.0 (circuits in the source): each factory's circuit settings and wires, laid again from
    # its source on the layout as it stands, before the surface is composed
    for factory, lay in list(layouts.items()):
        flat = flats.get(factory)
        if flat is None:
            continue
        new, clines, cchecks = circuits.lay(flat, lay, cat,
                                            keep_out=blocked.get(factory, frozenset()))
        out[factory] = new
        lines += [f"circuits {factory}: {line}" for line in clines]
        checks += [Check(c.code, f"{factory} {c.where}", c.msg) for c in cchecks]
        checks += _invariant_checks(factory, fkp.invariants(new, cat))
    infra_lay = None
    if infra is not None:
        ents = infra.entities
        if bridge_power:
            ents, gone = _bridge_in_plots(infra.entities, sf, cat)
            if gone:
                lines.append(f"bridge power: {len(gone)} of its poles stand in a plot now "
                             f"({', '.join(gone)}): taken out, the bridge is laid again around "
                             "the plots")
        infra_lay = fkp.Layout("surface", sf.name, covers=infra.covers, marks=infra.marks,
                               entities=ents, node=infra.node)
    surface_lay = surfacemod.floorplan(sf, infra_lay)
    composed = compose.compose(surface_lay, out, cat)
    grid = terrainmod.grid(ground)
    # 3.5 (P1, Rory 11-11): the world grid's poles, for the wire networks below (never laid)
    grid_rows = powermod.grid_rows(grid, cat) if grid is not None else []
    if bridge_power:
        pole = bridge_power if isinstance(bridge_power, str) else "medium-electric-pole"
        try:
            kinds = powermod.parse_kinds(pole, cat, need=_need(out, previous or {}, cat,
                                                               "electric-pole"),
                                         flag="floorplan(bridge_power=...)")
        except ValueError as exc:
            raise StepError(str(exc)) from None
        pole = kinds[0]
        s = composed
        keep = set()
        for p in s.plots.values():
            keep |= set(cells.box_cells(p.box()))
        for c in s.claims.values():
            keep |= set(cells.box_cells((c.x0, c.y0, c.x1, c.y1)))
        for m in s.marks.values():
            keep |= {tuple(t) for t in m.tiles}
        if ground is not None:
            keep |= set(ground.blocked)              # no bridge pole on water or a cliff
        poles, blines = cover.bridge(list(s.entities.values()) + grid_rows, cat, keep, pole,
                                     more=kinds[1:], grid={e.key for e in grid_rows})
        if poles and "bridge" not in surface_lay.covers:
            surface_lay.covers["bridge"] = fkp.Cover("bridge", "power", {"pole": pole})
        for e in poles:
            surface_lay.put(*e.row(e.node))     # the bridge's poles stand in surface cells
        lines += [f"bridge power: {l}" for l in blines] or ["bridge power: every network is "
                                                             "already joined"]
        composed = compose.compose(surface_lay, out, cat)
    s = composed
    lines.insert(0, f"surface {sf.name}: {len(s.plots)} plots, {len(s.claims)} claims, "
                    f"{len(s.marks)} marks, {len(s.entities)} entities composed, {len(s.tiles)} tiles")
    if ground is not None:
        tlines, tchecks = _on_terrain(ground, s, cat)
        lines += tlines
        checks += tchecks
    for name, p in sorted(s.plots.items()):
        lay = out.get(name)
        size_ = f"{lay.size[0]}x{lay.size[1]}" if lay is not None and lay.size else "?"
        lines.append(f"  plot {name} origin {p.x},{p.y} rot {p.rot} size {p.w}x{p.h} "
                     f"(factory {size_})")
    if grid is None:
        nets = cover.networks(list(s.entities.values()), cat)
        lines.append(f"power: {len(nets)} wire network{'s' if len(nets) != 1 else ''}, "
                     f"{sum(1 for n in nets if n['sources'])} with generation")
        for name in sorted(s.plots):
            mine = {k for k in s.entities if k.startswith(f"{sf.name}:{name}/")
                    and cat.kind(s.entities[k].name) == "electric-pole"}
            powered = any(n["sources"] for n in nets if mine & set(n["poles"]))
            lines.append(f"  {name}: {len(mine)} poles, "
                         + ("on a grid with generation" if powered else "NOT on a grid with "
                                                                         "generation"))
            if mine and not powered:
                checks.append(Check("NO_POWER", f"{sf.name} {name}",
                                    "its grid reaches no generator (bridge it: "
                                    "floorplan(d, bridge_power=True))"))
    else:
        # 3.5 (P1, Rory 11-11: "look at that grid as the global power stat"): a plot whose poles
        # wire to a pole of the world grid is on it, whatever generator the design holds
        gkeys = {e.key for e in grid_rows}
        nets = cover.networks(list(s.entities.values()) + grid_rows, cat)
        named = powermod.grid_text(grid)
        lines.append(f"power: {len(nets)} wire network{'s' if len(nets) != 1 else ''}, "
                     f"{sum(1 for n in nets if n['sources'])} with generation; {named}")
        for name in sorted(s.plots):
            mine = {k for k in s.entities if k.startswith(f"{sf.name}:{name}/")
                    and cat.kind(s.entities[k].name) == "electric-pole"}
            on_grid = any(gkeys & set(n["poles"]) for n in nets if mine & set(n["poles"]))
            powered = any(n["sources"] for n in nets if mine & set(n["poles"]))
            lines.append(f"  {name}: {len(mine)} poles, "
                         + (f"on {named}" if on_grid else
                            "on a grid with generation, not the world grid's" if powered else
                            f"NOT on the world grid #{grid.get('id')} or a grid with generation"))
            if mine and not (on_grid or powered):
                checks.append(Check("NO_POWER", f"{sf.name} {name}",
                                    f"its poles reach neither a generator nor {named} (cover "
                                    "power bridges to the grid's poles in reach of the plot; "
                                    "else bridge it: floorplan(d, bridge_power=True))"))
        if (grid.get("stats") or {}):
            slines, schecks = powermod.short(
                {n: out[n] for n in sorted(s.plots) if n in out}, cat, grid, sf.name)
            lines += slines
            checks += schecks
    doms = _domains(out, flats, s, cat)
    ports = terrainmod.roboports(ground)
    if ports is not None:
        # 3.4 (Rory 11-11): reach from every roboport the terrain read found, no game needed
        er = ground.entities_read
        rlines, rchecks = robots.check_reach(
            s, robots.standing_rows(ports, cat), cat,
            read=f"read-terrain --entities found at tick {er.get('tick')}")
    else:
        rlines, rchecks = robots.check_surface(s, cat, free=sf.free)
    return Floorplan(out, surface_lay, composed, doms, lines + rlines,
                     checks + rchecks + _invariant_checks(sf.name, s.problems))


#: the checks ``checks`` runs when the script names none (SPEC B10), in the order they report:
#:   connect      every net's connectivity (``connect.connect``); always run: its report is
#:                what the others read
#:   long-pipes   a pipe run too long to carry its fluid
#:   sinks        the makers that reach no sink (``no-destination``)
#:   invariants   the layout's own (two on a tile, a key twice: ``malformed``), and with
#:                ``composed`` the surface's
#:   bootstrap    a net that starts only when something it feeds runs
#:   platform     a platform's foundation, its collectors' mouths, islands
DEFAULT_CHECKS = ("connect", "long-pipes", "sinks", "invariants", "bootstrap", "platform")


def checks(layouts, flats, cat, *, composed=None, surface=None, prior=(),
           which=DEFAULT_CHECKS, extra=()) -> Checked:
    """The checks the script chose, as the layouts stand (SPEC B10), in one report.

    ``which``: names of ``DEFAULT_CHECKS`` (the default: all of them); ``connect`` runs
    whatever is named. ``extra``: the script's own, each a ``Check`` or a function
    ``(layouts, flats, cat) -> [Check]``; what they find is reported with the rest.

    ``composed``: ``floorplan``'s ``compose.Surface`` (its two-on-a-tile problems are
    ``malformed``), or None. ``surface``: the ``surface.SurfaceFile`` (for its name), with
    ``composed``. ``prior``: [(step, Check)] the build found before this step: they are listed
    in ``lines`` after this step's own, they decide the loud ``LOGISTIC OUT OF RANGE`` line, and
    a ``bootstrap`` finding already in them is not found twice. They are not in ``checks``."""
    from . import circuits
    unknown = [w for w in which if w not in DEFAULT_CHECKS]
    if unknown:
        raise StepError(f"checks: no check named {', '.join(unknown)} (there are: "
                        f"{', '.join(DEFAULT_CHECKS)})")
    prior = list(prior)
    reports, lines, found = {}, [], []
    for factory, lay in layouts.items():
        flat = flats[factory]
        ports = expand.port_edges(flat, lay, cat) if flat.ports else None   # 2.0.48
        rep = connect_layout(lay, cat, connect.endpoints(flat), ports)
        reports[factory] = rep
        lines.append(f"{factory}: {rep.summary()}")
        found += [Check(c.code, f"{factory} {c.where}", c.msg) for c in rep.checks]
        if "long-pipes" in which:
            found += [Check(c.code, f"{factory} {c.where}", c.msg)
                      for c in connect.long_pipes(rep.graph)]          # 3.0
        if "sinks" in which:
            sink_lines, sink_checks = _sinks(cat, factory, flat, rep)
            lines += sink_lines
            found += sink_checks
        if "invariants" in which:
            found += _invariant_checks(factory, fkp.invariants(lay, cat, nets=flat.nets))
        if "bootstrap" in which:
            seen = {c.where for _step, c in prior if c.code == "bootstrap"}
            found += [c for c in _bootstrap_checks(cat, factory, flat, lay)
                      if c.where not in seen]
    if composed is not None and "invariants" in which:
        found += _invariant_checks(surface.name, composed.problems)
    # 4.0.26: a layout with a platform hub: its foundation, a collector's mouth, holes, islands
    loud = []
    for factory, lay in layouts.items():
        f = platmod.foundation(lay.entities.values(), cat) if "platform" in which else None
        if f is None:
            continue
        lines.append(f"  platform  {factory}: {f.summary()}")
        found += [Check(code, f"{factory} {where}", msg) for code, where, msg in f.problems]
        if f.islands:
            loud.append(f"!! PLATFORM ISLAND: {len(f.islands)} entit"
                        f"{'ies' if len(f.islands) != 1 else 'y'} of {factory} on foundation "
                        "joined to the hub's by no tile; the platform never builds: "
                        + ", ".join(i[0] for i in f.islands[:6])
                        + (" ..." if len(f.islands) > 6 else ""))
        n = sum(1 for code, _w, _m in f.problems if code == "platform-mouth")
        if n:
            loud.append(f"!! PLATFORM MOUTH: {n} collector{'s' if n != 1 else ''} of {factory} "
                        "with foundation where empty space must be: "
                        + ", ".join(w for code, w, _m in f.problems if code == "platform-mouth"))
    lines[1:1] = loud
    for x in extra:
        found += [x] if isinstance(x, Check) else list(x(layouts, flats, cat))
    run = [(step, c) for step, c in prior] + [("report_checks", c) for c in found]
    # 90-keep: every limited hand and what it feeds, so a review sees the stock path has the
    # limit and the path to another maker has none
    for factory, lay in layouts.items():
        for k, cond, feeds in circuits.limited_hands(flats[factory], lay, cat):
            lines.append(f"  limit     {factory} {k}: {cond} -> {feeds}")
    dead = [c for _step, c in run if c.code == "logistic-out-of-range"]
    if dead:
        # Rory 2026-11-22: "logistic logic out of logistic range should be a loud problem"
        lines.insert(1, f"!! LOGISTIC OUT OF RANGE: {len(dead)} logistic condition"
                        f"{'s' if len(dead) != 1 else ''} outside every logistic area never "
                        "fire: " + ", ".join(c.where.split(" ")[-1] for c in dead[:6])
                        + (" ..." if len(dead) > 6 else ""))
    codes = {}
    for _step, c in run:
        codes[c.code] = codes.get(c.code, 0) + 1
    lines.append("check lines this run: " + (", ".join(f"{k} {v}" for k, v in sorted(codes.items()))
                                             or "none"))
    lines += [f"  {step:<13} {c}" for step, c in run]
    return Checked(reports, lines, found)


def write_layout(layouts, modules, cat, *, root, surface=None, surface_layout=None,
                 history=None) -> Written:
    """The layouts written: ``<root>/<module>.fkp`` for each module that has a layout, then
    ``<root>/<surface>.fkp`` for the surface's own. This is the step whose output is files.

    ``history``: a folder; a file about to change is copied there first (``keep_prior``), or
    None for no copies. A layout that breaks an invariant is not written: ``fkp.save`` refuses
    it and its problems are ``malformed`` findings."""
    files, lines, found = [], [], []

    def write(lay, path, where, kind, count, word):
        try:
            if history is not None:
                keep_prior(path, fkp.dumps(lay, cat), history)
            fkp.save(lay, path, cat)
        except fkp.InvariantError as exc:
            found.extend(_invariant_checks(where, exc.problems, "malformed"))
            return
        files.append((path, kind, count))
        lines.append(f"wrote {os.path.basename(path)}: {count} {word}")

    for m in modules:
        lay = layouts.get(m.factory)
        if lay is None:
            continue
        write(lay, os.path.join(root, f"{m.module}.fkp"), m.factory, "factory",
              len(lay.entities), "entities")
    if surface_layout is not None:
        write(surface_layout, os.path.join(root, f"{surface.name}.fkp"), surface.name, "surface",
              len(surface_layout.plots), "plots")
    return Written(files, lines, found)


# SPEC V7: a build script may draw any layout it holds between steps (fkcore.picture)
from .picture import Picture, picture  # noqa: E402

__all__ += ["picture", "Picture"]
