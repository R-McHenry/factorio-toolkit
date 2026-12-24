"""The oracle (O1-O5).

It starts as a bare world (the ``fk-oracle`` scenario). The test, written in code, supplies each
driver at its written rate, or freely where it has none; at a consumer the sink takes up to the
connection's ask. An intermittent connection is tested alone at its rate; with ``rate=0`` the
sink takes only enough to show it is joined (O2).

Inside the oracle a script may do four things: paste layouts, set supply and sinks at declared
connections, advance time, and measure through toolkit calls. It may not run its own Lua; a
reading that is missing is added to the toolkit as a call (O3). Time is counted in game ticks:
the same layout, test, tick count and game version give the same result (O4). A measurement has
the judge table's shape: asked against got, for each connection (O5).

**Connections** (O2, O5). A connection of the test is a *port of the design*: each row of the ask
table (``fk.asks.table.AskTable``) names one. ``design.resolved(port)`` gives the port's cells or
edge in the design's system; the oracle finds what stands there in the pasted layout:

- a **cell port**, or an edge port whose outside cell is built on: the chest or crafting machine
  of the layout on those cells (or the entity the port names as ``machine``). A chest is
  supplied or sunk by topping it up or draining it; a machine is measured by its finished
  recipes, and its ingredients are topped up when no net feeds it, its output emptied when no net
  takes it.
- an **edge port** with nothing built on the cell just outside it (a loose end of the world): a
  stand-in on that cell: a steel chest and a loader on it (one lane: a belt and a chest in line
  behind it, the scenario's lane feed moving the chest's items onto that lane; a pipe port: a
  pipe and a storage tank). The chest is the counted store.
- any other port cannot be supplied or sunk: its row comes back unmeasured, with a finding.

**Supply** of a driver is topped up freely, or metered at the rate written for the connection.
**Sink** of a consumer takes at most the connection's figure: at every chunk boundary the chest is
drained of up to its allowance (the figure times the chunk's seconds, plus at most one item
carried) and has room for only a few chunks' worth, so once that waits the route backs up past it
to the connections behind. An intermittent connection, or one whose figure is 0, has room for one
item of its connection's item, made again at the start of each window: it takes at most one item a
window, and shows only that it is joined.

**Got** is counted exactly, at every boundary, and never read from production statistics: the
figure of a chest connection is what arrived in (or left) the chest over the window; of a machine,
``products_finished`` read at the window's two ends (the cycles that took ingredients, for its
consumer role).

**Power.** Every paste gets free power: an electric energy interface beside one pole of each
of the layout's own pole networks, then a substation with an energy interface beside it near any
powered entity still unconnected (as few as it takes, on tiles no stand-in needs). ``advance``
refuses to run a paste with a dark powered entity.
"""
from __future__ import annotations

import dataclasses
import json
import math
import os
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from typing import NamedTuple

from .. import config
from ..asks.table import PORT, WRITTEN
from ..design.model import CELL, CONSUMER, DRIVER, EDGE
from ..geom import Transform, boundary
from ..geom.cells import side_step
from ..judge.table import JudgeRow
from ..report import Broken, Finding, Misuse, Result
from ..game import server
from . import standin as S

__all__ = ["adopt", "OracleError", "Measurement", "Connection", "Paste", "Oracle", "measure", "pool",
           "SURFACE", "FORCE", "CHUNK", "SUSHI_TRICKLE", "JAM_SHARE", "sushi_nets", "sushi_line",
           "jam_of", "carry", "fluid_amount", "MAX_WINDOWS", "Generated", "generated_lines",
           "ground_rows", "research_rows"]

SURFACE, FORCE = S.SURFACE, S.FORCE
HERE = os.path.dirname(os.path.abspath(__file__))
SCENARIO = "fk-oracle"
#: ticks a chunk: the oracle stands still and services its connections every CHUNK ticks
CHUNK = 120
#: game.speed while ticks run (the game runs as fast as the CPU allows up to this)
SPEED = 1000
#: the tick every oracle stands at when it is ready (the boot runs a few ticks first)
START_TICK = 600
#: built-in mods besides base
BUILTIN = ("elevated-rails", "quality", "space-age")

LOGISTIC_CHESTS = frozenset({"requester-chest", "passive-provider-chest", "active-provider-chest",
                             "storage-chest", "buffer-chest"})
CHEST_TYPES = frozenset({"container", "logistic-container", "infinity-container"})
MACHINE_TYPES = frozenset({"assembling-machine", "furnace", "lab", "rocket-silo"})
#: items a second of each of its items a sushi net's driver is given (N10: a sushi net's rates
#: are not asked, so the oracle chooses a modest trickle; provisional call, NOTES.md "Third
#: corpus batch"). A driver that is a machine makes what it makes.
SUSHI_TRICKLE = 1.0
#: a sushi driver that hands on less than this share of its trickle in a window has backed up:
#: the belt jammed (the oracle adds no circuit, J8; a limit that needs one is the player's)
JAM_SHARE = 0.5


def sushi_nets(design, table) -> tuple:
    """The nets of ``table`` that are sushi (N7)."""
    nets = getattr(design, "nets", None) or {}
    return tuple(sorted({r.net for r in table.rows
                         if getattr(nets.get(r.net), "sushi", False)}))


def sushi_line(nets) -> str:
    """The head line that says how the oracle drives sushi nets (provisional, N10)."""
    return (f"sushi: {', '.join(nets)}: each driver is given {SUSHI_TRICKLE:g} of each of its "
            "items a second; its chests and ends are emptied freely; each consumer is read as "
            "each item arriving or not, no rate compared; no circuit is added (J8)")


def jam_of(net, drivers, short, missing=()) -> Finding:
    """The finding for a sushi net whose drivers backed up: ``drivers`` ((port, item, gave), ...)
    handed on under JAM_SHARE of their trickle; ``short`` the ordinary consumer rows ((port,
    asked, got), ...) under their figure; ``missing`` ((port, item), ...) the sushi consumers an
    item no longer reaches. With either, the net jammed (``sushi-jam``); with neither, the belt
    is only full and still feeds every consumer (``sushi-full``, a warning)."""
    gave = "; ".join(f"{p} gave {g:.3f}/s of its {SUSHI_TRICKLE:g}/s of {it}"
                     for p, it, g in drivers)
    if not short and not missing:
        return Finding("sushi-full", net, f"sushi net {net} backed up: {gave}: the belt is full "
                       "and takes only what its consumers take; every item still reaches them "
                       "(the oracle adds no circuit: the limit is the player's)", warning=True)
    why = []
    if missing:
        why.append("no longer arriving: " + ", ".join(f"{it} at {p}" for p, it in missing))
    if short:
        why.append("ordinary ends short with it: " + ", ".join(
            f"{p} {g:.3f}/s of {a:.3f}/s" for p, a, g in short) + " (the jam, not a route fault)")
    return Finding("sushi-jam", net, f"sushi net {net} jammed: {gave}; " + "; ".join(why)
                   + "; the oracle adds no circuit, so a limit that needs one is the player's to "
                   "build")


class OracleError(Broken):
    """The oracle could not start or lost its game, or a paste could not be built (B16)."""


@dataclass(frozen=True)
class Measurement(Result):
    """Asked against got for each connection (O5): ``rows`` are ``fk.judge.table.JudgeRow``
    values whose ``together`` (or ``alone``, for an intermittent connection) is measured."""
    rows: tuple = ()
    ticks: int = 0
    game_version: str = ""
    unmoved: tuple = ()             # Lua mode: connections the script cannot move items for (O7)
    #: a sushi net's connections over the last window (N10: joining only):
    #: ((net, port, role, item, arrived), ...); a driver's ``arrived`` says the belt took it
    arrived: tuple = ()
    jams: tuple = ()                # the sushi nets that jammed in the last window
    #: ``measure``: True once the factory settled (O4); False when it never did within its
    #: bound, so its figures are no steady state (finding ``not-steady``); None: not tested
    steady: bool | None = None
    #: what the oracle generated for the measurement, outside the design (O2, O8; the owner on
    #: proposal 14, 2026-12-13: "it could raise some report about what items it generated"):
    #: ``Generated`` rows, the window's from ``measured``, the research from ``measure``
    generated: tuple = ()

    @property
    def generated_lines(self) -> tuple:
        """The ``generated`` rows as report lines (``generated_lines``)."""
        return generated_lines(self.generated)


class Generated(NamedTuple):
    """One thing the oracle generated for a measurement (O2), outside the design.

    ``kind``: ``ground`` (resources pasted: ``where`` says stand-in or terrain and the drills on
    it, ``amount`` the cells, ``rate`` the amount on each cell), ``supply`` (a driver end topped
    up or metered: ``where`` its port, ``amount`` what left it over the window, ``rate`` per
    second), ``free`` (ingredients put into a machine freely: a machine driver no net feeds, or
    the rest of a routed machine's recipe; ``where`` the machine), ``research`` (``where``
    ``force`` for the stated research, ``labs`` for the technology started so labs consume, its
    prerequisites marked researched; ``item`` its name)."""
    kind: str
    where: str
    item: str
    amount: float | None = None
    rate: float | None = None


def generated_lines(rows) -> tuple:
    """The report of what the oracle generated (O2): one line for each row."""
    # TEST: O2 the report names the ground pasted, each supply and free ingredient by item and rate,
    #       and the research
    out = []
    for g in rows:
        if g.kind == "ground":
            out.append(f"generated: ground {g.item} on {g.amount:g} cells, {g.rate:g} each "
                       f"({g.where})")
        elif g.kind == "supply":
            out.append(f"generated: supply at {g.where}: {g.item} {g.rate:.3f}/s "
                       f"({g.amount:g} in the window)")
        elif g.kind == "free":
            out.append(f"generated: free {g.item} into {g.where}: {g.rate:.3f}/s "
                       f"({g.amount:g} in the window)")
        elif g.kind == "research":
            out.append(f"generated: research {g.item}" + (
                " (the force's stated research)" if g.where == "force" else
                " started for the labs, its prerequisites marked researched"))
        else:
            out.append(f"generated: {g.kind} {g.where} {g.item} {g.amount} {g.rate}")
    return tuple(out)


def ground_rows(paste, catalog) -> tuple:
    """The ``ground`` rows of a paste (O2): each resource pasted, its cells, and on what."""
    pasted = {}
    for res, _x, _y, amount in paste.ground:
        n, amounts = pasted.get(res, (0, set()))
        pasted[res] = (n + 1, amounts | {amount})
    drills = {}
    for key, th in paste.things.items():
        if catalog.kind(th.name) == "mining-drill":
            r = th.attrs.get("resource") or "?"
            drills[r] = drills.get(r, 0) + 1
    out = []
    for res, (n, amounts) in sorted(pasted.items()):
        d = drills.get(res, 0) if paste.ground_from == "stand-in" else sum(drills.values())
        out.append(Generated("ground", f"{paste.ground_from}"
                             + (f", under {d} drill{'' if d == 1 else 's'}" if d else ""),
                             res, float(n), float(max(amounts))))
    return tuple(out)


class Thing(NamedTuple):
    """An entity of a paste as it stands in the world: its layout key, the prototype pasted
    (the stand-in's, for a logistic chest), its origin cell on world cells, its direction and its
    attributes."""
    key: str
    name: str
    cell: tuple
    d: int | None
    attrs: dict


@dataclass
class Connection:
    """One connection of a paste: a port of the design in one role, resolved to what stands
    for it in the game (the module docstring). A pair port with an item on each lane is two
    connections (``<port>.L`` and ``<port>.R``), ``parent`` naming the port."""
    name: str
    port: str
    role: str
    kind: str                         # "chest" | "machine" | "end" | "fluid" | "none"
    items: tuple = ()
    nets: tuple = ()
    key: str = ""                     # the layout entity (a holder), or the port's
    entity: str = ""                  # its prototype
    stand: str = ""                   # what stands in the game for it
    why: str = ""                     # why it is not supplied or sunk (kind "none")
    internal: bool = False            # a "none" that is no fault: not an end of the design
    parent: str = ""
    lane: str | None = None           # "L" | "R": the one lane a stand-in feeds
    plan: dict | None = None          # the stand-in's cells and Units (an end)
    tiles: tuple = ()                 # cells a stand-in needs
    tile: tuple = (0, 0)              # a fluid end: its outside cell
    out: tuple = (0, 0)               # a fluid end: the step outward
    # set by supply / sink
    mode: str | None = None           # top|meter|drain|cap|intermittent|machine-in|machine-out
    figure: float | None = None       # the meter rate or the cap
    unit: S.Unit | None = None        # the counted container or machine
    item: str | None = None
    supply_items: list = field(default_factory=list)
    intermittent: bool = False
    ask: float | None = None
    pad: float = 0
    # bookkeeping between boundaries
    allow: float = 0.0
    post: dict = field(default_factory=dict)
    acc: dict = field(default_factory=dict)
    seen: set = field(default_factory=set)
    pf: int | None = None
    cyc: float = 0.0
    # a connection of a sushi net (N7, N10): supplied at SUSHI_TRICKLE, read as arrived or not
    sushi: bool = False
    inp: dict = field(default_factory=dict)     # a machine's input slots at the last boundary
    inp0: dict = field(default_factory=dict)    # ... at the window's start
    gen: dict = field(default_factory=dict)     # a machine: items put in freely this window


@dataclass
class Paste:
    """A layout pasted in the oracle: its entities on world cells, the box it occupies (grown by
    2), the paste's counts and its connections."""
    id: int
    name: str
    at: tuple                         # (x, y, rot)
    box: tuple
    layout: object                    # the layout on world cells
    things: dict                      # key -> Thing
    tile: dict                        # world cell -> Thing
    built: int
    revived: int
    dark: int = 0
    power: dict = field(default_factory=dict)
    original: dict = field(default_factory=dict)      # key -> (name, attrs) of a swapped chest
    transform: Transform = Transform()
    connections: dict = field(default_factory=dict)   # name -> Connection
    by_port: dict = field(default_factory=dict)       # (port, role) -> [Connection]
    roles: dict = field(default_factory=dict)         # holder key -> {role}
    findings: tuple = ()
    resolved: object = None           # (design, table) the connections were found for
    repower: bool = False
    ground: tuple = ()                # the resources pasted: ((resource, x, y, amount), ...)
    ground_from: str = ""             # "stand-in" (no terrain: each drill on its own) or "terrain"


# -- helpers ---------------------------------------------------------------------------------------

def carry(allow: float, used: float) -> float:
    """A meter's or cap's allowance after a service that used ``used`` of ``allow``: at most one
    unit carried to the next, and a float residue (a fluid's 1e-8 units) is nothing."""
    # TEST: O2 carry(1.7, 1.7 - 4.86e-08) is 0, not a residue
    x = min(allow - used, 1.0)
    return 0.0 if abs(x) < 1e-6 else x


#: chunks of its meter a metered fluid stand-in may hold above what the design's own pipes in its
#: segment hold, plus METER_HOLD_UNITS (a machine draws by the batch). Before, its storage tank
#: (25000 units) filled while the design could not yet draw, and the design drew it down later
#: above the meter: chain-rfchain acid_in read 25.44 of 23.24/s (oracle pass 15, C5).
METER_HOLD_CHUNKS = 2
METER_HOLD_UNITS = 20.0


def meter_hold(figure, chunk=CHUNK) -> float:
    """How much a metered fluid stand-in holds at most above the design's own pipes (O2)."""
    # TEST: O2 a metered fluid driver's stand-in holds at most two chunks of its meter
    return float(figure or 0.0) * chunk / 60.0 * METER_HOLD_CHUNKS + METER_HOLD_UNITS


def fluid_amount(allow: float) -> float:
    """What a fluid meter or cap is told it may move at a service: its allowance, or 0 below
    ``standin.FLUID_FLOOR`` (the game refuses an amount that is not positive; the residue stays
    in the allowance and is moved once it grows)."""
    return float(allow) if allow >= S.FLUID_FLOOR else 0.0


def pool(fn, items, n=4):
    """Run ``fn(item)`` for every item, ``n`` at a time, each in its own thread; -> the results
    in ``items``' order, an item whose call raised giving the exception instead (one failure
    never stops the rest). ``fn`` opens its own ``Oracle`` (its own temp folder, ports, game
    process, RCON connection): oracles share nothing but the read-only catalog, and each kills
    only its own game."""
    from concurrent.futures import ThreadPoolExecutor

    def safe(item):
        try:
            return fn(item)
        except BaseException as exc:            # noqa: BLE001 - returned, not lost
            return exc
    with ThreadPoolExecutor(max_workers=max(1, int(n)), thread_name_prefix="oracle") as ex:
        return list(ex.map(safe, items))


def adopt(design, layout):
    """``layout`` in the design's own coordinate system. A layout read from a file has a node of
    its own, in no hierarchy with the design's; its cells are the design's (the file's origin is
    the design's origin), so its entities move over unchanged. A layout already in the design's
    hierarchy is returned as it is."""
    if layout.node is not None and layout.node.root is design.root.root:
        return layout
    from ..layout import ops
    from ..layout.record import Layout
    return ops.place_into(Layout(name=layout.name, node=design.root), layout, 0, 0)


def top_ports(design) -> frozenset:
    """The ports the design's top level names in a net of its own (scope ``""``): the ends of
    the design. Every other port is a place two of the design's own parts meet, or a loose end a
    module leaves unwritten (M22); the oracle puts no supply or sink there (O2)."""
    got = design.__dict__.get("_oracle_top")
    if got is None:
        got = frozenset(c.port for n in design.nets.values() if n.scope == ""
                        for c in n.connections)
        try:
            object.__setattr__(design, "_oracle_top", got)
        except (AttributeError, TypeError):
            pass
    return got


#: cells beyond a layout's box whose terrain resources are pasted (a drill mines past its edge)
GROUND_MARGIN = 5


def ground(things, catalog, terrain, transform, area, name="") -> list:
    """The resources a paste stands on, as ``(resource, x, y, amount)`` rows on world cells.

    With a ``terrain`` (in the layout's own cells): every resource cell of it within
    ``GROUND_MARGIN`` of the paste's ``area``. With none: the ground is a stand-in, as much
    outside the design as a source chest is (O2): each mining drill gets the resource its
    ``resource`` attribute names on every cell it occupies (a fluid resource, which a pumpjack
    reaches only at its centre, on that one cell). A drill with no ``resource``
    attribute and no terrain cannot be given ground: ``OracleError`` names it."""
    # TEST: O2 a layout with drills and no terrain pastes, each drill on its own resource
    # TEST: O2 with a terrain only its resources are pasted, none under a drill it leaves bare
    rows = {}
    if terrain is not None:
        x0, y0 = area[0] - GROUND_MARGIN, area[1] - GROUND_MARGIN
        x1, y1 = area[2] + GROUND_MARGIN, area[3] + GROUND_MARGIN
        for res, cells in sorted(terrain.resources.items()):
            for c, amount in cells.items():
                wx, wy = transform.cell(*c)
                if x0 <= wx <= x1 and y0 <= wy <= y1:
                    rows[(wx, wy)] = (res, wx, wy, int(amount))
        return [rows[c] for c in sorted(rows)]
    from ..facts.catalog import MINING_TIME
    missing = []
    for key, th in sorted(things.items()):
        if catalog.kind(th.name) != "mining-drill":
            continue
        res = th.attrs.get("resource")
        if not res:
            missing.append(key)
            continue
        if res in MINING_TIME:
            cells = catalog.cells(th.name, th.cell, th.d)
        else:                                   # a fluid resource: one entity at the centre
            gx, gy = catalog.centre_of(th.name, th.cell, th.d)
            cells = {(math.floor(gx), math.floor(gy))}
        for c in cells:
            rows[c] = (str(res), c[0], c[1], S.STANDIN_AMOUNT)
    if missing:
        raise OracleError(f"{name}: {len(missing)} mining drills name no resource and no terrain "
                          f"was given, so they have no ground ({', '.join(missing[:5])}): give "
                          "the drills a resource attribute or the test a terrain")
    return [rows[c] for c in sorted(rows)]


def _install_dir(exe):
    return os.path.dirname(os.path.dirname(os.path.dirname(exe)))


def _counts(v):
    """get_contents() as {item: count}: 2.x gives [{name, count, quality}]. A fluid's amount
    (a float) stays a float."""
    out = {}
    if isinstance(v, dict):
        for k, n in v.items():
            out[k] = out.get(k, 0) + (n if isinstance(n, float) and n != int(n) else int(n))
    elif isinstance(v, list):
        for x in v:
            out[x["name"]] = out.get(x["name"], 0) + int(x["count"])
    return out


def _add(c, s, k=1):
    return (c[0] + s[0] * k, c[1] + s[1] * k)


# -- the oracle ------------------------------------------------------------------------------------
def stated_research(research=None):
    """``research`` as given, or with None the research of the force the compile stated (F2, C5):
    the oracle never assumes one, so with none stated this stops with ``fk.force.NoForce``."""
    if research is not None:
        return research
    from .. import force as _force
    f = _force.stated()
    if f is None:
        _force.hands()                                  # raises NoForce, listing the options
    return f.research


class Oracle:
    """A private game for one test. A context manager: the game is started on entry and destroyed
    on exit (O1).

    ``factorio``: the game's executable (default: env ``FK_FACTORIO``). ``port``: the RCON port
    (default: a free one). ``research``: ``none`` (every recipe enabled, hands 1), ``all``, or
    technology names (a list or ``a,b``), each researched with its prerequisites; None (the
    default): the force the compile stated (``fk.force.force``), and an error when it stated none;
    ``hands=(hand, bulk_hand)`` and ``belt_stack=N`` set the force's inserter hand, bulk hand and
    belt stack directly, after any research. ``mods``: the built-in mods on besides base (None:
    every one the install has). ``chunk``: ticks between the oracle's services."""

    def __init__(self, *, factorio=None, port=None, name="oracle", research=None, mods=None,
                 chunk=CHUNK, boot_s=90, hands=None, belt_stack=None, catalog=None):
        research = stated_research(research)            # F2: the compile's force, never assumed
        if isinstance(research, str) and research not in ("none", "all"):
            research = tuple(t for t in research.split(",") if t)
        if not isinstance(research, str):
            research = tuple(research)
            if not research:
                research = "none"
        if hands is not None and (len(hands) != 2 or min(int(h) for h in hands) < 1):
            raise Misuse(f"hands={hands!r}: (hand, bulk hand), each at least 1")
        if belt_stack is not None and int(belt_stack) < 1:
            raise Misuse(f"belt_stack={belt_stack!r}: at least 1")
        self.exe = server.default_factorio(factorio) or ""
        self.port = port
        self.name, self.research, self.chunk, self.boot_s = name, research, int(chunk), boot_s
        self.set_hands = tuple(int(h) for h in hands) if hands is not None else None
        self.set_belt_stack = int(belt_stack) if belt_stack is not None else None
        self._mods = mods
        self.mods = ()
        self.dir = None
        self.proc = None
        self.server = None
        self.rcon = None
        self.game = None                  # the fk.game.Game on this oracle (reading)
        self.version = ""
        self.versions = ""
        self.hands = None
        self.pastes = []
        self._cat = catalog
        self._dirty = False
        self._window = 0                  # ticks advanced since the window opened
        self.boot_seconds = None

    # -- O1: start and destroy --------------------------------------------------------------------
    def _server(self):
        """The private server this oracle starts: its own folder under ``.game`` (the shared
        launcher, ``fk.game.server``)."""
        base = server.game_root()
        os.makedirs(base, exist_ok=True)
        self.dir = tempfile.mkdtemp(prefix=f"oracle-{re.sub(r'[^A-Za-z0-9_-]', '_', self.name)}-",
                                    dir=base)
        return server.Server(
            self.dir, name="fk oracle", description="private test game", exe=self.exe,
            mods=self.mods, scenario_dir=os.path.join(HERE, "scenario", SCENARIO),
            scenario=SCENARIO, keep_password=False,
            map_gen={"seed": 1, "width": 64, "height": 64, "peaceful_mode": True,
                     "no_enemies_mode": True, "starting_area": 1,
                     "autoplace_controls": {"enemy-base": {"frequency": 0, "size": 0}}})

    def __enter__(self):
        if not self.exe or not os.path.exists(self.exe):
            raise OracleError("no game to start: pass factorio= or set FK_FACTORIO to the game's "
                              f"executable (got {self.exe!r})")
        data = os.path.join(_install_dir(self.exe), "data")
        self.mods = tuple(sorted(m for m in (BUILTIN if self._mods is None else self._mods)
                                 if os.path.isdir(os.path.join(data, m))))
        return self._enter()

    def _enter(self):
        from ..game.game import Game
        t0 = time.time()
        self.server = self._server()
        try:
            self.rcon = self.server.start(scenario=SCENARIO, boot_s=self.boot_s,
                                          rcon_timeout=5.0)
            self.proc = self.server.proc
            self.game = Game(self.rcon, self.dir, surface=SURFACE, force=FORCE)
            self.game.kind = "oracle"
            self._setup()
        except server.ServerError as exc:
            self.destroy()
            raise OracleError(str(exc)) from None
        except BaseException:
            self.destroy()
            raise
        self.boot_seconds = time.time() - t0
        return self

    def _log_tail(self):
        return self.server.log_tail() if self.server else "(no log)"

    def _setup(self):
        got = json.loads(self._send(f"""
game.tick_paused = true
local f = game.forces['{FORCE}']
{"f.research_all_technologies()" if self.research == "all" else ""}
{S.lua_research_named(self.research) if not isinstance(self.research, str) else ""}
{f"f.inserter_stack_size_bonus = {self.set_hands[0] - 1} f.bulk_inserter_capacity_bonus = {self.set_hands[1] - 1}" if self.set_hands else ""}
{f"f.belt_stack_size_bonus = {self.set_belt_stack - 1}" if self.set_belt_stack else ""}
local s = game.get_surface('{SURFACE}')
rcon.print(helpers.table_to_json({{mods = script.active_mods, hand = f.inserter_stack_size_bonus,
  bulk = f.bulk_inserter_capacity_bonus, belt = f.belt_stack_size_bonus, surface = s ~= nil,
  lab = s and s.generate_with_lab_tiles, unknown = fk_unknown}}))
"""))
        if not got.get("surface"):
            raise OracleError("the scenario made no 'oracle' surface")
        mods = got["mods"]
        self.version = mods.get("base", "")
        self.versions = " ".join(f"{m}={v}" for m, v in sorted(mods.items()))
        self.hands = {"hand": 1 + int(got["hand"]), "bulk_hand": 1 + int(got["bulk"]),
                      "belt_stack": 1 + int(got["belt"])}
        if got.get("unknown"):
            raise OracleError(f"research: no technology {', '.join(got['unknown'])}")
        # the game ran a few ticks before the first call paused it, as many as the boot took:
        # every oracle starts its work at the same tick, so absolute ticks match between runs
        now = self.tick()
        if now > START_TICK:
            raise OracleError(f"the game was at tick {now} before it was paused (> {START_TICK})")
        self._run(START_TICK - now, now)

    def destroy(self):
        """Stop the game and delete everything it wrote (O1)."""
        if self.server is not None:
            self.server.stop()
            self.server = None
        self.rcon = None
        self.proc = None
        if self.dir:
            for _ in range(40):                   # Windows keeps the files a moment after exit
                shutil.rmtree(self.dir, ignore_errors=True)
                if not os.path.exists(self.dir):
                    break
                time.sleep(0.25)
            self.dir = None

    def __exit__(self, *exc):
        self.destroy()
        return False

    # -- the game link (private: a script never sends Lua, O3) ------------------------------------
    def _send(self, body: str) -> str:
        if self.rcon is None:
            raise OracleError("the oracle is not running (use it in a with block)")
        reply = self.rcon.lua(S.assert_safe(body))
        if "Cannot execute command" in reply or reply.startswith("Error"):
            raise OracleError("the game refused a call: " + reply.strip()[:500])
        return reply.strip()

    @property
    def catalog(self):
        if self._cat is None:
            from ..facts import catalog as _catalog
            self._cat = _catalog.Catalog.load()
        return self._cat

    def tick(self) -> int:
        return int(self._send("rcon.print(game.tick)"))

    # -- O3: paste --------------------------------------------------------------------------------
    def paste(self, layout, x: int = 0, y: int = 0, rot: int = 0, *, design=None, table=None,
              terrain=None, logistic=False):
        """Paste a layout, built and powered: its origin on cell ``(x, y)``, turned ``rot``
        quarter turns. Logistic chests stand as steel chests (a bare world has no robots), or as they are with ``logistic``.
        ``design`` and ``table`` (an ``AskTable``), when given, name the connections the power
        keeps clear of. ``terrain`` (an ``fk.terrain.Terrain`` in the layout's cells) gives the
        ground: its resources around the layout are pasted first; with none, each mining drill
        stands on its own stand-in resource (``ground``). -> a ``Paste``. Raises ``OracleError``
        when an entity could not be built."""
        from ..layout import blueprint
        if design is not None:
            layout = adopt(design, layout)
        cat = self.catalog
        t = Transform(x, y, rot)
        things, ents, original = {}, [], {}
        for key, e in sorted(layout.entities.items()):
            cx, cy = layout.xy(e)
            d = layout.dir(e)
            wx, wy = t.cell(cx, cy)
            wd = None if d is None else t.dir(d)
            name, attrs = e.name, dict(e.attrs)
            if name in LOGISTIC_CHESTS and not logistic:
                original[key] = (name, dict(attrs))
                name, attrs = "steel-chest", {}
            things[key] = Thing(key, name, (wx, wy), wd, attrs)
            ents.append(layout.entity(key, name, wx, wy, wd, attrs))
        if not things:
            raise OracleError(f"{layout.name}: the layout has no entity")
        world = layout.with_entities(add=ents)
        extent = world.box(cat)
        area = (extent[0] - 2, extent[1] - 2, extent[2] + 2, extent[3] + 2)
        self._send(S.lua_generate((area[0] - 64, area[1] - 64, area[2] + 64, area[3] + 64)))
        pasted = ground(things, cat, terrain, t, area, layout.name)
        self._paste_ground(pasted)
        bp = blueprint.to_blueprint(world, cat)
        built = self._send(S.lua_paste(blueprint.encode(bp), S.anchor(extent)))
        if not built.isdigit():
            raise OracleError(f"{layout.name}: the paste failed: {built}")
        rev = self._send(S.lua_revive(area)).split()
        revived, failed = int(rev[0]), int(rev[1])
        if failed or int(built) != len(things) or revived != len(things):
            raise OracleError(f"{layout.name}: {len(things)} entities, the paste made {built} "
                              f"ghosts, {revived} revived, {failed} could not be built")
        self._send(S.lua_modules(area))
        tile = {}
        for th in things.values():
            for c in cat.cells(th.name, th.cell, th.d):
                tile[c] = th
        p = Paste(id=len(self.pastes),
                      name=layout.name or f"paste{len(self.pastes)}",
                      at=(x, y, rot), box=area, layout=world, things=things, tile=tile,
                      built=int(built), revived=revived, original=original, transform=t,
                      ground=tuple(pasted),
                      ground_from="terrain" if terrain is not None else "stand-in")
        self.pastes.append(p)
        if design is not None and table is not None:
            self._connections(p, design, table)
        self._power(p)
        self._dirty = True
        return p

    def trains(self) -> tuple:
        """What each train does now, a line each."""
        from ..planner.play import LIBRARY_DIR, lua_args
        with open(os.path.join(LIBRARY_DIR, "train.lua"), encoding="utf-8") as f:
            got = json.loads(self._send(lua_args(["list", f"force={FORCE}"]) + "\n" + f.read()))
        return tuple(f"train {t['cars']}: {t['state']}" + (f" at {t['at']}" if t.get("at") else "")
                     + (f", next {t['next']}" if t.get("next") else "") + ", holds "
                     + (", ".join(f"{k} {v}" for k, v in sorted((t.get("cargo") or {}).items())) or "nothing")
                     for t in got["trains"] or ())

    def train(self, words: str) -> dict:
        """A train on the last paste, whole and fuelled, as robots would have built it (O9): ``words`` are those of a `put`
        of the library's train.lua. -> what it answers."""
        from ..planner.play import LIBRARY_DIR, lua_args
        with open(os.path.join(LIBRARY_DIR, "train.lua"), encoding="utf-8") as f:
            put = lua_args(["put", *words.split(), f"force={FORCE}"]) + "\n" + f.read()
        got = json.loads(self._send(put))
        if not got.get("ok"):
            raise Misuse(f"trains: {words}: {got.get('why')}", advice="at=STOP to=STOP:full,STOP:empty cars=LCL fuel=coal:40")
        bad = self._send(S.lua_revive_trains())
        if bad != "0":
            raise OracleError(f"a train could not be built at {got['at']}: {bad} carriages left")
        return got

    def force_line(self) -> str:
        """Which force a measurement ran with: its research and what that gives the hands."""
        r = self.research if isinstance(self.research, str) else ",".join(self.research)
        h = self.hands or {}
        return (f"force: research {r}; inserter hand {h.get('hand')}, bulk hand "
                f"{h.get('bulk_hand')}, belt stack {h.get('belt_stack')}")

    def research_for(self, packs) -> str:
        """Start a research that takes exactly ``packs`` (or the fewest more), so labs fed them
        consume: a lab has no recipe and stands still with no research running. Its
        prerequisites are marked done first. -> the technology's name ('' when none takes them)."""
        if not packs:
            return ""
        got = self._send(S.lua_research_for(sorted(packs)))
        return "" if got == "-" else got

    def consumed(self, items) -> dict:
        """{item: count} the force has consumed of each of ``items`` so far (its production
        statistics): what labs use, which no recipe counts."""
        if not items:
            return {}
        got = json.loads(self._send(S.lua_consumed(sorted(items))))
        return {k: float(v) for k, v in got.items()} if isinstance(got, dict) else {}

    def _paste_ground(self, rows):
        for i in range(0, len(rows), 150):
            got = self._send(S.lua_ground(rows[i:i + 150])).split()
            if len(got) != 2 or got[1] != "0":
                bad = sorted({r[0] for r in rows[i:i + 150]})
                raise OracleError(f"the ground could not be pasted ({' '.join(got)}): is each of "
                                  f"{', '.join(bad)} a resource of the game?")

    # -- the connections of a paste -----------------------------------------------------------
    def _paste(self, paste, design, table) -> Paste:
        if paste is None:
            if not self.pastes:
                raise Misuse("nothing is pasted: paste a layout first")
            paste = self.pastes[-1]
        if (paste.resolved is None or paste.resolved[0] is not design
                or paste.resolved[1] is not table):
            self._connections(paste, design, table)
        return paste

    def _connections(self, p, design, table):
        """Resolve every row of ``table`` against what stands in ``p`` (the module docstring)."""
        cat = self.catalog
        node = p.layout.node or design.root
        by_port = {}
        for r in table.rows:
            by_port.setdefault((r.port, r.role), []).append(r)
        p.connections, p.by_port, p.roles = {}, {}, {}
        found = []
        resolved = {}
        for (port, role), rows in sorted(by_port.items()):
            nets = tuple(dict.fromkeys(r.net for r in rows))
            conns = self._resolve_port(p, design, node, port, role, rows, nets)
            resolved[(port, role)] = conns
            for c in conns:
                if c.kind in ("chest", "machine"):
                    p.roles.setdefault(c.key, set()).add(role)
        for (port, role), conns in resolved.items():
            p.by_port[(port, role)] = conns
            for c in conns:
                p.connections[c.name if c.name not in p.connections else f"{c.name}:{role}"] = c
        # holders must stand in the game
        need = [c for c in p.connections.values() if c.kind in ("chest", "machine")]
        if need:
            units = json.loads(self._send(S.lua_units(cat, [c.unit for c in need])) or "[]")
            for c, u in zip(need, units):
                if not u:
                    c.kind, c.why = "none", f"no {c.stand} stands at {c.unit.cell}"
        for c in p.connections.values():
            if c.kind == "none" and not c.internal:
                found.append(Finding("unmeasured", c.port, f"{c.port} ({c.role}) is not supplied "
                                     f"or sunk in the oracle: {c.why}"))
        p.findings = tuple(found)
        p.resolved = (design, table)
        p.repower = True

    def _resolve_port(self, p, design, node, port, role, rows, nets):
        """The connection or connections of one port in one role."""
        cat = self.catalog
        pd = design.ports.get(port)
        items = tuple(dict.fromkeys(it for r in rows for it in r.items))
        if not items and pd is not None:
            items = tuple(dict.fromkeys(
                it for lane in pd.items
                for it in (lane if isinstance(lane, (tuple, list)) else (lane,))))

        top = port in top_ports(design)

        def none(why, internal=None):
            return [Connection(port, port, role, "none", items=items, nets=nets, why=why,
                               internal=(not top) if internal is None else internal)]
        if pd is None:
            return none("the design has no such port")
        if pd.kind not in (EDGE, CELL):
            return none(f"a {pd.kind} port is not a connection of items")
        v = design.resolved(port)
        if v is None:
            return none("an unpinned edge port has no edge yet")
        v = v.in_(node)
        t = p.transform
        if pd.kind == CELL:
            cells = {t.cell(x, y) for x, y in v.cells(node)}
            th = self._holder(p, pd, cells)
            if th is None:
                return none("no chest or crafting machine stands on its cells")
            return [self._holder_connection(p, th, port, role, items, nets)]
        (ex, ey), side = v.at(node)
        cell, side = t.edge(((ex, ey), side))
        out = side_step(side)
        a = _add(cell, out)
        if a in p.tile:
            th = self._holder(p, pd, {cell})
            if th is None:
                return none("a route is built on its outside cell: it joins two parts of the "
                            "design, and no chest or machine stands at it", internal=True)
            return [self._holder_connection(p, th, port, role, items, nets)]
        if cell not in p.tile:
            return none("nothing stands at the port's edge cell")
        if not top:
            return none("no net of the design's top level names it: not an end")
        if pd.instance:
            return none("nothing is built outside it: the design's own parts are not joined "
                        "there (a route is missing)", internal=False)
        if not items:
            return none("no item is known for it")
        if pd.fluid:
            return [self._fluid_end(p, port, role, items, nets, cell, out)]
        lanes = [(None, items)]
        if role == DRIVER:
            groups = [tuple(g) for g in pd.items if isinstance(g, (tuple, list))]
            if len(groups) == 2 and groups[0] and groups[1]:
                lanes = [("L", groups[0]), ("R", groups[1])]
            elif pd.lane in ("L", "R"):
                lanes = [(pd.lane, items)]
        conns = []
        for lane, litems in lanes:
            try:
                plan = S.end_plan(cat, cell, side, role, lane)
            except ValueError as exc:
                return none(str(exc))
            if any(c in p.tile for c in plan["tiles"]):
                return none("the cells its stand-in needs are taken")
            pair = len(lanes) > 1
            conns.append(Connection(f"{port}.{lane}" if pair else port, port, role, "end",
                                    items=tuple(litems), nets=nets, key=port, plan=plan,
                                    tiles=tuple(plan["tiles"]), parent=port if pair else "",
                                    lane=lane))
        return conns

    def _holder(self, p, pd, cells):
        """The chest or crafting machine a port is: the entity it names as ``machine``, else the
        first entity on its cells."""
        cat = self.catalog
        th = p.things.get(pd.machine) if getattr(pd, "machine", None) else None
        if th is None:
            for c in sorted(cells):
                cand = p.tile.get(c)
                if cand is not None:
                    th = cand
                    break
        if th is not None and cat.kind(th.name) in CHEST_TYPES | MACHINE_TYPES:
            return th
        return None

    def _holder_connection(self, p, th, port, role, items, nets):
        kind = "chest" if self.catalog.kind(th.name) in CHEST_TYPES else "machine"
        name, attrs = p.original.get(th.key, (th.name, th.attrs))
        if not items:
            listed = [i for i in str(attrs.get("item") or "").split(",") if i]
            req = self._requested(attrs)
            items = tuple(listed or ([req] if req else []))
        return Connection(port, port, role, kind, items=tuple(items), nets=nets, key=th.key,
                          entity=name, stand=th.name, unit=S.Unit(th.name, tuple(th.cell), th.d))

    def _fluid_end(self, p, port, role, items, nets, cell, out):
        a = _add(cell, out)
        room = [_add(a, (dx, dy)) for dx in range(-3, 4) for dy in range(-3, 4)
                if dx * out[0] + dy * out[1] >= 0]
        tiles = [a] + [c for c in room if c != a and c not in p.tile]
        return Connection(port, port, role, "fluid", items=tuple(items), nets=nets, key=port,
                          entity="pipe", tile=a, out=out, tiles=tuple(tiles))

    @staticmethod
    def _requested(attrs):
        """The first item a (swapped) requester chest's request filters name."""
        try:
            cfg = json.loads(attrs.get("request_filters") or "{}")
        except (ValueError, TypeError):
            return None
        for sec in (cfg or {}).get("sections") or []:
            for fl in sec.get("filters") or []:
                if fl.get("name"):
                    return fl["name"]
        return None

    # -- stand-ins --------------------------------------------------------------------------------
    def _stand_end(self, p, c):
        """The steel chest and loader (or the lane's belt and in-line chest) of an end. -> the
        chest's Unit."""
        cat = self.catalog
        plan = c.plan
        if plan["belt"] is None:
            got = self._send(S.lua_stand_chest_loader(cat, plan["chest"], plan["loader"],
                                                      plan["ltype"]))
            parts = got.split()
            if len(parts) != 3 or not parts[0].isdigit():
                raise OracleError(f"{c.name}: could not stand its feed: {got}")
            if parts[2] != parts[0]:
                raise OracleError(f"{c.name}: the loader ({parts[1]}) is not on its chest "
                                  f"(container {parts[2]}, chest {parts[0]})")
            c.stand = f"{parts[1]} + steel-chest"
        else:
            items = list(c.supply_items or c.items)
            got = self._send(S.lua_stand_lane(cat, plan["belt"], plan["chest"], plan["line"],
                                              items))
            if got != "ok":
                raise OracleError(f"{c.name}: could not stand its lane feed: {got}")
            c.stand = f"steel-chest in line, fed onto the {'left' if plan['line'] == 1 else 'right'} lane"
        p.repower = True
        return plan["chest"]

    def _stand_fluid(self, p, c):
        """A pipe on the port's outside cell and a storage tank joined to it (the first spot near
        it, outward, where the tank joins the pipe's fluid segment and merges no other): the
        segment is the connection's counted store. -> the pipe's Unit."""
        cat = self.catalog
        ox, oy = c.tile
        pipe = S.Unit("pipe", (ox, oy))
        out = c.out
        cands = sorted({(ox + dx, oy + dy) for dx in range(-3, 4) for dy in range(-3, 4)
                        if (dx * out[0] + dy * out[1]) >= 2},
                       key=lambda q: (abs(q[0] - ox) + abs(q[1] - oy), q))
        spots = ", ".join(S.pos(cat, S.Unit("storage-tank", q)) for q in cands)
        px, py = S.game_pos(cat, pipe.name, pipe.cell)
        got = self._send(S.LUA_FLUID_STAND.replace("__X__", str(px))
                         .replace("__Y__", str(py)).replace("__SPOTS__", spots))
        if not got.startswith("ok"):
            raise OracleError(f"{c.name}: could not stand its fluid store: {got}")
        tx, ty = (float(v) for v in got.split()[1].split(","))
        tcell = boundary.from_game(tx, ty, cat.size("storage-tank"))
        c.stand = f"pipe + storage-tank {tcell[0]},{tcell[1]}"
        p.repower = True
        return pipe

    def _power(self, p):
        reserved = sorted({t for c in p.connections.values() for t in c.tiles})
        x0, y0, x1, y1 = p.box
        got = json.loads(self._send(S.lua_power((x0 - 4, y0 - 4, x1 + 4, y1 + 4), reserved)))
        if int(got.get("dark", 0)):
            # no room for a substation near them: the surface's own network powers what no
            # pole reaches (O2: the oracle's power is free)
            more = json.loads(self._send(S.lua_global_power((x0 - 4, y0 - 4, x1 + 4, y1 + 4))))
            got["global"] = int(got.get("dark", 0)) - int(more.get("dark", 0))
            got["dark"], got["darks"] = more.get("dark", 0), more.get("darks", [])
        p.power = got
        p.dark = int(got.get("dark", 0))
        p.repower = False
        return got

    @staticmethod
    def power_line(p) -> str:
        """What the oracle added to power a paste (O2: free power)."""
        g = p.power or {}
        return (f"power: {g.get('eei', 0)} energy interfaces on the layout's own pole networks, "
                f"{g.get('subs', 0)} substations with one each, {g.get('global', 0)} entities on "
                f"the surface's own network" + (f"; {p.dark} still dark" if p.dark else ""))

    # -- O3: supply and sink ----------------------------------------------------------------------
    def _lookup(self, p, port, role):
        conns = p.by_port.get((port, role))
        if not conns:
            roles = sorted(r for (q, r) in p.by_port if q == port)
            if roles:
                raise Misuse(f"{port} is a {'/'.join(roles)} connection, not a {role}")
            raise Misuse(f"{p.name}: no connection {port!r}; connections: "
                         f"{', '.join(sorted({q for q, _r in p.by_port}))}")
        return conns

    @staticmethod
    def _row(table, port, role):
        return next((r for r in table.rows if r.port == port and r.role == role), None)

    def supply(self, design, table, port: str, rate: float | None = None, *, paste=None,
               item: str | None = None):
        """Supply a driver at its written rate, or freely where it has none (O2). ``rate``
        overrides the written one; ``item`` names what to supply where the design does not.
        A metered supply of several items shares its rate between them."""
        p = self._paste(paste, design, table)
        conns = self._lookup(p, port, DRIVER)
        row = self._row(table, port, DRIVER)
        if rate is None and row is not None and row.net in sushi_nets(design, table):
            # N10: a sushi net's rates are not asked: a trickle of each item (SUSHI_TRICKLE)
            # TEST: N10 a sushi driver is metered at SUSHI_TRICKLE of each of its items
            for c in conns:
                c.sushi = True
                k = 1 if item else max(1, len(c.items))
                self._supply(p, c, SUSHI_TRICKLE * k, item)
            return
        if rate is None and row is not None:
            pd = design.ports.get(port)
            if row.source == WRITTEN or (row.source == PORT and pd is not None
                                         and pd.rate_written):
                rate = row.figure
        for c in conns:
            self._supply(p, c, None if rate is None else rate / len(conns), item)

    def _supply(self, p, c, rate, item):
        if c.kind == "none":
            raise OracleError(f"{c.port}: not supplied: {c.why}")
        if c.kind == "machine":
            if CONSUMER in p.roles.get(c.key, ()):
                return                      # fed by its own route: nothing to supply
            c.mode = "machine-in"
            self._dirty = True
            return
        c.supply_items = [item] if item else list(c.items)
        if not c.supply_items:
            raise OracleError(f"{c.port}: no item to supply; pass item=")
        c.item = c.supply_items[0]
        if c.unit is None:
            c.unit = self._stand_fluid(p, c) if c.kind == "fluid" else self._stand_end(p, c)
        # a supply starts empty: a metered one must not hand out old stock
        self._send(f"local e = game.get_surface('{SURFACE}').find_entity({S.lua_q(c.unit.name)}, "
                   f"{S.pos(self.catalog, c.unit)}) "
                   + ("e.clear_fluid_segment_fluid(1) " if c.kind == "fluid" else
                      "e.get_inventory(defines.inventory.chest).clear() ") + "rcon.print(1)")
        c.mode = "top" if rate is None else "meter"
        c.figure = None if rate is None else float(rate)
        c.allow, c.post = 0.0, {}
        self._dirty = True

    def sink(self, design, table, port: str, rate: float | None = None, *, intermittent=None,
             paste=None, item: str | None = None):
        """A sink at a consumer that takes up to the connection's ask (O2): ``rate``, else the
        table's figure. An intermittent connection, or a figure of 0, takes only enough to show it
        is joined (``intermittent`` says so, or denies it)."""
        p = self._paste(paste, design, table)
        conns = self._lookup(p, port, CONSUMER)
        row = self._row(table, port, CONSUMER)
        if (rate is None and intermittent is None and row is not None
                and row.net in sushi_nets(design, table)):
            # N10: a sushi net's consumer is read as arrived or not; its chest or end is
            # emptied freely, so the oracle's sink is never what stops the belt
            # TEST: N10 a sushi consumer's chest is drained, not padded to one item
            for c in conns:
                c.sushi = True
                self._sink(p, c, math.inf, False, item)
            return
        cap = rate if rate is not None else (row.figure if row is not None else None)
        if intermittent is None:
            intermittent = (rate is None and row is not None
                            and (row.intermittent or not row.figure))
        for c in conns:
            self._sink(p, c, cap, bool(intermittent), item)

    def _sink(self, p, c, cap, intermittent, item):
        if c.kind == "none":
            raise OracleError(f"{c.port}: not sunk: {c.why}")
        if c.kind == "machine":
            if DRIVER in p.roles.get(c.key, ()):
                return                      # its output is its own route's
            c.mode = "machine-out"
            self._dirty = True
            return
        if cap is None and not intermittent:
            raise Misuse(f"{c.port}: give its rate or intermittent=True")
        cap_f = None if cap is None else float(cap)
        if intermittent:
            c.item = item or (list(c.items) or self._expected(p, c) or [None])[0]
            if c.item is None:
                raise OracleError(f"{c.port}: intermittent, and no known item to prove its "
                                  "connection with; pass item=")
        if c.unit is None:
            c.unit = self._stand_fluid(p, c) if c.kind == "fluid" else self._stand_end(p, c)
        if c.kind == "fluid":
            return self._sink_fluid(p, c, cap_f, intermittent, item)
        find = (f"local e = game.get_surface('{SURFACE}').find_entity({S.lua_q(c.unit.name)}, "
                f"{S.pos(self.catalog, c.unit)}) "
                "local inv = e.get_inventory(defines.inventory.chest) ")
        c.allow, c.post = 0.0, {}
        c.ask = None if cap_f is None or math.isinf(cap_f) else cap_f
        c.intermittent = intermittent
        if intermittent:
            c.mode, c.figure = "intermittent", None
            n = int(self._send(find + "inv.clear() inv.set_bar(2) local n = prototypes.item["
                               f"{S.lua_q(c.item)}].stack_size - 1 if n > 0 then "
                               f"inv.insert{{name = {S.lua_q(c.item)}, count = n}} end rcon.print(n)"))
            c.post = {c.item: n} if n else {}
        elif math.isinf(cap_f):
            c.mode, c.figure = "drain", None
            self._send(find + "inv.clear() inv.set_bar() rcon.print(1)")
        else:
            c.mode, c.figure = "cap", cap_f
            c.item = item or (list(c.items) or self._expected(p, c) or [None])[0]
            if c.item is None:
                raise OracleError(f"{c.port}: a capped sink pads its chest with its item, and "
                                  "none is known: supply its drivers first, or pass item=")
            # room for a few chunks' worth above a pad of the item, so a consumer the route
            # over-serves fills its buffer within the warm-up, not within the window
            room = math.ceil(cap_f * self.chunk / 60.0) + 2          # a count of items
            c.pad = int(self._send(find + "inv.clear() inv.set_bar(2) local n = 0 "
                                   f"n = math.max(0, prototypes.item[{S.lua_q(c.item)}].stack_size"
                                   f" - {room}) if n > 0 then inv.insert{{name = "
                                   f"{S.lua_q(c.item)}, count = n}} end rcon.print(n)"))
            c.post = {c.item: c.pad} if c.pad else {}
        self._dirty = True

    def _sink_fluid(self, p, c, cap, intermittent, item):
        """sink() at a fluid connection: the segment of its pipe and tank is the counted store; a
        cap keeps it full but for a few chunks' worth, intermittent but for one unit, take-all
        empties it at every boundary."""
        c.item = item or c.item or (c.items[0] if c.items else None)
        c.allow, c.post = 0.0, {}
        c.ask = None if cap is None or math.isinf(cap) else float(cap)
        c.intermittent = intermittent
        if intermittent:
            c.mode, c.figure, room = "intermittent", None, 1.0
        elif math.isinf(cap):
            c.mode, c.figure, room = "drain", None, None
        else:
            c.mode, c.figure = "cap", float(cap)
            # two chunks' allowance and two batches: a machine pushes fluid in batches
            room = c.figure * self.chunk / 60.0 * 2 + 20
        find = (f"local e = game.get_surface('{SURFACE}').find_entity('pipe', "
                f"{S.pos(self.catalog, c.unit)}) ")
        pad = float(self._send(
            find + "e.clear_fluid_segment_fluid(1) local n = 0 "
            + (f"n = math.max(0, e.get_fluid_segment_capacity(1) - {room}) if n > 0 then "
               f"n = e.add_fluid_segment_fluid(1, {{name = {S.lua_q(c.item)}, amount = n}}) end "
               if room is not None else "") + "rcon.print(n)"))
        c.pad = pad
        c.post = {c.item: pad} if pad else {}
        self._dirty = True

    def _expected(self, p, c):
        """The items a consumer should get: what the drivers on its nets carry."""
        got = set()
        for d in p.connections.values():
            if d.role == DRIVER and set(d.nets) & set(c.nets):
                got |= set(d.items) | ({d.item} if d.item else set())
        return sorted(got)

    # -- O4: time ---------------------------------------------------------------------------------
    def advance(self, ticks: int, *, warmup: bool = False):
        """Advance time by game ticks, exactly, servicing every supplied and sunk connection at
        each chunk boundary (O4). The ticks count in the window ``measured`` reports, unless
        ``warmup``: they are run and then forgotten. -> the tick the game stands at."""
        ticks = int(ticks)
        if ticks < 0:
            raise Misuse("ticks must be >= 0")
        for p in self.pastes:
            if p.repower:
                self._power(p)
            if p.dark:
                raise OracleError(f"{p.name}: {p.dark} powered entities have no power "
                                  f"({p.power.get('darks')})")
        now = self.tick()
        if self._dirty:
            self._service(0, now)
            self._dirty = False
        left = ticks
        while left > 0:
            n = min(self.chunk, left)
            self._run(n, now)
            now += n
            left -= n
            self._service(n, now)
        if warmup:
            self._open_window(now)
        else:
            self._window += ticks
        return now

    def _run(self, n, now):
        self._send(f"game.speed = {SPEED} game.ticks_to_run = {n} rcon.print(1)")
        want = now + n
        t0 = time.time()
        while True:
            t = int(self._send("rcon.print(game.tick)"))
            if t >= want:
                break
            if time.time() - t0 > 120:
                raise OracleError(f"the game did not reach tick {want} in 120 s (at {t})")
            time.sleep(0.002)
        if t != want:
            raise OracleError(f"the game ran past tick {want} to {t}")

    def _open_window(self, now=None):
        """Start counting: forget what was counted, and give each intermittent sink its room
        back."""
        now = self.tick() if now is None else now
        self._service(0, now, reset=True)
        self._dirty = False
        for p in self.pastes:
            for c in p.connections.values():
                c.acc, c.seen = {}, set()
                c.inp0 = dict(c.inp)
                c.gen = {}
        self._window = 0

    def _service(self, dt, now, reset=False):
        """Top up, meter, drain and read every served connection at tick ``now``, ``dt`` ticks
        after the last service."""
        conns = [c for p in self.pastes for c in p.connections.values()
                 if c.unit is not None and (c.mode or c.kind == "machine")]
        if not conns:
            return
        ops = []
        secs = dt / 60.0
        cat = self.catalog
        carried = {}                # a machine's key -> the items its routes bring, or None
        for e in conns:
            if e.kind == "machine" and e.role == CONSUMER:
                have = carried.get(e.key, ())
                carried[e.key] = None if (have is None or not e.items) else have + tuple(e.items)
        for e in conns:
            if e.kind == "machine":
                # a machine its routes feed gets the rest of its recipe freely: those
                # ingredients come from outside the design (robots, a hand), as a supply does (O2)
                keep = carried.get(e.key)
                top = "nil" if e.mode != "machine-out" or keep is None else S.lua_items(keep)
                ops.append(f"{{'k', {S.ref(cat, e.unit)}, {S.lua_q(e.mode or '')}, {top}}}")
            elif e.kind == "fluid":
                if e.mode in ("meter", "cap"):
                    e.allow += e.figure * secs
                pad = meter_hold(e.figure, self.chunk) if e.mode == "meter" else e.pad
                ops.append(f"{{'f', {S.ref(cat, e.unit)}, {S.lua_q(e.item)}, {S.lua_q(e.mode)}, "
                           f"{fluid_amount(e.allow)!r}, {pad!r}, {1 if reset else 0}}}")
            elif e.mode == "top":
                ops.append(f"{{'t', {S.ref(cat, e.unit)}, {S.lua_items(e.supply_items)}, -1}}")
            elif e.mode == "meter":
                e.allow += e.figure * secs
                ops.append(f"{{'t', {S.ref(cat, e.unit)}, {S.lua_items(e.supply_items)}, "
                           f"{int(e.allow)}}}")
            elif e.mode == "drain":
                ops.append(f"{{'d', {S.ref(cat, e.unit)}, -1, '', 0}}")
            elif e.mode == "cap":
                e.allow += e.figure * secs
                ops.append(f"{{'d', {S.ref(cat, e.unit)}, {int(e.allow)}, {S.lua_q(e.item or '')}, "
                           f"{e.pad}}}")
            elif e.mode == "intermittent":
                ops.append(f"{{'p', {S.ref(cat, e.unit)}, {S.lua_q(e.item)}, {1 if reset else 0}}}")
        got = json.loads(self._send(S.LUA_SERVICE.replace("__OPS__", ", ".join(ops))
                                    .replace("__TOP__", str(S.TOP_STACKS))))
        labs = [e for e, g in zip(conns, got) if isinstance(g, dict) and g.get("lab")
                and e.role == CONSUMER]
        if labs:
            # a lab's row is the force's consumption of its packs, shared by the labs fed them
            items = sorted({i for e in labs for i in e.items})
            now_used = self.consumed(items)
            last = getattr(self, "_used", None) or {}
            for e in labs:
                for i in e.items:
                    share = sum(1 for x in labs if i in x.items)
                    e.acc[i] = e.acc.get(i, 0.0) + (now_used.get(i, 0.0) - last.get(i, now_used.get(i, 0.0))) / share
                    if now_used.get(i, 0.0) > last.get(i, now_used.get(i, 0.0)):
                        e.seen.add(i)
            self._used = now_used
        for e, g in zip(conns, got):
            if not isinstance(g, dict):
                raise OracleError(f"{e.name}: its entity is gone")
            have = _counts(g.get("have"))
            if isinstance(g, dict) and g.get("lab"):
                continue
            if e.kind == "machine":
                # products_finished counts every finished set of products, the productivity
                # bonus's extra sets too; the cycles that took ingredients are (products_finished
                # + bonus_progress) / (1 + productivity): the bonus fills by the productivity at
                # each cycle
                pf = int(g["pf"])
                prod = float(g.get("prod") or 0.0)
                cyc = (pf + float(g.get("bp") or 0.0)) / (1.0 + prod)
                if e.pf is not None:
                    e.acc["sets"] = e.acc.get("sets", 0) + pf - e.pf
                    e.acc["cycles"] = e.acc.get("cycles", 0.0) + cyc - e.cyc
                e.pf, e.cyc = pf, cyc
                e.inp = _counts(g.get("inp"))
                for it, k in _counts(g.get("gave")).items():     # the report only (O2)
                    e.gen[it] = e.gen.get(it, 0) + k
                if g.get("recipe"):
                    e.acc["recipe"] = g["recipe"]
                continue
            if e.role == DRIVER:
                if e.kind == "fluid":
                    puts = {e.item: g.get("put", 0)}
                else:
                    puts = _counts(g.get("put")) if isinstance(g.get("put"), (dict, list)) else {}
                put = sum(puts.values())
                # what left between the last service and this one; a metered fluid end counts
                # what its meter put in (O2, C5): what the design drew from the meter. Its
                # segment's level is no flow: the segment holds the design's own pipes, filled
                # while the machines wait and drawn down later (chain-rfchain acid_in read 25.1
                # of its 23.237/s meter by the level even with the stand-in's tank held empty)
                if e.kind == "fluid" and e.mode == "meter":
                    if put:
                        e.acc[e.item] = e.acc.get(e.item, 0) + put
                        e.seen.add(e.item)
                elif e.post:
                    for it in set(e.post) | set(have):
                        out = e.post.get(it, 0) - have.get(it, 0)
                        if out:
                            e.acc[it] = e.acc.get(it, 0) + out
                            e.seen.add(it)
                if e.mode == "top" and e.post and any(have.get(it, 0) == 0
                                                      for it in (e.supply_items or [e.item])):
                    raise OracleError(f"{e.name}: its supply ran dry within a chunk "
                                      f"({self.chunk} ticks): shorten the chunk")
                if e.mode == "meter":
                    e.allow = carry(e.allow, put)
                post = dict(have)
                for it, k in puts.items():
                    post[it] = post.get(it, 0) + k
                e.post = post
            else:
                removed = _counts(g.get("took"))
                if e.mode == "drain" and g.get("half"):
                    raise OracleError(f"{e.name}: its sink was more than half full at tick {now}: "
                                      f"the chunk ({self.chunk} ticks) is too long for its flow")
                for it in set(e.post) | set(have):
                    inn = have.get(it, 0) - e.post.get(it, 0)
                    if inn:
                        e.acc[it] = e.acc.get(it, 0) + inn
                        e.seen.add(it)
                if e.mode == "cap":
                    e.allow = carry(e.allow, sum(removed.values()))
                if e.kind == "fluid" and e.mode == "intermittent":
                    e.post = {e.item: float(g["room"])} if g.get("reset") else dict(have)
                elif e.mode == "intermittent":
                    e.post = {e.item: int(g["room"])} if g.get("reset") else dict(have)
                else:
                    e.post = {it: have.get(it, 0) - removed.get(it, 0) for it in have}

    # -- O5: measure ------------------------------------------------------------------------------
    def measured(self, design, table, *, paste=None) -> Measurement:
        """What each connection took or gave over the ticks advanced since the last reset (the
        last ``measured``, or the last ``advance(..., warmup=True)``), as rates in items a second
        (O5): one ``JudgeRow`` for each row of the table. A consumer's ``joined`` says an item
        arrived. An intermittent connection's figure is in ``alone``, any other's in
        ``together``. Starts a new window."""
        p = self._paste(paste, design, table)
        if self._window <= 0:
            raise Misuse("no ticks have been advanced since the window opened: advance first")
        secs = self._window / 60.0
        recipes = {}
        rows = []
        findings = list(p.findings)
        for r in table.rows:
            conns = p.by_port.get((r.port, r.role)) or []
            if not conns or conns[0].kind == "none" or not any(
                    c.mode or c.kind == "machine" for c in conns):
                if conns and conns[0].kind != "none":
                    findings.append(Finding("unmeasured", r.port,
                                            f"{r.port} was neither supplied nor sunk"))
                rows.append(JudgeRow(r.net, r.port, r.role, r.figure, None, None, False, False,
                                     r.intermittent))
                continue
            got, joined = self._got(conns, r, secs, recipes)
            met = joined if not r.figure else config.met(r.figure, got)
            if not r.figure and r.role == DRIVER:
                met = True
            if r.intermittent:
                rows.append(JudgeRow(r.net, r.port, r.role, r.figure, got, None, bool(met),
                                     bool(joined), True))
            else:
                rows.append(JudgeRow(r.net, r.port, r.role, r.figure, None, got, bool(met),
                                     bool(joined), False))
        arrived, jams, lines = self._sushi_read(p, design, table, rows, secs, recipes, findings)
        m = Measurement(findings=tuple(findings), rows=tuple(rows), ticks=self._window,
                        game_version=self.version, arrived=arrived, jams=jams,
                        generated=self._generated(p, secs),
                        lines=tuple(lines.get(i) or (f"{x.port} ({x.role}): asked {x.asked:.3f}, "
                                    "got " + ("-" if x.got is None else f"{x.got:.3f}"))
                                    for i, x in enumerate(rows))
                        + tuple(f.text() for f in findings if f.code in ("sushi-jam", "sushi-full")))
        self._open_window()
        return m

    def _generated(self, p, secs) -> tuple:
        """What the oracle generated over the window (O2): the ground under the paste, what
        left each supplied driver end, what went freely into each machine. -> ``Generated``
        rows."""
        out = list(ground_rows(p, self.catalog))
        free = {}
        for c in sorted(p.connections.values(), key=lambda c: c.name):
            if c.role == DRIVER and c.kind != "machine" and c.mode in ("top", "meter"):
                for it, n in sorted(c.acc.items()):
                    if isinstance(n, (int, float)) and n > 0:
                        out.append(Generated("supply", c.port, it, float(n), n / secs))
            if c.kind == "machine":
                for it, n in c.gen.items():
                    free[(c.key, it)] = free.get((c.key, it), 0) + n
        for (key, it), n in sorted(free.items()):
            if n > 0:
                out.append(Generated("free", key, it, float(n), n / secs))
        return tuple(out)

    def _sushi_read(self, p, design, table, rows, secs, recipes, findings):
        """A sushi net's rows read as joining (N10; provisional, NOTES.md "Third corpus
        batch"): each item arriving at each consumer, each driver's trickle taken by the belt;
        a net whose drivers back up is a jam (``jam_of``). ``rows`` are made met by arrival and
        ``findings`` take the jams, in place. -> (arrived, jams, {row index: line})."""
        # TEST: N10 a sushi consumer's line names each item arrived or not arrived, no rate
        # TEST: N10 a sushi driver that hands on under JAM_SHARE of its trickle is a sushi-jam
        sushi = set(sushi_nets(design, table))
        if not sushi:
            return (), (), {}
        arrived, lines, backed = [], {}, {}
        for i, r in enumerate(table.rows):
            if r.net not in sushi:
                continue
            conns = [c for c in p.by_port.get((r.port, r.role)) or []
                     if c.kind != "none" and (c.mode or c.kind == "machine")]
            if not conns:
                continue
            got = self._arrivals(conns, r, secs, recipes)
            for it, ok, rate in got:
                arrived.append((r.net, r.port, r.role, it, ok))
            if r.role == DRIVER:
                metered = [(it, rate) for it, _ok, rate in got
                           if any(c.mode == "meter" for c in conns)]
                for it, rate in metered:
                    if rate < JAM_SHARE * SUSHI_TRICKLE:
                        backed.setdefault(r.net, []).append((r.port, it, rate))
                text = ", ".join(f"{it} {rate:.3f}/s" for it, _ok, rate in got) or "nothing"
                given = (f"given {SUSHI_TRICKLE:g}/s of each item, " if metered else "")
                lines[i] = f"{r.port} ({r.role}): sushi net {r.net}, {given}the belt took {text}"
            else:
                text = ", ".join(f"{it} {'arrived' if ok else 'not arrived'}"
                                 for it, ok, _rate in got) or "no item known"
                lines[i] = f"{r.port} ({r.role}): sushi net {r.net}, {text}"
            ok_all = bool(got) and all(ok for _it, ok, _rate in got)
            rows[i] = dataclasses.replace(rows[i], met=ok_all, joined=any(ok for _i, ok, _r in got))
        short = [(x.port, x.asked, x.got or 0.0) for x in rows
                 if x.net not in sushi and x.role == CONSUMER and x.asked and not x.met]
        jams = []
        for net in sorted(backed):
            missing = [(port, it) for n, port, role, it, ok in arrived
                       if n == net and role == CONSUMER and not ok]
            f = jam_of(net, backed[net], short, missing)
            findings.append(f)
            if f.code == "sushi-jam":
                jams.append(net)
        return tuple(arrived), tuple(jams), lines

    def _arrivals(self, conns, row, secs, recipes):
        """((item, arrived, items a second), ...) of a row over the window, item by item: what
        entered (a consumer) or left (a driver) its chest or end; a machine consumer's inflow is
        its input slots' change plus what its cycles took; a machine driver's, its products."""
        out = {}

        def add(it, n):
            out[it] = out.get(it, 0.0) + n
        for e in conns:
            if e.kind == "machine":
                recipe = e.acc.get("recipe")
                if not recipe:
                    for it in row.items or e.items:
                        add(it, 0.0)
                    continue
                if recipe not in recipes:
                    recipes[recipe] = json.loads(self._send(S.lua_recipe(recipe)))
                rec = recipes[recipe]
                if e.role == CONSUMER:
                    n = e.acc.get("cycles", 0.0)
                    for it, amount in rec["ingredients"]:
                        if row.items and it not in row.items:
                            continue
                        add(it, max(0.0, e.inp.get(it, 0) - e.inp0.get(it, 0) + n * amount))
                else:
                    n = e.acc.get("sets", 0)
                    for it, amount in rec["products"]:
                        if not row.items or it in row.items:
                            add(it, n * amount)
                continue
            for it in (row.items or e.supply_items or e.items):
                add(it, max(0.0, float(e.acc.get(it, 0))))
        return tuple((it, n > 0.5, n / secs) for it, n in sorted(out.items()))

    def _got(self, conns, row, secs, recipes):
        """(items a second, whether an item arrived) of a row over the window."""
        want = set(row.items) or None
        total, joined = 0.0, False
        for e in conns:
            if e.kind == "machine" and self.catalog.kind(e.stand or e.entity) == "lab":
                for it in e.items:
                    if want is None or it in want:
                        total += e.acc.get(it, 0.0) / secs
                        joined = joined or it in e.seen
                continue
            if e.kind == "machine":
                recipe = e.acc.get("recipe")
                if not recipe:
                    continue
                if recipe not in recipes:
                    recipes[recipe] = json.loads(self._send(S.lua_recipe(recipe)))
                rec = recipes[recipe]
                side, n = (("ingredients", e.acc.get("cycles", 0.0)) if e.role == CONSUMER
                           else ("products", e.acc.get("sets", 0)))
                for it, amount in rec[side]:
                    if want is None or it in want:
                        total += n * amount / secs
                        joined = joined or n > 0
                continue
            for it in set(e.acc) | set(e.seen):
                if it in ("sets", "cycles", "recipe") or (want is not None and it not in want):
                    continue
                total += e.acc.get(it, 0) / secs
                joined = joined or e.acc.get(it, 0) > 0
        return total, joined

    def stock(self, paste=None) -> int:
        """The items the pasted layout holds on its belts, in its inserters' hands and in its
        machines (``standin.LUA_STOCK``): a factory whose stock still grows is still filling, one
        whose stock falls is draining (O4, ``measure``). The stand-ins are left out."""
        return int(sum(self.stock_items(paste).values()))

    def stock_items(self, paste=None) -> dict:
        """``stock`` item by item: {item: count}."""
        # TEST: O4 the stock leaves out the stand-ins' chests, loaders and lane-feed belts
        p = paste or (self.pastes[-1] if self.pastes else None)
        if p is None:
            raise Misuse("stock: nothing is pasted")
        skip = {boundary.tile_of(t) for c in p.connections.values() for t in c.tiles}
        for c in p.connections.values():          # a machine the oracle tops up or empties
            if c.kind == "machine" and c.mode in ("machine-in", "machine-out") and c.unit:
                x, y = S.game_pos(self.catalog, c.unit.name, c.unit.cell, c.unit.d)
                skip.add((math.floor(x), math.floor(y)))
        skip = sorted(skip)
        lua = (S.LUA_STOCK.replace("__AREA__", S.lua_area(p.box))
               .replace("__SKIP__", "{" + ", ".join(f"{{{x}, {y}}}" for x, y in skip) + "}"))
        got = json.loads(self._send(lua) or "{}")
        return {k: int(v) for k, v in (got.items() if isinstance(got, dict) else ()) if k != "?"}

    def starved(self, items, paste=None) -> dict:
        """The pasted layout's crafting machines standing idle for want of one of ``items`` (a
        burner with no fuel it burns, a machine holding less of an ingredient than its recipe
        takes), counted by the item wanted: {item: machines} (``standin.LUA_STARVED``; O4)."""
        p = paste or (self.pastes[-1] if self.pastes else None)
        if p is None or not items:
            return {}
        got = json.loads(self._send(S.LUA_STARVED.replace("__AREA__", S.lua_area(p.box))
                                    .replace("__ITEMS__", S.lua_items(sorted(items)))) or "{}")
        return {k: int(v) for k, v in (got.items() if isinstance(got, dict) else ())
                if k != "?" and v}

    def reading(self, area):
        """The one read of a game (X1), on the oracle."""
        from ..game.read import read
        return read(self.game, area, catalog=self.catalog)


#: the most windows ``measure`` runs before it gives up and says "not steady" (O4): 120 windows
#: of 3600 ticks are two hours of game time. Measured (2.1.27, this laptop, oracle pass 15): the
#: oracle runs chain-rfchain, the corpus's deepest chain (about 300 entities and 4000 items held),
#: at 2300 to 4000 ticks a second, so the bound costs at most about three minutes; the
#: chunk-by-chunk servicing is about 15% of that, the game's own simulation the rest. chain-rfchain
#: fills in about 90000 ticks (25 windows).
MAX_WINDOWS = 120
#: a factory's stock (``Oracle.stock``) is steady when the mean of its last STOCK_SPAN windows
#: differs from the mean of the STOCK_SPAN before by no more than STOCK_SETTLE of the items that
#: flowed in over a span, or STOCK_FLOOR items (a small factory steps by whole hands and stacks).
#: Measured on chain-rfchain at research all: while it fills (its last battery maker still
#: starving, the frames at 0.6 of 0.85/s for 16 windows whose figures agree) the stock grows by
#: 13 to 15% of the inflow; once full it moves by at most 2.3%.
STOCK_SPAN = 3
STOCK_SETTLE = 0.04
STOCK_FLOOR = 30
#: a slow fill of one item (O4): while a machine stands idle for want of an item a driver of the
#: design supplies (``Oracle.starved``, sampled STARVE_SAMPLES times a window), that item's own
#: stock in the layout must have stopped moving: the mean of its last STOCK_SPAN windows within
#: STOCK_SETTLE of the item's own inflow over them, or ITEM_FLOOR items, of the STOCK_SPAN before.
#: Measured (orc19, 2.1.27, research none): smelter-stack's coal chest is metered at exactly the
#: 24 furnaces' need, so its dead-end feed lanes fill only from the surplus; the far furnaces
#: wait for fuel (17.5 machines on average in window 1, 2 in window 10, none from window 19) while
#: the coal held grows 34, 94, 103, 109, 115, 118 (windows 1, 7, 10, 13, 16, 20) and then
#: stays within 112-121; the ends meanwhile agree within 2% from window 10 at 6.85/s, 7.2/s from
#: window 19. The whole stock's test cannot see it (coal is 0.54/s of 15/s in) and must not be
#: tightened to: the plates behind box1's cap pile up by 17 a window until window 32 without
#: changing an end. Idle machines alone do not hold a measurement: a design short by design
#: starves some for ever, with a flat stock.
STARVE_SAMPLES = 6
ITEM_FLOOR = 4
#: a slow fill behind a short end (O4): while a consumer end of the design gets less of an item
#: than its ask, the items of it the layout holds must not be growing by FILL_SHARE or more of
#: what the short ends lacked over the same span (and by more than ITEM_FLOOR): the items going
#: in and not coming out are piling up on a belt that has not yet backed up to the splitter that
#: would send them to the short end. Measured (pass 60, 2.1.27, research none): hourglass-32to32
#: routed at round 3 takes 64.0/s in and gives 63.5/s out; c23.fill reads 1.617 to 1.633 and
#: c11.fill 1.867 to 1.883 for windows 2 to 20 (their figures agree, the whole stock's test
#: passes: 30 items a window against 7680 flowing), while the plates held grow by the 0.5/s the
#: two ends lack; the side-loaded branch below them fills, backs up, and from window 30 to 40
#: every end reads 2.000, in 64.0/s and out 64.0/s, as the judge says. A design short by design
#: starves its ends with a flat stock and is not held.
FILL_SHARE = 0.5


def _agree(a, b, settle, ticks, ends=None) -> bool:
    """Every consumer's figure of measurement ``a`` within ``settle`` of ``b``'s, or within two
    items a window (a count is whole at each end of a window); every figure where there is no
    consumer. ``ends``: the ports read, the design's ends (what a measurement is for, C2, C5);
    a connection inside the design (a machine taking fluid by the batch) need never settle."""
    pairs = [(x, y) for x, y in zip(a.rows, b.rows) if x.role == CONSUMER
             and (ends is None or x.port in ends)] or list(zip(a.rows, b.rows))
    return all(abs((x.got or 0.0) - (y.got or 0.0))
               <= max(settle * max(x.got or 0.0, y.got or 0.0), 2 * 60.0 / ticks)
               for x, y in pairs)


def _stock_steady(stocks, inflow, ticks) -> bool:
    """Whether the factory has stopped filling (or draining): ``stocks`` the items it held at
    the end of each window, ``inflow`` the items a second that flowed in (or out) at its ends in
    each. The mean of the last STOCK_SPAN against the mean of the STOCK_SPAN before."""
    # TEST: O4 a stock growing by 15% of the inflow is not steady; one moving 2% is
    n = STOCK_SPAN
    if len(stocks) < 2 * n:
        return False
    last, before = stocks[-n:], stocks[-2 * n:-n]
    moved = abs(sum(last) / n - sum(before) / n)
    flowed = sum(inflow[-n:]) * ticks / 60.0
    return moved <= max(STOCK_SETTLE * flowed, STOCK_FLOOR)


def _item_filling(stocks, inflow, starved, ticks) -> tuple:
    """The items still filling (or draining) while machines wait for them (O4): ``stocks`` the
    layout's {item: count} at the end of each window, ``inflow`` the {item: items a second} its
    drivers gave in each, ``starved`` {item: machines idle for it} averaged over the last window.
    -> ((item, moved, machines), ...): each starved item whose mean over the last STOCK_SPAN
    windows moved from the STOCK_SPAN before by more than STOCK_SETTLE of its own inflow over
    them, or ITEM_FLOOR items."""
    # TEST: O4 coal growing 9 items a span of 97 in while furnaces wait for fuel is still filling
    # TEST: O4 machines starved with the item's stock flat (short by design) are steady
    n = STOCK_SPAN
    if len(stocks) < 2 * n:
        return ()
    out = []
    for it, machines in sorted((starved or {}).items()):
        if machines <= 0:
            continue
        s = [w.get(it, 0) for w in stocks]
        moved = sum(s[-n:]) / n - sum(s[-2 * n:-n]) / n
        flowed = sum(w.get(it, 0.0) for w in inflow[-n:]) * ticks / 60.0
        if abs(moved) > max(STOCK_SETTLE * flowed, ITEM_FLOOR):
            out.append((it, moved, machines))
    return tuple(out)


def _lacks(m, takes, settle, ticks) -> dict:
    """{item: items/s} the consumer ends ``takes`` ({port: items}) of measurement ``m`` got short
    of their asks, past the noise ``_agree`` allows (``settle`` of the ask, or two items a
    window); an end taking several items lacks each by an equal share."""
    out = {}
    for r in m.rows:
        its = takes.get(r.port) if r.role == CONSUMER else None
        if not its or not r.asked:
            continue
        lack = r.asked - (r.got or 0.0)
        if lack > max(settle * r.asked, 2 * 60.0 / ticks):
            for it in its:
                out[it] = out.get(it, 0.0) + lack / len(its)
    return out


def _short_filling(stocks, lacks, ticks) -> tuple:
    """The items piling up behind a short end (O4): ``stocks`` the layout's {item: count} at the
    end of each window, ``lacks`` the {item: items/s} its consumer ends lacked in each
    (``_lacks``). -> ((item, grew, lacked), ...): each item the ends lacked over the last
    STOCK_SPAN windows whose stock's mean over them grew from the STOCK_SPAN before by more than
    ITEM_FLOOR and by more than FILL_SHARE of the items lacked over the last span."""
    # TEST: O4 tests/test_oracle_p60_short_fill.py hourglass-32to32's plates growing by what
    #       c23 and c11 lack hold the measurement; a short end with a flat stock does not
    n = STOCK_SPAN
    if len(stocks) < 2 * n or len(lacks) < n:
        return ()
    out = []
    for it in sorted({i for w in lacks[-n:] for i in w}):
        lacked = sum(w.get(it, 0.0) for w in lacks[-n:]) * ticks / 60.0
        if lacked <= 0:
            continue
        s = [w.get(it, 0) for w in stocks]
        grew = sum(s[-n:]) / n - sum(s[-2 * n:-n]) / n
        if grew > max(ITEM_FLOOR, FILL_SHARE * lacked):
            out.append((it, grew, lacked))
    return tuple(out)


def _windows(o, design, table, ticks, settle, max_windows, *, ends=None, stock=None,
             flows=None, starved=None, feeds=None, takes=None):
    """Run windows of ``ticks`` and measure each until the factory is steady: the last window
    agrees with the one before it and with the one two before (every end's figure within
    ``settle``, or two items a window, ``_agree``), so a slow ramp (buffers still filling down a
    belt) is not taken for a steady state; and, where ``stock`` reads the items the layout holds
    (``Oracle.stock``), that stock has stopped growing or falling (``_stock_steady``, the items
    flowing through the ports ``flows`` its scale), so a plateau while a far branch still fills
    is not taken for one either; and, where ``starved`` reads the machines idle for want of a
    driver's item (``Oracle.starved``, ``feeds`` {driver port: its items}) and ``stock`` reads
    item by item, no item they wait for is still filling (``_item_filling``), so a slow fill of
    one item (fuel metered at the exact need) is not taken for one either; and, where ``takes``
    names the items of the consumer ends ({port: its items}) and ``stock`` reads item by item, no
    item a short end lacks is piling up in the layout by a good part of what it lacks
    (``_short_filling``), so ends that agree while a side branch still fills behind them are not
    taken for a steady state either. Or ``max_windows`` have run, which is reported as the finding
    ``not-steady``, an error the corpus does not admit on. -> (the mean of the three that agree,
    or of the later half of the windows when none did, or the one window when ``settle`` is
    None; how many ran)."""
    # TEST: O4 a design whose buffers fill slowly is measured only once three windows agree
    got, stocks, inflow, items, item_in, lacks = [], [], [], [], [], []
    steady = settle is None
    filling = piling = ()
    while True:
        want = {}
        if starved is None or settle is None:
            o.advance(ticks)
        else:
            k = STARVE_SAMPLES
            for j in range(k):
                o.advance(ticks // k + (ticks % k if j == k - 1 else 0))
                for it, n in (starved() or {}).items():
                    want[it] = want.get(it, 0.0) + n / k
        m = o.measured(design, table)
        got.append(m)
        if settle is None:
            break
        if stock is not None:
            s = stock()
            if isinstance(s, dict):
                items.append(s)
                s = sum(s.values())
            stocks.append(s)
            inflow.append(sum(abs(r.got or 0.0) for r in m.rows
                              if flows is None or r.port in flows))
            per = {}
            for r in m.rows:
                its = (feeds or {}).get(r.port)
                if r.role == DRIVER and its:
                    for it in its:
                        per[it] = per.get(it, 0.0) + abs(r.got or 0.0) / len(its)
            item_in.append(per)
            if takes:
                lacks.append(_lacks(m, takes, settle, ticks))
        filling = _item_filling(items, item_in, want, ticks) if items and want else ()
        piling = _short_filling(items, lacks, ticks) if items and takes else ()
        if len(got) >= 3 and _agree(got[-1], got[-2], settle, ticks, ends) \
                and _agree(got[-1], got[-3], settle, ticks, ends) \
                and (stock is None or _stock_steady(stocks, inflow, ticks)) \
                and not filling and not piling:
            steady = True
            break
        if len(got) >= max_windows:
            break
    # steady: the three that agree; not steady: the later half of the windows, so an
    # oscillation is averaged over many of its swings rather than caught at one
    last = got[-3:] if steady else got[-max(3, len(got) // 2):]
    if len(last) == 1:
        return dataclasses.replace(last[0], steady=None if settle is None else steady), len(got)

    def mean(vals):
        return None if any(v is None for v in vals) else sum(vals) / len(vals)
    rows = tuple(dataclasses.replace(rs[-1], alone=mean([r.alone for r in rs]),
                                     together=mean([r.together for r in rs]))
                 for rs in zip(*(m.rows for m in last)))
    m = dataclasses.replace(last[-1], rows=rows, ticks=last[-1].ticks * len(last), steady=steady)
    if not steady:
        grew = ""
        if stocks and len(stocks) >= 2 * STOCK_SPAN:
            d = sum(stocks[-STOCK_SPAN:]) / STOCK_SPAN - sum(stocks[-2 * STOCK_SPAN:
                                                                   -STOCK_SPAN]) / STOCK_SPAN
            grew = (f"; the items it holds {'grew' if d > 0 else 'fell'} by {abs(d):.0f} over "
                    f"its last {STOCK_SPAN} windows")
        if filling:
            grew += "; machines still waited for " + ", ".join(
                f"{it} ({w:.1f} idle, its stock {'up' if mv > 0 else 'down'} {abs(mv):.0f})"
                for it, mv, w in filling)
        if piling:
            grew += "; the items short ends lacked still piled up: " + ", ".join(
                f"{it} (up {g:.0f}, {lk:.0f} lacked)" for it, g, lk in piling)
        m = dataclasses.replace(m, findings=tuple(m.findings) + (Finding(
            "not-steady", design.name or "oracle",
            f"the measurement did not settle in {len(got)} windows of {ticks} ticks: the last "
            f"three disagree by more than {settle:.0%} or the factory was still filling{grew}; "
            f"the figures are the mean of the last {len(last)} and are not a steady state "
            "(no admission is made on them, C2)"),))
    return m, len(got)


def measure(design, layout, table, *, ticks: int = 3600, warmup: int = 1800,
            factorio=None, settle: float | None = 0.02, max_windows: int = MAX_WINDOWS,
            terrain=None, research=None, trains=()) -> Measurement:
    """The standard test of a routed layout (O2): paste it, supply every driver, sink every
    consumer, run, measure; then each intermittent connection alone, at its rate, the net's other
    consumers not drawing. ``warmup`` ticks run first; counting starts only once the design's
    ends agree over three windows and the items the layout holds have stopped growing
    (``_windows``), so the warmup need not be set by hand; a measurement that is still not
    steady after ``max_windows`` says so (``Measurement.steady`` False, finding ``not-steady``).
    ``terrain`` is the ground (``paste``); ``research`` the force's (``Oracle``; None: the force
    the compile stated, F2). The first line names the force. ``trains``: trains to run meanwhile, each
    the words of a `put` of the library's train.lua, ``"at=Mine to=Mine:full,Steel:empty"`` (O9): what
    they carry from one station to another is then in the figures."""
    # TEST: O1 nothing of the oracle exists after the call
    # TEST: O2 drivers at their written rates or free; sinks capped at the ask; intermittent alone
    # TEST: O3 Oracle has no call that takes Lua text
    # TEST: O4 two runs of the same layout, test and ticks give equal measurements
    # TEST: O5 the rows are JudgeRows: asked against got for each connection
    research = stated_research(research)                # F2: the compile's force
    top = top_ports(design)
    with Oracle(factorio=factorio, research=research) as o:
        p = o.paste(layout, design=design, table=table, terrain=terrain)
        force = o.force_line()
        power = o.power_line(p)
        packs = sorted({i for c in p.connections.values() if c.kind == "machine"
                        and o.catalog.kind(c.stand or c.entity) == "lab" for i in c.items})
        idle = []
        tech = o.research_for(packs) if packs else ""
        if packs and not tech:                  # a lab consumes only while research runs
            idle.append(Finding("lab-idle", ",".join(packs), "no technology left to research "
                                f"takes {', '.join(packs)}: the labs stand still (research "
                                "fewer technologies)", warning=True))
        seen = set()
        for r in table.rows:
            if (r.port, r.role) in seen:
                continue
            seen.add((r.port, r.role))
            if o._lookup(p, r.port, r.role)[0].kind == "none":
                continue
            (o.supply if r.role == DRIVER else o.sink)(design, table, r.port)
        # the design's ends whose figures are counted items (not fluid): the scale of the stock
        ends = {r.port for r in table.rows if r.role == CONSUMER and r.port in top} or None
        flows = {r.port for r in table.rows if r.port in top and not r.intermittent
                 and all(c.kind in ("chest", "end") for c in (p.by_port.get((r.port, r.role))
                                                               or ()))}
        reads = getattr(o, "stock_items", None) or getattr(o, "stock", None)
        # the items the design's driver ends give (chests and loose ends): a machine waiting
        # for one of them while its stock still moves is a slow fill (O4, _item_filling)
        feeds = {r.port: tuple(r.items) for r in table.rows if r.role == DRIVER
                 and r.port in flows and r.items and r.net not in sushi_nets(design, table)}
        fed = sorted({it for its in feeds.values() for it in its})
        # the items the design's consumer ends take: one a short end lacks that piles up in the
        # layout is a fill not yet done (O4, _short_filling)
        takes = {r.port: tuple(r.items) for r in table.rows if r.role == CONSUMER
                 and r.port in flows and r.items and r.net not in sushi_nets(design, table)}
        wait = getattr(o, "starved", None)
        sent = [o.train(words) for words in trains]
        idle += [Finding("trains-crowded", g["at"], g["warning"], warning=True) for g in sent if g.get("warning")]
        o.advance(warmup, warmup=True)
        m, n_windows = _windows(o, design, table, ticks, settle, max_windows, ends=ends,
                                stock=(lambda: reads(p)) if reads and p.by_port else None,
                                flows=flows, feeds=feeds,
                                starved=(lambda: wait(fed, p)) if wait and fed else None,
                                takes=takes)
        alone = {}
        for r in table.rows:
            if not (r.intermittent and r.role == CONSUMER and r.figure):
                continue
            if o._lookup(p, r.port, r.role)[0].kind == "none":
                continue
            for q in table.rows:
                if q.net == r.net and q.role == CONSUMER and q.port != r.port:
                    qc = p.by_port.get((q.port, q.role))
                    if qc and qc[0].kind != "none":
                        o.sink(design, table, q.port, intermittent=True)
            o.sink(design, table, r.port, rate=r.figure, intermittent=False)
            o.advance(warmup, warmup=True)
            o.advance(ticks)
            one = o.measured(design, table)
            alone[(r.net, r.port)] = next(x for x in one.rows
                                          if x.net == r.net and x.port == r.port)
        running = o.trains() if trains else ()
    rows = []
    for x, r in zip(m.rows, table.rows):
        a = alone.get((x.net, x.port))
        if a is not None:
            x = dataclasses.replace(x, alone=a.alone, met=config.met(r.figure, a.alone),
                                    joined=a.joined)
        rows.append(x)
    head = (force, f"oracle: {warmup} ticks of warmup, then {n_windows} windows of {ticks} ticks"
            + (", the last three agreeing" if m.steady else
               ", NOT STEADY: the figures are no steady state" if m.steady is False else ""),
            power)
    sushi = sushi_nets(design, table)
    if sushi:
        head += (sushi_line(sushi),)
    gen = tuple(m.generated) + research_rows(research, tech)
    return dataclasses.replace(m, rows=tuple(rows), generated=gen,
                               lines=head + tuple(m.lines) + running + generated_lines(gen),
                               findings=tuple(m.findings) + tuple(idle))


def research_rows(research, tech="") -> tuple:
    """The ``research`` rows of the report (O2): the force's stated research, and the technology
    started for the labs."""
    r = research if isinstance(research, str) else ",".join(research or ())
    out = (Generated("research", "force", r or "none"),)
    if tech:
        out += (Generated("research", "labs", tech),)
    return out
