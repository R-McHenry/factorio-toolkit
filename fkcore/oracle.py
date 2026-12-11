"""fkcore.oracle: a private game that tests a layout and is then destroyed (SPEC.md O1-O5).

    from fkcore import oracle
    with oracle.Oracle(name="x") as o:            # O1: a private headless game, killed and deleted
        p = o.place(layout, at=(0, 0))            # a .fkp path or an fkp.Layout -> a Placement
        o.feed(p)                                 # O2: supply / sink every open connection of p
        rows = o.measure(p, 3600, warm=600)       # O4/O5: [Row(connection, item, asked, got, ...)]
        o.version                                 # "2.1.26", recorded on every measurement (C3)

**The four verbs (O3)** are ``place``, ``supply``/``sink``/``feed``, ``advance`` and ``measure``.
All the Lua is in this module; a script using the oracle never sends any, and nothing is ever
registered (no handler, no command: every call goes through ``link.assert_safe``).

**The world (O2).** The game is started from the scenario ``scenario/fk-oracle``: the surface
``oracle`` is lab tiles with nothing autoplaced and a fixed seed, the force ``oracle`` has every
recipe enabled and no research (``research="all"`` researches everything: inserter hands and belt
stacking change with it, and ``o.hands`` says what the force has). Nauvis is 64 x 64 tiles, no
enemies, pollution off. The mods are fixed per oracle (``mods``; default: every built-in mod the
install has), so the same install gives the same world.

**Time (O4).** The game stands paused (``tick_paused``) except while ``advance`` runs it, by
``ticks_to_run``, in chunks of ``chunk`` ticks (default 120). Every write the oracle makes
(placing, topping up, draining) happens while it stands, at a chunk boundary, so the same layout,
calls and tick counts give the same rows. Nothing waits on the wall clock.

**Power.** Every placement gets free power: an electric energy interface beside one pole of each
of the layout's own pole networks, then a substation with an energy interface beside it near any
powered entity still unconnected (as few as it takes, on tiles no connection's feed needs).
``place`` returns with ``p.dark`` = the powered entities still not connected; ``measure`` refuses to run a
placement whose ``dark`` is not 0.

**Connections, and their names (B18).** A connection is where a net meets a machine, a chest or
a module port (SPEC part 1). The oracle names each place it can supply or sink, a ``Connection``:

- ``<key>``, a holder: a chest or a crafting machine (assembler, furnace, lab, silo) of the
  layout, named by its ``.fkp`` entity key, which is the netlist's connection key (``c3/c0`` in
  the hourglass). An inserter (or a loader) that drops into it makes it a **consumer**; one that
  picks from it makes it a **driver**; a machine can be both (two nets). Asks may also name the
  holder by its instance (``c3``) when the instance owns one holder.
- ``<key>.in`` / ``<key>.out``, a loose belt: a belt or underground whose tail nothing feeds
  (``.in``, a driver) or whose head feeds nothing (``.out``, a consumer); a splitter's halves are
  ``<key>.in.left`` / ``<key>.in.right`` / ``<key>.out.left`` / ``<key>.out.right`` (left
  looking downstream). **A loose belt is not a connection of the contract**: ``feed`` never
  feeds it; a test that wants it names it (``supply(p, "<key>.in", item=...)``,
  ``sink(p, "<key>.out", cap=...)``). It is listed with ``open=False`` and ``why`` saying so;
  ``feedable`` says whether a stand-in could stand there (no inserter drops on that tail or
  picks from that head, its net has no holder of the same role, its feed tiles are clear).
- ``<inst>/<port>``, a port: given the Flat (``place(..., flat=)`` or ``feed(..., flat=)``),
  the belt's end at an open port of a top-level sealed module is named by the port's key, the
  netlist's connection key (``p.alias`` maps its belt name to it). A fluid port has the same
  name; its stand-in is a pipe on the tile outside the port and a storage tank joined to it, and
  the fluid segment they make with the module's pipe is counted (``get_fluid_segment_fluid``):
  topped up, metered, capped (kept full but for a few chunks' worth) or intermittent (room for
  one unit) as a chest is. Pair ports are listed in ``p.ports`` as not fed.
- ``p.connections`` lists every connection found, with its role(s), kind, items and the stand-in.

**Stand-ins.** A logistic chest (requester, provider, buffer, storage, active) is pasted as a
steel chest at its position: a bare world has no robots, and the stand-in is recorded in
``Connection.stand``. Then:

- ``supply(p, connection)`` on a chest driver keeps the chest topped up with its item (the ``item=`` of
  the entity, else its request filter, else ``item=``) at every chunk boundary; with ``rate=`` it
  inserts that many items a second instead (the fraction carried). At a loose belt's ``.in`` it
  stands a steel chest and a loader feeding the belt, topped up the same way. At a machine with no
  consumer role it tops up the machine's ingredients.
- ``sink(p, connection, cap=ASK)`` on a chest consumer takes at most ``cap`` items/s: at every boundary
  it removes up to its allowance (``cap`` x the chunk's seconds, plus at most one item carried;
  unused allowance is not saved up), and the chest has room for only a few chunks' worth (one
  slot, ``set_bar(2)``, padded with the item), so once that waits the inserter stops and the
  route backs up past it to the connections behind.
- ``sink(p, connection, intermittent=True)``, a connection the designer marks intermittent (connected, owed no
  rate; tested as not drawing): the chest has room for one item of the connection's item and gets the
  room back only at the start of each measured window, so it takes at most one item a window and
  never starves another connection. Its row has ``asked=None``, ``intermittent=True`` and
  ``connected``.
- ``sink(p, connection, cap=math.inf)``: a diagnostic only, never a default: it drains everything at
  every boundary. A chest found more than half full at a boundary is an error (the chunk is too
  long for its flow).
- At a loose belt's ``.out`` a sink stands a loader and a steel chest, run the same ways. At a machine
  with no driver role it empties the machine's output (the machine runs at its own speed).
- ``feed(p)`` supplies every open driver connection and sinks every open consumer connection: a consumer takes
  at most its rate (``asks``, else the entity's ``rate=``); one whose rate is None is treated
  as intermittent.

**Got (O5).** ``measure(p, ticks, asks=None, warm=0)`` runs ``warm`` ticks, then ``ticks`` more,
and gives a ``Measurement``: a list of ``Row(connection, item, asked, got, connected, intermittent)``
(items/s), with
``.version``, ``.game`` (the mods and versions), ``.ticks``, ``.start`` (the window's first tick)
and ``.connections``. Got is counted, tick-exact over the window, never read from production statistics:

- a chest or loose-belt consumer: what arrived in its chest (what was drained plus the change in
  what it holds);
- a chest or loose-belt driver: what left its chest (what it held plus what was put in, less what
  it holds);
- a machine: ``products_finished`` read at the window's two ends, which counts every finished
  set of products including the productivity bonus's: times the recipe's product amounts for
  its driver role; for its consumer role the cycles that took ingredients, (products_finished +
  bonus_progress) / (1 + productivity), times the ingredient amounts.

``asked`` is ``asks[connection]`` (or ``asks[(connection, item)]``, or the instance's name), else the entity's
``rate=``, else None.
"""
from __future__ import annotations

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

from . import cells, codec, link
from . import fkp as fkpmod

__all__ = ["pool", "Oracle", "Placement", "Connection", "Row", "Measurement", "OracleError", "EXE", "SURFACE",
           "FORCE", "CHUNK"]

EXE = os.environ.get("FK_LAPTOP_FACTORIO",
                     r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENARIO = "fk-oracle"
SURFACE = FORCE = "oracle"
#: ticks a chunk: the oracle stands still and services its connections every CHUNK ticks
CHUNK = 120
#: game.speed while ticks run (the game runs as fast as the CPU allows up to this)
SPEED = 1000
#: J a tick from each energy interface (6 GW, as standin.POWER)
POWER = 100_000_000
#: what a topped-up chest is filled back to, in stacks of its item
TOP_STACKS = 20
#: why a loose belt or pipe is not fed by ``feed`` (a connection is where a net meets a machine, a
#: chest or a module port)
CONTRACT = "not a connection of the contract; name it to feed it"
#: the tick every oracle stands at when it is ready (the boot runs a few ticks first)
START_TICK = 600
#: built-in mods besides base
BUILTIN = ("elevated-rails", "quality", "space-age")
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

LOGISTIC_CHESTS = frozenset({"requester-chest", "passive-provider-chest", "active-provider-chest",
                             "storage-chest", "buffer-chest"})
CHEST_TYPES = frozenset({"container", "logistic-container", "infinity-container"})
MACHINE_TYPES = frozenset({"assembling-machine", "furnace", "lab", "rocket-silo"})
BELT_TYPES = frozenset({"transport-belt", "underground-belt", "splitter"})
_STEP = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
_DIR_OF = {v: k for k, v in _STEP.items()}
_LEFT = {(0, -1): (-1, 0), (1, 0): (0, -1), (0, 1): (1, 0), (-1, 0): (0, 1)}
_DEFINES = {0: "north", 4: "east", 8: "south", 12: "west"}
_DIR_NAMED = {v: k for k, v in _DEFINES.items()}
#: the prototype whose size stands for each kind of standin.feeds' entities
_STAND_NAME = {"chest": "steel-chest", "belt": "transport-belt", "loader": "loader",
               "pipe": "pipe"}
#: the counter of ``flow``: an arithmetic combinator facing south
_COUNTER = ("arithmetic-combinator", 8)


class Thing(NamedTuple):
    """An entity of a placement as it stands in the world: its .fkp key, the prototype pasted
    (the stand-in's, for a logistic chest), its origin cell, its direction and its attrs."""
    key: str
    name: str
    cell: tuple
    d: int | None
    attrs: dict


class Unit(NamedTuple):
    """What the oracle finds in the game by name and place: a prototype, its origin cell and its
    direction."""
    name: str
    cell: tuple
    d: int | None = None


# -- the game boundary -----------------------------------------------------------------------------
# Cells become the game's positions, and the game's positions cells, in these helpers only. The
# Lua texts do their own arithmetic on the game's side.
def _game(cat, name, cell, d=None):
    """An entity of ``name`` at origin ``cell`` facing ``d`` -> its game position, as Lua takes
    it."""
    return cat.centre_of(name, tuple(cell), d)


def _cell(gx, gy):
    """A game point (a tile, a pickup or drop point, an entity's position read back) -> the cell
    under it. An entity's position is always on a cell it covers."""
    return cells.cell_of(float(gx), float(gy))


def _origin(cat, name, gx, gy, d=None):
    """An entity's game position read back -> its origin cell."""
    return cat.origin_of(name, float(gx), float(gy), d)


def _lua_pos(cat, u):
    """A Unit or Thing -> its game position as a Lua table ``{x, y}``."""
    x, y = _game(cat, u.name, u.cell, u.d)
    return f"{{{x}, {y}}}"


def _lua_area(box):
    """A box of cells (first and last) -> the game's area as a Lua table."""
    x0, y0, x1, y1 = link.game_area(box)
    return f"{{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}"


def _stand_unit(cat, x):
    """One of standin.feeds' entities (its ``at`` is its origin cell) -> the Unit."""
    name = _STAND_NAME[x["k"]]
    d = _DIR_NAMED.get(x.get("dir"))
    return Unit(name, (x["at"][0], x["at"][1]), d)


def _origin_on(cat, name, d, covered):
    """The origin cell at which ``name`` facing ``d`` covers exactly the cells ``covered``."""
    covered = set(covered)
    for c in sorted(covered):
        if cat.cells(name, c, d) == covered:
            return c
    raise OracleError(f"a {name} facing {d} does not cover {sorted(covered)}")


class OracleError(RuntimeError):
    """A broken invariant or a misuse of the oracle (B16): a failed revive, a dark entity, a sink
    that filled, a connection with no item to supply."""


class Row(NamedTuple):
    connection: str
    item: str | None
    asked: float | None
    got: float | None
    connected: bool | None = None      # a consumer connection: did an item of this kind arrive
    intermittent: bool = False         # an intermittent connection: owed no rate, tested as not drawing


class Measurement(list):
    """[Row] plus what the measurement was taken on."""

    def __init__(self, rows, version, game, start, ticks, connections, hands=None):
        super().__init__(rows)
        self.version, self.game, self.start, self.ticks, self.connections = (version, game, start,
                                                                      ticks, connections)
        #: the force's hands when measured: {hand, bulk_hand, belt_stack}
        self.hands = dict(hands or {})
        #: windows run (1 unless warm="settle"), and whether the returned one settled
        self.windows, self.settled = 1, None

    def table(self):
        """The rows as aligned text, one per connection and item."""
        out = [f"{'connection':24} {'item':20} {'asked':>8} {'got':>8}  connected"]
        for r in self:
            a = "interm." if r.intermittent else ("-" if r.asked is None else f"{r.asked:.3f}")
            g = "-" if r.got is None else f"{r.got:.3f}"
            c = "-" if r.connected is None else ("yes" if r.connected else "NO")
            out.append(f"{r.connection:24} {str(r.item):20} {a:>8} {g:>8}  {c}")
        return "\n".join(out)


@dataclass
class Connection:
    """One connection of a placement (the module docstring names them)."""
    name: str
    kind: str                         # "chest" | "machine" | "belt" | "port"
    roles: set                        # {"driver", "consumer"}
    key: str                          # the .fkp entity key it belongs to
    entity: str                       # the layout's prototype
    stand: str                        # what stands in the game (the stand-in, or the entity)
    nets: set = field(default_factory=set)
    items: list = field(default_factory=list)
    rate: float | None = None         # the entity's rate= (the ask, when none is given)
    inst: str = ""
    pos: tuple = (0, 0)               # the holder's origin cell (world)
    tile: tuple = (0, 0)              # a loose belt: its cell
    d: tuple = (0, 0)                 # a loose belt: the belt's direction
    feed_tiles: list = field(default_factory=list)
    open: bool = False                # feed() stands something here
    why: str = ""                     # why a connection is not open (not fed), when it is not
    feedable: bool = True             # a loose belt or pipe: a stand-in could stand here
    parent: str = ""                  # a pair port's lane: the port's key (its rows' connection name)
    # a pair lane's stand-in: the Units of its belt, chest and loader, and the loader's type
    spec: list = field(default_factory=list)
    supply_items: list = field(default_factory=list)   # what a supply puts in (several: a share each)
    item_rates: dict = field(default_factory=dict)      # a metered supply's rate per item, if given
    item_allow: dict = field(default_factory=dict)
    # set by supply/sink
    mode: str | None = None           # "top" | "meter" | "drain" | "cap" | "machine-in" | "machine-out"
    figure: float | None = None       # the meter rate or the cap
    unit: tuple | None = None         # the counted container (or machine): a Unit
    item: str | None = None           # a supplied connection's item
    # bookkeeping between boundaries
    allow: float = 0.0
    post: dict = field(default_factory=dict)
    acc: dict = field(default_factory=dict)
    seen: set = field(default_factory=set)
    pf: int | None = None
    cyc: float = 0.0                  # a machine: crafting cycles so far (ingredients taken)
    attrs: dict = field(default_factory=dict)   # the layout entity's own attrs
    ask: float | None = None          # the rate its sink was capped at (feed's asks or cap=)
    intermittent: bool = False        # its sink proves connection only
    pad: int = 0                      # a capped sink: items of its item that stay in its chest

    @property
    def role(self):
        return "driver" if self.roles == {"driver"} else ("consumer" if self.roles == {"consumer"}
                                                         else "both")


@dataclass
class Placement:
    """A layout placed in the oracle: ``connections`` by name, ``box`` (the first and last cells of
    what it covers, grown by 2), its entities as ``things`` (on world cells), and the paste's
    counts."""
    id: int
    name: str
    at: tuple
    box: tuple
    connections: dict
    things: list
    built: int
    revived: int
    dark: int
    power: dict
    flat: object = None
    layout: object = None
    alias: dict = field(default_factory=dict)    # a loose belt's own name -> its port's key
    groups: dict = field(default_factory=dict)   # a pair port's key -> its lane connections' names
    ports: dict = field(default_factory=dict)    # a port not fed (fluid, pair) -> why

    def connection(self, name):
        name = self.alias.get(name, name)
        if name not in self.connections:
            why = f" ({self.ports[name]})" if name in self.ports else ""
            raise OracleError(f"{self.name}: no connection {name!r}{why}; connections: "
                              f"{', '.join(sorted(self.connections))}")
        return self.connections[name]


_PORTS_LOCK = threading.Lock()
_PORTS_GIVEN = set()            # ports handed to oracles of this process (never twice)


def _free_port(kind=socket.SOCK_STREAM):
    """A port the OS has free now and no other oracle of this process was given. (Another
    process can still take it before the game binds it: the boot then fails and is retried.)"""
    with _PORTS_LOCK:
        for _ in range(50):
            with socket.socket(socket.AF_INET, kind) as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            if port not in _PORTS_GIVEN:
                _PORTS_GIVEN.add(port)
                return port
    raise OracleError("no free port")


def pool(fn, items, n=4):
    """Run ``fn(item)`` for every item, ``n`` at a time, each in its own thread; -> the results
    in ``items``' order, an item whose call raised giving the exception instead (one failure
    never stops the rest). ``fn`` opens its own ``Oracle`` (its own temp folder, ports, game
    process, RCON connection): oracles share nothing but the read-only catalog, and each kills
    only its own game. Threads, not processes: an oracle spends its time waiting on its game
    (each 2.1.26 headless game is one process, about one core), so the GIL is no limit, and no
    second Python process (or console window) is started.

        def one(name):
            with oracle.Oracle(name=name) as o:
                p = o.place(layout_of(name)); o.feed(p)
                return o.measure(p, 3600, warm="settle")
        results = oracle.pool(one, names, n=4)
    """
    from concurrent.futures import ThreadPoolExecutor

    def safe(item):
        try:
            return fn(item)
        except BaseException as exc:            # noqa: BLE001 - returned, not lost
            return exc
    with ThreadPoolExecutor(max_workers=max(1, int(n)), thread_name_prefix="oracle") as ex:
        return list(ex.map(safe, items))


def _install_dir(exe):
    return os.path.dirname(os.path.dirname(os.path.dirname(exe)))


def _nets(net):
    return {n for n in re.split(r"[+|]", net or "") if n}


def _lua_q(s):
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


class Oracle:
    """A private game for testing layouts (the module docstring). ``research``: "none" (every
    recipe enabled, hands 1) or "all"; ``hands=(hand, bulk_hand)`` and ``belt_stack=N`` set the
    force's inserter hand (1 + ``inserter_stack_size_bonus``), bulk hand (1 +
    ``bulk_inserter_capacity_bonus``) and belt stack (1 + ``belt_stack_size_bonus``) directly,
    after any research, so a layout laid for given hands is measured at them; ``o.hands`` and
    every Measurement's ``.hands`` say what the force has. ``mods``: the built-in mods on
    besides base (None: every one the install has); ``chunk``: ticks between the oracle's
    services."""

    def __init__(self, name="oracle", research="none", mods=None, chunk=CHUNK, boot_s=90,
                 exe=None, hands=None, belt_stack=None):
        if research not in ("none", "all"):
            raise OracleError(f"research={research!r}: 'none' or 'all'")
        if hands is not None and (len(hands) != 2 or min(int(h) for h in hands) < 1):
            raise OracleError(f"hands={hands!r}: (hand, bulk hand), each at least 1")
        if belt_stack is not None and int(belt_stack) < 1:
            raise OracleError(f"belt_stack={belt_stack!r}: at least 1")
        self.set_hands = tuple(int(h) for h in hands) if hands is not None else None
        self.set_belt_stack = int(belt_stack) if belt_stack is not None else None
        self.name, self.research, self.chunk, self.boot_s = name, research, int(chunk), boot_s
        self.exe = exe or EXE
        data = os.path.join(_install_dir(self.exe), "data")
        self.mods = tuple(sorted(m for m in (BUILTIN if mods is None else mods)
                                 if os.path.isdir(os.path.join(data, m))))
        self.dir = None
        self.proc = None
        self.r = None
        self.version = None
        self.game = None
        self.hands = None
        self.placements = []
        self._cat = None
        self._dirty = False
        self.boot_seconds = None

    # -- O1: start and destroy --------------------------------------------------------------------
    def _files(self):
        self.dir = tempfile.mkdtemp(prefix=f"fk-oracle-{re.sub(r'[^A-Za-z0-9_-]', '_', self.name)}-")
        write = os.path.join(self.dir, "write")
        os.makedirs(os.path.join(write, "scenarios"))
        os.makedirs(os.path.join(write, "mods"))
        shutil.copytree(os.path.join(ROOT, "scenario", SCENARIO),
                        os.path.join(write, "scenarios", SCENARIO))
        with open(os.path.join(write, "mods", "mod-list.json"), "w", encoding="utf-8") as fh:
            json.dump({"mods": [{"name": "base", "enabled": True}]
                       + [{"name": m, "enabled": m in self.mods} for m in BUILTIN]}, fh)
        with open(os.path.join(self.dir, "config.ini"), "w", encoding="utf-8") as fh:
            fh.write("[path]\nread-data=__PATH__executable__/../../data\n"
                     f"write-data={write.replace(os.sep, '/')}\n")
        with open(os.path.join(self.dir, "server-settings.json"), "w", encoding="utf-8") as fh:
            json.dump({"name": "fk oracle", "description": "private test game",
                       "visibility": {"public": False, "lan": False},
                       "require_user_verification": False, "max_players": 0,
                       "auto_pause": False, "autosave_interval": 0, "autosave_slots": 0}, fh)
        with open(os.path.join(self.dir, "map-gen-settings.json"), "w", encoding="utf-8") as fh:
            json.dump({"seed": 1, "width": 64, "height": 64, "peaceful_mode": True,
                       "no_enemies_mode": True, "starting_area": 1,
                       "autoplace_controls": {"enemy-base": {"frequency": 0, "size": 0}}}, fh)
        self.pw_file = os.path.join(self.dir, "rcon.pw")
        with open(self.pw_file, "w", encoding="utf-8") as fh:
            fh.write(secrets.token_hex(12))

    def __enter__(self):
        for attempt in range(3):
            try:
                return self._enter()
            except OracleError as exc:
                # another process may have bound a port between our pick and the game's
                if attempt == 2 or "exited" not in str(exc):
                    raise
        raise OracleError("unreachable")

    def _enter(self):
        t0 = time.time()
        self._files()
        with open(self.pw_file, encoding="utf-8") as fh:
            pw = fh.read().strip()
        self.rcon_port = _free_port()
        args = [self.exe, "--config", os.path.join(self.dir, "config.ini"),
                "--port", str(_free_port(socket.SOCK_DGRAM)),
                "--rcon-bind", f"127.0.0.1:{self.rcon_port}", "--rcon-password", pw,
                "--server-settings", os.path.join(self.dir, "server-settings.json"),
                "--map-gen-settings", os.path.join(self.dir, "map-gen-settings.json"),
                "--start-server-load-scenario", SCENARIO]
        self.log = open(os.path.join(self.dir, "server.log"), "w", encoding="utf-8")
        try:
            self.proc = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
            while True:
                if self.proc.poll() is not None:
                    raise OracleError(f"the game exited ({self.proc.returncode}): "
                                      + self._log_tail())
                try:
                    self.r = link.Rcon("127.0.0.1", self.rcon_port, self.pw_file, timeout=5.0)
                    if self.r.lua("rcon.print(game.tick)").strip().isdigit():
                        break
                except (OSError, link.LinkError):
                    if self.r is not None:
                        self.r.close()
                    self.r = None
                if time.time() - t0 > self.boot_s:
                    raise OracleError(f"no RCON answer within {self.boot_s} s: " + self._log_tail())
                time.sleep(0.25)
            self._setup()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        self.boot_seconds = time.time() - t0
        return self

    def _log_tail(self):
        try:
            self.log.flush()
            with open(self.log.name, encoding="utf-8", errors="replace") as fh:
                return "".join(fh.readlines()[-8:])
        except OSError:
            return "(no log)"

    def _setup(self):
        got = json.loads(self._lua(f"""
game.tick_paused = true
local f = game.forces['{FORCE}']
if '{self.research}' == 'all' then f.research_all_technologies() end
{f"f.inserter_stack_size_bonus = {self.set_hands[0] - 1} f.bulk_inserter_capacity_bonus = {self.set_hands[1] - 1}" if self.set_hands else ""}
{f"f.belt_stack_size_bonus = {self.set_belt_stack - 1}" if self.set_belt_stack else ""}
local s = game.get_surface('{SURFACE}')
rcon.print(helpers.table_to_json({{mods = script.active_mods, hand = f.inserter_stack_size_bonus,
  bulk = f.bulk_inserter_capacity_bonus, belt = f.belt_stack_size_bonus, surface = s ~= nil,
  lab = s and s.generate_with_lab_tiles}}))
"""))
        if not got.get("surface"):
            raise OracleError("the scenario made no 'oracle' surface")
        mods = got["mods"]
        self.version = mods.get("base")
        self.game = " ".join(f"{m}={v}" for m, v in sorted(mods.items()))
        self.hands = {"hand": 1 + int(got["hand"]), "bulk_hand": 1 + int(got["bulk"]),
                      "belt_stack": 1 + int(got["belt"])}
        # the game ran a few ticks before the first call paused it, as many as the boot took:
        # every oracle starts its work at the same tick, so absolute ticks match between runs
        now = self.tick()
        if now > START_TICK:
            raise OracleError(f"the game was at tick {now} before it was paused (> {START_TICK})")
        self._run(START_TICK - now, now)

    def __exit__(self, *exc):
        if self.r is not None:
            try:
                self.r.close()
            except OSError:
                pass
            self.r = None
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
        if self.proc is not None:
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
        if getattr(self, "log", None):
            self.log.close()
        if self.dir:
            for _ in range(40):                   # Windows keeps the files a moment after exit
                shutil.rmtree(self.dir, ignore_errors=True)
                if not os.path.exists(self.dir):
                    break
                time.sleep(0.25)
        return False

    # -- the game link ----------------------------------------------------------------------------
    def _lua(self, body):
        if self.r is None:
            raise OracleError("the oracle is not running (use it in a with block)")
        reply = self.r.lua(link.assert_safe(body))
        if "Cannot execute command" in reply or reply.startswith("Error"):
            raise OracleError("the game refused a call: " + reply.strip()[:500])
        return reply.strip()

    @property
    def cat(self):
        if self._cat is None:
            from .catalog import Catalog
            self._cat = Catalog.load()
        return self._cat

    def tick(self):
        return int(self._lua("rcon.print(game.tick)"))

    # -- place ------------------------------------------------------------------------------------
    def place(self, layout, at=(0, 0), flat=None):
        """Paste ``layout`` (an ``fkp.Layout`` or a .fkp path) with its origin at cell ``at``,
        revive it, put its module requests in, power it, and find its connections. -> a
        Placement. Raises when a ghost could not be built."""
        lay = fkpmod.load(os.fspath(layout)) if isinstance(layout, (str, os.PathLike)) else layout
        ox, oy = at
        if ox != int(ox) or oy != int(oy):
            raise OracleError(f"at={at}: whole tiles only")
        ox, oy = int(ox), int(oy)
        cat = self.cat
        from .apply import _anchor, scope_area
        # things: the entities on world cells. rows: the same as codec rows, the game's side
        # (each at its game position), for the blueprint and the paste only
        things, rows, original = [], [], {}
        for r in codec.rows_of(lay, cat):
            e = lay.entities[r["src"]]
            x, y = lay.xy(e)
            name, attrs = r["name"], r["attrs"]
            if name in LOGISTIC_CHESTS:
                original[r["src"]] = (name, dict(attrs))
                name, attrs = "steel-chest", {}
            t = Thing(r["src"], name, (x + ox, y + oy), lay.dir(e), attrs)
            gx, gy = _game(cat, t.name, t.cell, t.d)
            things.append(t)
            rows.append(dict(r, name=name, attrs=attrs, x=gx, y=gy))
        if not rows:
            raise OracleError(f"{lay.name}: the layout has no entity")
        area = scope_area(rows, cat, margin=2)
        self._lua(link.lua_generate_area(SURFACE, FORCE, (area[0] - 64, area[1] - 64,
                                                          area[2] + 64, area[3] + 64)))
        bp = codec.blueprint(rows, label=f"oracle {lay.name}",
                             wires=codec.pole_wires(rows, cat),
                             links=codec.links_of(rows, getattr(lay, "wires", ())))
        built = self._lua(link.lua_paste(SURFACE, FORCE, bp, _anchor(rows, cat)))
        if not built.isdigit():
            raise OracleError(f"{lay.name}: the paste failed: {built}")
        rev = self._lua(link.lua_revive(SURFACE, area)).split()
        revived, failed = int(rev[0]), int(rev[1])
        if failed or int(built) != len(rows) or revived != len(rows):
            raise OracleError(f"{lay.name}: {len(rows)} entities, the paste made {built} ghosts, "
                              f"{revived} revived, {failed} could not be built")
        self._lua(_lua_modules(area))
        p = Placement(id=len(self.placements), name=lay.name, at=(ox, oy), box=area, connections={},
                      things=things, built=int(built), revived=revived, dark=0, power={},
                      flat=flat, layout=lay)
        self._connections(p, things, original)
        self._power(p)
        self.placements.append(p)
        self._dirty = True
        return p

    def _connections(self, p, things, original):
        cat = self.cat
        arms = json.loads(self._lua(f"""
local s = game.get_surface('{SURFACE}')
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {_lua_area(p.box)},
                                           type = {{'inserter', 'loader', 'loader-1x1'}}}}) do
  if e.type == 'inserter' then
    out[#out + 1] = {{'i', e.position.x, e.position.y, e.pickup_position.x, e.pickup_position.y,
                      e.drop_position.x, e.drop_position.y}}
  else
    local c = e.loader_container
    out[#out + 1] = {{'l', e.position.x, e.position.y, e.loader_type,
                      c and c.position.x or 0, c and c.position.y or 0, c and 1 or 0}}
  end
end
rcon.print(helpers.table_to_json(out))
""") or "[]")
        at_tile = {}                     # cell -> the Thing that covers it
        for r in things:
            for t in cat.cells(r.name, r.cell, r.d):
                at_tile[t] = r
        connections = {}
        stands = {}                      # holder connection -> the Unit that stands for it
        drops, picks = {}, {}            # cell -> [arm]
        held = set()                     # (role, net) of every holder connection

        def holder_connection(r):
            typ = cat.entity(r.name)["type"]
            if typ not in CHEST_TYPES | MACHINE_TYPES:
                return None
            key = r.key
            if key not in connections:
                name, attrs = original.get(key, (r.name, r.attrs))
                rate = attrs.get("rate")
                try:
                    rate = float(str(rate).rstrip("/s")) if rate is not None else None
                except ValueError:
                    rate = None
                items = [i for i in str(attrs.get("item") or "").split(",") if i]
                connections[key] = Connection(name=key, kind="chest" if typ in CHEST_TYPES else "machine",
                                roles=set(), key=key, entity=name, stand=r.name, rate=rate,
                                items=items, inst=key.rsplit("/", 1)[0] if "/" in key else "",
                                pos=tuple(r.cell), attrs=dict(attrs))
                stands[key] = Unit(r.name, tuple(r.cell), r.d)
            return connections[key]

        # the readbacks below are the game's positions: each is turned into its cell as it is
        # read (_cell), and everything after works on cells
        for a in arms:
            kind = a[0]
            arm = at_tile.get(_cell(a[1], a[2]))
            nets = _nets(arm.attrs.get("net")) if arm else set()
            if kind == "i":
                pick = _cell(a[3], a[4])
                drop = _cell(a[5], a[6])
                picks.setdefault(pick, []).append(arm)
                drops.setdefault(drop, []).append(arm)
                for t, role in ((pick, "driver"), (drop, "consumer")):
                    h = at_tile.get(t)
                    e = holder_connection(h) if h else None
                    if e:
                        e.roles.add(role)
                        e.nets |= nets
                        held |= {(role, n) for n in nets}
            elif a[6]:
                h = at_tile.get(_cell(a[4], a[5]))
                e = holder_connection(h) if h else None
                if e:
                    role = "driver" if a[3] == "output" else "consumer"
                    e.roles.add(role)
                    e.nets |= nets
                    held |= {(role, n) for n in nets}
        # machines joined by pipes: an input fluid box with a neighbour makes the machine a
        # consumer of the neighbours' net, an output one a driver
        fluid = json.loads(self._lua(_LUA_FLUIDS.replace("__AREA__", _lua_area(p.box)))) or {}
        net_fluid = {}                    # net -> fluid, from the machines' boxes
        for m in fluid.get("machines") or []:
            r = at_tile.get(_cell(m["x"], m["y"]))
            e = holder_connection(r) if r else None
            if e is None:
                continue
            for box in m.get("boxes") or []:
                role = {"input": "consumer", "output": "driver"}.get(box.get("type"))
                nets = set()
                for x, y in box.get("nb") or []:
                    nr = at_tile.get(_cell(x, y))
                    if nr:
                        nets |= _nets(nr.attrs.get("net"))
                if role and box.get("nb"):
                    e.roles.add(role)
                    e.nets |= nets
                    held |= {(role, n) for n in nets}
                    for n in nets:
                        if box.get("fluid"):
                            net_fluid[n] = box["fluid"]
        # holders nothing reaches are not connections
        connections = {k: e for k, e in connections.items() if e.roles}
        for e in connections.values():
            e.open = len(e.roles) == 1 and e.entity != "infinity-chest"
        for e in _belt_connections(things, cat):
            # a head a consumer already picks from, or a tail a driver already drops on, is
            # mid-net, not a connection
            touched = e.tile in (picks if "consumer" in e.roles else drops)
            role = next(iter(e.roles))
            if touched:
                e.why = ("an arm already picks from this head" if role == "consumer"
                         else "an arm already drops on this tail")
            elif any((role, n) in held for n in e.nets):
                e.why = f"its net has a holder {role} connection"
            elif any(t in at_tile for t in e.feed_tiles):
                e.why = "the tiles its feed needs are taken"
            # a loose belt or pipe is not a connection of the contract: fed only
            # when a test names it (supply / sink), or as a port given the Flat
            e.feedable = not e.why
            if not e.why:
                e.why = CONTRACT
            e.open = False
            connections[e.name] = e
        # open pipe ends: a pipe's connection with nothing on its far tile
        for k, c in enumerate(fluid.get("open") or []):
            here = _cell(c["x"], c["y"])
            r = at_tile.get(here)
            far = _cell(c["tx"], c["ty"])
            if r is None or far in at_tile:
                continue
            nets = _nets(r.attrs.get("net"))
            u = (far[0] - here[0], far[1] - here[1])
            side = {(0, -1): "n", (1, 0): "e", (0, 1): "s", (-1, 0): "w"}.get(u, str(k))
            has_c = any(("consumer", n) in held for n in nets)
            has_d = any(("driver", n) in held for n in nets)
            role = "driver" if has_c and not has_d else ("consumer" if has_d and not has_c
                                                          else None)
            fl = next((net_fluid[n] for n in sorted(nets) if n in net_fluid), None)
            e = Connection(name=f"{r.key}.{side}", kind="fluid", roles={role or "driver"},
                    key=r.key, entity=r.name, stand="", nets=nets,
                    items=[fl] if fl else [], tile=far, d=u)
            room = [(far[0] + dx, far[1] + dy) for dx in range(-3, 4) for dy in range(-3, 4)
                    if dx * u[0] + dy * u[1] >= 0]
            e.feed_tiles = [far] + [t for t in room if t != far and t not in at_tile]
            if role is None:
                e.why = ("its net has machines on both sides" if has_c else
                         "its net has no machine to say which way it runs")
            elif not fl:
                e.why = "no fluid known for its net"
            # a loose belt or pipe is not a connection of the contract: fed only
            # when a test names it (supply / sink), or as a port given the Flat
            e.feedable = not e.why
            if not e.why:
                e.why = CONTRACT
            e.open = False
            connections[e.name] = e
        p.connections = dict(sorted(connections.items(), key=lambda kv: fkpmod.natural_key(kv[0])))
        if p.flat is not None:
            self._apply_flat(p)
        if any(e.kind in ("chest", "machine") for e in p.connections.values()):
            holders = [e for e in p.connections.values() if e.kind in ("chest", "machine")]
            units = json.loads(self._lua(_lua_units(cat, [stands[e.key] for e in holders]))
                               or "[]")
            for e, u in zip(holders, units):
                if not u:
                    raise OracleError(f"{e.name}: no {e.stand} stands at {e.pos}")
                e.unit = stands[e.key]

    def _apply_flat(self, p):
        """With the Flat: items from its nets, and each open port of a top-level sealed module
        named by its port key (``inst/port``) in place of the loose belt at its edge. The feed
        tiles are standin.feeds' (2.1.26: the loader's halves read from the game as there).
        standin.feeds' entities hold game positions: each is read as a Unit on cells
        (``_stand_unit``)."""
        from . import standin
        cat = self.cat
        for e in p.connections.values():
            e.items = e.items or _flat_items(p.flat, e.key)
        try:
            ents, skipped = standin.feeds(p.flat, p.layout, self.cat, *p.at)
        except Exception as exc:                     # a Flat that is not this layout's
            raise OracleError(f"{p.name}: the Flat does not fit the layout: {exc}") from exc
        for key, why in skipped:
            p.ports[key] = why
        by_port = {}
        for x in ents:
            by_port.setdefault(x["port"], []).append(x)
        byfirst = {e.feed_tiles[0]: e for e in p.connections.values() if e.kind == "belt"}
        connections = dict(p.connections)
        for key, xs in sorted(by_port.items()):
            kinds = sorted(x["k"] for x in xs)
            if kinds == ["pipe"]:
                fe = self._fluid_connection(p, key, xs[0])
                if fe is not None:
                    for k2 in [k2 for k2, e2 in connections.items()
                               if e2.kind == "fluid" and e2.tile == fe.tile and k2 != key]:
                        p.alias[k2] = key
                        connections.pop(k2)
                    connections[key] = fe
                continue
            if kinds == ["belt", "chest", "chest", "loader", "loader"]:
                self._pair_connections(p, key, xs, byfirst, connections)
                continue
            if kinds != ["chest", "loader"]:
                p.ports[key] = f"an unknown stand-in ({', '.join(kinds)}): not fed"
                continue
            ld = next(x for x in xs if x["k"] == "loader")
            lu = _stand_unit(cat, ld)
            d = _STEP[lu.d]
            sgn = 1 if ld["type"] == "output" else -1      # the belt half is ahead of an output
            # the loader's two cells lie along d: its belt half is the one further along sgn * d
            half = max(cat.cells(lu.name, lu.cell, lu.d),
                       key=lambda c: sgn * (c[0] * d[0] + c[1] * d[1]))
            e = byfirst.get(half)
            if e is None:
                # the port's first belt does not run straight out of the edge (a turn: chain-
                # bluchain's sulfur_in enters from the south onto a belt facing west): stand the
                # feed on standin.feeds' tiles, the loader along the port's own direction
                inside = (half[0] + sgn * d[0], half[1] + sgn * d[1])
                found = self._key_at(p, inside)
                row = next((r for r in p.things if r.key == found), None)
                if row is None or cat.entity(row.name)["type"] not in BELT_TYPES:
                    what = f"{row.name} {found}" if row else "nothing"
                    p.ports[key] = (f"no belt at the port's inside tile {inside} ({what} there)")
                    continue
                role = "driver" if ld["type"] == "output" else "consumer"
                step = (-d[0], -d[1]) if role == "driver" else d
                e = Connection(name=key, kind="port", roles={role}, key=found, entity=row.name,
                        stand="", nets=_nets(row.attrs.get("net")), tile=inside, d=d,
                        feed_tiles=[half, (half[0] + step[0], half[1] + step[1]),
                                    (half[0] + 2 * step[0], half[1] + 2 * step[1])])
            connections.pop(e.name, None)
            p.alias[e.name] = key
            e.name, e.kind = key, "port"
            e.open, e.why = True, ""
            e.items = sorted(set(p.flat.ports[key].all_items)) if key in p.flat.ports else e.items
            connections[key] = e
        # with the Flat the design's connections are its ports and its holders: a loose belt inside the
        # layout that is no port (an unused splitter half, a stub) is listed, never fed
        for e in connections.values():
            if e.kind in ("belt", "fluid") and e.name not in p.flat.ports and e.why == CONTRACT:
                e.why = CONTRACT + " (it is at no port of the Flat)"
        p.connections = dict(sorted(connections.items(), key=lambda kv: fkpmod.natural_key(kv[0])))

    def _pair_connections(self, p, key, xs, byfirst, connections):
        """An in port with an item per lane: one driver connection per lane (``<port>.left`` /
        ``<port>.right``, rows under ``<port>``), each a chest and a loader side-loading
        standin.feeds' belt on the port's outside tile."""
        cat = self.cat
        belt = _stand_unit(cat, next(x for x in xs if x["k"] == "belt"))
        o = belt.cell
        old = byfirst.get(o)
        if old is not None:
            connections.pop(old.name, None)
            p.alias[old.name] = key
        chests = [x for x in xs if x["k"] == "chest"]
        loaders = [x for x in xs if x["k"] == "loader"]
        names = []
        for side, c, ld in zip(("left", "right"), chests, loaders):
            name = f"{key}.{side}"
            cu, lu = _stand_unit(cat, c), _stand_unit(cat, ld)
            tiles = {cu.cell, o} | cat.cells(lu.name, lu.cell, lu.d)
            connections[name] = Connection(name=name, kind="lane", roles={"driver"}, key=key, entity="",
                             stand="", items=list(c.get("items") or []), tile=o, open=True,
                             parent=key, spec=[belt, cu, lu, ld["type"]],
                             feed_tiles=sorted(tiles))
            names.append(name)
        p.groups[key] = names

    def _stand_lane(self, p, e):
        """A pair lane's stand-in (the port's belt once, a steel chest and its loader). -> the
        chest's Unit."""
        cat = self.cat
        belt, c, ld, ltype = e.spec
        bpos, cpos, lpos = _lua_pos(cat, belt), _lua_pos(cat, c), _lua_pos(cat, ld)
        got = self._lua(f"""
local s, f = game.get_surface('{SURFACE}'), '{FORCE}'
local function top(names) for _, n in ipairs(names) do if prototypes.entity[n] then return n end end end
local bn = top{{'turbo-transport-belt', 'express-transport-belt', 'fast-transport-belt', 'transport-belt'}}
local ln = top{{'turbo-loader', 'express-loader', 'fast-loader', 'loader'}}
local b = s.find_entities_filtered{{position = {bpos}, type = 'transport-belt'}}[1]
if not b then
  b = s.create_entity{{name = bn, position = {bpos}, force = f,
                      direction = defines.direction.{_DEFINES[belt.d]}}}
end
local c = s.create_entity{{name = 'steel-chest', position = {cpos}, force = f}}
local l = c and s.create_entity{{name = ln, position = {lpos}, force = f,
                                direction = defines.direction.{_DEFINES[ld.d]}, type = '{ltype}'}}
if not (b and c and l) then rcon.print('blocked') return end
l.update_connections()
rcon.print(l.loader_container == c and 'ok' or 'loose')
""")
        if got != "ok":
            raise OracleError(f"{e.name}: could not stand its lane feed: {got}")
        e.stand = "loader + steel-chest, side-loading the port's belt"
        p.__dict__.pop("_tiles", None)
        return c

    def _fluid_connection(self, p, key, x):
        """A fluid port's connection: standin.feeds' pipe tile just outside the port, the module's own
        pipe the tile next to it on the inside. -> End, or None (in p.ports) when that fails."""
        o = _stand_unit(self.cat, x).cell
        inside = [t for t in ((o[0] + 1, o[1]), (o[0] - 1, o[1]), (o[0], o[1] + 1),
                              (o[0], o[1] - 1)) if self._key_at(p, t)]
        if self._key_at(p, o) or len(inside) != 1:
            p.ports[key] = f"its outside tile {o} is taken or has {len(inside)} inside neighbours"
            return None
        u = (o[0] - inside[0][0], o[1] - inside[0][1])            # outward
        room = [(o[0] + dx, o[1] + dy) for dx in range(-3, 4) for dy in range(-3, 4)
                if (dx * u[0] + dy * u[1]) >= 0]
        room = [t for t in room if not self._key_at(p, t)]
        return Connection(name=key, kind="fluid", roles={"consumer" if x["out"] else "driver"}, key=key,
                   entity="pipe", stand="", items=[x["fluid"]], tile=o, d=u, open=True,
                   feed_tiles=[o] + [t for t in room if t != o])

    def _stand_fluid(self, p, e):
        """A pipe on the port's outside tile and a storage tank joined to it (the first spot near
        it, outward, where the tank joins the pipe's fluid segment and merges no other): the
        segment is the connection's counted store. -> the pipe's Unit."""
        cat = self.cat
        ox, oy = e.tile
        pipe = Unit("pipe", (ox, oy))
        # the tank's origin cells to try, nearest first (a 3 x 3 tank stands the same at either
        # facing the Lua tries)
        cands = sorted({(ox + dx, oy + dy) for dx in range(-3, 4) for dy in range(-3, 4)
                        if (dx * e.d[0] + dy * e.d[1]) >= 2},
                       key=lambda c: (abs(c[0] - ox) + abs(c[1] - oy), c))
        spots = ", ".join(_lua_pos(cat, Unit("storage-tank", c)) for c in cands)
        px, py = _game(cat, pipe.name, pipe.cell)
        got = self._lua(_LUA_FLUID_STAND.replace("__X__", str(px))
                        .replace("__Y__", str(py)).replace("__SPOTS__", spots))
        if not got.startswith("ok"):
            raise OracleError(f"{e.name}: could not stand its fluid store: {got}")
        tx, ty = _origin(cat, "storage-tank", *got.split()[1].split(","))
        e.stand = f"pipe + storage-tank {tx},{ty}"
        p.__dict__.pop("_tiles", None)
        return pipe

    def _power(self, p):
        reserved = sorted({t for e in p.connections.values() for t in e.feed_tiles})
        x0, y0, x1, y1 = p.box
        got = json.loads(self._lua(_lua_power((x0 - 4, y0 - 4, x1 + 4, y1 + 4), reserved)))
        p.power = got
        p.dark = int(got.get("dark", 0))
        return got

    # -- O2: supply and sink ----------------------------------------------------------------------
    def supply(self, p, connection, rate=None, item=None):
        """Free supply at the driver connection ``connection`` of ``p``: topped up at every boundary, or
        ``rate`` items/s metered in (a dict {item: items/s} meters each item of a connection that
        carries several on one lane: free or evenly split, such a lane fills with whichever
        item its loader takes first). ``item`` names what to supply where the layout does not."""
        if connection in p.groups:                          # a pair port: each lane, half the rate
            for sub in p.groups[connection]:
                self.supply(p, sub, rate=None if rate is None else rate / len(p.groups[connection]),
                            item=item)
            return p.connections[p.groups[connection][0]]
        e = p.connection(connection)
        if "driver" not in e.roles:
            raise OracleError(f"{connection} is not a driver connection (it is a {e.role} connection)")
        if e.kind == "machine":
            if "consumer" in e.roles:
                raise OracleError(f"{connection}: the machine is fed by its own route; nothing to supply")
            e.mode = "machine-in"
            return e
        e.supply_items = [item] if item else list(e.items)
        if e.kind == "chest" and not e.supply_items and self._requested(e):
            e.supply_items = [self._requested(e)]
        if not e.supply_items:
            raise OracleError(f"{connection}: no item to supply; pass item=")
        e.item = e.supply_items[0]
        if e.kind in ("belt", "port") and e.unit is None:
            e.unit = self._stand_belt(p, e, sink=False)
        if e.kind == "lane" and e.unit is None:
            e.unit = self._stand_lane(p, e)
        if e.kind == "fluid" and e.unit is None:
            e.unit = self._stand_fluid(p, e)
        # a supply starts empty: a metered one must not hand out old stock
        self._lua(f"local e = game.get_surface('{SURFACE}').find_entity({_lua_q(e.unit.name)}, "
                  f"{_lua_pos(self.cat, e.unit)}) "
                  + ("e.clear_fluid_segment_fluid(1) " if e.kind == "fluid" else
                     "e.get_inventory(defines.inventory.chest).clear() ") + "rcon.print(1)")
        e.mode = "top" if rate is None else "meter"
        if isinstance(rate, dict):
            e.item_rates = {it: float(r) for it, r in rate.items()}
            e.supply_items = sorted(e.item_rates)
            e.item = e.supply_items[0]
            e.figure = sum(e.item_rates.values())
        else:
            e.item_rates = {}
            e.figure = None if rate is None else float(rate)
        e.item_allow = {}
        e.allow = 0.0
        e.post = {}
        self._dirty = True
        return e

    def sink(self, p, connection, cap=None, intermittent=False, item=None):
        """A counted sink at the consumer connection ``connection`` of ``p``. ``cap`` items/s, the connection's rate:
        it takes at most that (a few chunks' worth fit in its chest: past them the route backs
        up). ``intermittent=True`` (a connection the designer marks intermittent: connected, owed no
        rate): the chest has room for one item of ``item`` (the connection's expected item when not
        given), made again only at the start of each measured window, so it takes at most one
        item a window and draws nothing from the others. ``cap=math.inf``: a diagnostic that takes
        everything that comes, drained at every boundary; never a default."""
        e = p.connection(connection)
        if "consumer" not in e.roles:
            raise OracleError(f"{connection} is not a consumer connection (it is a {e.role} connection)")
        if e.kind == "machine":
            if "driver" in e.roles:
                raise OracleError(f"{connection}: the machine's output is its own route's; nothing to sink")
            e.mode = "machine-out"
            return e
        if (cap is None) == (not intermittent):
            raise OracleError(f"{connection}: give its rate (cap=) or intermittent=True, one of them")
        if intermittent:
            e.item = item or (self._expected(p, e) or [None])[0]
            if e.item is None:
                raise OracleError(f"{connection}: intermittent, and no known item to prove its "
                                  "connection with; pass item=")
        if e.kind in ("belt", "port") and e.unit is None:
            e.unit = self._stand_belt(p, e, sink=True)
        if e.kind == "fluid":
            return self._sink_fluid(p, e, cap, intermittent)
        find = (f"local e = game.get_surface('{SURFACE}').find_entity({_lua_q(e.unit.name)}, "
                f"{_lua_pos(self.cat, e.unit)}) "
                "local inv = e.get_inventory(defines.inventory.chest) ")
        e.allow = 0.0
        e.ask = None if cap is None or math.isinf(cap) else float(cap)
        e.intermittent = bool(intermittent)
        if intermittent:
            e.mode, e.figure = "intermittent", None
            n = int(self._lua(find + "inv.clear() inv.set_bar(2) local n = prototypes.item["
                              f"{_lua_q(e.item)}].stack_size - 1 if n > 0 then "
                              f"inv.insert{{name = {_lua_q(e.item)}, count = n}} end rcon.print(n)"))
            e.post = {e.item: n} if n else {}
        elif math.isinf(cap):
            e.mode, e.figure = "drain", None
            self._lua(find + "inv.set_bar() rcon.print(1)")
        else:
            e.mode, e.figure = "cap", float(cap)
            e.item = item or (self._expected(p, e) or [None])[0]
            if e.item is None and e.kind != "fluid":
                raise OracleError(f"{connection}: a capped sink pads its chest with its item, and none "
                                  "is known: supply its drivers first, or pass item=")
            # room for a few chunks' worth above a pad of the item, so a consumer the route
            # over-serves fills its buffer within the warm-up, not within the window
            room = math.ceil(e.figure * self.chunk / 60.0) + 2    # scan: a count of items
            e.pad = int(self._lua(find + "inv.clear() inv.set_bar(2) local n = 0 "
                                  + (f"n = math.max(0, prototypes.item[{_lua_q(e.item)}].stack_size"
                                     f" - {room}) if n > 0 then inv.insert{{name = "
                                     f"{_lua_q(e.item)}, count = n}} end " if e.item else "")
                                  + "rcon.print(n)"))
            e.post = {e.item: e.pad} if e.pad else {}
        self._dirty = True
        return e

    def _sink_fluid(self, p, e, cap, intermittent):
        """sink() at a fluid connection: the segment of its pipe and tank is the counted store; a cap
        keeps it full but for a few chunks' worth (as a chest's pad), intermittent but for one
        unit, take-all empties it at every boundary."""
        if e.unit is None:
            e.unit = self._stand_fluid(p, e)
        e.item = e.item or (e.items[0] if e.items else None)
        e.allow = 0.0
        e.ask = None if cap is None or math.isinf(cap) else float(cap)
        e.intermittent = bool(intermittent)
        if intermittent:
            e.mode, e.figure, room = "intermittent", None, 1.0
        elif math.isinf(cap):
            e.mode, e.figure, room = "drain", None, None
        else:
            e.mode, e.figure = "cap", float(cap)
            # two chunks' allowance and two batches: a machine pushes fluid in batches, and with
            # one chunk's worth (2.1.26, lubricant at a rate of 8) the cap held it at 7.08
            room = e.figure * self.chunk / 60.0 * 2 + 20
        find = (f"local e = game.get_surface('{SURFACE}').find_entity('pipe', "
                f"{_lua_pos(self.cat, e.unit)}) ")
        pad = float(self._lua(
            find + "e.clear_fluid_segment_fluid(1) local n = 0 "
            + (f"n = math.max(0, e.get_fluid_segment_capacity(1) - {room}) if n > 0 then "
               f"n = e.add_fluid_segment_fluid(1, {{name = {_lua_q(e.item)}, amount = n}}) end "
               if room is not None else "") + "rcon.print(n)"))
        e.pad = pad
        e.post = {e.item: pad} if pad else {}
        self._dirty = True
        return e

    def _expected(self, p, e):
        """The items a consumer connection should get: its own, the Flat's, else what the drivers on its
        nets carry."""
        if e.items:
            return list(e.items)
        got = set()
        for d in p.connections.values():
            if "driver" in d.roles and d.nets & e.nets:
                got |= set(d.items) | ({d.item} if d.item else set())
                if d.kind == "machine" and not d.items:
                    recipe = self.inspect(p, d.name).get("recipe")
                    if recipe:
                        rec = json.loads(self._lua(_lua_recipe(recipe)))
                        got |= {name for name, _a in rec["products"]}
                if d.kind == "chest" and not d.items:
                    it = self._requested(d)
                    if it:
                        got.add(it)
        return sorted(got)

    def feed(self, p, flat=None, asks=None, items=None, supply="asks"):
        """Supply every open driver connection of ``p`` and sink every open consumer connection. A consumer
        takes at most its rate (``asks``, else its ``rate=``); one whose rate is None is
        intermittent (``sink``). A driver with a rate (stated supply: ``asks``, else its
        ``rate=``) is metered in at that rate with ``supply="asks"`` (the default) and supplied
        freely with ``supply="free"``; a driver with no rate is supplied freely either way.
        ``items``: the item for driver ends whose item the layout does not say (one name, or
        end -> name). An end whose item cannot be known is not fed: it is left
        ``open=False`` with ``why`` saying so, and feed goes on. ``asks`` values may be figures,
        dicts with a ``rate`` key (the corpus's asks.json rows), or None: no rate, so free
        supply at a driver and intermittent at a consumer. -> {connection: mode}."""
        if supply not in ("asks", "free"):
            raise OracleError(f"supply={supply!r}: 'asks' or 'free'")
        if flat is not None and p.flat is None:
            p.flat = flat
            self._apply_flat(p)
        out = {}
        for e in p.connections.values():
            if e.open and "driver" in e.roles:
                it = items.get(e.name) if isinstance(items, dict) else items
                if e.kind != "machine" and not (it or e.items or e.item or
                                                (e.kind == "chest" and self._requested(e))):
                    e.open, e.why = False, "no item known to supply (feed's items= names one)"
                    continue
                rate = _ask(asks, e, None) if supply == "asks" and e.kind != "machine" else None
                if (supply == "asks" and not it and len(e.items) > 1 and asks
                        and all((e.name, x) in asks for x in e.items)):
                    rate = {x: _ask(asks, e, x) for x in e.items}
                    if any(v is None for v in rate.values()):
                        rate = None
                self.supply(p, e.name, rate=rate, item=it)
        for e in p.connections.values():
            if e.open and "consumer" in e.roles:
                ask = _ask(asks, e, None)
                if e.kind != "machine" and not (e.item or self._expected(p, e)) and                         not (ask is not None and math.isinf(ask)):
                    e.open, e.why = False, ("no item known for its sink (its pad or its "
                                            "connection check): supply its drivers first, or "
                                            "sink it by name with item=")
                    continue
                self.sink(p, e.name, cap=ask, intermittent=ask is None)
        for e in p.connections.values():
            if e.open:
                out[e.name] = e.mode + (f" {e.figure:g}/s" if e.figure is not None else "")
        if any(e.kind in ("belt", "port") and e.unit is not None for e in p.connections.values()):
            self._power(p)
        return out

    @staticmethod
    def _requested(e):
        """The first item a (swapped) requester chest's request filters name, from its .fkp
        ``config=``."""
        try:
            cfg = json.loads(e.attrs.get("config") or "{}")
        except ValueError:
            return None
        for sec in (cfg.get("request_filters") or {}).get("sections") or []:
            for fl in sec.get("filters") or []:
                if fl.get("name"):
                    return fl["name"]
        return None

    def _stand_belt(self, p, e, sink):
        """A steel chest and a loader at loose belt ``e``. -> the chest's Unit."""
        cat = self.cat
        a, b, c = e.feed_tiles
        # the loader's belt half on a (just past the head, or just before the tail), its
        # container half on b, the chest on c; it faces along the belt either way
        facing = _DIR_OF[tuple(e.d)]
        loader = Unit("loader", _origin_on(cat, "loader", facing, (tuple(a), tuple(b))), facing)
        chest = Unit("steel-chest", tuple(c))
        ltype = "input" if sink else "output"
        got = self._lua(f"""
local s, f = game.get_surface('{SURFACE}'), '{FORCE}'
local function top(names) for _, n in ipairs(names) do if prototypes.entity[n] then return n end end end
local ln = top{{'turbo-loader', 'express-loader', 'fast-loader', 'loader'}}
local c = s.create_entity{{name = 'steel-chest', position = {_lua_pos(cat, chest)}, force = f}}
if not c then rcon.print('no chest') return end
local l = s.create_entity{{name = ln, position = {_lua_pos(cat, loader)}, force = f,
                          direction = defines.direction.{_DEFINES[facing]}, type = '{ltype}'}}
if not l then c.destroy() rcon.print('no loader') return end
l.update_connections()
rcon.print(c.unit_number .. ' ' .. l.name .. ' ' .. (l.loader_container == c and c.unit_number or 0))
""")
        parts = got.split()
        if len(parts) != 3 or not parts[0].isdigit():
            raise OracleError(f"{e.name}: could not stand its feed: {got}")
        if parts[2] != parts[0]:
            raise OracleError(f"{e.name}: the loader ({parts[1]}) is not on its chest "
                              f"(container {parts[2]}, chest {parts[0]})")
        e.stand = f"{parts[1]} + steel-chest"
        return chest

    # -- readings (O3: a reading a test needs is a call, not Lua) ---------------------------------
    # All read-only, at the tick the game stands at (a chunk boundary), nothing registered.
    def _row(self, p, key):
        key = p.alias.get(key, key)
        e = p.connections.get(key)
        row = next((r for r in p.things if r.key == (e.key if e else key)), None)
        if row is None:
            raise OracleError(f"{p.name}: no entity {key!r}")
        return row

    def _key_at(self, p, cell):
        """The .fkp key (or the stand-in's connection name) of what stands on world cell ``cell``."""
        if not hasattr(p, "_tiles"):
            tiles = {}
            for r in p.things:
                for t in self.cat.cells(r.name, r.cell, r.d):
                    tiles[t] = r.key
            for e in p.connections.values():
                if e.unit and e.kind in ("belt", "port"):
                    tiles[tuple(e.unit.cell)] = e.name + " (stand-in)"
            p._tiles = tiles
        return p._tiles.get(tuple(cell))

    def inspect(self, p, key):
        """What stands for the layout entity ``key`` (a connection name or any .fkp entity key) of
        ``p``, as a dict; fields an entity lacks are left out:

        - every entity: name, position (its origin cell), status (``defines.entity_status``
          name);
        - a machine or beacon: modules {item: n}, speed_bonus, productivity_bonus,
          consumption_bonus, recipe, products_finished, bonus_progress, and holds {item: n}
          over its other inventories (fuel, input, output);
        - a belt, underground or splitter: lanes, one {item: n} per transport line (a belt's
          line 1 is its left lane looking downstream, 2 its right; an underground and a splitter
          have more lines, in the game's order);
        - an inserter: held {item, count} (None when empty), pickup and drop: the .fkp key of
          the entity there (or None), with pickup_position and drop_position (the cells the
          points are on);
        - a container: contents {item: n} and bar (usable slots)."""
        row = self._row(p, key)
        gx, gy = _game(self.cat, row.name, row.cell, row.d)
        got = json.loads(self._lua(_LUA_INSPECT.replace("__NAME__", _lua_q(row.name))
                                   .replace("__X__", str(gx)).replace("__Y__", str(gy)))
                         or "{}")
        if not got:
            raise OracleError(f"{p.name}: {key} does not stand in the game")
        # the game's positions in the reading, as cells: the entity's origin, and the cell each
        # of an inserter's points is on
        got["position"] = list(_origin(self.cat, row.name, *got["position"], row.d))
        for k in ("pickup_position", "drop_position"):
            if got.get(k):
                got[k] = list(_cell(*got[k]))
        for k in ("modules", "contents", "holds"):
            if isinstance(got.get(k), list):
                got[k] = _counts(got[k]) if got[k] else {}
        if "lanes" in got:
            got["lanes"] = [_counts(x) if isinstance(x, list) else dict(x) for x in got["lanes"]]
        for k in ("pickup", "drop"):
            if f"{k}_target" in got:
                t = got.pop(f"{k}_target")
                got[k] = self._key_at(p, _cell(t[1], t[2])) or t[0] if t else None
        return got

    def census(self, p):
        """{entity type: {status: n}} over the placement's box (the layout and the oracle's
        stand-ins in it): how many inserters wait for source items, for space, work, have no
        power; machines by status. Entities without a status count as ``-``."""
        got = json.loads(self._lua(f"""
local s = game.get_surface('{SURFACE}')
local names = {{}}
for k, v in pairs(defines.entity_status) do names[v] = k end
local out = {{}}
for _, e in pairs(s.find_entities_filtered{{area = {_lua_area(p.box)}, force = '{FORCE}'}}) do
  local ok, st = pcall(function() return e.status end)
  local k = (ok and st and names[st]) or '-'
  out[e.type] = out[e.type] or {{}}
  out[e.type][k] = (out[e.type][k] or 0) + 1
end
rcon.print(helpers.table_to_json(out))
""") or "{}")
        return {t: dict(v) for t, v in sorted(got.items())} if isinstance(got, dict) else {}

    def flow(self, p, keys, ticks, strict=True):
        """Items that entered each belt tile of ``keys`` (.fkp keys of transport belts) over the
        next ``ticks`` ticks, counted exactly: the belt reads its contents in pulse mode (the
        items entering it each tick) into an arithmetic combinator that adds its own output back
        (a counter), stood beside it with its power; the counters are read at the window's two
        connections. -> {key: {item: items/s}}. Per tile, not per lane (the game's pulse has no lane).
        Exact on a belt that does not stop (a free-flowing or steadily drained line: 15.000 and
        6.000 on every tile); on the 8to8 trunk, where arms pick and the belt backs up, a tile
        read 6.93 after one reading 5.58 with nothing joining between (2.1.26): there the pulse
        is not a flow (the cause, stop-and-go movement, is a guess, not checked).
        The combinator's one-tick delay shifts the window one tick earlier, the same at both
        connections. New counters run 2 ticks before the window: wired to a belt that holds items, a
        counter counts them once at its first tick. The counters stay for later calls; the game advances (``advance``) meanwhile.
        ``strict=False``: a tile with no room for its counter within 3 tiles reads None instead
        of raising."""
        ticks = int(ticks)
        if ticks <= 0:
            raise OracleError("ticks must be > 0")
        counters = p.__dict__.setdefault("_counters", {})
        new = [k for k in keys if k not in counters]
        for k in new:
            row = self._row(p, k)
            if row.name not in ("transport-belt", "fast-transport-belt",
                                "express-transport-belt", "turbo-transport-belt"):
                raise OracleError(f"{k}: flow counts transport belts only ({row.name})")
            gx, gy = _game(self.cat, row.name, row.cell, row.d)
            pos = self._lua(_LUA_COUNTER.replace("__NAME__", _lua_q(row.name))
                            .replace("__X__", str(gx)).replace("__Y__", str(gy)))
            if not pos or pos.startswith("no"):
                if strict:
                    raise OracleError(f"{k}: no room for its counter within 3 tiles ({pos})")
                counters[k] = None
                continue
            # the counter's position, read back: kept as its Unit on cells
            counters[k] = Unit(_COUNTER[0], _origin(self.cat, _COUNTER[0], *pos.split(","),
                                                    _COUNTER[1]), _COUNTER[1])
        if new:
            x0, y0, x1, y1 = p.box
            got = json.loads(self._lua(_lua_power((x0 - 4, y0 - 4, x1 + 4, y1 + 4), [])))
            if int(got.get("dark", 0)):
                raise OracleError(f"{p.name}: counters without power: {got.get('darks')}")
            if hasattr(p, "_tiles"):
                del p._tiles
            # a counter wired to a belt that already holds items counts them once at its first
            # tick (2.1.26: a full yellow tile, 8 items): let that pass before the window
            self.advance(2)

        live = [k for k in keys if counters.get(k)]

        def read():
            spots = ", ".join(_lua_pos(self.cat, counters[k]) for k in live)
            return json.loads(self._lua(_LUA_READ_COUNTERS.replace("__SPOTS__", spots)) or "[]")

        a = read()
        self.advance(ticks)
        b = read()
        secs = ticks / 60.0
        out = {k: None for k in keys}
        for k, x, y in zip(live, a, b):
            x, y = _counts(x), _counts(y)
            out[k] = {it: (y.get(it, 0) - x.get(it, 0)) / secs for it in sorted(set(x) | set(y))}
        return out

    # -- O4: time ---------------------------------------------------------------------------------
    def advance(self, ticks):
        """Run the game ``ticks`` ticks exactly, servicing every supplied and sunk connection at each
        chunk boundary. -> the tick it stands at."""
        ticks = int(ticks)
        if ticks < 0:
            raise OracleError("ticks must be >= 0")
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
        return now

    def _run(self, n, now):
        self._lua(f"game.speed = {SPEED} game.ticks_to_run = {n} rcon.print(1)")
        want = now + n
        t0 = time.time()
        while True:
            t = int(self._lua("rcon.print(game.tick)"))
            if t >= want:
                break
            if time.time() - t0 > 120:
                raise OracleError(f"the game did not reach tick {want} in 120 s (at {t})")
            time.sleep(0.002)
        if t != want:
            raise OracleError(f"the game ran past tick {want} to {t}")

    def _service(self, dt, now, reset=False):
        """Top up, meter, drain and read every served connection at tick ``now``, ``dt`` ticks after the
        last service."""
        connections = [e for p in self.placements for e in p.connections.values()
                if e.mode or (e.kind == "machine" and e.unit)]
        if not connections:
            return
        ops = []
        secs = dt / 60.0
        cat = self.cat
        for e in connections:
            if e.kind == "machine":
                ops.append(f"{{'k', {_ref(cat, e.unit)}, {_lua_q(e.mode or '')}}}")
            elif e.kind == "fluid":
                if e.mode in ("meter", "cap"):
                    e.allow += e.figure * secs
                ops.append(f"{{'f', {_ref(cat, e.unit)}, {_lua_q(e.item)}, {_lua_q(e.mode)}, "
                           f"{e.allow!r}, {e.pad!r}, {1 if reset else 0}}}")
            elif e.mode == "top":
                ops.append(f"{{'t', {_ref(cat, e.unit)}, {_lua_items(e.supply_items)}, -1}}")
            elif e.mode == "meter" and e.item_rates:
                for it, r in e.item_rates.items():
                    e.item_allow[it] = e.item_allow.get(it, 0.0) + r * secs
                ns = "{" + ", ".join(str(int(e.item_allow[it])) for it in e.supply_items) + "}"
                ops.append(f"{{'t', {_ref(cat, e.unit)}, {_lua_items(e.supply_items)}, {ns}}}")
            elif e.mode == "meter":
                e.allow += e.figure * secs
                ops.append(f"{{'t', {_ref(cat, e.unit)}, {_lua_items(e.supply_items)}, "
                           f"{int(e.allow)}}}")
            elif e.mode == "drain":
                ops.append(f"{{'d', {_ref(cat, e.unit)}, -1, '', 0}}")
            elif e.mode == "cap":
                e.allow += e.figure * secs
                ops.append(f"{{'d', {_ref(cat, e.unit)}, {int(e.allow)}, {_lua_q(e.item or '')}, "
                           f"{e.pad}}}")
            elif e.mode == "intermittent":
                ops.append(f"{{'p', {_ref(cat, e.unit)}, {_lua_q(e.item)}, {1 if reset else 0}}}")
        got = json.loads(self._lua(_LUA_SERVICE.replace("__OPS__", ", ".join(ops))
                                   .replace("__TOP__", str(TOP_STACKS))))
        for e, g in zip(connections, got):
            if not isinstance(g, dict):
                raise OracleError(f"{e.name}: its entity is gone")
            have = _counts(g.get("have"))
            if e.kind == "machine":
                # products_finished counts every finished set of products, the productivity
                # bonus's extra sets too (2.1.26: 4 prod modules, +40%, read 1.4 sets a cycle);
                # the cycles that took ingredients are (products_finished + bonus_progress) /
                # (1 + productivity): the bonus fills by the productivity at each cycle
                pf = int(g["pf"])
                prod = float(g.get("prod") or 0.0)
                cyc = (pf + float(g.get("bp") or 0.0)) / (1.0 + prod)
                if e.pf is not None and e.acc is not None:
                    e.acc["sets"] = e.acc.get("sets", 0) + pf - e.pf
                    e.acc["cycles"] = e.acc.get("cycles", 0.0) + cyc - e.cyc
                e.pf, e.cyc = pf, cyc
                if g.get("recipe"):
                    e.acc["recipe"] = g["recipe"]
                continue
            if "driver" in e.roles:
                if e.kind == "fluid":
                    puts = {e.item: g.get("put", 0)}
                else:
                    puts = _counts(g.get("put")) if isinstance(g.get("put"), (dict, list)) else {}
                put = sum(puts.values())
                # what left between the last service and this one
                if e.post:
                    for it in set(e.post) | set(have):
                        out = e.post.get(it, 0) - have.get(it, 0)
                        if out:
                            e.acc[it] = e.acc.get(it, 0) + out
                            e.seen.add(it)
                if e.mode == "top" and e.post and any(have.get(it, 0) == 0
                                                      for it in (e.supply_items or [e.item])):
                    raise OracleError(f"{e.name}: its supply ran dry within a chunk "
                                      f"({self.chunk} ticks): shorten the chunk")
                if e.mode == "meter" and e.item_rates:
                    for it in e.item_allow:
                        e.item_allow[it] = min(e.item_allow[it] - puts.get(it, 0), 1.0)
                elif e.mode == "meter":
                    e.allow = min(e.allow - put, 1.0)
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
                    e.allow = min(e.allow - sum(removed.values()), 1.0)
                if e.kind == "fluid" and e.mode == "intermittent":
                    e.post = {e.item: float(g["room"])} if g.get("reset") else dict(have)
                elif e.mode == "intermittent":
                    e.post = {e.item: int(g["room"])} if g.get("reset") else dict(have)
                else:
                    e.post = {it: have.get(it, 0) - removed.get(it, 0) for it in have}

    # -- O5: measure ------------------------------------------------------------------------------
    def measure(self, p, ticks, asks=None, warm=0, settle_max=None, settle_tol=0.01,
                settle_n=3):
        """Run ``warm`` ticks, then ``ticks`` ticks counted. -> Measurement of Row(end, item,
        asked, got, connected, intermittent) per measured connection of ``p`` and item, got in items/s
        over the counted ticks; ``connected`` (consumer connections) is whether an item of that kind
        arrived in the window, None for a driver. An intermittent sink gets its room for one item
        back at the window's first tick.

        ``warm="settle"``: no guessed warm-up. Windows of ``ticks`` run back to back until the
        mean of the last ``settle_n`` windows (default 3) has every **settling row** within
        ``settle_tol`` (relative) or one item over those windows of the mean of the ``settle_n``
        before (so a row with few events a window, a machine making a few packs, is judged over
        a longer span, and one equal pair on a plateau is not enough); the mean of the last
        ``settle_n`` windows is returned with ``settled=True`` (its ``start`` their first tick,
        its ``ticks`` their length). ``settle_n=1``: window against window. Settling rows are the rows with an ask (consumers and
        stated drivers), else every chest, belt, port and fluid connection's rows; a machine's own rows
        (crafts a window, which step by whole crafts) never hold it back. At ``settle_max`` ticks
        (default ten windows, at least an hour of game time) the last window is returned with
        ``settled=False``. All in ticks, so deterministic. The Measurement records ``windows``
        (how many ran), ``start`` (the returned window's first tick) and ``settled``."""
        if p.dark:
            raise OracleError(f"{p.name}: {p.dark} powered entities have no power "
                              f"({p.power.get('darks')})")
        ticks = int(ticks)
        if ticks <= 0:
            raise OracleError("ticks must be > 0")
        if warm == "settle":
            limit = int(settle_max) if settle_max else max(10 * ticks, 216000)
            k = max(1, int(settle_n))
            floor = 60.0 / (k * ticks)                 # one item over k windows, in items/s
            wins, t0 = [], self.tick()
            keep = _settling(p)
            while True:
                wins.append(self._window(p, ticks, asks))
                last = _mean(wins[-k:])
                if len(wins) >= 2 * k and _settled(_mean(wins[-2 * k:-k]), last, settle_tol,
                                                   floor, keep):
                    last.settled = True
                    break
                if self.tick() - t0 + ticks > limit:
                    last.settled = False
                    break
            last.windows = len(wins)
            return last
        if warm:
            self.advance(warm)
        m = self._window(p, ticks, asks)
        m.windows, m.settled = 1, None
        return m

    def _window(self, p, ticks, asks):
        """One counted window of ``ticks`` from the tick the game stands at."""
        start = self.tick()
        self._service(0, start, reset=True)
        self._dirty = False
        for e in p.connections.values():
            e.acc, e.seen = {}, set()
        self.advance(ticks)
        secs = ticks / 60.0
        rows = []
        recipes = {}
        for e in p.connections.values():
            if e.kind == "machine":
                recipe = e.acc.get("recipe")
                if not recipe:
                    rows.append(Row(e.name, None, _ask(asks, e, None), 0.0,
                                    False if "consumer" in e.roles else None))
                    continue
                if recipe not in recipes:
                    recipes[recipe] = json.loads(self._lua(_lua_recipe(recipe)))
                rec = recipes[recipe]
                for role, side, n in (("consumer", "ingredients", e.acc.get("cycles", 0.0)),
                                      ("driver", "products", e.acc.get("sets", 0))):
                    if role in e.roles:
                        for it, amount in rec[side]:
                            rows.append(Row(e.name, it, _ask(asks, e, it), n * amount / secs,
                                            n > 0 if role == "consumer" else None))
                continue
            if not e.mode:
                continue
            items = sorted(set(e.seen) | ({e.item} if e.item else set()) | set(e.items)) or [None]
            cons = "consumer" in e.roles
            for it in items:
                asked = None if e.intermittent else _ask(asks, e, it)
                rows.append(Row(e.parent or e.name, it, asked, e.acc.get(it, 0) / secs,
                                e.acc.get(it, 0) > 0 if cons else None, e.intermittent))
        return Measurement(rows, self.version, self.game, start, ticks,
                           {n: e for n, e in p.connections.items()}, self.hands)


# -- helpers --------------------------------------------------------------------------------------
def _lua_items(items):
    return "{" + ", ".join(_lua_q(i) for i in items) + "}"


def _mean(ms):
    """The Measurement over consecutive windows ``ms``: each row's got the mean (the counts over
    their whole span), connected if any window saw an item."""
    if len(ms) == 1:
        return ms[0]
    first, n = ms[-1], len(ms)
    order, by = [], {}
    for m in ms:
        for r in m:
            k = (r.connection, r.item)
            if k not in by:
                order.append(k)
                by[k] = []
            by[k].append(r)
    rows = []
    for k in order:
        rs = by[k]
        gots = [r.got for r in rs]
        got = None if any(g is None for g in gots) else sum(gots) / n   # a window without the
        conn = None if rs[-1].connected is None else any(r.connected for r in rs)   # row: 0
        rows.append(rs[-1]._replace(got=got, connected=conn))
    return Measurement(rows, first.version, first.game, ms[0].start,
                       sum(m.ticks for m in ms), first.connections, first.hands)


def _settling(p):
    """A row filter: the rows that hold settling back (``measure``)."""
    kinds = {n: e.kind for n, e in p.connections.items()}
    for g, subs in p.groups.items():
        kinds[g] = "lane"

    def keep(rows):
        asked = [r for r in rows if r.asked is not None]
        if asked:
            return asked
        return [r for r in rows if kinds.get(r.connection) != "machine"]
    return keep


def _settled(a, b, tol, floor, keep=None):
    """Every settling row of window ``b`` within ``tol`` (relative) or ``floor`` (items/s) of
    ``a``'s."""
    keep = keep or (lambda rows: rows)
    was = {(r.connection, r.item): r.got for r in keep(a)}
    now = {(r.connection, r.item): r.got for r in keep(b)}
    if set(was) != set(now):
        return False
    for k, g in now.items():
        w = was[k]
        if g is None or w is None:
            if g != w:
                return False
            continue
        if abs(g - w) > max(tol * max(abs(g), abs(w)), floor + 1e-12):
            return False
    return True


def _ask(asks, e, item):
    """The ask of connection ``e`` (for ``item``): asks[(connection, item)], asks[connection], asks[inst], else the
    entity's rate=. A pair port's lane: asks[(port, item)], else its own, else the port's
    figure over its two lanes."""
    if e.parent and asks:
        for k in ((e.parent, item), e.name):
            if k in asks:
                v = asks[k]
                v = v.get("rate") if isinstance(v, dict) else v
                return None if v is None else float(v)
        if e.parent in asks:
            v = asks[e.parent]
            v = v.get("rate") if isinstance(v, dict) else v
            return None if v is None else float(v) / 2    # scan: a rate
    if asks:
        for k in ((e.name, item), e.name, (e.inst, item), e.inst):
            if k in asks:
                v = asks[k]
                if isinstance(v, dict):
                    v = v.get("rate")
                return None if v is None else float(v)
    return e.ask if e.ask is not None else e.rate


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


def _flat_items(flat, key):
    items = set()
    for n in getattr(flat, "nets", {}).values():
        for k, it in list(n.drivers) + list(n.consumers):
            if k == key and it:
                items.add(it)
    return sorted(items)


def _belt_connections(things, cat):
    """End candidates at the open tails and heads of the belts among ``things`` (module
    docstring)."""
    belts = {}                                   # cell -> (thing, d, kind, ugtype, its cells)
    for r in things:
        typ = cat.entity(r.name)["type"]
        if typ not in BELT_TYPES:
            continue
        d = _STEP.get(r.d or 0)
        if d is None:
            continue
        ug = r.attrs.get("ug") if typ == "underground-belt" else None
        own = cat.cells(r.name, r.cell, r.d)
        for t in own:
            belts[t] = (r, d, typ, ug, own)

    def outputs_into(src, t):
        """The belt piece on ``src`` puts its items onto tile ``t``."""
        b = belts.get(src)
        if not b:
            return False
        _r, d, typ, ug, _own = b
        if typ == "underground-belt" and ug == "in":
            return False
        return (src[0] + d[0], src[1] + d[1]) == t

    def accepts(t, d):
        """The piece on ``t`` takes items coming in moving along ``d``."""
        b = belts.get(t)
        if not b:
            return False
        _r, bd, typ, ug, _own = b
        if bd == (-d[0], -d[1]):
            return False
        if typ == "splitter":
            return bd == d
        if typ == "underground-belt" and ug == "out" and bd == d:
            return False
        return True

    out = []
    for t, (r, d, typ, ug, own) in sorted(belts.items(), key=lambda kv: kv[0]):
        key = r.key
        nets = _nets(r.attrs.get("net"))
        half = ""
        if typ == "splitter":
            # a splitter's two cells lie across its direction: the left half is the one on the
            # left of the other, looking downstream
            other = next(c for c in own if c != t)
            side = (t[0] - other[0]) * _LEFT[d][0] + (t[1] - other[1]) * _LEFT[d][1]
            half = ".left" if side > 0 else ".right"
        fed = any(outputs_into((t[0] + v[0], t[1] + v[1]), t) for v in _STEP.values())
        if not fed and not (typ == "underground-belt" and ug == "out"):
            a = (t[0] - d[0], t[1] - d[1])
            out.append(Connection(name=f"{key}.in{half}", kind="belt", roles={"driver"}, key=key,
                           entity=r.name, stand="", nets=nets, tile=t, d=d,
                           feed_tiles=[a, (a[0] - d[0], a[1] - d[1]),
                                       (a[0] - 2 * d[0], a[1] - 2 * d[1])]))
        if not (typ == "underground-belt" and ug == "in"):
            a = (t[0] + d[0], t[1] + d[1])
            if not accepts(a, d):
                out.append(Connection(name=f"{key}.out{half}", kind="belt", roles={"consumer"}, key=key,
                               entity=r.name, stand="", nets=nets, tile=t, d=d,
                               feed_tiles=[a, (a[0] + d[0], a[1] + d[1]),
                                           (a[0] + 2 * d[0], a[1] + 2 * d[1])]))
    return out


def _ref(cat, u):
    """A Unit -> a Lua table {name, x, y}: its name and game position."""
    x, y = _game(cat, u.name, u.cell, u.d)
    return "{" + f"{_lua_q(u.name)}, {x}, {y}" + "}"


def _lua_units(cat, units):
    rows = ", ".join(_ref(cat, u) for u in units)
    return f"""
local s = game.get_surface('{SURFACE}')
local out = {{}}
for i, t in ipairs({{{rows}}}) do
  local e = s.find_entity(t[1], {{t[2], t[3]}})
  out[i] = e and e.unit_number or 0
end
rcon.print(helpers.table_to_json(out))
"""


def _lua_modules(area):
    """Put a paste's module requests (item-request proxies) straight in (standin.lua_supply's)."""
    return f"""
local s = game.get_surface('{SURFACE}')
local n = 0
for _, p in pairs(s.find_entities_filtered{{area = {_lua_area(area)}, name = 'item-request-proxy'}}) do
  local t = p.proxy_target
  if t and t.valid then
    for _, plan in pairs(p.insert_plan or {{}}) do
      for _, at in pairs((plan.items and plan.items.in_inventory) or {{}}) do
        local inv = t.get_inventory(at.inventory)
        local slot = inv and inv[at.stack + 1]
        if slot and slot.set_stack{{name = plan.id.name, count = at.count or 1,
                                   quality = plan.id.quality or 'normal'}} then n = n + 1 end
      end
    end
    p.destroy()
  end
end
rcon.print(n)
"""


def _lua_power(box, reserved):
    """Free power over ``box`` (first and last cells): an energy interface on each pole network
    of the layout that has none, then a substation + energy interface (a 4 x 2 spot off the
    ``reserved`` cells) near each powered entity still unconnected. -> JSON {eei, subs, dark,
    darks}; ``darks`` names up to five dark entities with the tile each stands on."""
    res = ", ".join(f"['{x},{y}'] = true" for x, y in reserved)
    return f"""
local s, f = game.get_surface('{SURFACE}'), '{FORCE}'
local area = {_lua_area(box)}
local reserved = {{{res}}}
local out = {{eei = 0, subs = 0, dark = 0, darks = {{}}}}
local function eei(pos)
  local e = s.create_entity{{name = 'electric-energy-interface', position = pos, force = f}}
  e.power_production = {POWER}
  e.electric_buffer_size = {POWER}
  return e
end
local fed = {{}}
for _, e in pairs(s.find_entities_filtered{{area = area, name = 'electric-energy-interface'}}) do
  if e.electric_network_id then fed[e.electric_network_id] = true end
end
for _, p in pairs(s.find_entities_filtered{{area = area, type = 'electric-pole'}}) do
  local id = p.electric_network_id
  if id and not fed[id] then
    for r = 0, 3 do for dy = -r, r do for dx = -r, r do
      if not fed[id] and math.max(math.abs(dx), math.abs(dy)) == r then
        local pos = {{math.floor(p.position.x) + dx + 1, math.floor(p.position.y) + dy + 1}}
        local ok = true
        for i = -1, 0 do for j = -1, 0 do
          if reserved[(pos[1] + i) .. ',' .. (pos[2] + j)] then ok = false end
        end end
        if ok and s.can_place_entity{{name = 'electric-energy-interface', position = pos, force = f}} then
          local e = eei(pos)
          if e.electric_network_id == id then fed[id] = true out.eei = out.eei + 1 else e.destroy() end
        end
      end
    end end end
  end
end
local function unpowered()
  local list = {{}}
  for _, e in pairs(s.find_entities_filtered{{area = area, force = f}}) do
    local pr = e.prototype
    if pr.electric_energy_source_prototype and e.type ~= 'electric-energy-interface'
        and not (e.is_connected_to_electric_network() and fed[e.electric_network_id or -1]) then
      list[#list + 1] = e
    end
  end
  return list
end
local function free(x, y)
  for i = 0, 3 do for j = 0, 1 do if reserved[(x + i) .. ',' .. (y + j)] then return false end end end
  return s.can_place_entity{{name = 'substation', position = {{x + 1, y + 1}}, force = f}}
     and s.can_place_entity{{name = 'electric-energy-interface', position = {{x + 3, y + 1}}, force = f}}
end
for _ = 1, 400 do
  local dark = unpowered()
  if #dark == 0 then break end
  local e = dark[1]
  local cx, cy = math.floor(e.position.x), math.floor(e.position.y)
  local done = false
  for r = 1, 9 do
    for dy = -r, r do for dx = -r, r do
      if not done and math.max(math.abs(dx), math.abs(dy)) == r and free(cx + dx - 2, cy + dy - 1) then
        local x, y = cx + dx - 2, cy + dy - 1
        local sub = s.create_entity{{name = 'substation', position = {{x + 1, y + 1}}, force = f}}
        local ei = eei({{x + 3, y + 1}})
        if ei.electric_network_id then fed[ei.electric_network_id] = true end
        out.subs = out.subs + 1
        done = true
      end
    end end
    if done then break end
  end
  if not done then break end
end
for _, e in pairs(unpowered()) do
  out.dark = out.dark + 1
  if #out.darks < 5 then out.darks[#out.darks + 1] = e.name .. '@' .. math.floor(e.position.x) .. ',' .. math.floor(e.position.y) end
end
rcon.print(helpers.table_to_json(out))
"""


#: one boundary's service: ops {'t', unit, item, n}: n < 0 tops the chest up to __TOP__ stacks,
#: else inserts n; {'d', unit, n}: n < 0 drains, else removes up to n; {'k', unit, mode}: a
#: machine's products_finished and recipe, its ingredients topped up (machine-in) or its output
#: emptied (machine-out). Each -> {have, put | took, free, half | pf, recipe}.
_LUA_SERVICE = """
local out = {}
local function contents(inv) local c = {} for _, x in pairs(inv.get_contents()) do
  c[x.name] = (c[x.name] or 0) + x.count end return c end
for i, op in ipairs({__OPS__}) do
  local e = game.get_surface('oracle').find_entity(op[2][1], {op[2][2], op[2][3]})
  if not e then out[i] = false
  elseif op[1] == 'k' then
    local r = e.get_recipe and e.get_recipe()
    if not r and e.type == 'furnace' and e.previous_recipe then r = e.previous_recipe end
    local rn = nil
    if r then
      if type(r.name) == 'string' then rn = r.name elseif r.name then rn = r.name.name end
    end
    if op[3] == 'machine-in' and r then
      local rp = prototypes.recipe[rn]
      for _, ing in pairs(rp.ingredients) do
        if ing.type == 'item' then
          local want = math.max(ing.amount * 20, prototypes.item[ing.name].stack_size)
          local have = e.get_item_count(ing.name)
          if have < want then e.insert{name = ing.name, count = want - have} end
        end
      end
    elseif op[3] == 'machine-out' then
      local inv = e.get_output_inventory()
      if inv then inv.clear() end
    end
    out[i] = {pf = e.products_finished, recipe = rn or '', bp = e.bonus_progress or 0,
              prod = e.productivity_bonus or 0}
  elseif op[1] == 'f' then
    -- a fluid end: op = {'f', ref, fluid, mode, allowance, pad, reset}
    local f = e.get_fluid_segment_fluid(1)
    local a = f and f.amount or 0
    local nm = (f and f.name) or op[3]
    local cap = e.get_fluid_segment_capacity(1)
    local mode = op[4]
    local put, took, room = 0, 0, nil
    local function set(x) e.clear_fluid_segment_fluid(1)
      if x > 0 then e.add_fluid_segment_fluid(1, {name = op[3], amount = x}) end end
    if mode == 'top' then
      if cap - a > 0 then put = e.add_fluid_segment_fluid(1, {name = op[3], amount = cap - a}) end
    elseif mode == 'meter' then
      if op[5] > 0 then put = e.add_fluid_segment_fluid(1, {name = op[3], amount = op[5]}) end
    elseif mode == 'drain' then
      took = a
      if a > 0 then e.clear_fluid_segment_fluid(1) end
    elseif mode == 'cap' then
      took = math.max(0, math.min(op[5], a - op[6]))
      if took > 0 then set(a - took) end
    elseif mode == 'intermittent' and op[7] == 1 then
      room = math.max(0, cap - 1)
      set(room)
    end
    local have = {}
    if a > 0 then have[nm] = a end
    local tk = {}
    if took > 0 then tk[nm] = took end
    out[i] = {have = have, put = put, took = tk, reset = room ~= nil, room = room, half = false}
  elseif op[1] == 'p' then
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local room = nil
    if op[4] == 1 then
      inv.clear()
      room = prototypes.item[op[3]].stack_size - 1
      if room > 0 then inv.insert{name = op[3], count = room} end
    end
    out[i] = {have = have, reset = op[4] == 1, room = room}
  elseif op[1] == 't' then
    -- op = {'t', ref, {items}, n}: n < 0 tops each item up to its share of __TOP__ stacks; else
    -- n items in all, shared out in order (the first ones get the remainder)
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local k = #op[3]
    local put = {}
    for j, it in ipairs(op[3]) do
      local n = op[4]
      if type(n) == 'table' then
        n = n[j]
      elseif n < 0 then
        n = math.max(1, math.floor(__TOP__ / k)) * prototypes.item[it].stack_size - (have[it] or 0)
      else
        n = math.floor(op[4] / k) + ((j <= op[4] % k) and 1 or 0)
      end
      put[it] = 0
      if n > 0 then put[it] = inv.insert{name = it, count = n} end
    end
    out[i] = {have = have, put = put}
  else
    local inv = e.get_inventory(defines.inventory.chest)
    local have = contents(inv)
    local free = inv.count_empty_stacks()
    local half = free * 2 < #inv
    local took = {}
    if op[3] < 0 then
      for n, c in pairs(have) do took[n] = c end
      inv.clear()
    else
      local left = op[3]
      local names = {}
      for n, _ in pairs(have) do names[#names + 1] = n end
      table.sort(names)
      for _, n in ipairs(names) do
        local spare = have[n] - ((n == op[4]) and op[5] or 0)
        if left > 0 and spare > 0 then
          local k = inv.remove{name = n, count = math.min(left, spare)}
          took[n] = k
          left = left - k
        end
      end
    end
    out[i] = {have = have, took = took, free = free, half = half}
  end
end
rcon.print(helpers.table_to_json(out))
"""


_LUA_INSPECT = """
local s = game.get_surface('oracle')
local e = s.find_entity(__NAME__, {__X__, __Y__})
if not e then rcon.print('{}') return end
local function try(f) local ok, v = pcall(f) if ok then return v end return nil end
local function list(inv) local c = {} for _, x in pairs(inv.get_contents()) do
  c[#c + 1] = {name = x.name, count = x.count} end return c end
local out = {name = e.name, position = {e.position.x, e.position.y}}
out.status = try(function() for k, v in pairs(defines.entity_status) do
  if v == e.status then return k end end end)
if e.type == 'transport-belt' or e.type == 'underground-belt' or e.type == 'splitter' then
  out.lanes = {}
  for i = 1, e.get_max_transport_line_index() do
    out.lanes[i] = list(e.get_transport_line(i))
  end
elseif e.type == 'inserter' then
  local h = e.held_stack
  out.held = h.valid_for_read and {item = h.name, count = h.count} or nil
  local function at(t, pos) if t then return {t.name, t.position.x, t.position.y} end
    return nil end
  out.pickup_target = at(e.pickup_target) or at(s.find_entities_filtered{position = e.pickup_position,
    limit = 1}[1])
  out.drop_target = at(e.drop_target) or at(s.find_entities_filtered{position = e.drop_position,
    limit = 1}[1])
  out.pickup_position = {e.pickup_position.x, e.pickup_position.y}
  out.drop_position = {e.drop_position.x, e.drop_position.y}
elseif e.type == 'container' or e.type == 'logistic-container' or e.type == 'infinity-container' then
  local inv = e.get_inventory(defines.inventory.chest)
  out.contents = list(inv)
  out.bar = inv.get_bar() - 1
else
  local inv = try(function() return e.get_module_inventory() end)
  if inv then out.modules = list(inv) end
  -- every inventory but the modules': what the machine holds (fuel, input, output)
  out.holds = {}
  for i = 1, 10 do
    local v = try(function() return e.get_inventory(i) end)
    if v and v ~= inv then for _, x in pairs(v.get_contents()) do
      out.holds[#out.holds + 1] = {name = x.name, count = x.count} end end
  end
  out.speed_bonus = try(function() return e.speed_bonus end)
  out.productivity_bonus = try(function() return e.productivity_bonus end)
  out.consumption_bonus = try(function() return e.consumption_bonus end)
  out.products_finished = try(function() return e.products_finished end)
  out.bonus_progress = try(function() return e.bonus_progress end)
  local r = try(function() return e.get_recipe() end)
  out.recipe = r and r.name or nil
end
rcon.print(helpers.table_to_json(out))
"""

#: the placement's machines' fluid boxes (production type, filter fluid, neighbours' positions)
#: and its pipes' connections with no target -> JSON {machines: [...], open: [...]}
_LUA_FLUIDS = """
local s = game.get_surface('oracle')
local out = {machines = {}, open = {}}
for _, e in pairs(s.find_entities_filtered{area = __AREA__, force = 'oracle'}) do
  local ok, n = pcall(function() return e.fluids_count end)
  if ok and n and n > 0 then
    if e.type == 'assembling-machine' or e.type == 'furnace' then
      local m = {x = e.position.x, y = e.position.y, boxes = {}}
      for i = 1, n do
        local okp, pr = pcall(function() return e.get_fluid_box_prototype(i) end)
        if okp and type(pr) == 'table' and pr[1] then pr = pr[1] end
        local okt, pt = pcall(function() return pr.production_type end)
        local box = {type = okp and okt and pt or nil, nb = {}}
        local okf, f = pcall(function() return e.get_fluid_filter(i) end)
        box.fluid = okf and f and f.name or nil
        local okn, nbs = pcall(function() return e.get_fluid_box_neighbours(i) end)
        for _, r in pairs(okn and nbs or {}) do
          local t = r.entity or r.target or r[1]
          if t and t.valid then box.nb[#box.nb + 1] = {t.position.x, t.position.y} end
        end
        m.boxes[#m.boxes + 1] = box
      end
      out.machines[#out.machines + 1] = m
    elseif e.type == 'pipe' or e.type == 'pipe-to-ground' then
      -- a pipe joined on exactly one side ends on the opposite side; a pipe-to-ground ends
      -- where its one normal connection has nothing
      for i = 1, n do
        local okc, cs = pcall(function() return e.get_fluid_box_pipe_connections(i) end)
        local free, joined = {}, 0
        for _, c in pairs(okc and cs or {}) do
          if c.connection_type == 'normal' then
            if c.target then joined = joined + 1 else free[#free + 1] = c end
          end
        end
        local ends = {}
        if e.type == 'pipe-to-ground' then ends = free
        elseif joined == 1 and #free == 3 then
          for _, c in pairs(free) do
            local dx, dy = c.target_position.x - e.position.x, c.target_position.y - e.position.y
            local back = nil
            for _, d in pairs(cs) do if d.target then back = d end end
            if back and math.abs((back.target_position.x - e.position.x) + dx) < 0.01
                and math.abs((back.target_position.y - e.position.y) + dy) < 0.01 then
              ends[#ends + 1] = c
            end
          end
        end
        for _, c in pairs(ends) do
          out.open[#out.open + 1] = {x = e.position.x, y = e.position.y,
                                     tx = c.target_position.x, ty = c.target_position.y}
        end
      end
    end
  end
end
rcon.print(helpers.table_to_json(out))
"""

#: a pipe at __X__, __Y__ and a storage tank at the first of __SPOTS__ (either facing) that joins
#: the pipe's fluid segment and merges no other -> "ok x,y" | why
_LUA_FLUID_STAND = """
local s, f = game.get_surface('oracle'), 'oracle'
local pipe = s.create_entity{name = 'pipe', position = {__X__, __Y__}, force = f}
if not pipe then rcon.print('no room for the pipe') return end
local function segs()
  local ids = {}
  for _, x in pairs(s.find_entities_filtered{position = {__X__, __Y__}, radius = 8}) do
    local ok, id = pcall(function() return x.has_fluid_segment(1) and x.get_fluid_segment_id(1) end)
    if ok and id then ids[id] = true end
  end
  local n = 0 for _ in pairs(ids) do n = n + 1 end
  return n
end
local before = segs()
for _, c in ipairs({__SPOTS__}) do
  for _, d in ipairs({defines.direction.north, defines.direction.east}) do
    if s.can_place_entity{name = 'storage-tank', position = c, force = f, direction = d} then
      local t = s.create_entity{name = 'storage-tank', position = c, force = f, direction = d}
      if t.get_fluid_segment_id(1) == pipe.get_fluid_segment_id(1) and segs() == before then
        rcon.print('ok ' .. t.position.x .. ',' .. t.position.y) return
      end
      t.destroy()
    end
  end
end
pipe.destroy()
rcon.print('no spot joins the pipe alone')
"""

#: a pulse-reading belt into a self-adding arithmetic combinator, on the first free spot within
#: 3 tiles -> "x,y" of the combinator
_LUA_COUNTER = """
local s, f = game.get_surface('oracle'), 'oracle'
local b = s.find_entity(__NAME__, {__X__, __Y__})
if not b then rcon.print('no belt') return end
local spot = nil
for r = 1, 3 do for dy = -r, r do for dx = -r, r do
  if not spot and math.max(math.abs(dx), math.abs(dy)) == r then
    local pos = {math.floor(__X__) + dx + 0.5, math.floor(__Y__) + dy + 1}
    if s.can_place_entity{name = 'arithmetic-combinator', position = pos, force = f,
                          direction = defines.direction.south} then spot = pos end
  end
end end end
if not spot then rcon.print('no room') return end
local c = s.create_entity{name = 'arithmetic-combinator', position = spot, force = f,
                          direction = defines.direction.south}
local cb = b.get_or_create_control_behavior()
cb.read_contents = true
cb.read_contents_mode = defines.control_behavior.transport_belt.content_read_mode.pulse
c.get_control_behavior().parameters = {first_signal = {type = 'virtual', name = 'signal-each'},
  second_constant = 1, operation = '*', output_signal = {type = 'virtual', name = 'signal-each'}}
local W = defines.wire_connector_id
b.get_wire_connector(W.circuit_red, true).connect_to(c.get_wire_connector(W.combinator_input_red, true))
c.get_wire_connector(W.combinator_output_red, true).connect_to(c.get_wire_connector(W.combinator_input_red, true))
rcon.print(c.position.x .. ',' .. c.position.y)
"""

#: each counter's output signals -> [[{name, count}], ...]
_LUA_READ_COUNTERS = """
local s = game.get_surface('oracle')
local out = {}
for i, p in ipairs({__SPOTS__}) do
  local c = s.find_entity('arithmetic-combinator', p)
  local n = c and c.get_circuit_network(defines.wire_connector_id.combinator_output_red)
  local row = {}
  for _, sig in pairs((n and n.signals) or {}) do
    if sig.signal.type == nil or sig.signal.type == 'item' then
      row[#row + 1] = {name = sig.signal.name, count = sig.count}
    end
  end
  out[i] = row
end
rcon.print(helpers.table_to_json(out))
"""


def _lua_recipe(name):
    return f"""
local r = prototypes.recipe[{_lua_q(name)}]
local out = {{ingredients = {{}}, products = {{}}}}
for _, x in pairs(r.ingredients) do out.ingredients[#out.ingredients + 1] = {{x.name, x.amount}} end
for _, x in pairs(r.products) do
  local a = x.amount or ((x.amount_min + x.amount_max) / 2)
  out.products[#out.products + 1] = {{x.name, a * (x.probability or 1)}}
end
rcon.print(helpers.table_to_json(out))
"""
