"""5.0.24 (exp10, 12-09): a module whose sealing changes, and a lane pair asked by name.

1. A module sealed, built, then unsized again: the committed layout's record of it as sealed
   crashed the route step (``_module_fragment``: ``w, h = inst.size`` on None). It is read as
   swapped: its nets are laid again.
2. A module sealed over a route laid while it was unsized: that route's carriers inside the new
   frame go and the net is laid round it, so the module's own nets have their frame.
3. ``again=`` on a net of a lane pair names the pair (``fuel``, ``ore_|fuel``, ``fuel|ore_``).

Offline: small builds, a second each."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import buildrun, steps  # noqa: E402
from fkcore.build import (checks, elaborate, place, read_surface, read_terrain,  # noqa: E402
                          route, write_layout)
from fkcore.catalog import Catalog  # noqa: E402
from tests import plot_box

CAT = Catalog.load()


def game(src, plot):
    d = tempfile.mkdtemp(prefix="fkunsized-")
    with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box {plot_box(plot)}\n")
    write(d, src)
    return d


def write(d, src):
    with open(os.path.join(d, "t.fk"), "w", encoding="utf-8") as fh:
        fh.write(src)


def build(d, again=None):
    def fn(game):
        b = read_surface(game, "nauvis", cat=CAT, force=steps.Force(),
                         unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
        b = read_terrain(b)
        b = elaborate(b)
        b = place(b)
        b = route(b, only="stale", again=again or (), ug="yellow")
        b = checks(b)
        return write_layout(b)
    code = buildrun.call(fn, d, echo=lambda _l: None).code
    with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
        return code, fh.read()


FIELD = """module Field%s {
  a   = Chest<requester, item=coal, rate=1/s> @(0, 0)
  box = Chest<provider> @(0, 6)
  net c: a -> box
}
f   = Field @(4, 2)
src = Chest<requester, item=iron-plate, rate=1/s> @(1, 5)
dst = Chest<provider> @(14, 5)
net w: src -> dst
"""


class Sealing(unittest.TestCase):
    def setUp(self):
        self.d = game(FIELD % "", "20x12")
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_unsealed_again_lays_its_nets_again(self):
        write(self.d, (FIELD % " box (0,0) (5,7)").replace("{\n", "{\n  port c_out : out coal @(2, 7, s)\n", 1))
        self.assertEqual(build(self.d)[0], 0)
        write(self.d, FIELD % "")
        code, txt = build(self.d)
        self.assertEqual(code, 0)
        self.assertIn("f/c: routed again: f is unsized now, sealed in the committed .fkp", txt)

    def test_sealed_over_a_route_lays_that_route_round_it(self):
        code, txt = build(self.d)
        self.assertEqual(code, 0)
        self.assertIn("routed    w:", txt)
        write(self.d, FIELD % " box (0,0) (5,7)")
        code, txt = build(self.d)
        self.assertEqual(code, 0)
        self.assertIn("f/c: routed again: f is sealed now, unsized in the committed .fkp", txt)
        self.assertIn("routed    w:", txt)
        self.assertNotIn("crosses-frame", txt)


PAIR = """ore   = MinerRow<n=4, resource=iron-ore>   @(15, 8, rot 2)
coal  = MinerRow<n=2, resource=coal>       @(20, 8, rot 2)
smelt = SmelterRow<n=8, recipe=iron-plate, fuel=coal> @(10, 12)
box   = Chest<provider, limit=4>           @(4, 22)
net ore_:   ore -> smelt
net fuel:   coal -> smelt
net plates: smelt -> box
lanes ore_ | fuel
"""


class PairAgain(unittest.TestCase):
    def test_either_half_or_the_pair_names_the_pair(self):
        d = game(PAIR, "26x23")
        self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(build(d)[0], 0)
        for name in ("fuel", "ore_|fuel", "fuel|ore_"):
            code, txt = build(d, again=name)
            self.assertEqual(code, 0)
            self.assertNotIn("names no net", txt, name)
            self.assertIn("ore_|fuel: routed again: asked", txt, name)


if __name__ == "__main__":
    unittest.main()
