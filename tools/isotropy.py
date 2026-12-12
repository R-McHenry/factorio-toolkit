"""isotropy: does turning a design turn everything the build lays, and nothing else?

The property (assessment-20261208/ISOTROPY-AUDIT.md): turning a design is a pure rotation about
its origin. Build the same design at rot 0, 1, 2 and 3 (and at other positions), turn each result
back to rot 0, and every placed entity, instance box, frame, port, route, judge grade, rate and
check is the same. This tool runs those paper builds (the template's steps through
report_checks, as tests/test_examples_docs.py runs them) and reports every difference.

Two ways to turn a design:

- ``wrap`` (the default): the file's top level goes into an unsealed ``module IsoWrap { ... }``
  (its imports, kinds, tiers, keep-outs, power and copper lines and module definitions stay at
  the top) and one instance ``iso = IsoWrap @(X, Y, rot k)`` places it. Every instance then turns
  about the wrapper's origin, the way a module turns its children.
- ``source``: the file's own top-level hints are turned about the pivot (X, Y): ``@(x, y, rot r)``
  becomes ``@(X + x', Y + y', rot r + k)`` with (x', y') = (x, y) turned k quarter turns
  clockwise. This is what a designer does to turn a factory by hand; a single machine's
  top-left-tile reading shows up here.

Usage:

    python tools/isotropy.py FILE.fk [--mode wrap|source] [--at X,Y] [--plot X0,Y0,X1,Y1]
                             [--rots 0,1,2,3] [--also-at X,Y ...] [--limit N] [--keep]
    python tools/isotropy.py --suite [NAME ...]      # the audit's spread of designs
    python tools/isotropy.py --list                  # the suite's names

FILE's folder is copied to a scratch folder for each build (so imports resolve, and nothing of the
source folder is written); its ``out\\`` is left behind. The plot is an area in the factory's own
cells (``--plot X0,Y0,X1,Y1``; default 0,0 to twice ``--at``, or round the origin when ``--at``
is behind it), its origin on the surface's (0, 0). Each build is ``fresh`` (reads no store,
no committed .fkp). The baseline is rot 0 at the first ``--at``; every other build is compared
with it after its own transform is undone. ``--also-at`` adds rot-0 builds at other positions (a
translation test: ``--also-at -5,-5``).

Comparisons, each reported as ``same`` or with its differences:

  entities   every entity an instance lays (not a route's, not cover's), by key: name, position,
             direction, attrs
  boxes      every instance's placed box (expand.placed_box) and its rot relative to the build
  frames     every sealed instance's claimed frame tiles (expand.claim_shape_of: its declaration
             or territory)
  hull       every sealed instance's hull tiles (expand.frame_shape_of): what its routes covered
             (fkcore.hull), so ``equal cost`` when the same count of tiles
  ports      every port's edge: the tile inside and the tile outside (expand.port_edges); and the
             port records (own frame, so equal as they stand)
  routes     per net, the carriers as a set of (name, tile, direction, ug): ``equal``, ``equal
             cost`` (the same counts of each entity, other tiles) or ``cost differs``
  cover      the power and robot steps' entities as a set (name, position): equal, equal count,
             or count differs
  judge      the verdict line and each net's status, class, asked and got
  rates      the nominal model's utilisation and binding per machine
  checks     every check line (step, code, where), and its message with numbers masked

Exit status: 0 when every build matches (routes and cover at ``equal cost`` count as matching),
1 otherwise, 2 when a build failed to run.
"""
import argparse
import os
import re
import shutil
import sys
import tempfile
import traceback
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fkcore import cells, expand  # noqa: E402
from fkcore import buildrun  # noqa: E402
from fkcore import build as B  # noqa: E402
from fkcore.transform import Transform  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

EX = os.path.join(ROOT, "agent", "docs", "examples")
EXP10 = os.environ.get("FK_ISO_EXP10", r"C:\fk-exp\exp10\game")

#: the template's steps through report_checks (tests/test_examples_docs.py's script), fresh
def build_steps(game, cat=None):
    d = B.read_surface(game, "nauvis", fresh=True, cat=cat,
                       unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = B.read_terrain(d, "none")
    d = B.elaborate(d)
    d = B.size(d)
    d = B.report_rates(d)
    d = B.asks(d)
    d = B.place(d)
    d = B.route(d, only="stale", retry_failed="changed", failed="keep", effort="normal",
                hand="any", ug="yellow")
    d = B.hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = B.tier(d, "minimize", allow=["yellow"])
    d = B.judge(d)
    d = B.cover_robots(d, "logistic")
    d = B.cover_power(d, pole="any")
    d = B.floorplan(d)
    d = B.checks(d)
    return B.write_layout(d)


#: top-level statements that stay outside the wrapper (they may only stand at a file's top)
TOP_WORDS = ("import", "kind", "tiers", "keep-out", "power", "copper")
WRAPPER = "IsoWrap"
WRAP_INST = "iso"

_HINT = re.compile(r"@\(\s*(-?\d+)\s*,\s*(-?\d+)\s*(?:,\s*rot\s+(-?\d+)\s*)?\)")
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


# -- the transform -----------------------------------------------------------------------------

def turn_pt(x, y, k):
    """(x, y) turned k quarter turns clockwise about (0, 0) (y down, as the game's map)."""
    return cells.turn(x, y, k)


class Undo:
    """Undoes one build's placement: a turn of ``rot`` about the origin cell ``at`` -> the rot-0
    frame at the baseline's cell ``base``. Everything is whole cells: a cell turns about ``at``
    as a cell, a box by its first and last cells, an entity by the cells it covers."""

    def __init__(self, at, rot, base):
        self.at, self.rot, self.base = at, rot % 4, base
        # the build's placement undone, then the baseline's cell: one transform (the basis)
        self.back = Transform(at[0], at[1], self.rot).inverse().then(
            Transform(base[0], base[1], 0))

    def tile(self, t):
        return self.back.cell(t[0], t[1])

    def box(self, b):
        if b is None:
            return None
        return self.back.box(tuple(b))

    def dir(self, d):
        return None if d is None else self.back.dir(d)

    def entity(self, cat, name, cell, d):
        """An entity's origin cell and direction, turned back: the cells it covers are turned
        as cells, and the origin is the one an entity of that direction has over them (so one
        with no direction reads the same however its build was turned)."""
        back = self.dir(d)
        if not cat.has_entity(name):
            return self.tile(cell), back
        box = self.box(cat.box(name, cell, d))
        own = cat.box(name, (0, 0), back)
        return (box[0] - own[0], box[1] - own[1]), back

    def attrs(self, attrs):
        out = dict(attrs)
        for k in ("pick", "drop"):                 # an inserter's own vectors (fkcore.arms)
            v = out.get(k)
            if v:
                try:
                    vx, vy = (int(p) for p in str(v).split(","))
                except ValueError:
                    continue
                vx, vy = self.back.step(vx, vy)
                out[k] = f"{vx},{vy}"
        return out


# -- the source, turned ---------------------------------------------------------------------------

def _statements(text):
    """[(top, lines)]: the file cut into statements at depth 0 (a ``module`` block whole, a line
    whose brackets run on, with the lines that close them); ``top`` True for what stays at the
    file's top (TOP_WORDS, module blocks, blank lines and comments)."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        word = line.strip().split(" ", 1)[0].split("<", 1)[0] if line.strip() else ""
        chunk = [line]
        depth = _depth(line)
        while depth > 0 and i + 1 < len(lines):
            i += 1
            chunk.append(lines[i])
            depth += _depth(lines[i])
        assign = re.match(r"\s*[A-Za-z_][\w-]*\s*=", line) is not None   # `copper = Chest...`
        top = (not line.strip() or line.lstrip().startswith("#")
               or (word in TOP_WORDS and not assign) or word == "module")
        out.append((top, chunk))
        i += 1
    return out


def _depth(line):
    code = line.split("#", 1)[0]
    code = re.sub(r'"[^"]*"', "", code)
    return code.count("{") + code.count("(") - code.count("}") - code.count(")")


def wrap_source(text, at, rot):
    """The file with its top level inside ``module IsoWrap``, placed at ``at`` turned ``rot``."""
    head, body = [], []
    for top, chunk in _statements(text):
        (head if top else body).extend(chunk)
    return ("\n".join(head) + f"\n\nmodule {WRAPPER} {{\n" + "\n".join("  " + l for l in body)
            + f"\n}}\n{WRAP_INST} = {WRAPPER} @({at[0]}, {at[1]}, rot {rot})\n")


def turn_source(text, at, rot):
    """The file with every top-level ``@(x, y[, rot r])`` turned ``rot`` about (0, 0) and moved by
    ``at`` (a module's insides are left as written: they turn with their instance)."""
    def sub(m):
        x, y = int(m.group(1)), int(m.group(2))
        r = int(m.group(3) or 0)
        tx, ty = cells.turn(x, y, rot)
        return f"@({tx + at[0]}, {ty + at[1]}, rot {(r + rot) % 4})"
    out = []
    for top, chunk in _statements(text):
        word = chunk[0].strip().split(" ", 1)[0]
        if top or word == "module":
            out.extend(chunk)
        else:
            out.extend(_HINT.sub(sub, l) for l in chunk)
    return "\n".join(out) + "\n"


# -- one paper build ------------------------------------------------------------------------------

class Build:
    """One paper build's results, turned back to the baseline's frame."""

    def __init__(self, label):
        self.label = label
        self.error = None
        self.code = None
        self.entities = {}        # key -> (name, x, y, dir, attrs); x, y the origin cell
        self.routes = {}          # net -> Counter((name, x, y, dir, ug))
        self.cover = Counter()    # (name, x, y)
        self.boxes = {}           # path -> (box, rel rot); a box is its first and last cells
        self.frames = {}          # path -> frozenset(tiles)
        self.ports = {}           # port key -> (inside, outside)
        self.port_recs = {}       # port key -> (x, y, dir, lane)
        self.hulls = {}           # sealed path -> the tiles of its hull (frame_shape_of)
        self.judge = {}           # net -> (status, cls, asked, got)
        self.verdict = ""
        self.rates = {}           # machine -> (util, binding)
        self.checks = Counter()   # (step, code, where, masked msg)
        self.raw_checks = []
        self.folder = None


def _route_net(key, e):
    if "~" not in key:
        return None
    return e.attrs.get("net") or key.split("~", 1)[1].rsplit("/", 1)[0]


def paper_build(src_path, mode, at, rot, base, plot, cat, keep=False, label=None):
    """Build ``src_path`` turned ``rot`` about ``at`` (``mode`` wrap|source) in a scratch copy of
    its folder; -> Build, turned back to rot 0 at ``base``."""
    b = Build(label or f"rot {rot} at {at[0]},{at[1]}")
    folder = os.path.dirname(os.path.abspath(src_path))
    name = os.path.splitext(os.path.basename(src_path))[0]
    d = tempfile.mkdtemp(prefix="iso-")
    shutil.copytree(folder, d, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("out", ".git", "*.fkp", "lab", "__pycache__"))
    with open(src_path, encoding="utf-8") as fh:
        text = fh.read()
    text = wrap_source(text, at, rot) if mode == "wrap" else turn_source(text, at, rot)
    with open(os.path.join(d, name + ".fk"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    x0, y0, x1, y1 = plot
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {name} = {name} origin 0,0 rot 0 "
                 f"box {x0},{y0} {x1},{y1}\n")
    b.folder = d
    try:
        got = buildrun.call(build_steps, d, cat, echo=lambda _l: None, resume=False)
    except Exception as exc:                 # noqa: BLE001 - reported as the build's result
        where = [f"{os.path.basename(f.filename)}:{f.lineno} {f.name}"
                 for f in traceback.extract_tb(exc.__traceback__)
                 if os.sep + "fkcore" + os.sep in f.filename][-6:]
        b.error = f"{type(exc).__name__}: {exc} (at {' <- '.join(reversed(where))})"
        return b
    code = got.code
    b.code = code
    u = Undo(at, rot, base)
    # the last step's data: what the build returned, or (a build a stop code ended) the last
    # step's result as saved
    ctx = got.value if got.value is not None else got.load()
    flat = ctx.flats.get(name) if ctx is not None else None
    lay = ctx.layouts.get(name) if ctx is not None else None
    if lay is None or flat is None:
        b.error = f"no layout (exit {code}); " + "; ".join(
            got.log[-3:] + ([f"error: {got.error}"] if got.error else []))
        b.raw_checks = [(s, c.code, c.where, c.msg) for s, c in got.found]
        return b
    for key, e in lay.entities.items():
        facing = lay.dir(e)
        if facing is None and cat.has_entity(e.name) and len(set(cat.size(e.name))) == 2:
            facing = 0   # a footprint that isn't square, with no direction, faces north
        (x, y), d16 = u.entity(cat, e.name, lay.xy(e), facing)
        net = _route_net(key, e)
        if net is not None:
            b.routes.setdefault(net, Counter())[(e.name, x, y, d16, e.attrs.get("ug"))] += 1
        elif key.split("/", 1)[0] in ("power", "robots") or key.startswith("circuit-poles") \
                or "/" not in key or key.split("/", 1)[0].startswith("power-"):
            b.cover[(e.name, x, y)] += 1
        else:
            b.entities[key] = (e.name, x, y, d16, tuple(sorted(u.attrs(e.attrs).items())))
    base_rot = {}
    for path in flat.insts:
        try:
            box = expand.placed_box(flat, lay, path, cat)
        except Exception as exc:             # noqa: BLE001
            box = f"error {exc}"
        rec = lay.insts.get(path)
        rel = None if rec is None else (int(rec.rot) - rot) % 4
        base_rot[path] = rel
        b.boxes[path] = (u.box(box) if isinstance(box, tuple) else box, rel)
        inst = flat.insts[path]
        if inst.module is not None and rec is not None and (inst.box is not None
                                                             or getattr(inst, "shape", None)):
            for where, read in ((b.frames, expand.claim_shape_of), (b.hulls, expand.frame_shape_of)):
                try:
                    fr = read(flat, lay, path, cat)
                    if len(fr) <= 40000:
                        where[path] = frozenset(u.tile(t) for t in fr)
                except Exception as exc:         # noqa: BLE001
                    where[path] = f"error {exc}"
    try:
        for key, edge in expand.port_edges(flat, lay, cat).items():
            b.ports[key] = (u.tile(edge.inside), u.tile(edge.outside))
    except Exception as exc:                 # noqa: BLE001
        b.ports["!error"] = str(exc)
    for key, rec in (lay.ports or {}).items():
        b.port_recs[key] = (rec.x, rec.y, rec.dir, rec.lane)
    judged = ctx.judged.get(name)
    if judged is not None:
        for net, j in judged.nets.items():
            b.judge[net] = (j.status, j.cls, None if j.asked is None else round(j.asked, 6),
                            None if j.got is None else round(j.got, 6))
        b.verdict = judged.verdict.line
    try:
        model = ctx.model(name)
        for k, v in model.util.items():
            b.rates[k] = (round(v, 6), model.binding.get(k))
    except Exception as exc:                 # noqa: BLE001
        b.rates["!error"] = str(exc)
    for s, c in got.found:
        b.raw_checks.append((s, c.code, c.where, c.msg))
        b.checks[(s, c.code, str(c.where), _NUM.sub("#", c.msg))] += 1
    if not keep:
        shutil.rmtree(d, ignore_errors=True)
    return b


# -- comparing -----------------------------------------------------------------------------------

def _dict_diff(a, b, limit):
    """[line] for every key whose value differs, is missing or is new."""
    out = []
    for k in sorted(set(a) | set(b), key=str):
        if k not in b:
            out.append(f"only at rot 0: {k} = {a[k]}")
        elif k not in a:
            out.append(f"only here: {k} = {b[k]}")
        elif a[k] != b[k]:
            out.append(f"{k}: rot 0 {a[k]} | here {b[k]}")
    return out


def _counter_diff(a, b):
    lost, new = a - b, b - a
    return [f"only at rot 0: {k}" + (f" x{n}" if n > 1 else "") for k, n in sorted(lost.items(), key=str)] \
        + [f"only here: {k}" + (f" x{n}" if n > 1 else "") for k, n in sorted(new.items(), key=str)]


def _cost(c):
    return Counter({(k[0], k[4]): n for k, n in c.items()}) if c else Counter()


def compare(base, b, limit=12):
    """{part: (verdict, [lines])}: ``same`` | ``equal cost`` | ``differs``."""
    out = {}
    if b.error or base.error:
        return {"build": ("differs", [b.error or f"baseline: {base.error}"])}
    if b.code != base.code:
        out["exit"] = ("differs", [f"exit rot 0 {base.code} | here {b.code}"])
    d = _dict_diff(base.entities, b.entities, limit)
    out["entities"] = ("same" if not d else "differs", d)
    d = _dict_diff(base.boxes, b.boxes, limit)
    out["boxes"] = ("same" if not d else "differs", d)
    for part, mine, theirs in (("frames", base.frames, b.frames), ("hull", base.hulls, b.hulls)):
        d, worst = [], "same"
        for k in sorted(set(mine) | set(theirs)):
            fa, fb = mine.get(k), theirs.get(k)
            if fa != fb:
                if isinstance(fa, frozenset) and isinstance(fb, frozenset):
                    d.append(f"{k}: {len(fa - fb)} tiles only at rot 0, {len(fb - fa)} only here")
                    # a hull is what the routes covered (fkcore.hull): its area follows them
                    if part == "hull" and len(fa) == len(fb):
                        worst = "equal cost" if worst == "same" else worst
                        continue
                else:
                    d.append(f"{k}: rot 0 {fa if not isinstance(fa, frozenset) else len(fa)} | "
                             f"here {fb if not isinstance(fb, frozenset) else len(fb)}")
                worst = "differs"
        out[part] = (worst, d)
    d = _dict_diff(base.ports, b.ports, limit) + \
        [f"record {x}" for x in _dict_diff(base.port_recs, b.port_recs, limit)]
    out["ports"] = ("same" if not d else "differs", d)
    lines, worst = [], "same"
    for net in sorted(set(base.routes) | set(b.routes)):
        ra, rb = base.routes.get(net, Counter()), b.routes.get(net, Counter())
        if ra == rb:
            continue
        ca, cb = _cost(ra), _cost(rb)
        if ca == cb:
            lines.append(f"{net}: equal cost, other tiles ({sum(ra.values())} carriers)")
            worst = "equal cost" if worst == "same" else worst
        else:
            def fmt(c):
                return ", ".join(f"{n} {nm}{'(' + ug + ')' if ug else ''}"
                                 for (nm, ug), n in sorted(c.items(), key=str))
            lines.append(f"{net}: cost differs: rot 0 [{fmt(ca)}] | here [{fmt(cb)}]")
            worst = "differs"
    out["routes"] = (worst, lines)
    if base.cover == b.cover:
        out["cover"] = ("same", [])
    else:
        ca = Counter(k[0] for k in base.cover.elements())
        cb = Counter(k[0] for k in b.cover.elements())
        out["cover"] = ("equal cost" if ca == cb else "differs",
                        [f"rot 0 {dict(ca)} | here {dict(cb)}"])
    d = _dict_diff(base.judge, b.judge, limit)
    if base.verdict != b.verdict:
        d.insert(0, f"verdict: rot 0 '{base.verdict}' | here '{b.verdict}'")
    out["judge"] = ("same" if not d else "differs", d)
    d = _dict_diff(base.rates, b.rates, limit)
    out["rates"] = ("same" if not d else "differs", d)
    d = _counter_diff(base.checks, b.checks)
    out["checks"] = ("same" if not d else "differs", d)
    return out


PARTS = ("entities", "boxes", "frames", "hull", "ports", "routes", "cover", "judge", "rates",
         "checks")


def run_design(src_path, mode="wrap", at=(100, 100), plot=None, rots=(0, 1, 2, 3), also_at=(),
               cat=None, limit=12, keep=False, echo=print, title=None):
    """Build and compare one design. -> (ok, {label: {part: (verdict, lines)}}, [Build])."""
    cat = cat or Catalog.load()
    if plot is None:
        # the plot's area in the factory's cells: from the origin to twice the baseline's cell,
        # or round the origin when the design stands behind it (every turn lands in the area)
        r = 2 * max(abs(at[0]), abs(at[1]))
        plot = (0, 0, 2 * at[0] - 1, 2 * at[1] - 1) if min(at) > 0 else (-r, -r, r, r)
    base = paper_build(src_path, mode, at, 0, at, plot, cat, keep)
    builds = [base]
    runs = [(at, r) for r in rots if r % 4] + [(a, 0) for a in also_at]
    results = {}
    for a, r in runs:
        # a turn keeps the plot (its area holds every turn about the baseline's cell); a move
        # carries it along, so the moved design stands on the same ground
        dx, dy = a[0] - at[0], a[1] - at[1]
        moved = (plot[0] + dx, plot[1] + dy, plot[2] + dx, plot[3] + dy)
        b = paper_build(src_path, mode, a, r, at, moved, cat, keep)
        builds.append(b)
        results[b.label] = compare(base, b, limit)
    title = title or os.path.basename(src_path)
    echo(f"== {title} ({mode}, baseline rot 0 at {at[0]},{at[1]}; exit {base.code}"
         + (f"; BASELINE FAILED: {base.error}" if base.error else "")
         + f"; {len(base.entities)} entities, {sum(sum(c.values()) for c in base.routes.values())}"
         f" route carriers over {len(base.routes)} nets; {base.verdict})")
    if base.error:
        for s, code, where, msg in base.raw_checks[:limit]:
            echo(f"   {s} {code} {where}: {msg[:160]}")
    ok = not base.error
    for label, parts in results.items():
        summary = []
        for part in ("build", "exit") + PARTS:
            if part not in parts:
                continue
            verdict, _lines = parts[part]
            summary.append(f"{part} {verdict}")
            if verdict == "differs":
                ok = False
        echo(f"  {label}: " + ", ".join(summary))
        for part in ("build", "exit") + PARTS:
            if part not in parts:
                continue
            verdict, lines = parts[part]
            for line in lines[:limit]:
                echo(f"     {part}: {line}")
            if len(lines) > limit:
                echo(f"     {part}: ... {len(lines) - limit} more")
    return ok, results, builds


# -- the audit's spread --------------------------------------------------------------------------

#: designs the audit adds to the examples: (name, text, files it needs from the examples folder)
CASES = {
    # a sealed module with a port on every side, fed and drained from outside
    "sealed-4": """
module Four box (0,0) (11,9) {
  port n_in  : in  iron-plate      @(3, 0, n)
  port w_in  : in  copper-plate    @(0, 5, w)
  port e_out : out iron-gear-wheel @(11, 2, e)
  port s_out : out copper-cable    @(8, 9, s)
  g = Assembler<recipe=iron-gear-wheel> @(3, 3)
  c = Assembler<recipe=copper-cable>    @(7, 6)
  net fe: n_in -> g
  net cu: w_in -> c
  net gw: g -> e_out
  net cc: c -> s_out
}
m    = Four @(10, 10)
fe   = Chest<requester, item=iron-plate, rate=1/s>   @(13, 2)
cu   = Chest<requester, item=copper-plate, rate=1/s> @(2, 15)
gbox = Chest<provider, limit=4>                      @(28, 12)
cbox = Chest<provider, limit=4>                      @(18, 28)
net feed_fe: fe -> m.n_in
net feed_cu: cu -> m.w_in
net out_g:   m.e_out -> gbox
net out_c:   m.s_out -> cbox
""",
    # one Stack of each library cell that builds alone on paper
    "stacks": """
import FurnaceCell, FurnacePair, StoneFurnaceCell, SmelterPair, AsmCell, AsmCell1, LabCell, DrillCell, DrillPair from "cells.fk"
a = Stack<cell=FurnaceCell, n=3, plate=iron-plate, ore=iron-ore>      @(0, 0)
b = Stack<cell=FurnacePair, n=2, plate=iron-plate, ore=iron-ore>      @(12, 0)
c = Stack<cell=StoneFurnaceCell, n=3, plate=iron-plate, ore=iron-ore> @(26, 0)
d = Stack<cell=SmelterPair, n=2, plate=iron-plate, ore=iron-ore>      @(36, 0)
e = Stack<cell=AsmCell, n=2, recipe=automation-science-pack, ins=copper-plate|iron-gear-wheel, out=automation-science-pack> @(0, 30)
f = Stack<cell=AsmCell1, n=2, recipe=iron-gear-wheel, ins=iron-plate, out=iron-gear-wheel> @(12, 30)
g = Stack<cell=LabCell, n=2> @(24, 30)
h = Stack<cell=DrillCell, n=3, resource=iron-ore> @(36, 30)
i = Stack<cell=DrillPair, n=2, resource=iron-ore> @(46, 30)
""",
    # a sealed module whose box lies wholly behind its origin, placed in negative cells (SPEC G25):
    # sealed-4 with its inside moved by (-11, -9) and the whole design by (-100, -100)
    "negative": """
module Four box (-11,-9) (0,0) {
  port n_in  : in  iron-plate      @(-8, -9, n)
  port w_in  : in  copper-plate    @(-11, -4, w)
  port e_out : out iron-gear-wheel @(0, -7, e)
  port s_out : out copper-cable    @(-3, 0, s)
  g = Assembler<recipe=iron-gear-wheel> @(-8, -6)
  c = Assembler<recipe=copper-cable>    @(-4, -3)
  net fe: n_in -> g
  net cu: w_in -> c
  net gw: g -> e_out
  net cc: c -> s_out
}
m    = Four @(-79, -81)
fe   = Chest<requester, item=iron-plate, rate=1/s>   @(-87, -98)
cu   = Chest<requester, item=copper-plate, rate=1/s> @(-98, -85)
gbox = Chest<provider, limit=4>                      @(-72, -88)
cbox = Chest<provider, limit=4>                      @(-82, -72)
net feed_fe: fe -> m.n_in
net feed_cu: cu -> m.w_in
net out_g:   m.e_out -> gbox
net out_c:   m.s_out -> cbox
""",
    # two Stacks of library cells, one growing east, one turned to grow north
    "stack": """
import FurnaceCell, DrillPair from "cells.fk"
a = Stack<cell=FurnaceCell, n=3, plate=iron-plate, ore=iron-ore> @(0, 0)
d = Stack<cell=DrillPair, n=2, resource=iron-ore>               @(14, 12, rot 3)
""",
    "single-chest": """
c = Chest<provider, limit=4> @(3, 2)
""",
    "single-pump": """
src = InfinityPipe<fluid=water, rate=100/s> @(0, 0)
pm  = Pump<fluid=water> @(4, 1)
dst = Machine<entity=chemical-plant, recipe=sulfuric-acid> @(9, 1)
net a: src -> pm
net b: pm -> dst
""",
    "single-pump-alone": """
pm  = Pump<fluid=water> @(2, 4)
""",
    "single-offshore": """
op  = OffshorePump<rate=1200/s> @(2, 3)
""",
    "literal": """
lit = Literal<file="bus4.json"> @(0, 0)
""",
    "balancer": """
src0 = Chest<requester, item=iron-plate, rate=2/s> @(0, 0)
src1 = Chest<requester, item=iron-plate, rate=2/s> @(0, 4)
bal  = Balancer<belts=4> @(6, 0)
d0 = Chest<provider> @(30, 0)
d1 = Chest<provider> @(30, 3)
d2 = Chest<provider> @(30, 6)
d3 = Chest<provider> @(30, 9)
net ore width 4 balance: src0, src1 -> bal -> d0, d1, d2, d3
""",
}

#: exp10's iron line as it stood when it surfaced the flaw (exp10 991666d, game/lines.fk), its
#: Stacks turned about the module's origin, unsealed and sealed. Its cells (DrillPair,
#: SmelterPair) are the library's, as exp10 copied them: it builds beside the examples' cells.fk
IRON_UNSEALED = """
import DrillPair, SmelterPair from "cells.fk"
module IronLine<mines=5, smelts=8> {
  m = Stack<cell=DrillPair, n=$mines, resource=iron-ore>              @(0, -1, rot 3)
  s = Stack<cell=SmelterPair, n=$smelts, plate=iron-plate, ore=iron-ore> @(-2, 0, rot 2)
  coalq = Chest<requester, item=coal, rate=0.5/s, request=20>          @(-6, -20)
  box   = Chest<provider>                                              @(-12, -20)
  net ore items iron-ore: m.ore_out -> s.f_in
  net fuel items coal: coalq -> s.f_in
  lanes ore | fuel
  net plates: s.pw_out, s.pe_out -> box
}
fe_line = IronLine @(60, 60)
"""
IRON_SEALED = IRON_UNSEALED.replace("module IronLine<mines=5, smelts=8> {",
                                    "module IronLine<mines=5, smelts=8> box (0,0) (39,39) {")
#: the same sealed by a box round its turned Stacks, behind the origin (SPEC G25)
IRON_BOX = IRON_UNSEALED.replace("module IronLine<mines=5, smelts=8> {",
                                 "module IronLine<mines=5, smelts=8> box (-16,-24) (11,11) {")
#: exp10's iron line as it stands now (a Stack at a negative position, no turn)
IRON_LIVE = """
import FurnaceCellS, IronLine from "lines.fk"
fe_line = IronLine<mines=4, smelts=10> @(60, 60)
"""

EXAMPLES = ("gears", "beltless", "smelting", "red", "library-lines", "mall-loop", "bus4",
            "power-shed", "plastic-cell", "red-chain")


def suite():
    """[(name, source path, options)] of the audit's spread. Case files are written to a scratch
    folder beside a copy of the examples (exp10's live iron line beside its game folder)."""
    out = []
    for n in EXAMPLES:
        side = 400 if n in ("red-chain", "library-lines", "mall-loop", "plastic-cell",
                            "power-shed") else 240
        out.append((n, os.path.join(EX, n + ".fk"), dict(at=(side // 2, side // 2))))
    tmp = tempfile.mkdtemp(prefix="iso-cases-")
    shutil.copytree(EX, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("out"))
    for n, text in CASES.items():
        with open(os.path.join(tmp, n + ".fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        out.append((n, os.path.join(tmp, n + ".fk"), dict(at=(100, 100))))
    for n in ("single-chest", "single-pump", "single-pump-alone", "single-offshore", "sealed-4"):
        out.append((n + "/source", os.path.join(tmp, n + ".fk"), dict(at=(100, 100), mode="source")))
    # the negative case turns about the factory's origin, its design in negative cells
    out[[o[0] for o in out].index("negative")] = ("negative", os.path.join(tmp, "negative.fk"),
                                                  dict(at=(0, 0), plot=(-150, -150, 150, 150)))
    for n, text in (("iron-unsealed", IRON_UNSEALED), ("iron-sealed", IRON_SEALED),
                    ("iron-box", IRON_BOX)):
        with open(os.path.join(tmp, n + ".fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        out.append((n, os.path.join(tmp, n + ".fk"), dict(at=(150, 150), mode="source")))
    out.append(("gears/at-5", os.path.join(EX, "gears.fk"),
                dict(at=(100, 100), rots=(0,), also_at=((-5, -5), (0, 0), (37, 11)))))
    out.append(("sealed-4/at-5", os.path.join(tmp, "sealed-4.fk"),
                dict(at=(100, 100), rots=(0,), also_at=((-5, -5),), mode="source")))
    out.append(("iron-unsealed/wrap", os.path.join(tmp, "iron-unsealed.fk"), dict(at=(150, 150))))
    if os.path.isdir(EXP10) and os.path.exists(os.path.join(EXP10, "lines.fk")):
        # exp10's live iron line, when its game folder still holds lines.fk
        etmp = tempfile.mkdtemp(prefix="iso-exp10-")
        shutil.copytree(EXP10, etmp, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("out", "*.fkp", "*.terrain.json"))
        with open(os.path.join(etmp, "iron-live.fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(IRON_LIVE)
        out.append(("iron-live", os.path.join(etmp, "iron-live.fk"), dict(at=(150, 150),
                                                                         mode="source")))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file", nargs="*")
    ap.add_argument("--mode", choices=("wrap", "source"), default="wrap")
    ap.add_argument("--at", default="100,100")
    ap.add_argument("--plot", default=None, help="X0,Y0,X1,Y1: the plot's area in the factory's cells")
    ap.add_argument("--rots", default="0,1,2,3")
    ap.add_argument("--also-at", action="append", default=[])
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--keep", action="store_true", help="keep the scratch build folders")
    ap.add_argument("--suite", action="store_true")
    ap.add_argument("--list", action="store_true")
    o = ap.parse_args(argv)

    def pair(s):
        return tuple(int(v) for v in s.split(","))
    cat = Catalog.load()
    if o.list:
        for n, p, _opts in suite():
            print(f"{n:22} {p}")
        return 0
    if o.suite:
        rows, all_ok = [], True
        for n, p, opts in suite():
            if o.file and n not in o.file and n.split("/")[0] not in o.file:
                continue
            opts = dict(opts)
            ok, results, builds = run_design(p, cat=cat, limit=o.limit, keep=o.keep, title=n, **opts)
            all_ok &= ok
            rows.append((n, builds[0], results))
            print()
        print("summary (per build turned back to rot 0: the parts that differ; "
              "'~' marks equal cost)")
        for n, base, results in rows:
            if base.error:
                print(f"  {n:22} BASELINE FAILED: {base.error[:100]}")
                continue
            cells = []
            for label, parts in results.items():
                bad = [p for p, (v, _l) in parts.items() if v == "differs"]
                soft = [p for p, (v, _l) in parts.items() if v == "equal cost"]
                cells.append(f"{label}: " + (", ".join(bad) if bad else "PASS")
                             + ("".join(f" ~{s}" for s in soft)))
            print(f"  {n:22} " + " | ".join(cells))
        return 0 if all_ok else 1
    if not o.file:
        ap.error("a FILE, or --suite")
    ok = True
    for f in o.file:
        good, _results, builds = run_design(
            f, mode=o.mode, at=pair(o.at), plot=pair(o.plot) if o.plot else None,
            rots=pair(o.rots), also_at=[pair(a) for a in o.also_at], cat=cat, limit=o.limit,
            keep=o.keep)
        ok &= good
        if any(b.error for b in builds):
            return 2
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
