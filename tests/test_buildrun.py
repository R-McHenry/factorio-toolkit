"""A build as a plain Python script (fkcore.build) and the run context fk build gives it
(fkcore.buildrun): one small test for each promise of SPEC part 10 the context keeps, and the
promises of the steps as values.

- B5: the default build is an ordinary shipped script, short enough to read and copy;
- B1: a script run with ``python`` works without the run context, and lays what ``fk build``
  lays;
- B6: a summary line for every step, a stop request honoured between steps
  (tests/test_background.py: between nets, ``--background``);
- B17, U3: a step's result is saved as it returns; a rerun takes what is as it was and runs
  from the first input that changed;
- B14, B15: a patch after a named step, reported by name when it misses (tests/test_patches.py
  has the rest);
- J5: one verdict line ends every build, and a script that does not call the judge is judged
  at the end;
- B10: the script's own findings in the same report;
- B2, B3: the game is not the script's: a build reads none, and a ``.fkb`` is refused with the
  line to write instead;
- B12, B13: a step's result is a value; a script holds candidates and passes on the one it
  chooses; the run context holds no build data.
"""
from tests import plot_box
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fkcore import buildrun, default_build, steps  # noqa: E402
from fkcore import build as bd  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
EX = os.path.join(ROOT, "agent", "docs", "examples")
UNREAD = {"hand": "fast-inserter", "pole": "medium-electric-pole"}


def game(test, example="smelting", plot="26x26"):
    d = tempfile.mkdtemp(prefix="fkbuildrun-")
    test.addCleanup(shutil.rmtree, d, True)
    for f in os.listdir(EX):
        if f.endswith((".fk", ".json")):
            shutil.copy(os.path.join(EX, f), d)
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {example} = {example} origin 0,0 rot 0 "
                 f"box {plot_box(plot)}\n")
    return d


def offline(game_, hand="any", find=None, write=True, force=None, stops=()):
    """The default build's offline steps, as a function."""
    d = bd.read_surface(game_, "nauvis", cat=CAT, unread=UNREAD,
                        force=force if force is not None else steps.Force())
    d = bd.stop_on(d, *stops)
    d = bd.read_terrain(d)
    d = bd.elaborate(d)
    d = bd.size(d)
    d = bd.place(d)
    d = bd.route(d, only="stale", hand=hand, ug="yellow")
    d = bd.hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = bd.tier(d, "minimize", allow=["yellow"])
    d = bd.cover_robots(d, "logistic")
    d = bd.cover_power(d, pole="any")
    d = bd.floorplan(d)
    if find:
        d = bd.find(d, *find)
    d = bd.checks(d)
    return bd.write_layout(d) if write else d


def read(d, *path):
    with open(os.path.join(d, *path), encoding="utf-8") as fh:
        return fh.read()


def quiet(fn, root, **kw):
    return buildrun.call(fn, root, echo=lambda _l: None, **kw)


class DefaultBuild(unittest.TestCase):
    """SPEC B5: the default build is a shipped script, short enough to read and copy."""

    def test_it_is_short_reads_no_game_and_is_the_templates(self):
        src = read(os.path.dirname(default_build.__file__), "default_build.py")
        self.assertLess(len(src.splitlines()), 60)
        for word in ("diff", "apply", "stock=\"live\"", "fkb"):
            self.assertNotIn(word, src.split('"""', 2)[2], word)       # the code, not its doc
        self.assertEqual(src, read(ROOT, "kickoff", "template", "game", "nauvis.build.py"))
        calls = [ln.split("(")[0].split("=")[-1].strip() for ln in src.splitlines()
                 if ln.startswith("    d = ")]
        self.assertLess(calls.index("judge"), calls.index("write_layout"))

    def test_python_alone_lays_what_fk_build_lays(self):
        """SPEC B1: the script run with python, no run context: the same layout, nothing
        saved."""
        a, b = game(self), game(self)
        for d in (a, b):
            shutil.copy(default_build.__file__, os.path.join(d, "nauvis.build.py"))
        env = dict(os.environ, PYTHONPATH=ROOT)
        p = subprocess.run([sys.executable, os.path.join(a, "nauvis.build.py"), a],
                           capture_output=True, text=True, env=env, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertEqual(p.stdout, "")                    # nothing said without a run
        self.assertFalse(os.path.exists(os.path.join(a, "out", "steps")))
        got = buildrun.build(os.path.join(b, "nauvis.build.py"), echo=lambda _l: None)
        self.assertEqual(got.code, 0, got.error)
        self.assertTrue(os.path.isdir(os.path.join(b, "out", "steps")))
        for f in ("smelting.fkp", "nauvis.fkp"):
            self.assertEqual(read(a, f), read(b, f), f)


class Progress(unittest.TestCase):
    """SPEC B6: a summary line and a report from every step; a stop request between steps."""

    def test_a_line_and_a_report_for_every_step(self):
        d = game(self)
        said = []
        got = buildrun.call(offline, d, echo=said.append, resume=False)
        self.assertEqual(got.code, 0)
        names = ["read_surface", "stop_on", "read_terrain", "elaborate", "size", "place",
                 "route", "hands", "tier", "cover_robots", "cover_power", "floorplan",
                 "report_checks", "write_layout", "judge"]
        self.assertEqual([n for n, _r in got.run.saved], names)
        self.assertEqual(len(got.log), len(names))
        self.assertTrue(got.log[6].startswith("[ 7] route(only='stale', hand='any', ug='yellow')"),
                        got.log[6])
        self.assertEqual(said[:len(got.log)], got.log)
        self.assertTrue(read(d, "out", "route.txt").startswith(
            "# route(only='stale', hand='any', ug='yellow')   (step 7 of build.py)"))
        self.assertTrue(os.path.exists(os.path.join(d, "out", "route", "smelting.fkp")))

    def test_a_stop_asked_for_is_taken_before_the_next_step(self):
        d = game(self)

        class Stopper:
            def before(self, name, label):
                if name == "route":
                    raise buildrun.StopRequest(f"before {name}")

            def after(self, *a):
                pass

            def echo(self, line):
                pass
        got = buildrun.call(offline, d, echo=lambda _l: None, watch=Stopper(), resume=False)
        self.assertEqual(got.code, buildrun.STOPPED)
        self.assertEqual(got.run.saved[-1][0], "place")
        self.assertEqual(got.verdict, "verdict: none (the build stopped at route, before a judge)")
        self.assertIsNotNone(got.load("place"))           # what ran is saved


class StepsAreSaved(unittest.TestCase):
    """SPEC B17, U3: a step's result is saved when the step returns, keyed by the content of
    its inputs, and a rerun resumes."""

    def setUp(self):
        self.d = game(self)

    def test_a_build_that_stopped_resumes_at_the_step_that_stopped_it(self):
        mine = ("held", "smelting", "this script holds the build here")
        b1 = quiet(lambda g: offline(g, find=mine, stops=("held",)), self.d)
        self.assertEqual((b1.code, b1.taken), (1, ()))
        self.assertFalse(os.path.exists(os.path.join(self.d, "smelting.fkp")))
        os.remove(os.path.join(self.d, "out", "route.txt"))
        # again, with the hold gone: every step before the checks is taken as saved
        said = []
        b2 = buildrun.call(lambda g: offline(g, stops=("held",)), self.d, echo=said.append)
        self.assertEqual(b2.code, 0)
        self.assertEqual(b2.taken, ("read_surface", "stop_on", "read_terrain", "elaborate", "size",
                                    "place", "route", "hands", "tier", "cover_robots",
                                    "cover_power", "floorplan"))
        self.assertEqual(sum("(saved: its inputs are as they were)" in ln for ln in said), 12)
        self.assertTrue(os.path.exists(os.path.join(self.d, "out", "route.txt")))   # put back
        # and it wrote what a build that saves nothing writes
        other = game(self)
        self.assertEqual(quiet(offline, other, resume=False).code, 0)
        for f in ("smelting.fkp", "nauvis.fkp"):
            self.assertEqual(read(self.d, f), read(other, f), f)

    def test_a_changed_input_is_run_again_from_where_it_is_read(self):
        """SPEC U3: a change re-runs only the steps whose inputs changed."""
        b1 = quiet(lambda g: offline(g, write=False), self.d)
        self.assertEqual(b1.taken, ())
        # another option on the route step: the steps before it stand, it and the rest run
        b2 = quiet(lambda g: offline(g, hand="inserter", write=False), self.d)
        self.assertEqual(b2.taken, ("read_surface", "stop_on", "read_terrain", "elaborate",
                                    "size", "place"))
        # another force: nothing stands
        b3 = quiet(lambda g: offline(g, write=False, force=steps.Force(3, 3)), self.d)
        self.assertEqual(b3.taken, ())
        # the source edited: nothing stands
        with open(os.path.join(self.d, "smelting.fk"), "a", encoding="utf-8") as fh:
            fh.write("\n# a comment more\n")
        b4 = quiet(lambda g: offline(g, write=False), self.d)
        self.assertEqual(b4.taken, ())
        # and with nothing changed, everything does
        b5 = quiet(lambda g: offline(g, write=False), self.d)
        self.assertEqual(len(b5.taken), 14)               # its 13 steps and the judge

    def test_a_net_file_changed_by_hand_is_routed_again(self):
        quiet(lambda g: offline(g, write=False), self.d)
        design = os.path.join(self.d, "out", "design")
        nets = [os.path.join(base, f) for base, _d, fs in os.walk(design) for f in fs]
        self.assertTrue(nets)
        with open(nets[0], "a", encoding="utf-8") as fh:
            fh.write("\n")
        b2 = quiet(lambda g: offline(g, write=False), self.d)
        # the route step ran again; it laid what it had laid, so the steps after it stand
        self.assertNotIn("route", b2.taken)
        self.assertEqual(b2.taken[:6], ("read_surface", "stop_on", "read_terrain", "elaborate",
                                        "size", "place"))
        self.assertEqual(b2.taken[6:], ("hands", "tier", "cover_robots", "cover_power",
                                        "floorplan", "report_checks", "judge"))

    def test_a_value_the_script_made_is_run_every_build(self):
        """A draft the script changed by hand has no content key: the steps it feeds run."""
        def mine(g):
            d = bd.place(bd.size(bd.elaborate(bd.read_surface(g, "nauvis", cat=CAT,
                                                              unread=UNREAD))))
            import dataclasses
            d = dataclasses.replace(d, layouts=dict(d.layouts))
            self.assertIsNone(d.key)
            return bd.route(d, only="stale", ug="yellow")
        quiet(mine, self.d)
        b2 = quiet(mine, self.d)
        self.assertEqual(b2.taken, ("read_surface", "elaborate", "size", "place"))


class TheForceIsAnInput(unittest.TestCase):
    def test_the_hands_are_the_ones_given_and_no_file_is_read(self):
        d = game(self)
        os.makedirs(os.path.join(d, "out"))
        with open(os.path.join(d, "out", "force.json"), "w", encoding="utf-8") as fh:
            fh.write('{"force": "player", "hand": 9, "bulk_hand": 9}')
        got = quiet(lambda g: offline(g, force=steps.Force(2, 5, note="the hands this test gave")),
                    d)
        self.assertEqual(got.code, 0)
        self.assertEqual(got.value.force_now().sizes, (2, 5))
        self.assertIn("the hands this test gave", read(d, "out", "hands.txt"))
        self.assertEqual(bd.read_force(d).sizes, (9, 9))
        self.assertEqual(bd.read_force(os.path.join(d, "none")).sizes, (1, 1))


class ChecksAreCalls(unittest.TestCase):
    """SPEC B10: a script lists which checks run and may add its own; they land in the same
    report."""

    def test_the_scripts_own_finding_is_in_the_report_and_can_stop_the_build(self):
        d = game(self)
        mine = ("too-wide", "smelting", "wider than this script allows")
        got = quiet(lambda g: offline(g, find=mine), d)
        self.assertEqual(got.code, 0)
        self.assertIn("too-wide smelting: wider than this script allows",
                      read(d, "out", "report_checks.txt"))
        self.assertIn("too-wide", {c.code for c in got.findings})
        said = []
        got = buildrun.call(lambda g: offline(g, find=mine, stops=("too-wide",)), d,
                            echo=said.append)
        self.assertEqual(got.code, 1)
        self.assertTrue(any("stopped at" in ln and "too-wide" in ln for ln in said), said[-3:])

    def test_the_script_names_the_checks_that_run(self):
        d = game(self)
        path = os.path.join(d, "open.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:      # two on one tile
            fh.write("a = Chest<storage> @(0, 0)\nb = Chest<storage> @(0, 0)\n")
        mods = [steps.Module("open", "open", path)]
        net = steps.elaborate(mods, CAT)
        lays = steps.place(net.flats, mods, CAT).layouts
        every = steps.checks(lays, net.flats, CAT)
        some = steps.checks(lays, net.flats, CAT, which=("connect",))
        self.assertIn("invariant", {c.code for c in every.checks})
        self.assertNotIn("invariant", {c.code for c in some.checks})
        with self.assertRaises(steps.StepError):
            steps.checks(lays, net.flats, CAT, which=("spelling",))


class APatchAfterANamedStep(unittest.TestCase):
    """SPEC B14, B15: a patch is code placed after a named step; one that misses is said by
    name, every build."""

    def test_applied_or_reported_by_name(self):
        d = game(self)

        def lay(g, at):
            x = bd.route(bd.place(bd.size(bd.elaborate(bd.read_surface(
                g, "nauvis", cat=CAT, unread=UNREAD)))), only="stale", ug="yellow")
            e = next(e for e in x.layouts["smelting"].entities.values()
                     if e.name.endswith("inserter"))
            spot = x.layouts["smelting"].xy(e) if at is None else at
            return bd.patch(x, lambda p: p.set(recipe=None), after="route", module="smelting",
                            at=spot, kind="inserter", name="mine")
        got = quiet(lambda g: lay(g, None), d)
        rows = [e for e in got.value.layouts["smelting"].entities.values()
                if e.attrs.get(bd.PATCH_ATTR) == "mine"]
        self.assertEqual(len(rows), 1)
        self.assertNotIn("patch", {c.code for c in got.findings})
        missed = quiet(lambda g: lay(g, (-50, -50)), d)
        self.assertIn(("patch", "mine"), {(c.code, c.where) for c in missed.findings})
        self.assertIn("patch mine: NOT APPLIED", read(d, "out", "patch.txt"))


class EveryBuildEndsWithAVerdict(unittest.TestCase):
    """SPEC J5: one verdict line ends every build; with no judge call, the last result is
    judged."""

    def test_judged_at_the_end(self):
        d = game(self)
        said = []
        got = buildrun.call(lambda g: offline(g, write=False), d, echo=said.append)
        self.assertEqual(got.run.saved[-1][0], "judge")
        self.assertEqual(said[-1], got.verdict)
        self.assertTrue(got.verdict.startswith("verdict: "))
        self.assertIn(got.verdict, read(d, "out", "judge.txt"))


class NoGameInAScript(unittest.TestCase):
    """SPEC B2, B3: a build reads no game; a .fkb is no build script any more."""

    def test_the_live_stock_and_a_fkb_are_refused(self):
        d = game(self)
        x = bd.place(bd.elaborate(bd.read_surface(d, "nauvis", cat=CAT, unread=UNREAD)))
        with self.assertRaises(steps.StepError) as got:
            bd.report_bom(x, stock="live")
        self.assertIn("fk diff --stock", str(got.exception))
        old = os.path.join(d, "nauvis.build.fkb")
        with open(old, "w", encoding="utf-8") as fh:
            fh.write("read_surface nauvis\n")
        got = buildrun.build(old, echo=lambda _l: None)
        self.assertEqual(got.code, 2)
        self.assertIn("write a Python build script", got.error)
        self.assertIn("default_build.py", got.error)
        self.assertEqual(len(got.error.splitlines()), 1)


class StepsAreValues(unittest.TestCase):
    """SPEC B12, B13: a step never changes what it was given; a script holds candidates and
    passes on the one it chooses. The run context holds no build data."""

    def test_candidates(self):
        d = game(self)

        def two(g):
            x = bd.place(bd.size(bd.elaborate(bd.read_surface(g, "nauvis", cat=CAT,
                                                              unread=UNREAD))))
            before = dict(x.layouts)
            a = bd.route(x, only="all", hand="inserter", ug="yellow")
            b = bd.route(x, only="all", hand="fast-inserter", ug="yellow")
            self.assertEqual(dict(x.layouts), before)              # the input as it was
            with self.assertRaises(TypeError):
                a.layouts["smelting"] = None                       # a value
            hands_of = {k: {e.name for e in c.layouts["smelting"].entities.values()
                            if e.name.endswith("inserter")} for k, c in (("a", a), ("b", b))}
            self.assertNotEqual(hands_of["a"], hands_of["b"])
            return bd.write_layout(b)                              # the one chosen
        got = quiet(two, d)
        self.assertEqual(got.code, 0, got.error)
        self.assertIn("fast-inserter", read(d, "smelting.fkp"))
        # what the run kept of the build: names and keys only
        r = got.run
        kept = {k: v for k, v in vars(r).items()
                if isinstance(v, bd.Draft) or (isinstance(v, (list, tuple)) and any(
                    isinstance(x, bd.Draft) for x in v))}
        self.assertEqual(kept, {})


if __name__ == "__main__":
    unittest.main()
