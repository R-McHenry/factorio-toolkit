"""The command line (B7, B6, K17, S5, V1).

Every command is a function that returns data; this module parses the words, calls the one
function, and prints what it returned. Nothing is computed here.

    fk compile [SCRIPT | SOURCE.fk] [--fresh] [--background] | fk compile status|stop|wait     B5, B6
    fk seeds LAYOUT NET                                                               S5
    fk picture LAYOUT [--box X0,Y0,X1,Y1] [--zoom N] [--terrain FILE] [--empty]       V1
    fk draw LAYOUT [-o FILE] [--box X0,Y0,X1,Y1] [--zoom N] [--blocks]                V10
    fk ratio ITEM RATE                                                                K24
    fk rates SOURCE [--output PORT=RATE]                                              K24
    fk terrain read AREA -o FILE                                                      Z2
    fk read [AREA] | fk inspect [AREA] | fk walk [AREA] NET | fk census [AREA] | fk stock [AREA]   X1, X2
    fk look [AREA] [--layout FILE [--at @X,Y[,R]]] [--scale N]                               X19
    fk chart                                                                          X22
    fk alerts [--cells N]                                                             K32
    fk compare LAYOUT [@X,Y[,R]]                                                      X7
    fk paste LAYOUT [@X,Y[,R]] [ghosts] [--force]                                     X10, K17
    fk paste NAME X,Y [DIR] [--force] | fk remove ... | fk decon ...                  X11, X12
    fk turn | recipe | request | wire | cut | upgrade | research | game LUA           X13, X14
    fk carry ITEM COUNT in|out @X,Y [--name E] [--inventory NAME] [--slot N]          X18
    fk sim start|stop|play PLAN|save NAME|load NAME|saves|compare A B                 K6, K10-K12, K23
    fk sim play PLAN --background | fk sim status | read [--all] | run TIME           K36
    fk sim table RECORD [--items A,B] [--columns N] [--step N] [--with FILE.py]       K28
    fk oracle measure SOURCE LAYOUT | lua SOURCE | trains | waves SOURCE LAYOUT       O2, O6, O9, O10
    fk corpus [NAME ...]                                                              C1
    fk check power|power-budget|robots|beacons LAYOUT                                 Q11, Q14
    fk help [TOPIC | commands] | fk note TOPIC TEXT ...                               B23-B25

The write commands act on the live game, or on the planner with ``--sim`` (K17). A command that
reads or writes a game takes ``--folder DIR`` (the game folder, default the current one).
``fk CMD --help`` says each command's words. The exit code is 0 when the command found nothing
wrong, 1 when it returned findings (a compile: the verdict is not complete), 2 when it was used wrongly
or the source did not read, 3 for a compile that was stopped.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

__all__ = ["main", "COMMANDS"]

OK, FOUND, MISUSE, STOPPED = 0, 1, 2, 3


# -- shared helpers --------------------------------------------------------------------------

#: an area or a cell that starts below zero (`-22,18,-18,22`): a word of the command (X2)
_BELOW_ZERO = re.compile(r"^-\d+(?:\.\d+)?(?:,-?\d+(?:\.\d+)?)*$")


def _parser(name: str, desc: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=f"fk {name}", description=desc, allow_abbrev=False)
    # argparse reads a word that starts with `-` as an option unless it is a number by this
    # test of its own; with ours an area west or north of 0,0 needs no `--` before it
    # TEST: X2 tests/test_runner_pass_views.py an area that starts below zero is read as the area
    p._negative_number_matcher = _BELOW_ZERO
    return p


def _findings(result):
    return tuple(getattr(result, "findings", ()) or ())


def _code(result) -> int:
    """The exit code a result earns: 1 when it holds a finding that is not a warning."""
    return FOUND if any(not getattr(f, "warning", False) for f in _findings(result)) else OK


def _print(result, summary: str = "") -> int:
    """Print what a function returned (B7): its report lines, else its findings, else a
    ``summary``. Returns the exit code the findings earn."""
    lines = tuple(getattr(result, "lines", ()) or ())
    if not lines:
        lines = tuple(f.text() for f in _findings(result))
    for line in lines:
        print(line)
    if not lines and summary:
        print(summary)
    elif not lines and result is not None and not hasattr(result, "findings"):
        print(result)
    return _code(result)


def _area(word: str) -> tuple:
    try:
        p = tuple(int(v) for v in word.split(","))
    except ValueError:
        p = ()
    if len(p) != 4:
        raise _misuse(f"an area is X0,Y0,X1,Y1 (first and last cell), got {word!r}")
    return p


def _at(word: str | None) -> tuple:
    """``@X,Y[,R]`` -> (x, y, r)."""
    if not word:
        return (0, 0, 0)
    try:
        p = [int(v) for v in word.lstrip("@").split(",")]
    except ValueError:
        p = []
    if len(p) not in (2, 3):
        raise _misuse(f"a place is @X,Y or @X,Y,R, got {word!r}")
    return (p[0], p[1], p[2] if len(p) == 3 else 0)


def _misuse(msg: str):
    from .report import Misuse
    return Misuse(msg)


def _pairs(items, what: str) -> dict:
    out = {}
    for it in items or ():
        k, eq, v = it.partition("=")
        if not eq:
            raise _misuse(f"{what} is written KEY=VALUE, got {it!r}")
        out[k] = v
    return out


def _game(opts):
    """The game a command talks to: the live game of the folder, or the planner (K17); with
    ``--from SAVE`` the planner at that save state, loaded first (X2)."""
    folder = os.path.abspath(opts.folder)
    start = getattr(opts, "from_", None)
    if getattr(opts, "sim", False):
        from .planner.game import attach
        game = attach(folder)
        if start:
            game.load(start)
        return game
    if start:
        raise _misuse("--from reads a save state of the planner: write --sim with it")
    from .game.game import open_game
    return open_game(folder)


def _say_lua(word, game):
    """Say why a game that runs here was not read from its memory (X23), if it was not."""
    from .game.memory import why_not
    why = why_not(game)
    if why:
        print(f"fk {word}: read through Lua, which is slower: {why}", file=sys.stderr)


def _game_args(p, sim: bool = True, saves: bool = False):
    """The words that say which game a command talks to. An installation that names what it
    serves (B25) gives the game itself, so a command's help says nothing of them there."""
    hide = argparse.SUPPRESS if served() is not None else None
    p.add_argument("--folder", default=".", help=hide or "the game folder (default: here)")
    if sim:
        p.add_argument("--sim", action="store_true",
                       help=hide or "act on the planner, not the live game")
    if saves:
        p.add_argument("--from", dest="from_", metavar="SAVE",
                       help="read save state SAVE in place of the game as it stands (X2)")


# -- compile -----------------------------------------------------------------------------------

def _out_of(script, out) -> str:
    """Where a compile keeps its files (the same rule as ``run_script``: ``out`` beside the
    script or source, or here)."""
    if out:
        return os.path.abspath(out)
    base = os.path.dirname(os.path.abspath(script)) if script else os.getcwd()
    return os.path.join(base, "out")


def cmd_compile(args) -> int:
    """fk compile (B5, B6): run a script under the run context, in the foreground or the
    background; ``status``, ``stop`` and ``wait`` speak to a background compile."""
    from .compile import background
    p = _parser("compile", "Run a make script (B6), or the default compile when there is none "
                "(B5). A .fk argument is the source the default compile reads. "
                "`fk compile status|stop|wait` speak to a background compile of the same --out.")
    p.add_argument("words", nargs="*", help="[status|stop|wait] [SCRIPT | SOURCE.fk]")
    p.add_argument("--fresh", action="store_true", help="forget what the last compile saved")
    p.add_argument("--background", action="store_true", help="run it in a process of its own")
    p.add_argument("--out", help="the compile's folder (default: out beside the script)")
    p.add_argument("--seconds", type=float, default=600.0, help="wait: at most this long")
    p.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--research", help="the force's research (F2): none, all, or technologies "
                   "NAME,NAME,...; the default compile needs it, a script may state its own")
    p.add_argument("--argv", nargs=argparse.REMAINDER, default=[],
                   help="the words the script's own sys.argv gets (last)")
    o = p.parse_args(args)
    words = list(o.words)
    sub = None
    if words and words[0] in ("status", "stop", "wait") and not os.path.exists(words[0]):
        sub = words.pop(0)
    script = words[0] if words else None
    if len(words) > 1:
        raise _misuse("fk compile takes one script or source; give the script its own words "
                      "after --argv")
    out = _out_of(script, o.out)
    if sub == "status":
        s = background.status(out)
        for line in s["lines"]:
            print(line)
        return int(s["exit"] or 0) if s["state"] == "done" else OK
    if sub == "stop":
        if background.request_stop(out):
            print(f"fk compile stop: asked; the compile stops before its next step or net ({out})")
            return OK
        print(f"fk compile stop: no compile runs with out {out}")
        return FOUND
    if sub == "wait":
        s = background.wait(out, o.seconds)
        for line in s["lines"]:
            print(line)
        return int(s["exit"] or 0) if s["state"] == "done" else (FOUND if s["running"] else OK)
    if o.background:
        r = background.start(script or "", out, fresh=o.fresh, argv=tuple(o.argv),
                             research=o.research)
        print(f"fk compile: started in the background (pid {r['pid']}); its lines go to "
              f"{os.path.join(out, background.LOG)}, its steps to "
              f"{os.path.join(out, background.PROGRESS)}; `fk compile status|stop|wait` "
              f"(with the same --out {out})")
        return OK
    return _compile_here(script, out, o)


def _compile_here(script, out, o) -> int:
    """The compile itself, in this process; ``--child`` keeps the background state (B6)."""
    from .compile import background
    from .compile.context import run_script
    child = o.child
    if child:
        background.mark(out, state="running", pid=os.getpid())
    code = MISUSE
    try:
        compiled = run_script(script or "", out, fresh=o.fresh, argv=tuple(o.argv),
                           research=o.research)
        for path in compiled.written:
            print(f"wrote {path}")
        shown = [f for f in compiled.findings if not getattr(f, "warning", False)]
        if shown:
            print(f"{len(shown)} findings:")
            for f in shown:
                print("  " + f.text())
        if compiled.stopped:
            code = STOPPED
        else:
            code = OK if compiled.verdict is not None and compiled.verdict.complete else FOUND
        return code
    except Exception as exc:                    # noqa: BLE001 - the state must say how it ended
        if child:
            background.mark(out, state="done", exit=MISUSE, ended=_now(), error=repr(exc))
            child = False
        raise
    finally:
        if child:
            background.mark(out, state="done", exit=code, ended=_now())


def _now() -> float:
    import time
    return time.time()


# -- the layout commands ---------------------------------------------------------------------

def cmd_seeds(args) -> int:
    from . import api
    p = _parser("seeds", "The entity lines of a net's route as it stands: what to write after "
                "`seed NET:` to hold it (S5).")
    p.add_argument("layout")
    p.add_argument("net")
    o = p.parse_args(args)
    for line in api.seed_lines(api.read_layout(o.layout), o.net):
        print(line)
    return OK


def cmd_picture(args) -> int:
    from . import api
    p = _parser("picture", "Draw a layout to an image file (V1).")
    p.add_argument("layout")
    p.add_argument("-o", "--output", help="the image (default: the layout's name, .png)")
    p.add_argument("--box", help="X0,Y0,X1,Y1: the cells to show (default: the layout's box "
                   "plus 2, V5)")
    p.add_argument("--zoom", type=int, default=64, help="pixels a cell (V5)")
    p.add_argument("--terrain", help="a terrain file, for the ground (V3)")
    p.add_argument("--empty", action="store_true", help="draw the nets empty (V4)")
    p.add_argument("--design", help="the source the layout was compiled from, for what each lane "
                   "holds (V4)")
    p.add_argument("--factorio", help="the game's executable (default: env FK_FACTORIO)")
    o = p.parse_args(args)
    layout = api.read_layout(o.layout)
    design = api.elaborate(o.design) if o.design else None
    terrain = api.read_terrain(o.terrain) if o.terrain else None
    path = o.output or os.path.splitext(o.layout)[0] + ".png"
    r = api.picture(layout, path, design=design, box=_area(o.box) if o.box else None,
                    zoom=o.zoom, terrain=terrain, empty=o.empty, factorio=o.factorio)
    if r.drawn:
        _print(r, f"picture: {r.path}, {r.size[0]}x{r.size[1]} pixels, cells {r.box}, "
                  f"zoom {r.zoom}")
        return OK
    _print(r, f"picture: not drawn: {r.why}")
    return FOUND


def cmd_draw(args) -> int:
    from . import api
    p = _parser("draw", "Draw a layout as a plan, an SVG file (V10). No game is needed.")
    p.add_argument("layout")
    p.add_argument("-o", "--output", help="the file (default: the layout's name, .svg)")
    p.add_argument("--box", help="X0,Y0,X1,Y1: the cells to show (default: all that stands and 2 more)")
    p.add_argument("--zoom", type=int, default=12, help="pixels a cell (12)")
    p.add_argument("--blocks", action="store_true", help="rails in colours by the block their signals put them in")
    p.add_argument("--no-modules", action="store_true", help="leave the outlines and names of the modules out")
    o = p.parse_args(args)
    r = api.draw(api.read_layout(o.layout), o.output or os.path.splitext(o.layout)[0] + ".svg", zoom=o.zoom,
                 box=tuple(_area(o.box)) if o.box else None, blocks=o.blocks, modules=not o.no_modules)
    for line in r.lines:
        print(line)
    return OK


def _near(text):
    """``8:speed-module-3`` or ``beacon@rare:8:speed-module-3`` -> what ``ratio`` takes as beacons."""
    *kind, count, mods = [""] * max(0, 2 - len(text.split(":"))) + text.split(":")
    if not count.isdigit() or len(kind) > 1:
        raise _misuse(f"--beacons is written KEY=N:MODULE (foundry=8:speed-module-3), got {text!r}")
    return (int(count), tuple(mods.split(",")), *kind)


def cmd_ratio(args) -> int:
    from . import api
    p = _parser("ratio", "The machines and raw inputs a rate of an item takes (K24).")
    p.add_argument("item")
    p.add_argument("rate", type=float, help="items per second")
    p.add_argument("--machine", action="append", default=[], metavar="KEY=MACHINE",
                   help="the machine for a recipe category or recipe")
    p.add_argument("--modules", action="append", default=[], metavar="KEY=MOD[,MOD]",
                   help="modules in a machine or recipe's machines")
    p.add_argument("--beacons", action="append", default=[], metavar="KEY=N:MOD[,MOD]",
                   help="N beacons reach each of a machine or recipe's machines, each with these "
                   "modules (foundry=8:speed-module-3; beacon@rare:8:speed-module-3 names the "
                   "beacon)")
    p.add_argument("--recipe", action="append", default=[], metavar="ITEM=RECIPE",
                   help="the recipe to make an item by, where it has several")
    p.add_argument("--raw", action="append", default=[], metavar="ITEM",
                   help="an item to treat as a raw input")
    p.add_argument("--mining-productivity", type=int, default=0, help="the research level")
    o = p.parse_args(args)
    mods = {k: tuple(v.split(",")) for k, v in _pairs(o.modules, "--modules").items()}
    r = api.ratio(o.item, o.rate, machines=_pairs(o.machine, "--machine") or None,
                  modules=mods or None, recipes=_pairs(o.recipe, "--recipe") or None,
                  beacons={k: _near(v) for k, v in _pairs(o.beacons, "--beacons").items()} or None,
                  raw=tuple(o.raw), mining_productivity=o.mining_productivity)
    return _print(r)


def cmd_rates(args) -> int:
    from . import api
    p = _parser("rates", "What each machine connection of a design as built carries in steady "
                "state when its outputs take their asks, and the duty= to write (K24).")
    p.add_argument("source")
    p.add_argument("--output", action="append", default=[], metavar="PORT=RATE",
                   help="an output end's rate in place of its ask")
    p.add_argument("--research", help="the force's research (F2): none, all, or NAME,NAME,...")
    o = p.parse_args(args)
    if o.research:
        api.force(research=o.research)
    design = api.elaborate(o.source)
    outs = {k: float(v) for k, v in _pairs(o.output, "--output").items()}
    return _print(api.rate_plan(design, api.asks(design), outputs=outs or None))


def cmd_terrain(args) -> int:
    from . import api
    from .terrain import file as tfile
    p = _parser("terrain", "Read the ground of an area of a game into a terrain file (Z2): "
                "`fk terrain read AREA -o FILE`; `fk terrain info FILE` says what a file holds.")
    p.add_argument("word", choices=("read", "info"))
    p.add_argument("target", help="read: X0,Y0,X1,Y1; info: the file")
    p.add_argument("-o", "--output", help="read: the terrain file to write")
    _game_args(p, saves=True)
    o = p.parse_args(args)
    if o.word == "info":
        t = api.read_terrain(o.target)
    else:
        if not o.output:
            raise _misuse("fk terrain read AREA -o FILE: name the file to write")
        from .terrain.read import read_terrain
        t = read_terrain(_game(o), _area(o.target))
        tfile.save(t, o.output)
        print(f"wrote {o.output}")
    n = lambda g: sum(len(v) for v in g.values())          # noqa: E731
    print(f"terrain {t.surface} {t.box}: {n(t.blocked)} blocked cells, {n(t.resources)} resource "
          f"cells, {len(t.cliffs)} cliffs, {len(t.trees)} trees, {n(t.rocks or {})} rocks, "
          f"{n(t.nests or {})} nests, {len(t.ungenerated)} ungenerated cells")
    return OK


# -- the game: reading ------------------------------------------------------------------------

def cmd_view(word, args) -> int:
    """read | inspect | walk | census | stock | look (X1, X2, X19): read an area of a game, then
    show it. The area is an optional word: without it, everything the force has on the surface.
    ``look`` also reads the ground of the area (Z2) and draws both on one picture."""
    # TEST: X2 tests/test_runner_pass_views.py each view command with and without its area
    from .game import read as gread, views
    from .layout import text as ltext
    whole = " Without AREA (X0,Y0,X1,Y1): everything the force has on the surface."
    p = _parser(word, {
        "read": "Read an area of a game; -o FILE keeps the reading (X1).",
        "inspect": "What stands in an area, a line for each entity (X2).",
        "walk": "One net walked from its drivers to its consumers (X2).",
        "census": "The entities of an area counted (X2).",
        "stock": "The items of an area counted (X2).",
        "look": "An area drawn as text, a character a cell: the ground (water, cliffs, trees, "
                "rocks, ore) and what stands on one picture, with axes and a legend; with "
                "--layout, the layout drawn where it would stand and ! where it cannot "
                "(X19)."}[word] + whole + (" With --layout and no AREA: that and the layout's "
                                           "box where it stands." if word == "look" else ""))
    if word == "walk":
        p.add_argument("words", nargs="+", metavar="[AREA] NET", help="the area, then a "
                       "declared net's path or a found net's name")
    else:
        p.add_argument("words", nargs="*", metavar="AREA", help="X0,Y0,X1,Y1")
    p.add_argument("--layout", help="a layout to draw where it would stand" if word == "look"
                   else "a layout the area is meant to hold: names and nets come from it")
    p.add_argument("--at", default="@0,0", help="where the layout stands, @X,Y[,R]")
    if word == "read":
        p.add_argument("-o", "--output", help="write the reading to this file")
        p.add_argument("--editable", metavar="FILE", help="also write an editable Literal")
        p.add_argument("--swarm", action="store_true", help="print a robot snapshot as JSON")
        p.add_argument("--stock-item", help="include this item's network counts in --swarm")
    if word == "inspect":
        p.add_argument("--limit", type=int, help="show this many entities at most (default: all)")
        p.add_argument("--names", nargs="*", default=[], help="only these entities")
        p.add_argument("--ghosts", action="store_true", help="only ghosts")
        p.add_argument("--closed-lanes", action="store_true",
                       help="also show lanes blocked by underground side feeds in the area")
        p.add_argument("--carry", nargs="*", default=[], help="only carriers holding these items")
    if word == "look":
        p.add_argument("--scale", type=int, metavar="N", help="one character for N by N cells (default: 1, "
                       "or the least N that keeps a wide area's picture under "
                       f"{_look_budget()} characters)")
    _game_args(p, sim=True, saves=True)
    o = p.parse_args(args)
    words = list(o.words)
    if word == "walk":
        o.net = words.pop()
    if len(words) > 1:
        raise _misuse(f"fk {word} takes one area, got {' '.join(words)}")
    area = _area(words[0]) if words else None
    game = _game(o)
    layout = ltext.load(o.layout) if o.layout else None
    at = _at(o.at)
    if word == "look":
        from .terrain.read import read_with_ground
        reading, ground = read_with_ground(
            game, area, lambda r: area or _look_box(r, layout, at), **gread.FOR_LOOK)
        _say_lua(word, game)
        return _print(views.look(reading, ground, layout, at=at, scale=o.scale))
    # --closed-lanes and a kept reading have the wires too
    reading = gread.read(game, area, **({} if word == "read" or getattr(o, "closed_lanes", False)
                                        else gread.FOR_VIEW))
    _say_lua(word, game)
    if word == "read":
        n = len(reading.layout.entities)
        if o.editable:
            from .game.compare import to_literal
            to_literal(reading, o.editable, editable=True)
        if o.swarm or o.stock_item:
            import json
            from .game.swarm import sample
            print(json.dumps(sample(game, o.stock_item), sort_keys=True))
        if o.output:
            from .game.reading import dump
            dump(reading, o.output)
            print(f"wrote {o.output}")
        print(f"read: {n} entities in {','.join(str(v) for v in reading.area)} at tick "
              f"{reading.tick}")
        return OK
    if word == "inspect":
        if o.closed_lanes:
            from .game.inspection import closed_lanes
            for row in closed_lanes(reading):
                print(f"closed {row['cell']} lane {row['lane']} into {row['underground']}"
                      f" holding {row['held']}")
        v = views.inspect(reading, layout, limit=o.limit, names=tuple(o.names), ghosts=o.ghosts,
                          carry=tuple(o.carry), at=at)
    elif word == "walk":
        v = views.walk(reading, o.net, layout, at=at)
    else:
        v = (views.census if word == "census" else views.stock)(reading, layout, at=at)
    return _print(v)


def cmd_chart(args) -> int:
    """chart (X22): which chunks of the surface the force has charted."""
    # TEST: X22 tests/test_planner_kickoff.py the chart of a fresh start and of a start with no
    #       player
    from .game import chart as gchart
    p = _parser("chart", "What the force has charted of the surface: counts, the charted box "
                         "in cells, and a map of the chunks (X22).")
    _game_args(p, sim=True, saves=True)
    o = p.parse_args(args)
    return _print(gchart.chart(gchart.read_chart(_game(o))))


def _look_budget() -> int:
    from .game.look import BUDGET
    return BUDGET


def _look_box(reading, layout, at) -> tuple:
    """The box a look draws when no area is named: the reading's, and the layout's where it
    stands (X19)."""
    box = tuple(reading.area)
    if layout is not None:
        from .facts.catalog import Catalog
        from .game.match import placed
        lb = placed(layout, at).box(Catalog.load())
        if lb is not None:
            box = (min(box[0], lb[0]), min(box[1], lb[1]), max(box[2], lb[2]),
                   max(box[3], lb[3]))
    return box


def cmd_compare(args) -> int:
    """fk compare LAYOUT [@X,Y[,R]]: what the game holds against a layout (X7)."""
    from .game import compare as gcompare, read as gread
    from .facts.catalog import Catalog
    from .layout import ops, text as ltext
    p = _parser("compare", "Compare a layout, as pasted at @X,Y[,R], with the game: what only the "
                "game has, what only the layout has, and what differs (X7).")
    p.add_argument("layout")
    p.add_argument("at", nargs="?", default="@0,0")
    p.add_argument("--area", help="X0,Y0,X1,Y1: the cells to read (default: the layout's box)")
    _game_args(p, saves=True)
    o = p.parse_args(args)
    layout = ltext.load(o.layout)
    at = _at(o.at)
    if o.area:
        area = _area(o.area)
    else:
        placed = ops.turned(layout, at[2]) if at[2] else layout
        box = placed.box(Catalog.load())
        if box is None:
            raise _misuse(f"{o.layout} has no entities to compare")
        area = (box[0] + at[0], box[1] + at[1], box[2] + at[0], box[3] + at[1])
    game = _game(o)
    from .game import record as grecord
    c = gcompare.compare(gread.read(game, area, **gread.for_compare(layout)), layout, at=at,
                         record=grecord.load(game.folder).on(game.surface))  # X7: is a game-only row ours
    _say_lua("compare", game)
    got = (len(c.game_only), len(c.layout_only), len(c.differs))
    code = _print(c, f"compare: {got[0]} only in the game, {got[1]} only in the layout, "
                     f"{got[2]} differ")
    return FOUND if any(got) else code


# -- the game: writing ------------------------------------------------------------------------

def cmd_write(word, args) -> int:
    """A write command: the same words as the plan action (K17)."""
    from .game import write as gwrite
    from .planner.plan import Action
    from .planner.play import perform
    p = _parser(word, f"The plan action `{word}` (K17), done at once on the live game, or on "
                "the planner with --sim. The words after the command are the action's own "
                "(`fk help` and SPEC part 18 list them).")
    _game_args(p)
    o, rest = p.parse_known_args(args)
    if word not in gwrite.ACTIONS and word not in ("speed", "warn"):
        raise _misuse(f"{word}: not a write action")
    if word == "paste" and len(rest) > 1 and "," in rest[1] \
            and not rest[1].startswith("@"):
        rest[1] = "@" + rest[1]                  # `fk paste NAME X,Y` as the usage line has it
    from .planner import plan as pplan
    from .report import Misuse
    bad = pplan.misfit(word, rest)              # K29, K30: before a game is asked for
    if bad:
        raise Misuse(bad[0], advice=f"write: fk {bad[1]}")
    unknown = pplan.unknown_names(word, rest)   # K31
    if unknown:
        raise Misuse(pplan.no_such(word, rest, unknown[0]))
    game = None if word == "warn" else _game(o)         # a warning needs no game
    try:
        r = perform(game, Action(word, tuple(rest), text=" ".join([word, *rest])),
                    base_dir=os.getcwd(), echo=print)
    except Misuse:                              # K29-K31: said as it is
        raise
    except (IndexError, ValueError) as exc:
        raise _misuse(f"fk {word}: the words after it do not fit: {exc}") from None
    if r is None or isinstance(r, str):
        if r:
            print(r)
        return OK
    n = (len(getattr(r, "pasted", ())), len(getattr(r, "removed", ())),
         len(getattr(r, "changed", ())), len(getattr(r, "wires", ())))
    return _print(r, f"{word}: {n[0]} pasted, {n[1]} removed, {n[2]} changed, {n[3]} wires "
                     f"(tick {getattr(r, 'tick', 0)})")


# -- the planner -------------------------------------------------------------------------------

def _plays(folder) -> str:
    """Where a play's record goes by name: ``<folder>/plays``."""
    return os.path.join(folder, "plays")


def _record_path(folder, name) -> str:
    """A play record by path, or by name in ``<folder>/plays`` (``NAME`` or ``NAME.jsonl``)."""
    if os.path.exists(name) or os.sep in name or "/" in name:
        return name
    return os.path.join(_plays(folder), name if name.endswith(".jsonl") else name + ".jsonl")


def cmd_sim(args) -> int:
    """fk sim: the planner and its plans (K6, K10-K12, K23, K28, K36).

    ``start`` leaves the planner running; ``play`` plays on the running planner and leaves it
    running (a plan's ``stop`` ends the play, not the game); with no planner running ``play``
    starts one for the play and stops it afterwards, however the play ends, so no game is left
    behind that nothing names. Each line of a play is printed as it is made and kept beside
    its record. ``play --background`` starts the play in a process of its own and returns;
    ``status`` says where the folder's play is and ``read`` prints what it has printed since
    the last read (K36). ``stop`` ends a play that runs (K6); with none running it stops the
    planner. ``run TIME`` plays a plan of one line, ``end +TIME``.
    ``table`` prints a record's table from its file alone, with no game (K28), also of a play
    that has not ended (K37).
    ``checkpoints`` lists the folder's checkpoints by age; ``--keep`` has one kept longer than the
    others and ``--clear`` removes the old ones (K38). It needs no game either."""
    from .planner import (background as pback, game as pgame, plan as pplan, play as pplay,
                          record as prec)
    try:                                    # a line as it is made, also into a pipe
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass

    def echo(line):
        print(line, flush=True)
    p = _parser("sim", "The planner: a private copy of the run's game (K10). "
                "start | stop | play PLAN | save NAME | load NAME | saves | compare A B | "
                "table RECORD | status | read | run TIME | checkpoints. One play runs at a "
                "time: `stop` ends it, and with no play running stops the planner.")
    p.add_argument("word", choices=("start", "stop", "play", "save", "load", "saves", "compare",
                                    "table", "status", "read", "run", "checkpoints"))
    p.add_argument("names", nargs="*", help="PLAN (play; checkpoints --keep), NAME, the two "
                   "records to compare, the "
                   "record to print, or run's game time (10m)")
    p.add_argument("--robot-ticks", type=int, default=0, help="play, run: sample robots every N ticks into a new .robots.jsonl file")
    p.add_argument("--new-record", action="store_true",
                   help="play, run: refuse an existing record or log before starting")
    p.add_argument("--background", action="store_true", help="play, run: start it in a process "
                   "of its own and return; `fk sim status`, `read` and `stop` speak to it")
    p.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--all", action="store_true", help="read: every line the play printed, not "
                   "only those since the last read")
    p.add_argument("--grep", metavar="TEXT", help="read: only the lines that hold TEXT")
    p.add_argument("--until", metavar="TIME", help="read: first hold until the play is at that "
                   "game time (1h40m; +10m from where it is) or has ended")
    p.add_argument("--items", help="table: the items to show, NAME,NAME (default: every "
                   "item the play made)")
    p.add_argument("--columns", type=int, help="table: keep this many item columns, the most made "
                   "(default: all)")
    p.add_argument("--step", type=int, default=1, help="table: a row for every Nth interval "
                   "(default 1: every one)")
    p.add_argument("--with", dest="with_", action="append", default=[], metavar="FILE.py",
                   help="table: add the columns that file's columns(record) returns")
    p.add_argument("--map", help="start: the run's map (default: map.zip in the folder)")
    p.add_argument("--kickoff", action="store_true", help="start: begin fresh where the folder "
                   "has no start yet: a new nauvis, nothing researched (save state bare), the "
                   "kit set up on it (save state start)")
    p.add_argument("--seed", type=int, help="start --kickoff: the map's seed (default: the "
                   "library's kit/map-gen.json)")
    p.add_argument("--kit", help="start --kickoff: the kit's Lua file (default: the library's "
                   "kit/kickoff.lua)")
    p.add_argument("--no-player", action="store_true", help="start --kickoff: make the map "
                   "with no player on the force; such a game charts nothing (default: one "
                   "offline player, so radars reveal ground)")
    p.add_argument("--factorio", help="start: the game's executable (default: env FK_FACTORIO)")
    p.add_argument("--record", help="play: the play's record (K18), a path or a NAME in "
                   "FOLDER/plays (default: the plan's file name)")
    p.add_argument("--fresh", action="store_true", help="play: do not resume from a checkpoint")
    p.add_argument("--check", action="store_true", help="play: only parse and check the plan")
    p.add_argument("--clear", action="store_true", help="checkpoints: remove the ones not used "
                   "for as long as --older says, with their save states")
    p.add_argument("--older", metavar="TIME", help="checkpoints: how long without use is old "
                   "(12h; default: 1h, or the hours env FK_CHECKPOINT_HOURS says)")
    p.add_argument("--keep", action="append", default=[], metavar="WHICH", help="checkpoints: "
                   "keep this one longer than the others: its name, or with a PLAN a game time "
                   "(3h15m), for the last one by then that it resumes from. May be given again")
    p.add_argument("--for", dest="for_", metavar="TIME", help="checkpoints --keep: how long "
                   "after its last use, 24h at most (default: 24h)")
    p.add_argument("--folder", default=".", help=argparse.SUPPRESS if served() is not None
                   else "the game folder (default: here)")
    # intermixed: Python 3.12.3 refuses a name after an option else (`play --folder F PLAN`)
    o = p.parse_intermixed_args(args)
    folder = os.path.abspath(o.folder)

    def need(n):
        if len(o.names) != n:
            raise _misuse(f"fk sim {o.word} takes {n} name(s), got {len(o.names)}")

    if o.word == "start":
        if (o.seed is not None or o.kit or o.no_player) and not o.kickoff:
            raise _misuse("fk sim start: --seed, --kit and --no-player go with --kickoff")
        kick = (o.seed if o.seed is not None else True) if o.kickoff else None
        g = pgame.start(folder, map_file=o.map, factorio=o.factorio, kickoff=kick, kit=o.kit,
                        player_map=False if o.no_player else None)
        if o.kickoff and g.kickoff_report is not None:
            rep = g.kickoff_report
            echo(f"kickoff: {'ok' if rep.get('ok') else 'NOT ok'}; " + json.dumps(rep))
            world = pgame.read_world(folder) or {}
            if not (world.get("kickoff") or {}).get("player"):
                echo(pgame.NO_PLAYER)
        echo(f"planner started in {g.root} at tick {g.tick()} (pid {g.server.pid}); "
             "`fk sim stop` stops it")
        return OK
    if o.word == "table":
        # TEST: K28 tests/test_runner_pass_table.py the table of a record file, with no game
        need(1)
        path = _record_path(folder, o.names[0])
        if not os.path.exists(path):
            raise _misuse(f"no play record {path}")
        rec = prec.load(path)
        items = [w for w in (o.items or "").split(",") if w] or None
        extra = [c for f in o.with_ for c in prec.columns_from(f, rec)]
        for line in prec.table(rec, items, step=o.step, extra=extra,
                               columns=o.columns):
            print(line)
        if rec.ended is None:               # K37: the file has no end row yet
            print("  the play has not ended: these are its rows so far")
        return OK
    if o.word == "checkpoints":
        return _checkpoints(folder, o.older, o.clear, o.keep, o.for_, *o.names[:1])
    if o.word == "status":
        s = pback.status(folder)
        for line in s["lines"]:
            print(line)
        return int(s["exit"] or 0) if s["state"] == "done" else OK
    if o.word == "read":
        if o.until:
            pback.wait_until(folder, o.until)
        r = pback.read(folder, all=o.all, grep=o.grep)
        for line in r["lines"]:
            print(line)
        print(r["status"])
        return OK
    if o.word == "compare":
        need(2)
        recs = []
        for name in o.names:
            path = _record_path(folder, name)
            if not os.path.exists(path):
                raise _misuse(f"no play record {path}")
            recs.append(prec.load(path))
        return _print(prec.compare(*recs))
    if o.word in ("play", "run"):
        need(1)
        if o.word == "run":                     # K36: a plan of one line, `end +TIME`
            source, base, name = f"run {o.names[0]}", os.getcwd(), "run"
            text = f"end +{o.names[0].lstrip('+')}\n"
        else:
            source = os.path.abspath(o.names[0])
            base, name = os.path.dirname(source), os.path.splitext(os.path.basename(source))[0]
            with open(o.names[0], encoding="utf-8") as f:
                text = f.read()
        try:
            plan = pplan.parse(text)
            pplan.check(plan)
            pplan.check_names(plan)             # K31
        except pplan.PlanError as e:
            if o.word == "run":
                raise _misuse(f"run takes how long time moves on (10m, 1h30m): {e.msg}") from None
            print(f"{o.names[0]}:{e.line}: {e}")
            return MISUSE
        if o.check:
            print(f"{o.names[0]}: the plan reads")
            return OK
        record = os.path.abspath(_record_path(folder, o.record or name))
        robot_path = os.path.splitext(record)[0] + ".robots.jsonl"
        if o.robot_ticks < 0:
            raise _misuse("--robot-ticks needs a positive interval or zero to disable")
        if o.robot_ticks and (os.path.lexists(robot_path) or robot_path == record):
            raise _misuse(f"choose another --record NAME for robot samples: {robot_path}")
        if o.new_record:
            for output in (record, pback.log_of(record)):
                if os.path.lexists(output):
                    raise _misuse(f"{output} already exists, choose another --record NAME")
        os.makedirs(os.path.dirname(record), exist_ok=True)
        if o.background:                        # K36: in a process of its own
            words = [o.word, source if o.word == "play" else o.names[0], "--folder", folder,
                     "--record", record]
            words += ["--fresh"] if o.fresh else []
            if o.robot_ticks:
                words += ["--robot-ticks", str(o.robot_ticks)]
            words += ["--map", os.path.abspath(o.map)] if o.map else []
            words += ["--factorio", o.factorio] if o.factorio else []
            st = pback.start(folder, words, plan=source, record=record)
            print(f"fk sim {o.word}: started in the background (pid {st['pid']}); its lines go "
                  f"to {st['log']}, its record to {record}; `fk sim status`, `fk sim read` and "
                  f"`fk sim stop` speak to it (with the same --folder {folder})")
            return OK
        mine = pback.claim(folder, plan=source, record=record, child=o.child)
        # a play's lines are kept beside its record (K36): a background play prints into that
        # file, a play in the foreground prints and writes it
        log = None if o.child else open(mine.st["log"], "w", encoding="utf-8", newline="\n")

        def say(line):
            echo(line)
            if log is not None:
                log.write(line + "\n")
                log.flush()
        code, how, rec, played = MISUSE, "", None, False
        try:
            own = pgame.running(folder) is None
            if own:
                game = pgame.start(folder, map_file=o.map, factorio=o.factorio)
                say(f"planner started for this play (pid {game.server.pid}); it stops when the "
                    "play ends")
            else:
                game = pgame.attach(folder)
            try:
                played = True
                from contextlib import ExitStack
                with ExitStack() as stack:
                    capture = {}
                    if o.robot_ticks:
                        stream = stack.enter_context(open(robot_path, "x", encoding="utf-8", newline="\n"))
                        say(f"robot samples: {robot_path}")

                        def emit(row):
                            print(json.dumps(row, separators=(",", ":")), file=stream, flush=True)

                        capture = dict(robot_ticks=o.robot_ticks, on_robots=emit)
                    rec = pplay.play(plan, game, record=record, resume=not o.fresh, echo=say,
                                     base_dir=base, folder=folder, stop=mine, **capture)
            finally:
                if own:
                    game.stop()
                    say("planner stopped")
            say(f"record: {record}")
            code = FOUND if getattr(rec, "undone", ()) else OK
            return code
        except BaseException as exc:            # noqa: BLE001 - the state must say how it ended
            how = f"on a failure: {exc}" if str(exc) else f"on a failure: {type(exc).__name__}"
            try:                                # the play saved its record as it failed
                rec = prec.load(record) if played and rec is None else rec
            except (OSError, ValueError):
                pass
            raise
        finally:
            mine.finish(code, how or pback.how_ended(plan, rec, taken=mine.taken), rec)
            if log is not None:
                log.close()
    if o.word == "stop" and pback.running(folder) is not None:
        # K6: a play that runs is ended at once; the planner stays up unless the play started it
        pback.request_stop(folder)
        s = pback.wait(folder, 20.0)
        print(s["lines"][0])
        if s["running"]:
            print("fk sim stop: asked; the play has not taken it yet (`fk sim status`)")
        return FOUND if s["running"] else OK
    if o.word == "stop" and pgame.running(folder) is None:
        echo("the planner is not running")
        return OK
    game = pgame.attach(folder)
    if o.word == "stop":
        game.stop()
        echo("planner stopped")
    elif o.word == "save":
        need(1)
        game.save(o.names[0])
        print(f"saved {o.names[0]}")
    elif o.word == "load":
        need(1)
        game.load(o.names[0])
        print(f"loaded {o.names[0]} (tick {game.tick()})")
    else:
        for name in game.saves():
            print(name)
    return OK


def _checkpoints(folder, older, clear, keep=(), for_=None, plan=None) -> int:
    """fk sim checkpoints [--older TIME] [--clear] [[PLAN] --keep WHICH [--for TIME]] (K38)."""
    import time
    from .planner import checkpoints as cps, plan as pplan, record as prec
    try:
        life = pplan.ticks_of(older) / 60 if older else cps.lifetime()
    except ValueError as exc:
        raise _misuse(f"--older: {exc}") from None

    def when(name):
        tick = cps.tick_of(folder, name)
        return f"{name}" if tick is None else f"{name}, at {prec._hms(tick)}"

    def named(which):
        if which.startswith(cps.PREFIX):
            return which
        tick = pplan.ticks_of(which)
        if plan is None:
            raise ValueError(f"{which} asks for the plan: fk sim checkpoints PLAN --keep {which}")
        with open(plan, encoding="utf-8") as f:
            name = cps.at(pplan.parse(f.read()), folder, tick,
                          base_dir=os.path.dirname(os.path.abspath(plan)))
        if name is None:
            raise ValueError(f"{plan} resumes from no checkpoint by {which}")
        return name
    if (for_ or plan) and not keep:
        raise _misuse(f"{'--for' if for_ else 'PLAN'} goes with --keep WHICH")
    try:
        long = pplan.ticks_of(for_) / 60 if for_ else cps.LONGEST
        for name in [named(w) for w in keep]:
            cps.keep(folder, name, long)
            print(f"{when(name)}: kept for {cps.hours(long)} after its last use")
    except (OSError, ValueError, pplan.PlanError) as exc:
        raise _misuse(f"--keep: {exc}") from None
    if keep and not clear:
        return OK
    now, have, rows = time.time(), cps.kept(folder), cps.shared(folder)

    def gb(of):
        return f"{sum(c.size for c in of) / 1e9:.2f} GB"
    print(f"{len(have)} checkpoints, {gb(have)}"
          + (f"; the rows they share, {gb(rows)}" if rows else ""))
    edges, since = (1, 6, 12, 24, 48, 96), 0
    for h in (*edges, float("inf")):
        of = [c for c in have if since * 3600 <= max(0, now - c.used) < h * 3600]
        if of:
            print(f"  used {f'{since} to {h} hours' if h in edges else f'over {since} hours'} ago: "
                  f"{len(of)}, {gb(of)}")
        since = h
    for c in have:
        if c.life:
            print(f"  asked to be kept for {cps.hours(c.life)}: {when(c.name)}")
    if not older and not life:
        print("they are kept for good (FK_CHECKPOINT_HOURS=0)")
        return OK
    if clear:
        n, size = cps.clear(folder, now, life)
        print(f"removed {n} not used for {cps.hours(life)}: {size / 1e9:.2f} GB")
    else:
        old, old_rows = cps.unused(folder, now, life)
        print(f"--clear removes {len(old)} not used for {cps.hours(life)}: {gb(old + old_rows)}")
    return OK


# -- the oracle and the corpus ----------------------------------------------------------------

def _oracle_lines(m, what: str) -> int:
    lines = tuple(m.lines)
    if not lines:
        lines = (f"{what}: {len(m.rows)} connections, {m.ticks} ticks, game {m.game_version}",
                 *(f"  {r.net} {r.port}: asked {r.asked:g}, got "
                   f"{'-' if r.got is None else format(r.got, 'g')}" for r in m.rows),
                 *(f"  not moved: {u}" for u in m.unmoved))
    for line in lines:
        print(line)
    return _code(m)


def cmd_oracle(args) -> int:
    """fk oracle measure SOURCE LAYOUT | fk oracle lua SOURCE | fk oracle trains | waves SOURCE LAYOUT (O2, O6, O9, O10)."""
    from . import api
    p = _parser("oracle", "measure SOURCE LAYOUT: build a layout in the oracle's bare world and "
                "measure asked against got (O2, O5). lua SOURCE: the design's own figure with "
                "no route (O6, O7). trains SOURCE LAYOUT: trains sent from stop to stop, their arrivals and "
                "what holds them up (O9). waves SOURCE LAYOUT: waves of biters sent against it, whether it holds and what it loses (O10).")
    p.add_argument("word", choices=("measure", "lua", "trains", "waves"))
    p.add_argument("source")
    p.add_argument("layout", nargs="?")
    p.add_argument("--ticks", type=int, default=3600)
    p.add_argument("--warmup", type=int, default=1800)
    p.add_argument("--factorio", help="the game's executable (default: env FK_FACTORIO)")
    p.add_argument("--terrain", help="a terrain file: the ground the layout stands on (Z3); "
                   "without one each drill stands on the resource it names")
    p.add_argument("--research", help="the force's research (F2, required): none (inserter "
                   "hand 1, belt stack 1), all, or technologies NAME,NAME,...")
    p.add_argument("--trains", type=int, help="trains: how many (default: three for every five the stops have room for)")
    p.add_argument("--train", default="LCL", help="trains: one train front to back, L locomotive, C cargo wagon, F fluid "
                   "wagon (LCL)")
    p.add_argument("--minutes", type=float, default=5, help="trains: minutes of the game that are counted (5)")
    p.add_argument("--fuel", default="coal", help="trains: what the locomotives burn (coal)")
    p.add_argument("--seed", type=int, default=1, help="trains: another number, other orders")
    p.add_argument("--waves", default="100", help="waves: the size of each, one after the other: 50,100,200 (100)")
    p.add_argument("--evolution", type=float, default=0.5, help="waves: 0 to 1, who comes (0.5)")
    p.add_argument("--side", default="n", help="waves: where they come from, n e s w (n)")
    p.add_argument("--open", action="store_true", help="waves: open land, where they may walk round the layout")
    p.add_argument("--ammo", action="append", default=[], metavar="TURRET=ITEM", help="waves: put into those turrets by hand, "
                   "once for each kind; with neither --ammo nor --fluid the design's own nets are supplied")
    p.add_argument("--fluid", default="", help="waves: put into flamethrower turrets by hand")
    p.add_argument("--put", action="append", default=[], metavar="\"at=STOP to=STOP:full,STOP:empty\"", help="measure: a train "
                   "that runs meanwhile, in the words of train.lua; once for each")
    o = p.parse_args(args)
    if o.word == "trains":                  # O9: no hand moves an item, so no research is asked
        if not o.layout:
            raise _misuse("fk oracle trains SOURCE LAYOUT: name the layout")
        got = api.run_trains(api.elaborate(o.source), api.read_layout(o.layout), trains=o.trains, train=o.train,
                             minutes=o.minutes, fuel=o.fuel, seed=o.seed, factorio=o.factorio)
        for line in got.lines:
            print(line)
        return _code(got)
    api.force(research=o.research)          # F2: stated, never assumed (none given: NoForce)
    design = api.elaborate(o.source)
    table = api.asks(design)
    if o.word == "waves":                   # O10
        if not o.layout:
            raise _misuse("fk oracle waves SOURCE LAYOUT: name the layout")
        try:
            sizes = tuple(int(n) for n in o.waves.split(","))
            ammo = dict(a.split("=") for a in o.ammo)
        except ValueError:
            raise _misuse("--waves 50,100,200 and --ammo gun-turret=firearm-magazine") from None
        hand = bool(ammo or o.fluid)
        got = api.run_waves(design, api.read_layout(o.layout), waves=sizes, evolution=o.evolution, side=o.side, closed=not o.open,
                            ammo=ammo, fluid=o.fluid, table=None if hand else table, warmup=0 if hand else o.warmup // 60, seed=o.seed,
                            research=o.research, factorio=o.factorio)
        for line in got.lines:
            print(line)
        return _code(got)
    terrain = api.read_terrain(o.terrain) if o.terrain else None
    if o.word == "lua":
        return _oracle_lines(api.lua_mode(design, table, ticks=o.ticks, warmup=o.warmup,
                                          factorio=o.factorio, terrain=terrain,
                                          research=o.research), "lua mode")
    if not o.layout:
        raise _misuse("fk oracle measure SOURCE LAYOUT: name the layout")
    return _oracle_lines(api.measure(design, api.read_layout(o.layout), table, ticks=o.ticks,
                                     warmup=o.warmup, factorio=o.factorio, terrain=terrain,
                                     research=o.research, trains=o.put),
                         "oracle")


def cmd_corpus(args) -> int:
    """fk corpus [NAME ...] (C1): the corpus's two results for each design."""
    from .corpus.run import run
    p = _parser("corpus", "Run the corpus, or the named entries: whether each design routes "
                "complete and at which round, and what its consumers carry in the oracle "
                "against their own figures (C1).")
    p.add_argument("names", nargs="*")
    p.add_argument("--no-oracle", action="store_true", help="the first result only")
    p.add_argument("--root", help="the folder of entries (default: the shipped corpus)")
    p.add_argument("--factorio", help="the game's executable (default: env FK_FACTORIO)")
    p.add_argument("--research", help="the force's research for every entry (F2), in place of "
                   "each entry's own `research` line: none, all, or NAME,NAME,...")
    o = p.parse_args(args)
    r = run(tuple(o.names) or None, oracle=not o.no_oracle, root=o.root, factorio=o.factorio,
            research=o.research)
    return _print(r)


# -- checks --------------------------------------------------------------------------------------

def cmd_check(args) -> int:
    """fk check power|power-budget|robots|beacons LAYOUT (Q11, Q14)."""
    from . import api
    p = _parser("check", "A cover's check on a layout as it stands (Q11): findings, whatever "
                "placed it. beacons takes KEY=COUNT words (the beacons each entity wants); "
                "robots takes logistic or construction (default logistic). power-budget "
                "weighs what each power net's sources make against what its consumers draw "
                "(Q14).")
    p.add_argument("word", choices=("power", "power-budget", "robots", "beacons"))
    p.add_argument("layout")
    p.add_argument("rest", nargs="*")
    o = p.parse_args(args)
    layout = api.read_layout(o.layout)
    if o.word == "power":
        found = api.check_power(layout)
    elif o.word == "power-budget":                 # Q14: what each net makes against its draw
        found = api.check_power_budget(layout)
    elif o.word == "robots":
        found = api.check_robots(layout, o.rest[0] if o.rest else "logistic")
    else:
        found = api.check_beacons(layout, {k: int(v) for k, v in _pairs(o.rest, "beacons").items()})
    for f in found:
        print(f.text())
    if not found:
        print(f"check {o.word}: nothing found")
    return FOUND if any(not getattr(f, "warning", False) for f in found) else OK


_VIEWS = ("read", "inspect", "walk", "census", "stock", "look")
_WRITES = ("paste", "remove", "decon", "turn", "recipe", "request", "wire", "cut",
           "upgrade", "research", "carry", "game", "speed", "warn")

COMMANDS = {"compile": cmd_compile, "seeds": cmd_seeds, "picture": cmd_picture, "draw": cmd_draw, "ratio": cmd_ratio,
            "rates": cmd_rates,
            "terrain": cmd_terrain, "compare": cmd_compare, "sim": cmd_sim, "oracle": cmd_oracle,
            "corpus": cmd_corpus, "check": cmd_check}
COMMANDS.update({w: (lambda a, w=w: cmd_view(w, a)) for w in _VIEWS})
COMMANDS.update({w: (lambda a, w=w: cmd_write(w, a)) for w in _WRITES})
COMMANDS["chart"] = cmd_chart


HELP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "help")

#: B6: what `fk build` answers; the command is `fk compile`
BUILD_REFUSED = "build is done in the game; a design is compiled"

#: what each command does, in a line (B23, B25); its words come before it in ``fk help
#: commands``, a write command's from the plan action of the same word (K17)
_WHAT = {
    "compile": ("fk compile [SCRIPT | SOURCE.fk]",
              "run a make script, or the default compile of a source"),
    "seeds": ("fk seeds LAYOUT NET", "a net's route as it stands, as seed lines"),
    "picture": ("fk picture LAYOUT", "draw a layout to an image, as the game draws it (Windows)"),
    "draw": ("fk draw LAYOUT", "draw a layout as a plan, an SVG file; no game is needed"),
    "ratio": ("fk ratio ITEM RATE", "the machines and raw inputs a rate of an item takes"),
    "rates": ("fk rates SOURCE", "what each machine of a design carries at its asks"),
    "terrain": ("fk terrain read X0,Y0,X1,Y1 -o FILE", "keep the ground of an area in a file"),
    "read": ("fk read [X0,Y0,X1,Y1] [-o FILE]", "read what stands; -o keeps the reading"),
    "inspect": ("fk inspect [X0,Y0,X1,Y1]", "what stands, a line for each entity"),
    "walk": ("fk walk [X0,Y0,X1,Y1] NET", "one net from its drivers to its consumers"),
    "census": ("fk census [X0,Y0,X1,Y1]", "what stands, counted by name"),
    "stock": ("fk stock [X0,Y0,X1,Y1]", "the items there are, by where they are"),
    "look": ("fk look [X0,Y0,X1,Y1] [--layout FILE --at @X,Y] [--scale N]",
             "the ground and what stands drawn as text, a character a cell"),
    "chart": ("fk chart", "which chunks of the map the force has charted"),
    "compare": ("fk compare LAYOUT [@X,Y]", "what stands against a layout"),
    "sim": ("fk sim play PLAN [--background] | status | read | stop | table RECORD",
            "play a plan on the planner; look in on it; print a play's table"),
    "oracle": ("fk oracle measure SOURCE LAYOUT", "measure a layout in a bare test world; "
               "`trains`: run trains on it"),
    "corpus": ("fk corpus [NAME ...]", "route and measure the stored designs"),
    "check": ("fk check power|power-budget|robots|beacons LAYOUT", "a cover's check on a layout"),
    "game": ("fk game LUA | fk game --file NAME [WORD ...]", "run Lua in the game"),
    "paste": (None, "paste a layout, or one entity, into the game"),
    "remove": ("fk remove X0,Y0,X1,Y1", "take away what stands in an area"),
    "decon": ("fk decon X0,Y0,X1,Y1", "order out what stands in an area, for robots to take"),
    "turn": (None, "turn an entity"),
    "recipe": (None, "set a machine's recipe"),
    "request": (None, "set a chest's requests (replaces the old ones)"),
    "wire": (None, "add a wire between two entities"),
    "cut": (None, "cut a wire"),
    "upgrade": (None, "order an entity upgraded"),
    "research": (None, "queue research, in order"),
    "carry": ("fk carry ITEM COUNT in|out @X,Y", "have robots carry items into or out of an "
              "entity"),
    "speed": (None, "set the game's speed"),
    "warn": (None, "print a warning"),
    "note": ("fk note TOPIC TEXT ...", "add a line to your notes on a topic or a command"),
    # one word of a command served alone (B25)
    "sim table": ("fk sim table RECORD [--items A,B] [--step N]", "a play's table from its "
                  "record"),
    "sim compare": ("fk sim compare RECORD RECORD", "two plays' records side by side"),
    "terrain read": ("fk terrain read X0,Y0,X1,Y1 -o FILE", "keep the ground of an area in a "
                     "file"),
    "terrain info": ("fk terrain info FILE", "what a terrain file holds"),
}
_NOTE_NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]*"


def command_line(word: str) -> str:
    """A command's line in ``fk help commands`` (B23, B25): its words, then what it does."""
    usage, what = _WHAT.get(word, (None, ""))
    if usage is None:
        from .planner.plan import USAGE
        usage = "fk " + USAGE[word][1] if word in USAGE else f"fk {word}"
    return f"  {usage:<46}  {what}"


def served():
    """The commands this installation serves (B25): the words ``FK_SERVES`` names, separated by
    commas, or None where it names none: every command. A name of two words (``sim table``) is
    that one word of a command, served alone."""
    words = [" ".join(w.split()) for w in (os.environ.get("FK_SERVES") or "").split(",")
             if w.strip()]
    return tuple(words) or None


def _served_as(argv, only):
    """The served name a command line falls under (``inspect``, or ``sim table`` where only
    that word of ``sim`` is served), or None where the installation does not serve it."""
    if argv[0] in only:
        return argv[0]
    sub = next((a for a in argv[1:] if not a.startswith("-")), None)
    if sub is not None and f"{argv[0]} {sub}" in only:
        return f"{argv[0]} {sub}"


# -- the player's notes (B24) ------------------------------------------------------------------

def notes_dir() -> str:
    """The player's notes folder (B24): the one ``FK_NOTES`` names, else ``notes`` here."""
    return os.environ.get("FK_NOTES") or "notes"


def note_pages() -> dict:
    """{topic: path} of the note pages there are (``TOPIC.md`` in the notes folder)."""
    import re
    d = notes_dir()
    if not os.path.isdir(d):
        return {}
    return {f[:-3]: os.path.join(d, f) for f in sorted(os.listdir(d))
            if f.endswith(".md") and re.fullmatch(_NOTE_NAME, f[:-3])}


def note_text(topic: str):
    """The player's page on ``topic``, or None."""
    path = note_pages().get(topic)
    if path is None:
        return None
    with open(path, encoding="utf-8") as f:
        return f.read().rstrip()


def _print_notes(topic: str) -> bool:
    """The player's page on a topic or a command under the heading ``Your notes`` (B24)."""
    text = note_text(topic)
    if text is None:
        return False
    print(f"\nYour notes\n\n{text}")
    return True


def cmd_note(args) -> int:
    """fk note TOPIC TEXT ...: add the text as a line to the player's page on the topic,
    making the page (and the notes folder) if there is none (B24)."""
    # TEST: B24 tests/test_runner_pass_help.py a note is added, and help prints it
    import re
    if not args or args[0] in ("-h", "--help"):
        print("usage: fk note TOPIC TEXT ...\n\nAdd TEXT as a line to your notes on TOPIC: a "
              "help topic (plan), a command (inspect), or a topic of your own. `fk help TOPIC` "
              "and `fk TOPIC --help` print the page under `Your notes`; `fk help` lists the "
              f"pages. The pages are plain text files, {os.path.join(notes_dir(), 'TOPIC.md')}, "
              "and can be edited as files.")
        return OK if args else MISUSE
    topic, text = args[0], " ".join(args[1:]).strip()
    if not re.fullmatch(_NOTE_NAME, topic):
        raise _misuse(f"a notes topic is one word of letters, digits, - _ and ., got {topic!r}")
    if not text:
        raise _misuse("fk note TOPIC TEXT ...: the text to add is missing")
    d = notes_dir()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, topic + ".md")
    old = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(("\n" if old and not old.endswith("\n") else "") + text + "\n")
    print(f"fk note: {'added to' if old else 'wrote'} {path}")
    return OK


COMMANDS["note"] = cmd_note


# -- the game's alerts (K32) --------------------------------------------------------------------

def cmd_alerts(args) -> int:
    """fk alerts: a game's alerts read at once from what stands (K25, K32). The exit code is 1
    while any alert stands; the totals since the map began (lost, kills) do not count."""
    # TEST: K32 each kind that has any is a line with its count, its names and their cells
    from .game import alerts as galerts
    p = _parser("alerts", "The alerts of a game, read from what stands (K32): each kind that "
                "has any with its count, its names and the cells of the first few of each. "
                "The kinds: " + "; ".join(f"{k}: {v}" for k, v in galerts.GLOSS.items()) + ".")
    p.add_argument("--cells", type=int, default=4, metavar="N",
                   help="the cells of this many of each name (default 4; 0: none)")
    _game_args(p, saves=True)
    o = p.parse_args(args)
    found = galerts.read(_game(o), o.cells)
    _print(found)
    return FOUND if found.standing() else OK


COMMANDS["alerts"] = cmd_alerts
_WHAT["alerts"] = ("fk alerts [--cells N]", "what is short in the game now: power, fuel, "
                   "material, storage, robots, research")


def cmd_help(args) -> int:
    """fk help [TOPIC]: the toolkit's own pages (fk/help/*.txt) and, after each, the player's
    notes on it (B23, B24); `fk help commands` lists the commands this installation serves, each
    with its line (B25)."""
    # TEST: B23 B24 B25 tests/test_runner_pass_help.py
    topics = sorted(f[:-4] for f in os.listdir(HELP_DIR) if f.endswith(".txt"))
    notes = note_pages()
    word = args[0] if args else "start"
    only = served()
    if word == "commands":
        names = []
        for w in COMMANDS:
            if only is None or w in only:
                names.append(w)
            else:                               # the words of it that are served alone
                names += [n for n in only if n.split()[0] == w and " " in n]
        print("fk commands (`fk CMD --help` says a command's words in full):\n")
        for w in names:
            print(command_line(w))
        if only is None:
            print("\nThe write commands act on the live game, or on the planner with --sim. A "
                  "command that reads or\nwrites a game takes --folder DIR (the game folder, "
                  "default the current one). The exit code is 0\nwhen the command found nothing "
                  "wrong, 1 when it returned findings, 2 when it was used wrongly.")
        _print_notes(word)
        return OK
    if word not in topics:
        if _print_page_of_notes(word):
            return OK
        print(f"fk help: no topic {word!r}; topics: "
              f"{', '.join(topics + [n for n in notes if n not in topics])}, commands")
        return MISUSE
    with open(os.path.join(HELP_DIR, word + ".txt"), encoding="utf-8") as f:
        print(f.read().rstrip())
    if word == "start":
        print("\nfk help commands: " + ("every command (those that read or write a game need "
                                        "one)." if only is None else "the commands there are."))
        if notes:
            print("\nYour notes (fk help TOPIC prints a page):")
            wide = max(len(n) for n in notes)
            for n, path in notes.items():
                with open(path, encoding="utf-8") as f:
                    first = next((ln.strip() for ln in f if ln.strip()), "")
                print(f"  {n:<{wide}}  {first}")
        return OK
    _print_notes(word)
    return OK


def _print_page_of_notes(topic: str) -> bool:
    """A topic only the notes have, printed as a page of its own (B24)."""
    text = note_text(topic)
    if text is None:
        return False
    print(text)
    return True


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        return cmd_help(argv[1:])
    cmd = COMMANDS.get(argv[0])
    if cmd is None and argv[0] == "place":
        # X12: `place` is no command; a misuse that says the paste to write
        from .planner.plan import PLACE_REFUSED
        from .report import Misuse
        print(f"fk place: {Misuse(PLACE_REFUSED[0], advice=f'write: fk {PLACE_REFUSED[1]}')}")
        return MISUSE
    if cmd is None and argv[0] == "build":
        # B6: `build` is no command; a misuse that says the compile to write
        from .report import Misuse
        print(f"fk build: {Misuse(BUILD_REFUSED, advice='write: ' + _WHAT['compile'][0])}")
        return MISUSE
    if cmd is None:
        print(f"fk: no command {argv[0]!r}; `fk help` lists them")
        return MISUSE
    only = served()
    if only is not None and _served_as(argv, only) is None:
        sub = next((a for a in argv[1:] if not a.startswith("-")), None)
        half = sub is not None and any(n.split()[0] == argv[0] for n in only)
        print(f"fk {argv[0]}{' ' + sub if half else ''}: not served here; `fk help commands` "
              "lists the commands there are")
        return MISUSE
    from .report import Broken, Misuse
    from .lang.tokens import FkSyntaxError
    from .game.link import LinkError
    try:
        return cmd(argv[1:])
    except SystemExit as e:                      # argparse: --help, or a word it did not read
        if e.code in (0, None) and {"-h", "--help"} & set(argv[1:]):
            _print_notes(argv[0])                # B24: the player's page on the command
        return e.code if isinstance(e.code, int) else (OK if e.code is None else MISUSE)
    except Misuse as e:
        print(f"fk {argv[0]}: {e}")
    except Broken as e:
        print(f"fk {argv[0]}: broken: {e}")
    except FkSyntaxError as e:
        print(e)
    except LinkError as e:
        print(f"fk {argv[0]}: the game: {e}")
    except FileNotFoundError as e:
        print(f"fk {argv[0]}: no such file: {e.filename}")
    return MISUSE
