"""togame_live: fk diff / fk apply on a written layout, against a real game (SPEC B2, B3).

    python tools/togame_live.py

Starts the laptop's test server twice (``tools/laptop_server.py``, scenario fk-play, the lab
surface under play rules; a few seconds each, no window, killed when its block ends) and checks
what ``tests/test_togame.py`` can only hold with fakes:

1. a build with ``n=auto`` rows (examples/sized.fk) gives ``togame.read`` the net items the
   build held;
2. the game lines games/lab-play ran after its build (``togame.lines``: ``diff`` and ``apply``,
   scope stale, stopping on ``invariant`` and ``by-hand``) paste the written layout: a ghost
   for every design row, and once they are built (revived: test setup) ``fk diff LAYOUT``
   finds every one ``ok``;
3. the own-record and the placements they write are the same on a second server and a second
   copy of the folder, built and pasted the same way (until 12-12 that copy pasted inside its
   build, which a build no longer does);
4. a recipe set by hand is a ``by-hand`` finding that holds the paste (the hand's recipe
   stands), and the same lines with ``diff yes`` paste (the design's recipe is back; the exit
   is still 1, since the apply reports what it replaced under the same code);
5. a dry run: the source changed and built up to report_checks, ``fk diff out/floorplan``
   names what is not placed; no ``.fkp`` and nothing in the game changes.

Prints a line a check and exits 0 when all hold."""
from __future__ import annotations

import os
import runpy
import shutil
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from fkcore import buildrun, link, own as ownmod, placements, togame  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from tools.laptop_server import LaptopServer  # noqa: E402

SURFACE = """surface  lab
force    lab
terrain  none
catalog  base

place sized = sized origin 200,600 rot 0 box 0,0 41,31

watch plots:      keep
watch sanctioned: mark 2h
notify            off
"""
AREA = (190, 590, 251, 641)              # its first and last cells
RESULTS = []
#: games/lab-play's own game lines (a build has none since 12-12): what stands against the
#: design, then the paste; a hand edit (by-hand) holds the paste
STOPS = ("invariant", "by-hand")


def say(ok, what, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'OK ' if ok else 'NOT'} {what}" + (f": {detail}" if detail else ""), flush=True)


def game(d, name):
    root = os.path.join(d, name)
    os.makedirs(root)
    shutil.copy(os.path.join(ROOT, "agent", "docs", "examples", "sized.fk"), root)
    shutil.copy(os.path.join(ROOT, "games", "lab-play", "lab.build.py"), root)
    with open(os.path.join(root, "lab.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(SURFACE)
    return root, os.path.join(root, "lab.build.py")


def built(script, **how):
    """The game folder's build script run (``buildrun.call`` on its ``build``). -> (exit code,
    the last step's data)."""
    got = buildrun.call(runpy.run_path(script)["build"], os.path.dirname(script),
                        name=os.path.basename(script), resume=False, **how)
    return got.code, got.value


def game_lines(root, r, echo, yes=False):
    """games/lab-play's game lines on the written layout: diff (``yes``: paste over the hand
    edits it lists) and apply, scope stale. -> (exit code, Game)."""
    diff = togame.line("diff", scope="stale", yes=True) if yes else togame.line("diff",
                                                                               scope="stale")
    return togame.lines(root, [diff, togame.line("apply", scope="stale")], stop_on=STOPS,
                        link=r, echo=echo)


def count(r, what):
    """How many things of the lab force stand in AREA: ``ghost``, ``built`` or a prototype."""
    x0, y0, x1, y1 = link.game_area(AREA)
    area = f"area = {{{{{x0}, {y0}}}, {{{x1}, {y1}}}}}, force = 'lab'"
    if what == "ghost":
        body = f"s.count_entities_filtered{{{area}, type = 'entity-ghost'}}"
    elif what == "built":
        body = (f"s.count_entities_filtered{{{area}}} - "
                f"s.count_entities_filtered{{{area}, type = 'entity-ghost'}}")
    else:
        body = f"s.count_entities_filtered{{{area}, name = '{what}'}}"
    return int(r.lua(f"local s = game.get_surface('lab') rcon.print({body})").strip())


def recipe(r, cat, m, to=None):
    """The recipe of composed machine ``m`` as the game has it (found at its game position);
    ``to`` sets it first."""
    x, y = cat.centre_of(m.name, (m.x, m.y), m.dir)              # scan: compose.Placed's cell
    setit = f"e.set_recipe('{to}') " if to else ""
    return r.lua("local e = game.get_surface('lab').find_entities_filtered{position = "
                 f"{{{x}, {y}}}, radius = 0.3, type = 'assembling-machine'}}[1] {setit}"
                 "local c = e.get_recipe() rcon.print(c and c.name or 'none')").strip()


def records(root):
    own = ownmod.load(root, "lab") or {}
    recs = placements.load(root, "lab")
    return (sorted((r.key, r.name, r.x, r.y, r.dir, r.net) for r in own.values()),  # scan: own.Row's cell
            sorted((k, v.module, tuple(v.area), v.label) for k, v in recs.items()))


def lines_of(root, name):
    with open(os.path.join(root, "out", name), encoding="utf-8") as fh:
        return fh.read()


def main():
    cat = Catalog.load()
    d = tempfile.mkdtemp(prefix="fk-togame-live-")
    quiet = lambda _line: None       # noqa: E731
    try:
        root, script = game(d, "new")
        code, made = built(script, echo=quiet)
        design = [e for e in made.composed.entities.values() if not e.attrs.get("dnp")]
        say(code == 0 and len(design) > 50, "the build, no game", f"{len(design)} rows to lay")
        # 1. n=auto
        got = togame.read(root, cat)
        sized = lines_of(root, "size.txt")
        say(got.net_items == togame._net_items(togame.Game(root, script, cat, made.out,
                                                           flats=dict(made.flats)))
            and "(auto)" in sized,
            "net items of a sized (n=auto) build, from the written layout",
            f"{len(got.net_items)} nets; " + next((ln.strip() for ln in sized.splitlines()
                                                    if "(auto)" in ln), "no auto line"))
        with LaptopServer("togame", scenario="fk-play") as srv:
            with srv.rcon() as r:
                r.lua(link.lua_generate_area("lab", "lab", AREA))
                # 2. the paste
                code, ctx = game_lines(root, r, quiet)
                ghosts = count(r, "ghost")
                say(code == 0 and ghosts == len(design), "the game lines (diff, apply) paste it",
                    f"exit {code}, {ghosts} ghosts for {len(design)} rows; "
                    + lines_of(root, "apply.txt").splitlines()[1].strip()[:110])
                after_paste = records(root)
                r.lua(link.lua_revive("lab", AREA))
                code, ctx = togame.diff(root, cat=cat, link=r, echo=quiet)
                counts = ctx.last_diff.counts()
                say(code == 0 and set(counts) == {"ok"} and counts["ok"] == len(design),
                    "fk diff LAYOUT once it is built", f"{counts}")
                say(len(after_paste[0]) == len(design) and [k for k, *_ in after_paste[1]] == ["sized"],
                    "the own-record and the placement the command wrote",
                    f"{len(after_paste[0])} own rows; placements {after_paste[1]}")
                # 4. a hand edit holds the paste; --yes pastes
                m = next(e for e in design if e.attrs.get("recipe") == "iron-gear-wheel")
                had = recipe(r, cat, m)
                recipe(r, cat, m, to="copper-cable")
                said = []
                code, ctx = game_lines(root, r, said.append)
                held = recipe(r, cat, m)
                ran = [s.split()[1] for s in said if s.startswith("[game]")]
                say(had == "iron-gear-wheel" and code == 1 and ran == ["diff"]
                    and held == "copper-cable" and any("by-hand" in s for s in said),
                    "a recipe set by hand holds the paste",
                    f"exit {code}, ran {ran}, the recipe stands as {held}; "
                    + next((s.strip() for s in said if "by-hand:" in s), "")[:120])
                said = []
                code, ctx = game_lines(root, r, said.append, yes=True)
                back = recipe(r, cat, m)
                ran = [s.split()[1] for s in said if s.startswith("[game]")]
                code2, ctx = togame.diff(root, cat=cat, link=r, echo=quiet)
                # (the exit is 1: the apply names what it replaced as by-hand too, and the
                # lines stop on that code after the paste, as a build's apply step did)
                say(code == 1 and ran == ["diff", "apply"] and back == "iron-gear-wheel"
                    and set(ctx.last_diff.counts()) == {"ok"},
                    "the same with diff yes pastes over it",
                    f"exit {code}, ran {ran}, the recipe is {back}; diff after: "
                    f"{ctx.last_diff.counts()}")
                # 5. a dry run
                with open(os.path.join(root, "sized.fk"), "a", encoding="utf-8",
                          newline="\n") as fh:
                    fh.write("extra = Chest<provider, item=iron-plate>  @(2, 28)\n")
                before = {n: open(os.path.join(root, n), "rb").read()
                          for n in os.listdir(root) if n.endswith(".fkp")}
                stood = (count(r, "built"), count(r, "ghost"))
                code, _made = built(script, echo=quiet, until="report_checks")
                code2, ctx = togame.diff(os.path.join(root, "out", "floorplan"), cat=cat, link=r,
                                         echo=quiet)
                same = before == {n: open(os.path.join(root, n), "rb").read()
                                  for n in os.listdir(root) if n.endswith(".fkp")}
                counts = ctx.last_diff.counts()
                say(code == 0 and code2 == 0 and same and counts.get("not-placed", 0) >= 1
                    and stood == (count(r, "built"), count(r, "ghost")),
                    "a dry run: fk diff out/floorplan",
                    f"{counts}; no .fkp changed: {same}; the game as it stood: "
                    f"{stood == (count(r, 'built'), count(r, 'ghost'))}")
        # 3. a second copy, built and pasted the same way on a second server
        old, old_script = game(d, "old")
        code, _made = built(old_script, echo=quiet)
        with LaptopServer("togame-old", scenario="fk-play") as srv:
            with srv.rcon() as r:
                r.lua(link.lua_generate_area("lab", "lab", AREA))
                if code == 0:
                    code, _ctx = game_lines(old, r, quiet)
                ghosts_old = count(r, "ghost")
        was = records(old)
        say(code == 0 and ghosts_old == len(design) and was == after_paste,
            "the same ghosts, own-record and placements from a second copy and server",
            f"{ghosts_old} ghosts; own rows {len(was[0])} against {len(after_paste[0])}; "
            f"placements {was[1]}")
    finally:
        shutil.rmtree(d, True)
    print(f"{sum(RESULTS)} of {len(RESULTS)} hold")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
