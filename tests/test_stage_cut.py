"""stage.cut (12-08, PLAIN-TOOLS-SURVEY 1): a stage as a function of one routed layout. The cut
marks what the stage does not hold ``dnp=1`` at its place, keeps the carriers that serve a kept
pair, says which kept makers lost their feed or sink, reads nothing and changes nothing; and the
example build script agent/docs/examples/build-stages.py on the template game.

Offline: two small builds (under a second each) and the example's (a few seconds)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import fkp, stage  # noqa: E402
from fkcore import script as scriptmod  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from tests import plot_box

CAT = Catalog.load()
TEMPLATE = os.path.join(ROOT, "kickoff", "template", "game")

ROW = """import FurnaceCell from "cells.fk"
module Gears box (0,0) (11,7) {
  port fe : in iron-plate @(0, 2, w)
  g1 = Assembler<recipe=iron-gear-wheel> @(3, 2)
  box = Chest<provider, limit=10> @(8, 2)
  net fe: fe -> g1
  net g: g1 -> box
}
ore = Chest<requester, item=iron-ore, rate=5/s> @(0, 2)
fur = Stack<cell=FurnaceCell, n=4> @(3, 0)
gears = Gears @(30, 0)
net o: ore -> fur.ore_in
net p: fur.pl_out -> gears.fe
"""


def routed(src, plot, files=("cells.fk",)):
    """(layout, flat) of ``src`` routed offline as factory ``t``."""
    d = tempfile.mkdtemp(prefix="fkcut-")
    try:
        for f in files:
            shutil.copy(os.path.join(TEMPLATE, f), d)
        for name, text in (("t.fk", src),
                           ("nauvis.surface", f"surface nauvis\nterrain none\n"
                                              f"place t = t origin 0,0 rot 0 box {plot_box(plot)}\n"),
                           ("nauvis.build.fkb", "unread hand=fast-inserter pole=medium-electric-pole\n"
                                                "read_surface nauvis\nread_terrain none\n"
                                                "elaborate\nplace --keep pinned\n"
                                                "route --only stale --ug yellow\n")):
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        code, ctx = scriptmod.run_fkb(os.path.join(d, "nauvis.build.fkb"), cat=CAT, echo=lambda _l: None, resume=False)
        assert code == 0, ctx.log
        return ctx.layouts["t"], ctx.flats["t"]
    finally:
        shutil.rmtree(d, True)


def dnp(lay):
    return {k for k, e in lay.entities.items() if e.attrs.get("dnp")}


def places(lay):
    return {k: (e.name, *lay.xy(e), lay.dir(e)) for k, e in lay.entities.items()}


class Cut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay, cls.flat = routed(ROW, "60x60")

    def test_without_marks_dnp_and_keeps_the_places(self):
        st = stage.cut(self.lay, self.flat, CAT, without=("gears",))
        self.assertEqual(places(st.layout), places(self.lay))      # nothing deleted or moved
        cut = dnp(st.layout)
        self.assertIn("gears/g1/m0", cut)
        self.assertIn("gears/box/c0", cut)
        self.assertTrue(any(k.startswith("~p/") for k in cut))     # the plates lead only there
        self.assertFalse([k for k in cut if k.startswith(("fur/", "ore/", "~o/", "~fur/"))])
        self.assertIn(("gears", "without"), st.left_out)
        self.assertNotIn("assembling-machine-1", st.bill)
        self.assertEqual(st.bill["electric-furnace"], 4)
        self.assertEqual(st.counts["built"], len(self.lay.entities) - len(cut))

    def test_only(self):
        st = stage.cut(self.lay, self.flat, CAT, only=("ore", "fur"))
        self.assertEqual(dnp(st.layout),
                         dnp(stage.cut(self.lay, self.flat, CAT, without=("gears",)).layout))
        self.assertIn(("gears", "not in only"), st.left_out)
        # a sub-instance by its source name, and a net is no instance
        st = stage.cut(self.lay, self.flat, CAT, only=("ore", "fur", "gears.g1"))
        self.assertIn("gears/box/c0", dnp(st.layout))
        self.assertNotIn("gears/g1/m0", dnp(st.layout))
        with self.assertRaisesRegex(ValueError, "no such instance: p .p: a net"):
            stage.cut(self.lay, self.flat, CAT, only=("p",))

    def test_cells(self):
        st = stage.cut(self.lay, self.flat, CAT, cells={"fur": 2})
        cut = dnp(st.layout)
        self.assertTrue(cut and all(k.startswith(("fur/2/", "fur/3/", "~fur/2/", "~fur/3/"))
                                    for k in cut), sorted(cut))
        self.assertIn("fur/2/f/m0", cut)
        self.assertEqual(st.bill["electric-furnace"], 2)
        self.assertIn(("fur/2", "cell 2 of fur, past its first 2"), st.left_out)
        self.assertEqual(st.starved, [])                  # the row's end is no starved maker

    def test_a_starved_maker_is_reported(self):
        st = stage.cut(self.lay, self.flat, CAT, without=("ore",))
        self.assertEqual([k for k, _why in st.starved], ["fur/0/ore_in"])
        self.assertIn("net o (iron-ore): its feed is cut", st.starved[0][1])
        self.assertIn("ore/c0", st.starved[0][1])
        sink = stage.cut(self.lay, self.flat, CAT, without=("gears",)).starved
        self.assertEqual([k for k, _why in sink], ["fur/0/pl_out"])
        self.assertIn("its sink is cut", sink[0][1])

    def test_the_function_is_pure(self):
        before = fkp.dumps(self.lay)
        nets = {n: (list(v.drivers), list(v.consumers)) for n, v in self.flat.nets.items()}
        a = stage.cut(self.lay, self.flat, CAT, without=("gears",), cells={"fur": 3})
        b = stage.cut(self.lay, self.flat, CAT, without=("gears",), cells={"fur": 3})
        self.assertEqual(fkp.dumps(self.lay), before)
        self.assertEqual({n: (list(v.drivers), list(v.consumers))
                          for n, v in self.flat.nets.items()}, nets)
        self.assertEqual(fkp.dumps(a.layout), fkp.dumps(b.layout))
        self.assertEqual((a.left_out, a.starved, a.bill, a.counts),
                         (b.left_out, b.starved, b.bill, b.counts))
        # its rows are its own: editing one stage's row edits no other layout
        a.layout.entities["ore/c0"].attrs["recipe"] = "x"
        self.assertNotIn("recipe", self.lay.entities["ore/c0"].attrs)
        self.assertNotIn("recipe", b.layout.entities["ore/c0"].attrs)


class PairedBelt(unittest.TestCase):
    def test_a_paired_belt_is_kept_while_one_net_is_live(self):
        with open(os.path.join(ROOT, "agent", "docs", "examples", "shared-belt.fk"),
                  encoding="utf-8") as fh:
            src = fh.read()
        lay, flat = routed(src, "26x23", files=("prelude.fk",))
        pair = {k for k in lay.entities if k.startswith("~ore_|fuel/")}
        self.assertTrue(pair)
        st = stage.cut(lay, flat, CAT, without=("coal",))
        kept = pair - dnp(st.layout)
        self.assertTrue(kept and dnp(st.layout) & pair)     # the coal's branch goes, ore's stays
        self.assertIn("smelt/m0", [k for k, _why in st.starved])        # no fuel
        both = stage.cut(lay, flat, CAT, without=("coal", "ore"))
        self.assertEqual(pair - dnp(both.layout), set())     # no live net: its stubs go too


class TheExample(unittest.TestCase):
    """SPEC B4: build-stages.py, a staged build as a script, on the template game with a small
    smelting factory east of the kit: an ordered series of stage layouts from one route."""

    EXTRA = """
import FurnaceCell from "cells.fk"
ore   = Chest<requester, item=iron-ore, rate=2/s>  @(1060, 1002)
fur   = Stack<cell=FurnaceCell, n=3>               @(1063, 1000)
gears = AsmRow<n=2, recipe=iron-gear-wheel>        @(1078, 1002)
box   = Chest<provider, limit=4>                   @(1078, 1012)
net o:    ore -> fur.ore_in
net p:    fur.pl_out -> gears
net gear: gears -> box
"""

    def test_the_example_script_runs(self):
        with tempfile.TemporaryDirectory() as d:
            game = os.path.join(d, "game")
            shutil.copytree(TEMPLATE, game)
            shutil.copy(os.path.join(ROOT, "agent", "docs", "examples", "build-stages.py"), game)
            with open(os.path.join(game, "world.fk"), "a", encoding="utf-8") as fh:
                fh.write(self.EXTRA)
            p = subprocess.run([sys.executable, "-m", "fkcore", "build", "build-stages.py"],
                                cwd=game, env=dict(os.environ, PYTHONPATH=ROOT),
                               capture_output=True, text=True, timeout=300)
            out = p.stdout + p.stderr
            self.assertEqual(p.returncode, 0, out)
            self.assertIn("s1-smelt: starved fur/0/pl_out", out)
            got = {n: fkp.load(os.path.join(game, "out", "stages", f"{n}.fkp"))
                   for n in ("s1-smelt", "s2-gears", "s3-full")}
            cut = {n: dnp(lay) for n, lay in got.items()}
            self.assertTrue(cut["s1-smelt"] > cut["s2-gears"] > cut["s3-full"] == set())
            # the same rows at the same places in every stage, the grid growing
            designs = [{k: v for k, v in places(lay).items()
                        if not k.startswith(("power/", "robots/"))} for lay in got.values()]
            self.assertTrue(designs[0] == designs[1] == designs[2])
            poles = [{k for k in lay.entities if k.startswith("power/")} for lay in got.values()]
            self.assertTrue(poles[0] and poles[0] <= poles[1] <= poles[2])
            world = fkp.load(os.path.join(game, "world.fkp"))
            self.assertEqual(places(world), places(got["s3-full"]))


if __name__ == "__main__":
    unittest.main()
