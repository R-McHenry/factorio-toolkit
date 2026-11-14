"""3.9: side-load joins (Rory 11-14: "the router should be smart enough to use one when multiple
sources go to one sink ... It should be able to just happen from going from an a->b stage to an
a->b, c"; "both options ... should be valid ways to build the staged base (dnp, vs multiple
builds that have the previous overlapping parts pinned)").

One net grown over three builds, a -> b, then a -> b, c, then a, d -> b, c, two ways:
- **grown**: each build routes what is new into what stands (the patch): c forks off with a
  splitter, d side-loads onto the standing belt;
- **routed once**: the last net routed whole, the later ends `dnp` in the earlier builds: the
  merging tree joins d by a side-load, not a splitter merge (the new `side` start in
  ``steiner``), and every build only adds to the one before.
"""
import os
import shutil
import tempfile
import unittest

from fkcore import flow, fkp, steiner
from fkcore.catalog import Catalog

CAT = Catalog.load()
SCRIPT = ("read_surface nauvis\nread_terrain none\nelaborate\nplace --keep pinned\n"
          "route --only stale\nfloorplan\nreport_checks\nwrite_layout\n")
A = ("a = Chest<requester, item=iron-plate, rate=2/s> @(2, 10)\n"
     "b = Assembler<recipe=iron-gear-wheel> @(34, 10)\n")
C = "c = Assembler<recipe=iron-gear-wheel> @(22, 2)\n"
D = "d = Chest<requester, item=iron-plate, rate=2/s> @(16, 20)\n"
FINAL = A + C + D + "net fe: a, d -> b, c\n"
_V = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}


class _Builds(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkside-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("nauvis.surface", "surface nauvis\nterrain none\nplace t = t plot 0,0 44x26\n")
        self.write("nauvis.build.fkb", SCRIPT)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def build(self, src):
        self.write("t.fk", src)
        code, ctx = flow.run(os.path.join(self.dir, "nauvis.build.fkb"), cat=CAT,
                             echo=lambda _l: None)
        self.assertEqual(code, 0, ctx.log[-2:])
        lay = fkp.load(os.path.join(self.dir, "t.fkp"))
        live = [e for e in lay.entities.values()
                if e.owner == "~fe" or e.owner.startswith("~fe/")]
        live = [e for e in live if not e.attrs.get("dnp")]
        with open(os.path.join(self.dir, "out", "route.txt"), encoding="utf-8") as fh:
            text = fh.read()
        return live, text

    @staticmethod
    def side_loads(ents):
        """Belts that run into the side of a straight belt of the net (fed from behind)."""
        belts = {(int(e.x // 1), int(e.y // 1)): e for e in ents if e.name == "transport-belt"}
        n = 0
        for (x, y), e in belts.items():
            dx, dy = _V[e.dir or 0]
            o = belts.get((x + dx, y + dy))
            if o is None or (o.dir or 0) % 8 == (e.dir or 0) % 8:
                continue
            ox, oy = _V[o.dir or 0]
            behind = belts.get((x + dx - ox, y + dy - oy))
            if behind is not None and behind.dir == o.dir:
                n += 1
        return n

    @staticmethod
    def keys(ents):
        return {(e.name, e.x, e.y, e.dir) for e in ents}


class GrownTest(_Builds):
    def test_a_new_consumer_forks_and_a_new_driver_side_loads(self):
        one, _ = self.build(A + "net fe: a -> b\n")
        two, text2 = self.build(A + C + "net fe: a -> b, c\n")
        three, text3 = self.build(FINAL)
        self.assertIn("a splitter in place of", text2)
        self.assertIn("side-loaded onto", text3)
        self.assertEqual(sum(e.name == "splitter" for e in three), 1)
        self.assertEqual(self.side_loads(three), 1)
        self.assertLessEqual(len(self.keys(one) - self.keys(two)), 1)   # the splitter's place
        self.assertEqual(self.keys(two) - self.keys(three), set())


class RoutedOnceTest(_Builds):
    def test_two_drivers_join_by_a_side_load_not_a_splitter_merge(self):
        ents, text = self.build(FINAL)
        self.assertIn("0 merges", text)
        self.assertEqual(sum(e.name == "splitter" for e in ents), 1)    # the fork to c
        self.assertEqual(self.side_loads(ents), 1)                      # d onto a's belt

    def test_each_stage_only_adds(self):
        a, _ = self.build(FINAL + "dnp c, d\n")
        b, _ = self.build(FINAL + "dnp d\n")
        c, _ = self.build(FINAL)
        self.assertEqual(self.keys(a) - self.keys(b), set())
        self.assertEqual(self.keys(b) - self.keys(c), set())
        self.assertGreater(len(self.keys(c) - self.keys(b)), 0)


class StartsTest(unittest.TestCase):
    """The search's starts: a side start only laid reversed, only onto a straight belt."""

    def tree(self, reverse):
        grid = steiner.Grid(set())
        if reverse:
            grid.keep_clear, grid.drop_taps = set(), True
        t = steiner.Tree(grid, (0, 0, 1, 0))
        t.sink_terminal = {}
        # a straight run east: (0,0) -> (1,0) -> (2,0) -> (3,0)
        t.succ = {(0, 0, 1, 0): ("step", (1, 0, 1, 0)), (1, 0, 1, 0): ("step", (2, 0, 1, 0)),
                  (2, 0, 1, 0): ("step", (3, 0, 1, 0))}
        t.sink_at = {(3, 0, 1, 0): 0}
        t.touch()
        return t

    def test_forward_has_no_side_start(self):
        self.assertFalse([s for s in steiner._starts(self.tree(False)) if s[2][0] == "side"])

    def test_reversed_offers_both_sides_of_straight_belts(self):
        side = [s for s in steiner._starts(self.tree(True)) if s[2][0] == "side"]
        froms = {(h[1], h[2]) for _st, _g, h, *_ in side}
        self.assertIn(((1, 0, 1, 0), 1), froms)
        self.assertIn(((1, 0, 1, 0), 3), froms)
        self.assertNotIn((3, 0, 1, 0), {h[1] for _st, _g, h, *_ in side})   # a sink's belt
        st = next(st for st, _g, h, *_ in side if h[1] == (1, 0, 1, 0) and h[2] == 1)
        self.assertEqual(st, (1, 1, 2, 0))       # beside it, heading away (south)


if __name__ == "__main__":
    unittest.main()
