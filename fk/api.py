"""What a make script may use: the one list (B18, B7, B8).

    from fk.api import *

The functions and data shapes named here are part of the spec: changing one is a change to
``SPEC.md`` (B18, D3). ``docs/API.md`` describes each, field by field (``tools/api_doc.py``
writes it from the docstrings). Every toolkit command is one of these functions, and the
command line prints what the function returns (B7).

Each step is a function from documented data to documented data (B8): the netlist (``Design``),
the ask table (``AskTable``), the routes (``Routed``), the layout rows (``Layout``). A step never
changes what it was given (B19). Under ``fk compile`` each is wrapped by the run context (B20);
run bare, the same call returns the same value (B21).
"""
from __future__ import annotations

import functools
from dataclasses import dataclass as _dataclass, field as _field
from .compile.context import step as _step, say, finding, Stopped, out_dir, stop_requested
from .compile.checks import checks as _checks, stop_on, CHECKS, Checked
from .compile.patch import patch as _patch, Patched
from .compile.write import write_layout as _write_layout, Written
from .report import Finding, Misuse, Broken, DESIGN_BOUND, LIMITED, UNRESOLVED
from .geom import Cell, Step, Dir, Edge, Box, Cells, Piece, Transform, Node
from .design.model import (Design, Instance, Port, Net, Connection, PowerNet, Signal, WireNet,
                           WireEnd, Setting, Seed, RailPort, Track)
from .design.elaborate import elaborate as _elaborate
from .design import search as _search, edit as _edit, power as _power
from .layout import Layout, Entity, InstRec, WireRec, loads as layout_loads, dumps as layout_dumps
from .layout import text as _text, ops as _ops
from .asks import AskRow, AskNet, AskTable
from .asks import step as _asks, policy as _policy
from .router import Options, Effort, Obstacles, Routed, RouteRec, UnitRec, Plan
from .router.options import Scoped
from .router import calls as _router, standing as _standing, seeds as _seeds
from .rail import lay as _rlay
from .rail.lay import Tracked, TrackRec, JunctionRec
from .judge import Judged, JudgeRow, JudgeNet, Verdict
from .judge import calls as _judge
from .judge.ends import Ends, EndRow
from .covers import Cover
from .covers import power as _cpower, robots as _crobots, beacons as _cbeacons
from .circuits import place as _place
from .circuits.place import Wired
from .circuits import ride as _ride
from .picture.picture import picture as _picture
from .picture.picture import Picture
from .picture.plan import draw as _draw, Drawing
from .facts.catalog import Catalog                         # the game's data: Catalog.load() (B18)
from .terrain import Terrain, load as _tload                # Z3: one call gives the contents
from .terrain import save as _tsave
from .ratio import ratio as _ratio, Ratio, RatioRow, material_cost
from .rate_plan import rate_plan as _rate_plan, RatePlan, RateRow, MachineRun
from .oracle.oracle import Oracle, measure
from .force import force, Force, NoForce                    # F2: the compile states its force
from .force import stated as force_stated
from .oracle.lua_mode import lua_mode
from .oracle.trains import run_trains, TrainRun            # O9
from .oracle.waves import run_waves, WaveRun, Wave         # O10
from .oracle.oracle import Measurement

# -- the steps (B8) --------------------------------------------------------------------------

def _file(path, what, made_by=""):
    """``path`` when it names a file. A path that names none is a misuse (B16) whose message
    gives the full path looked at, the folder the script runs in (a path is taken from there)
    and what makes such a file."""
    # TEST: B16 tests/test_api_paths.py a path that names no file says where it looked
    import os
    if not os.path.isfile(path):
        raise Misuse(f"no {what} at {os.path.abspath(path)}: a path is taken from the folder "
                     f"the script runs in, {os.getcwd()}", advice=made_by)
    return path


def read_terrain(path):                                     # -> Terrain (Z3)
    """The contents of a terrain file (``fk terrain read AREA -o FILE``, ``write_terrain``):
    the ground of an area as documented data (``Terrain``)."""
    return _tload(_file(path, "terrain file", "`fk terrain read X0,Y0,X1,Y1 -o FILE` keeps one"))


def _read_by(source) -> str:
    """A digest of what an elaboration of ``source`` may read: the source itself, then every
    .fk and .ent file beside it and in the library. The step's saved result is keyed on it
    (U1), so an edit to an imported file or an entity list is seen, and two sources in one
    folder are two designs."""
    import hashlib
    import os
    if not isinstance(source, str):
        return ""
    h = hashlib.sha256()
    try:                                    # which of the folder's files is the source
        with open(source, "rb") as fh:
            h.update(b"source\0" + fh.read() + b"\0")
    except OSError:
        pass
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
    for root in (os.path.dirname(os.path.abspath(source)), lib):
        for d, _dirs, files in sorted(os.walk(root)):
            for f in sorted(files):
                if f.endswith((".fk", ".ent")):
                    with open(os.path.join(d, f), "rb") as fh:
                        h.update(f.encode() + b"\0" + fh.read())
    return h.hexdigest()


@_dataclass(frozen=True)
class _Where:
    """The path an elaboration reads from. It is in no key (U1): the key holds what was read
    (``read``), not where it stood."""
    path: str = _field(metadata={"key": False})


@_step("elaborate")
def _elaborate_keyed(source, params=None, *, read="", **kw):
    if isinstance(source, _Where):
        source = source.path
    return _elaborate(source, params, **kw)


def elaborate(source, params=None, **kw):                  # source -> Design
    """``fk.design.elaborate.elaborate`` as a step. ``module=KIND`` (B9): the module kind alone,
    its body the top level in its own frame, ``params`` its parameters."""
    where = _Where(_file(source, "design")) if isinstance(source, str) else source
    return _elaborate_keyed(where, params, read=_read_by(source), **kw)
asks = _step("asks")(_asks.asks)                            # Design -> AskTable (A3)


def _asking(fn):
    """The router call, asked the run's stop request between nets (B6, B20). The request is
    added inside the step, so it is in no key; a ``stop=`` the script gives is asked as well.
    Without a run it is always False (``stop_requested``)."""
    @functools.wraps(fn)
    def call(*args, stop=None, **kw):
        own = stop
        return fn(*args, stop=(lambda: stop_requested() or (own is not None and bool(own()))), **kw)
    return call


plan_routes = _step("plan_routes")(_router.plan_routes)     # -> Plan (standing/seed planning)
lay_tracks = _step("lay_tracks")(_rlay.lay_tracks)          # -> Tracked (RL9-RL12)
route = _step("route")(_asking(_router.route))              # -> Routed (B9: a whole compile)
route_unit = _step("route_unit")(_asking(_router.route_unit))   # B9: one unit
route_net = _step("route_net")(_asking(_router.route_net))  # B9: one net


def route_module(source, kind, params=None, *, options: Options = Options(), committed=None,
                 catalog=None, stop=None):                  # -> Routed (B9, pass 44)
    """One module kind routed alone, in its own frame (B9): ``source`` (a ``.fk`` path) is
    elaborated with the module ``kind`` as its top level and ``params`` its parameters
    (``elaborate(..., module=kind)``), its edge ports the ends of its nets, its asks its own (A5),
    and routed with ``options`` on ``committed`` (a layout routed before), without a plan: the
    player's seeds stand, a net the module's own pieces carry is carried, and a toolkit route
    standing in ``committed`` is placed fresh, not kept (S2). The result's layout is the module's;
    ``place_routes`` puts its routes at each copy of it in the outer design, where a top-level
    route given a plan (``plan_routes``) keeps them and ends the outer legs at the module's
    ports; without a plan they are placed fresh like any toolkit route."""
    # TEST: B9 tests/test_router_p44_hierarchy.py a module routed alone is complete with its
    #       ports as ends, and its routes placed at every copy are kept by the top-level route
    d = elaborate(source, params, module=kind)
    t = asks(d)
    return route(d, standing_layout(d, committed), t, options=options, catalog=catalog,
                 stop=stop)


def standing_tier(layout, net, catalog=None):               # -> belt name | None (P2)
    """The belt tier ``net`` stands at in ``layout`` (its fastest belt's), for a make script to
    read and name (card 0033; ``RouteRec.tier`` gives it for every routed net)."""
    from .router.tiers import stands_at
    from .facts.catalog import Catalog
    return stands_at(layout, catalog if catalog is not None else Catalog.load(), net)


judge = _step("judge", judged=True)(_judge.judge)           # -> Judged, the verdict (J1, J5)
judge_unit = _step("judge_unit")(_judge.judge_unit)         # B9, A8
judge_net = _step("judge_net")(_judge.judge_net)            # B9
ends = _step("ends")(_judge.ends)                           # E1
place_poles = _step("place_poles")(_cpower.place_poles)     # Q1
place_roboports = _step("place_roboports")(_crobots.place_roboports)
place_beacons = _step("place_beacons")(_cbeacons.place_beacons)
from .covers.standing import join_standing                  # noqa: E402  (Q3, X1): what a
#                                       reading shows standing, in a layout, for the covers
place_wires = _step("place_wires")(_place.place_wires)              # Y9, Y18 (ride=, span=)
checks = _step("checks")(_checks)                           # B10
patch = _step("patch")(_patch)                              # B14
write_layout = _step("write_layout", save=False)(_write_layout)   # B3, B4, I1
picture = _step("picture", save=False)(_picture)      # V7, V9
draw = _step("draw", save=False)(_draw)               # V10: a plan, with no game
ratio = _step("ratio")(_ratio)                              # K24
rate_plan = _step("rate_plan")(_rate_plan)                  # K24: the rates a built design runs at

# -- checks as calls (B10, Q11) --------------------------------------------------------------

check_power = _cpower.check_power
check_robots = _crobots.check_robots
check_beacons = _cbeacons.check_beacons
from .covers.budget import power_budget, check_power_budget, PowerBudget  # noqa: E402  (Q14):
#                                       what each power net makes against what it draws


def check_ground(layout, ground, catalog=None, *, paste=False):  # -> [Finding] (Z9)
    """Where the game would not let a piece of ``layout`` stand on ``ground``, a terrain the
    script hands over (``read_terrain``, ``platform_ground``): a surface condition its properties
    fail, a footprint on empty space, a thruster's or collector's edge rule, a cliff under a
    footprint. Findings with code ``ground``; also the ``ground`` check of ``checks(...,
    ground=)``. The toolkit draws nothing from ground it was not handed (Z4). ``paste=True``
    judges the ground as the layout's paste leaves it (K26, ``with_foundation`` over every cell
    the layout occupies): on a platform only a piece on an island stands on empty space, and a
    piece in a thruster's exhaust or a collector's mouth breaks its rule."""
    # TEST: Z9 K26 tests/test_api_p63_platform.py with paste=True a piece joined to the
    #       foundation is not on empty space, one on an island is, one in an exhaust breaks it
    from .compile.checks import ground_findings as _gf
    if paste and ground is not None:
        from .terrain import platform as _tplat
        if catalog is None:
            from .facts.catalog import Catalog
            catalog = Catalog.load()
        under = set()
        for e in layout.entities.values():
            try:
                under |= {tuple(c) for c in layout.cells(catalog, e)}
            except (ValueError, KeyError, AttributeError):
                continue                # the invariants check reports an entity it cannot place
        ground, _islands = _tplat.with_foundation(ground, under)
    return _gf(layout, ground, catalog)

# -- searching and changing step data (B11, B12, B13) ----------------------------------------

search = _search.search
add_instance = _edit.add_instance
add_net = _edit.add_net
add_connection = _edit.add_connection                       # N6
alter = _edit.alter
remove_net = _edit.remove_net                               # B12, card 0035
remove_instance = _edit.remove_instance                     # B12, card 0035
not_flowing = _edit.not_flowing                             # Y11
automatic_ask = _policy.automatic                           # P1: the policy a script may replace

# -- what stands (S4, S5, S6) ----------------------------------------------------------------

seed = _edit.seed
unroute = _edit.unroute
hold = _edit.hold
unhold = _edit.unhold
seed_lines = _seeds.seed_lines                              # fk seeds
standing_layout = _standing.standing_layout                 # the committed layout as an input (U1)

# -- layouts (B4, G17, Q2) -------------------------------------------------------------------

select = _ops.select
merge = _ops.merge
place_into = _ops.place_into                                     # design= names by the outer groups (B9)
place_routes = _ops.place_routes                            # B9: a module's routes at one copy
turned = _ops.turned
read_layout = _text.load
power_ids = _power.ids_of_layout                            # M26, M31
power_switches = _power.switches_of                         # Q12: the switch sides a cover wires
power_poles = _ride.power_poles                             # Y18: the poles a wire spans

# -- the planner and its plans (K1-K24) -----------------------------------------------------

from .planner.plan import Plan, PlanError                   # noqa: E402  (K1-K5)
from .planner.game import PlannerGame                       # noqa: E402  (K10-K13)
from .planner.record import (PlayRecord, ActionRow, IntervalRow, ViewRow,  # noqa: E402
                             Comparison as PlayComparison, INTERVAL_TICKS as _INTERVAL)


def start_planner(folder, *, map_file=None, factorio=None, kickoff=None, map_gen=None,
                  kit=None, player_map=None):               # -> PlannerGame (K10)
    """Start the planner, a private game of the run (K10): a headless server with its write-data
    in ``<folder>/planner``, time stopped, from the run's map ``map_file`` (default
    ``<folder>/map.zip``) at its first tick, or with no map from the planner's own scenario (a
    lab surface on a force of its own, everything researched). ``factorio``: the executable
    (default env ``FK_FACTORIO`` or the Steam install). The game's ``stop()`` stops it; the
    script that started it stops it.

    ``kickoff`` (True, or a map seed): begin fresh instead, where the folder has no start yet: a
    new nauvis from ``map_gen`` (a dict of map-gen settings; default the library's
    ``kit/map-gen.json``), nothing researched, saved as ``bare``, then the kit set up by the Lua
    file ``kit`` (default the library's ``kit/kickoff.lua``) and saved as ``start``; the game's
    ``kickoff_report`` says what the kit built and what failed. Later starts of the folder begin
    from that ``start``; a plan's ``from start`` plays from it. The fresh map holds one offline
    player of the force, so the game charts and radars reveal ground; ``player_map=False``
    makes it with none, and ``player_map=FILE`` from another bare map that holds a player."""
    from .planner import game as _pgame
    return _pgame.start(folder, map_file=map_file, factorio=factorio, kickoff=kickoff,
                        map_gen=map_gen, kit=kit, player_map=player_map)


def attach_planner(folder, *, factorio=None):               # -> PlannerGame
    """A handle on the planner of ``folder`` that is already running (``fk sim start``)."""
    from .planner import game as _pgame
    return _pgame.attach(folder, factorio=factorio)


def parse_plan(text):                                       # -> Plan (K1-K5)
    """A plan from its text. A wait that nothing waits on is refused before anything runs
    (K5): ``PlanError`` names the line and what to write instead."""
    from .planner import plan as _pplan
    return _pplan.parse(text)


def read_plan(path):                                        # -> Plan
    """A plan from its file (``parse_plan`` of the file's text)."""
    with open(path, encoding="utf-8") as f:
        return parse_plan(f.read())


def play(plan, game, *, record=None, resume=True, echo=None, base_dir=".", folder=None,
         interval=_INTERVAL, capital=3600, look=600):       # -> PlayRecord (K6-K9, K18-K22)
    """Play a plan (a ``Plan`` or its text) on the planner ``game``. ``record``: a path the
    play's record is saved to (JSON lines, K22); ``resume``: a plan with a ``from`` line resumes
    from its newest checkpoint (K8); ``echo(line)`` gets each line as it is made; ``base_dir``
    is where the plan's file names are read from; ``folder``: the game folder (default the
    game's); ``interval``: the record's fixed interval of game time in ticks (K19; default 3600,
    one game minute); ``capital``: the interval of the record's capital reads in ticks (K19;
    default 3600, 60 game seconds; 0: none; read them with ``capital_reads``); ``look``: the
    time between two looks at the game in ticks while a statement waits on a condition (K7;
    default 600, 10 game seconds; 60 looks every game second, 1 at least). Returns the
    ``PlayRecord``; its ``undone`` holds a line for each statement never done (K9). A play that
    stops on a failure raises it, after saving the record with the reason in ``stopped``."""
    from .planner import play as _pplay
    return _pplay.play(plan, game, record=record, resume=resume, echo=echo, base_dir=base_dir,
                       folder=folder, interval=interval, capital=capital, look=look)


def capital_reads(record):                                  # -> [dict] (K19)
    """The capital reads of a play's record (a ``PlayRecord`` or its file's path), oldest
    first: raw counts of what the force owned at each read, unpriced. Each is a dict ``{tick,
    since, seconds, machines, units, infra, items, robots, research}``; the keys are
    written down in SPEC K19 and ``fk.planner.capital.read``."""
    from .planner import capital as _pcap
    return _pcap.reads(record)


def read_record(path):                                      # -> PlayRecord (K22)
    """A play's record from its file: one row for each action, interval and view."""
    from .planner import record as _precord
    return _precord.load(path)


def compare_plays(a, b):                                    # -> Comparison (K23)
    """Two plays' records compared: each named action's done times, and each item's totals at
    the same game times."""
    from .planner import record as _precord
    return _precord.compare(a, b)


def record_table(record, items=None, *, columns=None, step=1, extra=()):   # -> lines (K22, K27)
    """The lines a player reads of a record, made from it alone (K27): a row for each interval
    (every ``step``-th, and the last, where ``step`` is above 1) with its game time to the
    second, what was made of each chosen item since the row above (``items``, else every
    item the play made, most made first; ``columns`` keeps that many), ghosts, robots busy of all and research;
    ``power``, ``pollution`` and ``evolution`` among ``items`` add the columns of K33; a line at
    each action's time with its words and under it everything it found; a line at each view's
    time with its result in full; the reason where the play stopped on a failure; each
    never-done line. ``extra`` adds columns: ``(heading, cells)`` each, ``cells`` one for each
    interval row of the record in order, or a function of the row (``table_columns`` reads them
    from a script, as ``fk sim table --with`` does)."""
    from .planner import record as _precord
    return _precord.table(record, items, columns=columns, step=step, extra=extra)


def table_columns(path, record):                            # -> ((heading, cells), ...) (K27)
    """The columns a script adds to a record's table: what the ``columns(record)`` of the
    Python file ``path`` returns (``scripts/capital.py`` gives working and idle)."""
    from .planner import record as _precord
    return _precord.columns_from(path, record)


def read_alerts(game, cells=4):                             # -> game.alerts.Alerts (K25, K32)
    """A game's alerts read at once from what stands, as ``fk alerts`` prints them: ``rows`` of
    ``(kind, name, count, cells)`` for each kind and name that has any, with the origin cells
    of up to ``cells`` of what each counts, and ``lines``."""
    from .game import alerts as _galerts
    return _galerts.read(game, cells)


# -- a kept reading (X1) -----------------------------------------------------------------------

from .game.reading import Reading, Seen                     # noqa: E402  (X1)


def read_reading(path):                                     # -> Reading (X1)
    """A reading kept in a file (``fk read -o FILE``; ``fk.game.reading.dump``): what one read
    of a game returned, with no game. Its ``layout`` is every entity that stood, in the layout's
    own form (keys ``?/<x>,<y>,<name>``): what a compile keeps off (``Obstacles``, ``merge``) and
    joins. ``seen[key]`` is each entity's live state (``Seen``): whether it is a ghost or
    ordered out, what it holds, what it is doing, what it asks the logistic network for."""
    # TEST: X1 tests/test_runner_pass_views.py a kept reading loads back through fk.api
    from .game import reading as _reading
    return _reading.load(_file(path, "reading", "`fk read [--from SAVE] -o FILE` keeps one"))


def reading_nets(reading, layout=None, *, at=(0, 0, 0), catalog=None):   # -> Reading (X3, X4)
    """The reading with each entity's key, instance path and net filled in, as every view reads
    it: with ``layout`` (pasted at ``at`` = (x, y, rot)) each entity of the reading is matched
    to the layout entity on its cell with its name and carries that entity's key, path and
    declared net (X4); every carrier left without one gets the net that stands there (X3, X6),
    and ``Reading.nets`` holds those found nets. The reading given is not changed."""
    from .game import views as _views
    return _views.prepared(reading, layout, at=at, catalog=catalog)


def hand_cells(name, cell, d=0, attrs=()):                  # -> (pick cell, drop cell) | None
    """The cell an inserter ``name`` standing on ``cell`` and facing ``d`` picks from and the
    cell it drops on: it faces the side it picks from and reaches one cell (a long-handed one
    two), unless its attributes ``pick`` and ``drop`` say otherwise. None for a direction
    between the compass points."""
    from .facts import arms as _arms
    return _arms.tiles(name, d or 0, dict(attrs or ()), (int(cell[0]), int(cell[1])))


# -- the ground (Z1, Z2, Z3) -----------------------------------------------------------------

def terrain_from_game(game, area, *, surface=None):         # -> Terrain (Z2)
    """Read the ground of ``area`` (a box of cells or ``X0,Y0,X1,Y1``, first and last cell) from
    a game (``start_planner``'s or any ``fk.game`` handle): the call ``fk terrain read`` makes.
    It changes nothing in the game and generates no chunk; a cliff is the cells it occupies (Z1).
    Not a compile step: a make script reads no game (B2), so a script of its own keeps the
    ground in a file (``write_terrain``) and the compile reads that (``read_terrain``)."""
    from .terrain import read as _tread
    return _tread.read_terrain(game, area, surface)


def write_terrain(terrain, path):                           # -> path (Z3)
    """Write a ``Terrain`` to its plain-text file (``fk.terrain.file``), the file
    ``read_terrain`` reads back."""
    return _tsave(terrain, path)


def cliff_blocks(name, cell, cliffs, d=0):                  # -> bool (Z6, Z4)
    """Whether an entity ``name`` with its origin at ``cell`` facing ``d`` has a footprint cell
    among ``cliffs`` (a terrain's cliff cells): measured in the game, every kind is refused
    wherever that holds, but poles, inserters, lamps and machines whose box sits inside their
    footprint fit where a cliff only grazes a cell (``fk.facts.cliff_blocks.occupied_rule``).
    A fact for the script's own decision (Z4): the toolkit concludes nothing from it."""
    from .facts import cliff_blocks as _cb
    return _cb.blocks(name, cell, cliffs, d)


def underground_crosses(name, a, b, cliffs):                # -> bool (Z6, Z4)
    """Whether an underground ``name`` (belt tier or pipe-to-ground) with ends at cells ``a``
    and ``b`` stands and pairs over ground whose cliff cells are ``cliffs``: measured, a cliff
    never refuses the span, so both ends off the cliff cells and within the tier's reach (ends
    5 apart for yellow, 7 red, 9 blue, 11 green, 10 pipe-to-ground)."""
    from .facts import cliff_blocks as _cb
    return _cb.span_crosses(name, a, b, cliffs)


def pump_places(ground, *, box=None):                       # -> [(cell, d)] (Z6, Z4)
    """Every (cell, direction) where the game lets a player build an offshore pump, from
    ``ground``: a ``Terrain`` (its water tiles; land is every other cell of its box that blocks
    nothing) or a set of water cells. Measured: a pump stands on land with water on the six
    cells ahead of it (``fk.facts.pumps``). ``box`` (x0, y0, x1, y1) limits the cells tried."""
    from .facts import pumps as _pumps
    if hasattr(ground, "blocked"):
        water = _pumps.water_cells(ground)
        x0, y0, x1, y1 = ground.box
        land = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} \
            - set(ground.blocking()) - set(ground.cliffs) - set(ground.ungenerated)
        return _pumps.places(water, land=land, box=box or ground.box)
    return _pumps.places(ground, box=box)


# -- the game's swap in place (X11, K16) -----------------------------------------------------

def upgrades_in_place(old, new, catalog=None):              # -> bool (X11, K16)
    """Whether a paste of ``new`` on the cell where ``old`` stands swaps it in place, the rule
    ``remove --dropped`` and ``decon --dropped`` follow (X11): two names of one fast-replace
    group and one collision box, of one kind, as the game's data gives them (an upgrade or a
    downgrade: assembling-machine-1 and -2, a yellow belt and a red one, an inserter and a fast
    one; a belt and an underground are no swap). Such an entity is not dropped: the paste swaps
    it, keeping what it holds, its settings and its wires, and is built once the swap is done
    (K16). ``catalog`` gives the kinds (default: the game's facts)."""
    from .game import swaps as _swaps
    return _swaps.upgrades_in_place(old, new, catalog)


# -- space platforms (Z7, Z8, Z9)-----------------------------------------------------------

def platform_ground(foundation, box=None, *, hub=None):     # -> Terrain (Z7)
    """A platform's ground as data, with no game: ``foundation`` cells foundation, every other
    cell of ``box`` empty space, the platform's surface properties; ``hub`` (an origin cell)
    adds the starter pack's foundation round a hub (``fk.terrain.platform``)."""
    from .terrain import platform as _tplat
    return _tplat.ground(foundation, box, hub=hub)


def foundation_of(terrain):                                 # -> frozenset of cells (Z7)
    """The foundation cells of a platform's terrain (every buildable cell of a planet's)."""
    from .terrain import platform as _tplat
    return _tplat.foundation(terrain)


def empty_space_of(terrain):                                # -> frozenset of cells (Z7)
    """The empty-space cells of a terrain."""
    from .terrain import platform as _tplat
    return _tplat.empty_space(terrain)


def with_foundation(terrain, cells):                        # -> (Terrain, islands) (Z9, K26)
    """The ground after foundation is asked on ``cells`` (a paste's footprint), with no game:
    ``(terrain, islands)``. A cell a chain of cells (sides, not corners) joins to the terrain's
    foundation is pasted; the rest are islands, which a platform never pastes. A planet's terrain
    comes back as it is, with no island (``fk.terrain.platform``)."""
    from .terrain import platform as _tplat
    return _tplat.with_foundation(terrain, cells)


def foundation_over_rule(name, cell, d, cells, *, free=False):  # -> (outcome, cells) (Z9)
    """What foundation asked on ``cells`` does to a standing ``name`` (a thruster or an asteroid
    collector) at origin ``cell`` facing ``d``: ``(outcome, hit)``, ``hit`` the cells on its
    rule's empty cells, ``(None, frozenset())`` where none is. Measured in the game, nothing is
    removed: as tile ghosts (the paste where the hub builds) ``"refused"``, the ghosts are never
    built and those cells stay empty space; pasted at once (``free``, the planner) ``"pasted"``, the
    tiles go in under the entity, which still stands (``fk.facts.platform``)."""
    from .facts import platform as _fplat
    return _fplat.foundation_over_rule(name, cell, d, cells, free=free)


def surface_allows(name, surface="space-platform"):         # -> bool (Z8)
    """Whether entity ``name``'s surface conditions hold on ``surface``: ``space-platform``, a
    planet's name or a properties dict (a terrain's ``properties``). Measured in the game."""
    from .facts import platform as _fplat
    return _fplat.allowed_on(name, surface)


def edge_rule(name, d=0):                                   # -> (cells, cells) | None (Z9)
    """The cells, relative to ``name``'s origin cell facing ``d``, that must be foundation and
    that must be empty space: the thruster's and the asteroid collector's measured rules."""
    from .facts import platform as _fplat
    return _fplat.edge_rule(name, d)


# -- quality (card 0035: the three facts a quality calculator needs) -------------------------

def quality_roll(quality, effect, top=None):                # -> {quality: probability}
    """{quality: probability} of a product crafted at ``quality`` with quality effect
    ``effect`` (0.1 is 10%), at most ``top`` (the highest quality the force has unlocked; None:
    all): the game's roll, measured (``fk.facts.quality.roll``)."""
    from .facts import quality as _q
    return _q.roll(quality, effect, top)


def qualities():                                            # -> {quality: facts}, lowest first
    """Every quality, lowest first, with the game's facts for it as read from the game:
    ``level``, ``next``, ``next_probability``, ``chain_probability``, the multipliers
    (``crafting_machine_speed_multiplier``, ``module_quality_multiplier``, ...)."""
    from .facts import quality as _q
    t = _q._table()
    return {n: dict(t[n]) for n in _q.names()}


def module_effects(module):                                 # -> {effect: value}
    """{effect: value} of one module at its quality, written as an item key
    (``quality-module-3``, ``quality-module-3@legendary``): ``speed``, ``productivity``,
    ``quality``, ``consumption``, ``pollution`` as the game gives them; {} for no module."""
    from .facts import quality as _q
    return _q.module_effects(module)


from .facts.work import (Work, machine_work, beacon_strength,     # noqa: E402  (A2): what a
                         beacon_share)
#                                       machine works at with its modules and beacons


def game_facts():                                           # -> dict (F2)
    """The facts of the data set as read from the game (F2, F3), a copy: ``entities`` {name: its
    energy use, module slots, allowed effects, crafting categories, speeds...}, ``recipes``
    {name: allowed effects, categories, greatest productivity, whether hands may craft it},
    ``resources`` {name: mining time, category, results, the fluid it takes}, ``fuels`` {item:
    its value in J, category}, ``modules``, ``qualities``, ``fluids``, ``steam_per_s``,
    ``character`` (what the player's hands craft and how fast they mine) and ``spoils``. A
    recipe's ingredients and products are ``Catalog.load().recipe(NAME)``."""
    # TEST: F2 tests/test_work.py the facts a script gets are a copy
    import copy
    from .facts import facts as _facts
    return copy.deepcopy(_facts.load())


# -- technologies (F2; the facts a script reads research costs from) --------------------------

def tech_cost(name, level=None):                            # -> facts.research.Cost
    """What researching technology ``name`` takes, as the game states it: labs (``count`` units
    of ``time`` s, ``packs`` {science pack: amount per unit}; ``total()`` the whole level) or a
    ``trigger`` (2.1's trigger technologies: craft-item, mine-entity, build-entity...). An
    infinite technology's count is its formula at ``level``. One technology, one level: a
    total over prerequisites is the script's own sum (``technologies``)."""
    from .facts import research as _research
    return _research.cost(name, level)


def technologies():                                         # -> {name: Technology}
    """Every technology of the data set: prerequisites, the recipes it unlocks, its unit or
    trigger, its levels (``fk.facts.research``)."""
    from .facts import research as _research
    return _research.technologies()


# -- the oracle (O1-O7) ----------------------------------------------------------------------

# Oracle, measure, lua_mode: imported above

__all__ = [n for n in dir() if not n.startswith("_") and n not in ("annotations",)]

# TEST: B18 every name a shipped script or example uses from fk is in fk.api.__all__
# TEST: B7 every command of fk.cli calls one function and prints what it returns
# TEST: B13 a script can hold two Routed values, compare them and pass one on; nothing is
#       written until write_layout
# TEST: B16 no function of this module raises for a design problem
# TEST: B19 no function of this module changes an argument; no option is a string of words
