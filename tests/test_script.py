"""A build as a Python script (fkcore.script): SPEC B5 (the default build is a script), B10
(checks are calls the script chooses), B17 (a step's result is saved as it returns and a re-run
resumes), and the force as an input of the build. That the script path lays what ``fk build``
lays is tests/test_steps_golden.py (``tools/steps_golden.py paths`` for every case)."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fkcore import default_build, script, steps  # noqa: E402
from fkcore import fkb as fkbmod  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from tests import plot_box

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")


def game(example="smelting", plot="26x26"):
    d = tempfile.mkdtemp(prefix="fkscript-")
    for f in os.listdir(EX):
        if f.endswith((".fk", ".json")):
            shutil.copy(os.path.join(EX, f), d)
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace {example} = {example} origin 0,0 rot 0 box {plot_box(plot)}\n")
    return d


def offline(b, hand="any", find=None, write=True):
    """The default build's offline steps."""
    b.unread(hand="fast-inserter", pole="medium-electric-pole")
    b.read_surface("nauvis")
    b.read_terrain()
    b.elaborate()
    b.size()
    b.place(keep="pinned")
    b.route(only="stale", hand=hand, ug="yellow")
    b.hands("minimize", allow="inserter,fast-inserter,bulk-inserter")
    b.tier("minimize", allow="yellow")
    b.cover_robots()
    b.cover_power(pole="any")
    b.floorplan()
    if find:
        b.find(*find)
    b.checks()
    if write:
        b.write_layout()


def read(d, *path):
    with open(os.path.join(d, *path), encoding="utf-8") as fh:
        return fh.read()


class Recorder:
    """Stands in for a Build: what a script calls, in order."""

    def __init__(self):
        self.calls, self.stocks = [], {}

    def stock(self, when):
        self.stocks[len(self.calls)] = when

    def __getattr__(self, name):
        def call(*words, later=False, **options):
            self.calls.append((name, tuple(str(w) for w in words),
                               {k: str(v) if v is not True else True
                                for k, v in options.items()}, later))
        return call


class DefaultBuild(unittest.TestCase):
    """SPEC B5: the default build is a shipped script, short enough to read and copy."""

    def test_it_reads_no_game_and_stops_on_malformed_alone(self):
        """SPEC B2, J6: the default build has no game line, and the only code it stops on is
        ``malformed``."""
        rec = Recorder()
        default_build.build(rec)
        steps_called = [c[0] for c in rec.calls]
        self.assertNotIn("diff", steps_called)
        self.assertNotIn("apply", steps_called)
        self.assertNotIn(("report_bom", (), {"stock": "live"}, False), rec.calls)
        self.assertEqual(default_build.STOP_ON, ("malformed",))
        self.assertLess(steps_called.index("judge"), steps_called.index("write_layout"))

    def test_it_is_short(self):
        src = read(os.path.dirname(default_build.__file__), "default_build.py")
        self.assertLess(len(src.splitlines()), 60)

    def test_a_fkb_is_written_out_as_the_same_calls(self):
        path = os.path.join(ROOT, "kickoff", "template", "game", "nauvis.build.fkb")
        space = {}
        exec(script.to_python(read(path), path), space)
        a, b = Recorder(), Recorder()
        space["build"](a)
        cs, _stops, _lines = script.calls(read(path), path)
        for c in cs:
            getattr(b, "checks" if c.step == "report_checks" else c.step)(
                *c.words, later=c.later, **dict(c.options))
        codes = lambda calls: [w for c in calls if c[0] == "stop_on" for w in c[1]]  # noqa: E731
        plain = lambda calls: [c for c in calls if c[0] != "stop_on"]              # noqa: E731
        self.assertEqual(plain(a.calls), plain(b.calls))
        self.assertEqual(sorted(set(codes(a.calls))), sorted(set(codes(b.calls))))

    def test_every_fkb_in_the_tree_reads_into_calls_that_say_the_same(self):
        seen = 0
        for base, _dirs, files in os.walk(ROOT):
            rel = os.path.relpath(base, ROOT)
            if rel.startswith(".") and rel != "." or os.sep + "out" in os.sep + rel:
                continue
            for f in files:
                if not f.endswith(".fkb"):
                    continue
                path = os.path.join(base, f)
                try:
                    cs, _stops, lines = script.calls(read(path), path)
                except fkbmod.FkbError:
                    continue                     # a script of an older toolkit's steps
                for c, ln in zip(cs, lines):
                    if ln.cmd == "unread":       # its FAMILY=KIND words are the call's keywords
                        self.assertEqual(script._unread_picks(c.args()),
                                         script._unread_picks(ln.args))
                        continue
                    self.assertEqual(fkbmod.opts(c.args()), fkbmod.opts(ln.args), (path, ln.text))
                seen += len(lines)
        self.assertGreater(seen, 100)


class TheForceIsAnInput(unittest.TestCase):
    def test_the_hands_are_the_ones_given_and_no_file_is_read(self):
        d = game()
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "out"))
        with open(os.path.join(d, "out", "force.json"), "w", encoding="utf-8") as fh:
            fh.write('{"force": "player", "hand": 9, "bulk_hand": 9}')
        code, ctx = script.run(offline, d, cat=CAT, echo=lambda _l: None,
                               force=steps.Force(2, 5, note="the hands this test gave"))
        self.assertEqual(code, 0)
        self.assertEqual(ctx.force_now().sizes, (2, 5))
        self.assertIn("the hands this test gave", read(d, "out", "hands.txt"))
        self.assertEqual(script.read_force(d).sizes, (9, 9))
        self.assertEqual(script.read_force(os.path.join(d, "none")).sizes, (1, 1))


class ChecksAreCalls(unittest.TestCase):
    """SPEC B10: a script lists which checks run and may add its own; they land in the same
    report."""

    def setUp(self):
        self.d = game()
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_the_scripts_own_finding_is_in_the_report_and_can_stop_the_build(self):
        mine = ("too-wide", "smelting", "wider than this script allows")
        code, ctx = script.run(lambda b: offline(b, find=mine), self.d, cat=CAT,
                               echo=lambda _l: None, force=steps.Force())
        self.assertEqual(code, 0)
        self.assertIn("too-wide smelting: wider than this script allows",
                      read(self.d, "out", "report_checks.txt"))
        self.assertIn("too-wide", {c.code for c in ctx.last.checks} | {
            c.code for _s, c in ctx.found})
        said = []
        code, _ctx = script.run(lambda b: offline(b, find=mine), self.d, cat=CAT,
                                echo=said.append, force=steps.Force(), stop_on=("too-wide",))
        self.assertEqual(code, 1)
        self.assertTrue(any("stopped at" in ln and "too-wide" in ln for ln in said), said[-3:])

    def test_the_script_names_the_checks_that_run(self):
        path = os.path.join(self.d, "open.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:      # two on one tile
            fh.write("a = Chest<storage> @(0, 0)\nb = Chest<storage> @(0, 0)\n")
        mods = [steps.Module("open", "open", path)]
        net = steps.elaborate(mods, CAT)
        lays = steps.place(net.flats, mods, CAT).layouts
        every = steps.checks(lays, net.flats, CAT)
        some = steps.checks(lays, net.flats, CAT, which=("connect",))
        self.assertIn("invariant", {c.code for c in every.checks})
        self.assertNotIn("invariant", {c.code for c in some.checks})
        self.assertLess(len(some.checks), len(every.checks))
        self.assertEqual(some.lines[0], every.lines[0])
        with self.assertRaises(steps.StepError):
            steps.checks(lays, net.flats, CAT, which=("spelling",))
        own = steps.checks(lays, net.flats, CAT, which=("connect",), extra=[
            lambda layouts, flats, cat: [steps.Check("mine", f, "said") for f in layouts]])
        self.assertEqual([c.where for c in own.checks if c.code == "mine"], ["open"])


class StepsAreSaved(unittest.TestCase):
    """SPEC B17: a step's result is saved when the step returns, keyed by the content of its
    inputs, and a re-run resumes."""

    def setUp(self):
        self.d = game()
        self.addCleanup(shutil.rmtree, self.d, True)

    def run_it(self, fn, **kw):
        said = []
        with script.Build(self.d, cat=CAT, echo=said.append, force=steps.Force(), resume=True,
                          **kw) as b:
            fn(b)
        return b, said

    def test_a_build_that_stopped_resumes_at_the_step_that_stopped_it(self):
        mine = ("held", "smelting", "this script holds the build here")
        b1, _ = self.run_it(lambda b: offline(b, find=mine), stop_on=("held",))
        self.assertEqual((b1.code, b1.taken), (1, []))
        self.assertFalse(os.path.exists(os.path.join(self.d, "smelting.fkp")))
        os.remove(os.path.join(self.d, "out", "route.txt"))
        # again, with the hold gone: every step before the checks is taken as saved
        b2, said = self.run_it(offline, stop_on=("held",))
        self.assertEqual(b2.code, 0)
        self.assertEqual(b2.taken, ["read_surface", "read_terrain", "elaborate", "size", "place",
                                    "route", "hands", "tier", "cover_robots", "cover_power",
                                    "floorplan"])
        self.assertEqual(sum("(saved: its inputs are as they were)" in ln for ln in said), 11)
        self.assertTrue(os.path.exists(os.path.join(self.d, "out", "route.txt")))   # put back
        # and it wrote what a build that saves nothing writes
        other = game()
        self.addCleanup(shutil.rmtree, other, True)
        code, _ctx = script.run(offline, other, cat=CAT, echo=lambda _l: None,
                                force=steps.Force())
        self.assertEqual(code, 0)
        for f in ("smelting.fkp", "nauvis.fkp"):
            self.assertEqual(read(self.d, f), read(other, f), f)
        self.assertEqual(read(self.d, "out", "report_checks.txt"),
                         read(other, "out", "report_checks.txt"))

    def test_a_changed_input_is_run_again_from_where_it_is_read(self):
        """SPEC U3: a change re-runs only the steps whose inputs changed (the units inside the
        route step are the compile store's, tested with it)."""
        b1, _ = self.run_it(lambda b: offline(b, write=False))
        self.assertEqual(b1.taken, [])
        # another option on the route step: the steps before it stand, it and the rest run
        b2, _ = self.run_it(lambda b: offline(b, hand="inserter", write=False))
        self.assertEqual(b2.taken, ["read_surface", "read_terrain", "elaborate", "size", "place"])
        # another force: nothing stands
        said = []
        with script.Build(self.d, cat=CAT, echo=said.append, force=steps.Force(3, 3),
                          resume=True) as b3:
            offline(b3, write=False)
        self.assertEqual(b3.taken, [])
        # the source edited: nothing stands
        with open(os.path.join(self.d, "smelting.fk"), "a", encoding="utf-8") as fh:
            fh.write("\n# a comment more\n")
        b4, _ = self.run_it(lambda b: offline(b, write=False))
        self.assertEqual(b4.taken, [])
        # and with nothing changed, everything does
        b5, _ = self.run_it(lambda b: offline(b, write=False))
        self.assertEqual(len(b5.taken), 13)                 # its 12 steps and the judge

    def test_a_net_file_changed_by_hand_is_routed_again(self):
        b1, _ = self.run_it(lambda b: offline(b, write=False))
        design = os.path.join(self.d, "out", "design")
        nets = [os.path.join(base, f) for base, _d, fs in os.walk(design) for f in fs]
        self.assertTrue(nets)
        with open(nets[0], "a", encoding="utf-8") as fh:
            fh.write("\n")
        b2, _ = self.run_it(lambda b: offline(b, write=False))
        # the route step ran again; it laid what it had laid, so the steps after it stand
        self.assertNotIn("route", b2.taken)
        self.assertEqual(b2.taken[:5], ["read_surface", "read_terrain", "elaborate", "size",
                                        "place"])
        self.assertEqual(b2.taken[5:], ["hands", "tier", "cover_robots", "cover_power",
                                        "floorplan", "report_checks", "judge"])


if __name__ == "__main__":
    unittest.main()
