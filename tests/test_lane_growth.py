"""4.0: growth from the lane router (PLAN-4.0 N; Rory 11-14: "It should be able to just happen
from going from an a->b stage to an a->b, c", and both "dnp, vs multiple builds that have the
previous overlapping parts pinned" are valid ways to build a staged base).

One net over three stages, ``a -> b``, then ``a -> b, c``, then ``a, x -> b, c``, two ways:

- **grown**: each build routes what is new into what stands (``route._grow_net``, the lane search over the standing tree): ``c`` forks
  or taps off the standing belt, ``x`` side-loads onto it;
- **routed once**: the last net routed whole with the later ends ``dnp``: a net of several
  drivers is one lane-state job (``route._lane_job``, was ``_lane_hub``), ``x`` attaches to ``a``'s tree by the lane
  table's side-load, no splitter merges the drivers, and every stage only adds to the one before.

No lane rule is written here or in the router: what a side-load does is ``lanephys``' row.
"""
import os
import shutil
import tempfile
import unittest
from collections import namedtuple

from fkcore import buildrun, fkp
from fkcore.build import (checks, elaborate, floorplan, place, read_surface, read_terrain, route,
                          write_layout)
from fkcore.catalog import Catalog

CAT = Catalog.load()


def steps_(game):
    d = read_surface(game, "nauvis", cat=CAT,
                     unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = read_terrain(d, "none")
    d = elaborate(d)
    d = place(d)
    d = route(d, only="stale", ug="yellow")
    d = floorplan(d)
    d = checks(d)
    return write_layout(d)


A = ("a = Chest<requester, item=iron-plate, rate=2/s> @(2, 10)\n"
     "b = Assembler<recipe=iron-gear-wheel> @(35, 11)\n")
C = "c = Assembler<recipe=iron-gear-wheel> @(23, 3)\n"
X = "x = Chest<requester, item=iron-plate, rate=2/s> @(16, 20)\n"
STAGES = (A + "net fe: a -> b\n", A + C + "net fe: a -> b, c\n", A + C + X + "net fe: a, x -> b, c\n")
FINAL = STAGES[-1]
_V = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
#: an entity of the net as the layout reads it: its origin cell and direction
Row = namedtuple("Row", "key name x y d attrs")


class _Builds(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fklanegrow-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("nauvis.surface", "surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 43,25\n")

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def build(self, src):
        self.write("t.fk", src)
        got = buildrun.call(steps_, self.dir, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0, got.log[-2:])
        lay = fkp.load(os.path.join(self.dir, "t.fkp"))
        live = [Row(*e.row(lay.node)) for e in lay.entities.values()
                if (e.owner == "~fe" or e.owner.startswith("~fe/")) and not e.attrs.get("dnp")]
        with open(os.path.join(self.dir, "out", "route.txt"), encoding="utf-8") as fh:
            text = fh.read()
        return live, text

    @staticmethod
    def side_loads(ents):
        """Belts that run into the side of a belt of the net that is fed from behind (a belt's
        one cell is its origin cell)."""
        belts = {(e.x, e.y): e for e in ents if e.name in ("transport-belt", "underground-belt")}
        n = 0
        for (x, y), e in belts.items():
            if e.name != "transport-belt":
                continue
            dx, dy = _V[e.d or 0]
            o = belts.get((x + dx, y + dy))
            if o is None or (o.d or 0) % 8 == (e.d or 0) % 8:
                continue
            ox, oy = _V[o.d or 0]
            behind = belts.get((x + dx - ox, y + dy - oy))
            if behind is not None and behind.d == o.d:
                n += 1
        return n

    @staticmethod
    def keys(ents):
        return {(e.name, e.x, e.y, e.d) for e in ents}

    @staticmethod
    def line(text):
        return next(l for l in text.splitlines() if l.split()[1:2] == ["fe:"])


class GrownTest(_Builds):
    def test_a_new_consumer_forks_and_a_new_driver_side_loads(self):
        one, _ = self.build(STAGES[0])
        two, text2 = self.build(STAGES[1])
        three, text3 = self.build(STAGES[2])
        self.assertIn("side-loaded onto", text3)
        self.assertEqual(self.side_loads(three), 1)
        self.assertEqual(sum(e.name == "splitter" for e in three
                             if "merge" in str(e.attrs.get("role", ""))), 0)
        self.assertLessEqual(len(self.keys(one) - self.keys(two)), 1)   # a fork's splitter place
        self.assertEqual(self.keys(two) - self.keys(three), set())


class RoutedOnceTest(_Builds):
    def test_two_drivers_join_by_a_side_load_not_a_splitter_merge(self):
        ents, text = self.build(FINAL)
        line = self.line(text)
        self.assertIn("lane search (2 drivers on one tree", line)
        self.assertEqual(self.side_loads(ents), 1)                      # x onto a's belt
        self.assertLessEqual(sum(e.name == "splitter" for e in ents), 1)  # the fork to c at most

    def test_each_stage_only_adds(self):
        a, _ = self.build(FINAL + "dnp c, x\n")
        b, _ = self.build(FINAL + "dnp x\n")
        c, _ = self.build(FINAL)
        self.assertEqual(self.keys(a) - self.keys(b), set())
        self.assertEqual(self.keys(b) - self.keys(c), set())
        self.assertGreater(len(self.keys(c) - self.keys(b)), 0)


if __name__ == "__main__":
    unittest.main()
