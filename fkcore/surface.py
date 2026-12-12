"""fkcore.surface: the surface file (`<surface>.surface`), CORE-V1.md §6.2 and §11.

    surface  <name>
    free                                      # things are free here: a paste's ghosts are revived by
                                              # Lua, nothing is built by robots (3.1; the lab)
    force    <name>                           # whose the paste is (default player)
    terrain  <name> | none                    # the bare world the layout is made against
    cliffs   block | ignore                   # ignore: routes, rows and poles may cross cliffs
                                              # (cliff explosives); the default is block
    catalog  <name>
    design   <file>                           # the root .fk: every plot is a sealed instance there
    place <factory> = <module> origin <x>,<y> rot <r> box <x0>,<y0> <x1>,<y1>
          [patch <resource>[#<n>]] [gap <tiles>] [temporary until <condition or tick>] [retired]
                                              # the plot as the .fkp plot line holds it: the
                                              # surface cell the factory's cell (0, 0) stands
                                              # on, its turn about that cell, and its area: a
                                              # box in the factory's own cells about it
    robots <name>: cover <factory>, ...
    claim <name> box <x0>,<y0> <x1>,<y1> [until <tick>] ["reason"]   # its first and last cells
    watch plots|sanctioned: keep | revert | strict | mark [<duration>]
    notify   nearby | all | off
    remind   <duration>                       # 2h, 10min, 20s: the alert reminder cadence
    target   <item> <rate>/<unit>, ...
    power grid <x>,<y>                        # a standing pole: its network is the world's grid

A ``#`` starts a comment at the start of a line or after a space. ``<module>`` is a factory file of the game codebase (``<module>.fk`` beside the surface file); its
layout record is ``<module>.fkp``. An old ``place ... plot <x>,<y> <W>x<H>`` line, which named the
plot's first cell, is refused with the line to write, as is a ``place ... size <W>x<H>`` line
(before no-size: the plot's columns and rows on the surface). :func:`floorplan` turns the place and claim lines into the
surface's own .fkp (plots and claims); composing it with the factories' layouts is
``fkcore.compose``. The defaults follow CORE-V1.md §6.4/6.5: watch ``plots: keep`` and
``sanctioned: mark``, notify ``nearby``, or ``all`` on a free surface.

**Properties, not modes (3.1, PLAN-3.1 31-surface; Rory 11-08: "the lab is a surface").** A
surface file used to say ``mode play | lab``, and the lab mode implied everything at once: the
``lab`` force, revived ghosts, notify all, a look without an area, no roboports. Now each of those
is a property of its own or a general behaviour: ``free`` (the paste's ghosts are revived by Lua,
nothing is built by robots, a direct destroy is allowed, a look may take the whole design as its
area) and ``force``. The lab is a surface file like any other (``surface lab``, ``free``, ``force
lab``) and so will other planets be. An old ``mode`` line is still read, for one release: ``mode
lab`` reads as ``free`` with the force ``lab`` and is noted in ``notes``; ``mode play`` reads as
nothing; ``fk migrate-surface`` rewrites either as the properties (:func:`migrate_mode`).

**``design`` (2.0.43, PLAN-GLOBAL phase B).** With a ``design`` line the plot list no longer comes
from the ``place`` lines: it is derived from the root ``.fk``'s top-level sealed instances (name,
file, origin, rot, box, ``@patch``), by ``fkcore.root``. ``design`` wins when both are present, and
``place`` lines stay readable, so an old game codebase builds exactly as before. ``fk
migrate-surface`` writes the root design from the place lines and comments them out.

``remind`` is how often a persisting alert of the game's alert panel is pushed again
(``fkcore.alerts``; CORE-V1 §6.5, decision 11). Its default is 10min (CORE-V1 §13).

``power grid X,Y`` (3.5, PLAN-POWER P1; Rory 11-11: "world power is a type of global parameter,
we could indicate power network id from the pole, and then look at that grid as the global power
stat"): map coordinates of one standing electric pole. ``read-terrain --entities`` records that
pole's electric network (its poles and statistics), cover power takes the network's poles near a
plot as the roots it wires to, and floorplan judges ``NO_POWER`` and ``power-short`` against it.
It is a property of the surface (the world's), so a module built alone on it keeps it. Pure,
stdlib only.
"""
from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass, field

from . import fkp as fkpmod
from . import snapshot
from .sense import duration_ticks

__all__ = ["SurfaceError", "Place", "SurfaceFile", "loads", "load", "load_game", "floorplan",
           "derive_places", "migrate_text", "migrate_mode", "DESIGN_NOTE", "MODE_NOTE",
           "DEFAULT_FORCE", "properties", "PROPERTY_LINES"]

_UNITS = {"s": 1.0, "min": 60.0, "h": 3600.0}
#: The alert reminder cadence when the surface file has no ``remind`` line.
DEFAULT_REMIND = "10min"
#: whose a paste is when the surface file names no ``force``
DEFAULT_FORCE = "player"
#: the lines that say what is true of the surface itself (what a module built alone on it
#: copies into its own surface file, ``fkcore.alone``); the rest place things on it
PROPERTY_LINES = ("surface", "free", "force", "terrain", "cliffs", "catalog", "notify", "remind",
                  "watch", "power")
_FLAGS = {"": True, "yes": True, "on": True, "true": True, "no": False, "off": False,
          "false": False}


class SurfaceError(ValueError):
    pass


@dataclass
class Place:
    """A placed factory, as ``fkp.Plot`` holds one: ``(x, y)`` is its origin, the surface's cell
    the factory's cell (0, 0) stands on; ``rot`` its quarter turns clockwise about that cell
    (SPEC G8, G17); ``area`` the factory frame it holds, a box (x0, y0, x1, y1) in the factory's
    own cells about that origin."""
    factory: str
    module: str
    x: int
    y: int
    area: tuple
    rot: int = 0
    patch: str | None = None
    lifecycle: str = "placed"          # placed | temporary until ... | retired
    line: int = 0
    gap: int = 0                       # tiles kept free around the plot for the root's routes

    def plot(self, params=None):
        """The ``fkp.Plot`` of this place."""
        return fkpmod.Plot(self.factory, self.x, self.y, self.rot % 4, tuple(self.area),
                           dict(params or {}))

    def transform(self):
        """The factory's cells -> the surface's: ``transform().cell(cx, cy)``."""
        return self.plot().transform()

    def box(self):
        """The plot's first and last cells on the surface."""
        return self.plot().box()

    def text(self):
        """The ``place`` line that reads back as this place."""
        a = self.area
        out = (f"place {self.factory} = {self.module} origin {self.x},{self.y} rot {self.rot % 4} "
               f"box {a[0]},{a[1]} {a[2]},{a[3]}")
        if self.patch:
            out += f" patch {self.patch}"
        if self.gap:
            out += f" gap {self.gap}"
        if self.lifecycle != "placed":
            out += f" {self.lifecycle}"
        return out


@dataclass
class SurfaceFile:
    path: str
    name: str = ""
    free: bool = False                                # ghosts revived by Lua, nothing by robots
    terrain: str = "none"
    cliffs: str = "block"                             # ignore: cliffs are no obstacle
    catalog: str = "base"
    places: dict = field(default_factory=dict)        # factory -> Place
    robots: dict = field(default_factory=dict)        # name -> [factory]
    claims: dict = field(default_factory=dict)        # name -> fkp.Claim
    watch: dict = field(default_factory=lambda: {"plots": "keep", "sanctioned": "mark"})
    notify: str | None = None
    force: str | None = None                          # the paste's force; None = DEFAULT_FORCE
    targets: dict = field(default_factory=dict)       # item -> items/s
    notes: list = field(default_factory=list)         # old lines read for one more release
    remind: str = DEFAULT_REMIND                      # alert reminder cadence
    design: str | None = None                         # the root .fk (2.0.43): the plot list
    design_notes: list = field(default_factory=list)  # what the derivation could not make a plot
    lines_places: dict = field(default_factory=dict)  # the place lines, when a design won
    power_grid: tuple | None = None                   # 3.5: (x, y) of the pole naming the grid
    #: PLAN-FOOTPRINT wave 2: `keep-out EXPR` lines, footprints (fk fp) no factory's build lays
    #: anything on: [(expression, line)]
    keep_outs: list = field(default_factory=list)

    @property
    def notify_mode(self):
        return self.notify or ("all" if self.free else "nearby")

    @property
    def force_name(self):
        """Whose the paste is: the ``force`` line, else ``player``."""
        return self.force or DEFAULT_FORCE

    @property
    def remind_ticks(self):
        """The reminder cadence in game ticks (60 per second)."""
        return duration_ticks(self.remind)


def _pair(s, where):
    try:
        x, y = s.split(",")
        return int(x), int(y)
    except ValueError:
        raise SurfaceError(f"{where}: expected x,y, got {s!r}") from None


def _area_of(w, h, rot):
    """The area to write for a plot ``w`` x ``h`` on the surface, turned ``rot``: its box in the
    factory's own cells from the origin (a quarter turn swaps the columns and rows)."""
    fw, fh = (w, h) if rot % 2 == 0 else (h, w)
    return 0, 0, fw - 1, fh - 1


def _old_place(t):
    """What to say of an old ``place F = M plot X,Y WxH [rot R] ...`` line (tokens ``t``): it
    named the plot's first cell; the line to write names its origin and its area."""
    from .transform import Transform
    try:
        x, y = (int(v) for v in t[5].split(","))
        w, h = (int(v) for v in t[6].split("x"))
        rest = list(t[7:])
        rot = 0
        if "rot" in rest:
            i = rest.index("rot")
            rot = int(rest[i + 1]) % 4
            del rest[i:i + 2]
        a = _area_of(w, h, rot)
        low = Transform(0, 0, rot).box(a)
        new = " ".join([f"place {t[1]} = {t[3]} origin {x - low[0]},{y - low[1]} rot {rot} "
                        f"box {a[0]},{a[1]} {a[2]},{a[3]}"] + rest)
    except (IndexError, ValueError):
        new = "place <factory> = <module> origin x,y rot r box x0,y0 x1,y1 ..."
    return ("a place line names the plot's origin, the surface cell the factory's cell (0, 0) "
            f"stands on, and its area: write `{new}`")


def _point(s, where):
    """``x,y`` in map coordinates (a pole stands on a tile centre, 10.5,-3.5, or on a corner)"""
    try:
        x, y = s.split(",")
        return float(x), float(y)
    except ValueError:
        raise SurfaceError(f"{where}: expected x,y, got {s!r}") from None


def _num(v):
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def _strip(raw):
    """The line without its comment: a # at the start or after a space, outside quotes (so a
    patch name like iron-ore#2 survives)."""
    quoted = False
    for i, ch in enumerate(raw):
        if ch == '"':
            quoted = not quoted
        elif ch == "#" and not quoted and (i == 0 or raw[i - 1].isspace()):
            return raw[:i].strip()
    return raw.strip()


def loads(text, path="<surface>") -> SurfaceFile:
    sf = SurfaceFile(path)
    for n, raw in enumerate(text.splitlines(), 1):
        line = _strip(raw)
        if not line:
            continue
        where = f"{path}:{n}"
        t = shlex.split(line)
        head = t[0]
        try:
            if head == "free" and len(t) <= 2:
                flag = _FLAGS.get(t[1].lower() if len(t) == 2 else "")
                if flag is None:
                    raise SurfaceError(f"{where}: free, or free yes|no")
                sf.free = flag
            elif head == "mode" and len(t) == 2:
                # 3.1: read for one more release; fk migrate-surface writes the properties
                if t[1] not in ("play", "lab"):
                    raise SurfaceError(f"{where}: mode is gone (3.1): a surface is `free`, or not")
                if t[1] == "lab":
                    sf.free = True
                    sf.force = sf.force or "lab"
                sf.notes.append(f"{where}: `mode {t[1]}` is an old line; `fk migrate-surface` "
                                "writes it as the properties"
                                + (" `free` and `force lab`" if t[1] == "lab" else " (none)"))
            elif head in ("surface", "terrain", "cliffs", "catalog", "notify", "force",
                          "design") and len(t) == 2:
                if head == "cliffs" and t[1] not in ("block", "ignore"):
                    raise SurfaceError(f"{where}: cliffs is block or ignore")
                if head == "notify" and t[1] not in ("nearby", "all", "off"):
                    raise SurfaceError(f"{where}: notify is nearby, all or off")
                setattr(sf, "name" if head == "surface" else head, t[1])
            elif head == "place":
                if len(t) > 4 and t[2] == "=" and t[4] == "plot":
                    raise SurfaceError(f"{where}: {_old_place(t)}")
                if len(t) >= 10 and t[2] == "=" and t[4] == "origin" and t[6] == "rot" \
                        and t[8] == "size":
                    m = re.fullmatch(r"(\d+)x(\d+)", t[9])
                    if m:
                        a = _area_of(int(m.group(1)), int(m.group(2)), int(t[7]))
                        fix = " ".join(t[:8] + ["box", f"{a[0]},{a[1]}", f"{a[2]},{a[3]}"] + t[10:])
                    else:
                        fix = " ".join(t[:8]) + " box x0,y0 x1,y1"
                    raise SurfaceError(f"{where}: size {t[9]} is gone: a plot's area is a box "
                                       f"in the factory's own cells about its origin: write `{fix}`")
                if len(t) < 11 or t[2] != "=" or t[4] != "origin" or t[6] != "rot" \
                        or t[8] != "box":
                    raise SurfaceError(f"{where}: place <factory> = <module> origin x,y rot r "
                                       "box x0,y0 x1,y1 ...")
                x, y = _pair(t[5], where)
                x0, y0 = _pair(t[9], where)
                x1, y1 = _pair(t[10], where)
                if x1 < x0 or y1 < y0:
                    raise SurfaceError(f"{where}: a box is its first and last cells")
                p = Place(t[1], t[3], x, y, (x0, y0, x1, y1), int(t[7]) % 4, line=n)
                rest = t[11:]
                while rest:
                    if rest[0] == "patch":
                        p.patch, rest = rest[1], rest[2:]
                    elif rest[0] == "gap":
                        p.gap, rest = int(rest[1]), rest[2:]
                        if p.gap < 0:
                            raise SurfaceError(f"{where}: gap is 0 tiles or more")
                    elif rest[0] == "temporary":
                        p.lifecycle, rest = " ".join(rest), []
                    elif rest[0] == "retired":
                        p.lifecycle, rest = "retired", rest[1:]
                    else:
                        raise SurfaceError(f"{where}: unknown place option {rest[0]!r}")
                if p.factory in sf.places:
                    raise SurfaceError(f"{where}: {p.factory} is placed twice")
                sf.places[p.factory] = p
            elif head == "robots":
                name = t[1].rstrip(":")
                if t[2] != "cover":
                    raise SurfaceError(f"{where}: robots <name>: cover <factory>, ...")
                sf.robots[name] = [w.strip(",") for w in t[3:] if w.strip(",")]
            elif head == "claim":
                lay = fkpmod.loads("fkp 2 surface s\n" + line, where)
                (c,) = lay.claims.values()
                sf.claims[c.name] = c
            elif head == "watch":
                region = t[1].rstrip(":")
                if region not in ("plots", "sanctioned") or not t[2:]:
                    raise SurfaceError(f"{where}: watch plots|sanctioned: <action>")
                if t[2] not in ("keep", "revert", "strict", "mark"):
                    raise SurfaceError(f"{where}: a watch action is keep, revert, strict or mark")
                sf.watch[region] = " ".join(t[2:])
            elif head == "remind":
                if len(t) != 2 or not duration_ticks(t[1]):
                    raise SurfaceError(f"{where}: remind <duration>, like 10min or 20s")
                sf.remind = t[1]
            elif head == "power":
                if len(t) != 3 or t[1] != "grid":
                    raise SurfaceError(f"{where}: power grid <x>,<y> (a standing pole's position)")
                if sf.power_grid is not None:
                    raise SurfaceError(f"{where}: one power grid line (the world has one grid)")
                sf.power_grid = _point(t[2], where)
            elif head == "keep-out":
                expr = line.split(None, 1)[1].strip() if len(t) > 1 else ""
                if expr.startswith('"') and expr.endswith('"'):
                    expr = expr[1:-1].strip()
                if not expr:
                    raise SurfaceError(f"{where}: keep-out <footprint> (a saved name or an "
                                       "expression, fk fp)")
                sf.keep_outs.append((expr, n))
            elif head == "target":
                for part in " ".join(t[1:]).split(","):
                    item, rate = part.split()
                    num, unit = rate.split("/")
                    sf.targets[item] = float(num) / _UNITS[unit]
            else:
                raise SurfaceError(f"{where}: unknown line {head!r}")
        except (IndexError, KeyError, ValueError) as exc:
            if isinstance(exc, SurfaceError):
                raise
            raise SurfaceError(f"{where}: malformed {head} line ({exc})") from None
    if not sf.name:
        raise SurfaceError(f"{path}: no surface line")
    return sf


def load(path, derive=True) -> SurfaceFile:
    """A surface file, with its plot list derived from its ``design`` (2.0.43)."""
    sf = loads(snapshot.read(path), path)
    return derive_places(sf, os.path.dirname(os.path.abspath(path))) if derive else sf


def load_game(game_dir, derive=True) -> SurfaceFile:
    """The surface file of a game codebase: its first ``*.surface`` that is not ``free``, else its
    first (one surface per codebase; 2.0.3: a lab.surface copied in beside nauvis.surface came
    first alphabetically and every command read the lab's). With ``derive``, its ``design``
    names the plots (2.0.43)."""
    names = sorted(f for f in os.listdir(game_dir) if f.endswith(".surface"))
    if not names:
        raise SurfaceError(f"no .surface file in {game_dir}")
    files = []
    for n in names:
        path = os.path.join(game_dir, n)
        files.append(loads(snapshot.read(path), path))
    sf = next((sf for sf in files if not sf.free), files[0])
    return derive_places(sf, game_dir) if derive else sf


def properties(sf: SurfaceFile) -> str:
    """The surface's property lines as text (``PROPERTY_LINES``: what is true of the surface
    itself, not what is placed on it), for a surface file written from this one (``fkcore.alone``:
    a module built alone on the same surface)."""
    out = [f"surface  {sf.name}"]
    if sf.free:
        out.append("free")
    if sf.force:
        out.append(f"force    {sf.force}")
    out += [f"terrain  {sf.terrain}"]
    if sf.cliffs != "block":
        out.append(f"cliffs   {sf.cliffs}")
    out.append(f"catalog  {sf.catalog}")
    if sf.notify:
        out.append(f"notify   {sf.notify}")
    if sf.remind != DEFAULT_REMIND:
        out.append(f"remind   {sf.remind}")
    for region, action in sf.watch.items():
        if action != {"plots": "keep", "sanctioned": "mark"}[region]:
            out.append(f"watch {region}: {action}")
    if sf.power_grid is not None:
        out.append(f"power grid {_num(sf.power_grid[0])},{_num(sf.power_grid[1])}")
    return "\n".join(out) + "\n"


def derive_places(sf: SurfaceFile, folder) -> SurfaceFile:
    """``sf`` with the plot list its ``design`` names (2.0.43, PLAN-GLOBAL phase B): the root
    .fk's top-level sealed instances replace the ``place`` lines, which stay readable (what the
    design does not name is not a plot). ``design_notes`` says what could not be a plot."""
    if not sf.design:
        return sf
    from . import root                          # local: fkcore.root reads Place from here
    path = os.path.join(folder, sf.design)
    if not os.path.exists(path):
        raise SurfaceError(f"design {sf.design}: no such file in {folder}")
    sf.lines_places = dict(sf.places)
    sf.places, notes = root.places(path)
    sf.design_notes = list(notes)
    return sf


def floorplan(sf: SurfaceFile, infra=None) -> fkpmod.Layout:
    """The surface's own .fkp: a plot per placed factory (retired ones free their plot), its
    claims, and ``infra`` (a surface Layout of shared infrastructure, kept as it is). A plot's
    ``gap`` (2.0.43: tiles kept free around it for the root's routes) rides on its plot line."""
    lay = fkpmod.Layout("surface", sf.name)
    for name, p in sf.places.items():
        if p.lifecycle == "retired":
            continue
        params = {"module": p.module}
        if p.patch:
            params["patch"] = p.patch
        if p.gap:
            params["gap"] = str(p.gap)
        lay.plots[name] = p.plot(params)
    lay.claims.update(sf.claims)
    if infra is not None:
        lay.covers.update(infra.covers)
        lay.marks.update(infra.marks)
        for e in infra.entities.values():
            x, y = infra.xy(e)
            lay.put(e.key, e.name, x, y, infra.dir(e), dict(e.attrs))
    return lay


#: The line a migration adds to a surface file (2.0.43): the root design names the plots.
DESIGN_NOTE = "# (2.0.43) the plots are the sealed instances of {design}: these place lines are "\
              "their record"


#: what a migration writes over an old ``mode`` line (3.1)
MODE_NOTE = "# (3.1) `mode {mode}` was here: a surface has properties now{what}"


def migrate_mode(text):
    """``text`` (a surface file) with its ``mode`` line (gone in 3.1) written as the properties it
    implied: ``mode lab`` becomes ``free`` and ``force lab`` (unless a ``force`` line is there
    already), ``mode play`` becomes nothing; either is left as a comment saying so. -> (new text,
    the mode it had or None)."""
    lines = text.splitlines()
    has_force = any(_word(raw) == "force" for raw in lines)
    out, mode = [], None
    for raw in lines:
        if _word(raw) != "mode" or mode is not None:
            out.append(raw)
            continue
        mode = shlex.split(_strip(raw))[1]
        if mode == "lab":
            out.append(MODE_NOTE.format(mode=mode, what=": free, and the paste's force"))
            out.append("free")
            if not has_force:
                out.append("force    lab")
        else:
            out.append(MODE_NOTE.format(mode=mode, what=", and this one implied none"))
    return "\n".join(out) + ("\n" if text.endswith("\n") or out else ""), mode


def _word(raw):
    head = raw.split("#", 1)[0].strip()
    return head.split(" ", 1)[0] if head else ""


def migrate_text(text, design):
    """``text`` (a surface file) with ``design`` added and every ``place`` line commented out
    (2.0.43, PLAN-GLOBAL phase B: ``fk migrate-surface``): the root .fk is now what places the
    plots, and the old place lines stay as the record they were migrated from. ``design`` is the
    root file's name, relative to the surface file."""
    out, done = [], False
    for raw in text.splitlines():
        head = raw.split("#", 1)[0].strip()
        word = head.split(" ", 1)[0] if head else ""
        if not done and word not in ("", "surface", "free", "force", "terrain", "cliffs",
                                     "catalog"):
            out.append(f"design   {design}")
            out.append(DESIGN_NOTE.format(design=design))
            done = True
        out.append("# " + raw if word == "place" else raw)
    if not done:
        out.append(f"design   {design}")
    return "\n".join(out) + "\n"
