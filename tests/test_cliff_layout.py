"""65-cliff: modules laid out round the cliffs on the ground they stand on. No game.

- ``fk layout FILE MODULE`` in a design on a surface with a terrain sees the world ground under the
  module's placed instances, in its own frame (turned with the instance; the union over several),
  so a child moved by ``--all`` keeps off a cliff line the paper layout never saw. A fixed child
  or a port on it is a line, not a crash.
- The world placer lets a frame stand over cliffs (water stays hard) and says how many it took.
- The build routes the module's inner nets round the world's cliffs and lays nothing on them.
"""
import os
import shutil
import tempfile
import unittest

from fkcore import layout, terrain, territory
from fkcore import build as B, buildrun
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file

CAT = Catalog.load()

PLOT = (100, 50)                 # the plot's corner on the surface
SURFACE = """\
surface  nauvis
mode     play
terrain  map
catalog  base
place base = base origin 100,50 rot 0 box 0,0 47,25
"""


def steps_(game):
    """The build: the module laid on the map's ground."""
    d = B.read_surface(game, "t", cat=CAT,
                       unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = B.read_terrain(d, "map")
    d = B.elaborate(d)
    d = B.report_rates(d)
    d = B.place(d)
    d = B.route(d, ug="yellow")
    d = B.floorplan(d)
    d = B.checks(d)
    return B.write_layout(d)


GEARS = """\
module Gears box (0,0) (23,15) {
  port fe : in iron-plate @(0, 8, w)
  port g  : out iron-gear-wheel @(23, 8, e)
  a = AsmRow<n=1, recipe=iron-gear-wheel> @(9, 4)
  net fe_: fe -> a
  net g_: a -> g
}
"""
BASE = GEARS + """\
inbox = Chest<requester, item=iron-plate, rate=1/s> @(2, 10)
m = Gears {at}
box = Chest<provider> @(40, 10)
net plates: inbox -> m.fe
net gear: m.g -> box
"""


def cliff_line(x, y0, y1):
    """A north-south cliff line two tiles wide (x, x + 1) from y0 to about y1, cliffs of the
    game's 2x4 box every four tiles (test_terrain_flow's wall)."""
    return [terrain.Cliff("cliff", x + 1.0, c + 0.5, "south-to-north", (float(x), c - 1.5, x + 2.0, c + 2.5))
            for c in range(y0 + 2, y1, 4)]


def ground(cliffs, water=frozenset()):
    return terrain.Terrain("nauvis", (0, 0, 300, 200), 1, {}, frozenset(water), frozenset(), cliffs)


class Game:
    """A game folder: the surface, base.fk and the terrain (the build is ``steps_``)."""

    def __init__(self, test, t, at="@(8, 2)", base=None, surface=SURFACE):
        self.dir = tempfile.mkdtemp(prefix="fkcliff-")
        test.addCleanup(shutil.rmtree, self.dir, True)
        self.t = t
        terrain.save(t, os.path.join(self.dir, "map.terrain.json"))
        self.path = os.path.join(self.dir, "base.fk")
        for name, text in (("t.surface", surface),
                           ("base.fk", base if base is not None else BASE.replace("{at}", at))):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

    def flat(self):
        return elaborate_file(self.path, CAT)

    def layout(self, **kw):
        return layout.layout_file(self.path, self.flat(), CAT, **kw)

    def build(self):
        got = buildrun.call(steps_, self.dir, echo=lambda _l: None, resume=False)
        return got.code, got.value

    def read(self, name):
        with open(os.path.join(self.dir, "out", name), encoding="utf-8") as fh:
            return fh.read()



class InstanceGroundTest(unittest.TestCase):
    """The ground under the instance, mapped into the module's frame."""

    def setUp(self):
        # through the module at @(8, 2): local x 10..11, local rows 0..9 (world 118..119, 52..61)
        self.t = ground(cliff_line(118, 44, 62))

    def local(self, corner, rot, size=(24, 16)):
        """The cliff tiles under a Gears at ``corner`` (factory frame) turned ``rot``, mapped
        by hand into its own frame: clockwise quarter turns, the turned frame's corner on the hint."""
        w, h = size
        out = set()
        for ly in range(h):
            for lx in range(w):
                tx, ty = [(lx, ly), (h - 1 - ly, lx), (w - 1 - lx, h - 1 - ly), (ly, w - 1 - lx)][rot]
                if (PLOT[0] + corner[0] + tx, PLOT[1] + corner[1] + ty) in self.t.cliff_tiles:
                    out.add((lx, ly))
        return out

    def test_unturned(self):
        g = Game(self, self.t)
        place, name, t, notes = territory.surface_terrain(g.path)
        self.assertEqual((place.x, place.y, name, notes), (100, 50, "map", []))
        got = layout.instance_ground(g.flat(), CAT, "Gears", t, place, name)
        want = self.local((8, 2), 0)
        self.assertTrue(want)
        self.assertEqual(set(got.blocked), want)
        self.assertEqual({x for x, _y in want}, {10, 11})
        self.assertEqual(got.kinds, {"cliff": len(want)})
        self.assertEqual(got.placed, ["m"])

    def test_turned(self):
        # a turned hint is the origin (3.0.1; held as written since no-size): the 16x24 turned frame's
        # first cell lands at 12, 2
        g = Game(self, self.t, at="@(27, 2, rot 1)")
        place, name, t, _n = territory.surface_terrain(g.path)
        flat = g.flat()
        self.assertEqual(tuple(int(v) for v in flat.insts["m"].hints["at"]), (27, 2, 1))
        got = layout.instance_ground(flat, CAT, "Gears", t, place, name)
        want = self.local((12, 2), 1)
        self.assertTrue(want)
        self.assertEqual(set(got.blocked), want)
        # the line runs north-south on the ground: east-west in the turned module's own frame
        self.assertEqual(len({y for _x, y in want}), 2)

    def test_union_of_two_instances(self):
        base = GEARS + """\
inbox = Chest<requester, item=iron-plate, rate=1/s> @(2, 10)
m = Gears @(8, 2)
n = Gears @(41, 25, rot 2)
box = Chest<provider> @(40, 10)
net plates: inbox -> m.fe
net gear: m.g -> box
"""
        self.t = ground(cliff_line(118, 44, 76))
        g = Game(self, self.t, base=base)
        place, name, t, _n = territory.surface_terrain(g.path)
        flat = g.flat()
        cx, cy, rot = (int(v) for v in flat.insts["n"].hints["at"])
        self.assertEqual((cx, cy, rot), (41, 25, 2))          # the origin, as written
        cx, cy = cx - 23, cy - 15                              # its turned frame's first cell
        got = layout.instance_ground(flat, CAT, "Gears", t, place, name)
        self.assertEqual(got.placed, ["m", "n"])
        m, n = self.local((8, 2), 0), self.local((18, 10), 2)
        self.assertTrue(n - m)
        self.assertEqual(set(got.blocked), m | n)
        self.assertIn("the union of the instances' ground", got.line("Gears", (0, 0, 23, 15)))

    def test_a_paper_module_file_reads_no_ground(self):
        d = tempfile.mkdtemp(prefix="fkcliff-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "gears.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(GEARS + "m = Gears @(0, 0)\n")
        lines, code = layout.layout_file(path, elaborate_file(path, CAT), CAT, module="Gears")
        self.assertEqual(code, 0)
        self.assertFalse(any("ground" in l for l in lines), lines)


class ModuleLayoutTest(unittest.TestCase):
    """``fk layout base.fk Gears`` with a cliff line through the module's frame."""

    def setUp(self):
        self.t = ground(cliff_line(118, 44, 62))
        self.g = Game(self, self.t)

    def cliffs_local(self):
        return {(x - PLOT[0] - 8, y - PLOT[1] - 2) for x, y in self.t.cliff_tiles}

    def test_a_fixed_child_on_the_cliff_is_a_line(self):
        lines, code = self.g.layout(module="Gears")
        self.assertEqual(code, 0)
        text = "\n".join(lines)
        self.assertIn("ground map under 1 instance of Gears (m): ", text)
        self.assertRegex(text, r"on-ground m/a: its @\(9, 4\) covers \d+ blocked tiles of the "
                               r"ground; fixed by its hint \(--all moves it\)")

    def test_all_moves_the_child_off_the_cliff_and_the_build_routes_round_it(self):
        lines, code = self.g.layout(module="Gears", all_=True, write=True)
        self.assertEqual(code, 0, lines)
        text = "\n".join(lines)
        self.assertIn("placed afresh", text)
        self.assertIn("every net reaches its consumers", text)
        built = layout.build_spec(self.g.flat(), CAT, module="Gears")
        si = built.spec.insts[built.paths.index("m/a")]
        self.assertNotEqual(tuple(si.at), (9, 4, 0))
        foot = {(si.at[0] + dx, si.at[1] + dy) for dx, dy in si.shapes[si.at[2]][0]}
        self.assertFalse(foot & self.cliffs_local(), text)
        # the build lays the module's inside off the cliffs and routes its nets round them
        code, ctx = self.g.build()
        checks = self.g.read("report_checks.txt")
        self.assertNotIn("on-water-or-cliff", checks)
        self.assertIn("base: 4 nets: 4 connected, 0 open, 0 unrouted", checks)
        lay = ctx.layouts["base"]
        on = [e.key for e in lay.entities.values()
              if lay.cells(CAT, e) & ctx.terrain]
        self.assertEqual(on, [])

    def test_a_port_on_the_cliff_is_a_line(self):
        # a cliff under the west port's tile (local 0, 8: world 108, 60)
        t = ground(cliff_line(107, 56, 64))
        g = Game(self, t)
        lines, code = g.layout(module="Gears", all_=True)
        self.assertEqual(code, 0)
        self.assertIn("  port-on-ground m/fe: its tile 0,8 in the frame is blocked ground; move the "
                      "port (@side[pos]) or the frame", lines)


class BuildRouteTest(unittest.TestCase):
    """Point 3: with the child where the paper put it, clear of the cliff, the build routes the
    module's inner net from its west port across the cliff line without a carrier on it."""

    def test_inner_net_crosses_the_line_off_its_tiles(self):
        t = ground(cliff_line(112, 44, 72))     # local x 4..5, the module's full height
        g = Game(self, t)
        code, ctx = g.build()
        checks = g.read("report_checks.txt")
        self.assertNotIn("on-water-or-cliff", checks)
        self.assertIn("base: 4 nets: 4 connected, 0 open, 0 unrouted", checks)
        lay = ctx.layouts["base"]
        fe = [e for e in lay.entities.values() if e.attrs.get("net") == "m/fe_"]
        # the line spans the whole frame: the net goes under it (3.4.3: world x 110 -> 115)
        ug = sorted(lay.xy(e)[0] + PLOT[0] for e in fe if e.name == "underground-belt")
        self.assertEqual(len(ug), 2, ug)
        self.assertTrue(ug[0] < 112 and ug[1] >= 114, ug)
        self.assertEqual([e.key for e in lay.entities.values() if lay.cells(CAT, e) & ctx.terrain],
                         [])


class ModuleTerritoryTest(unittest.TestCase):
    """A module whose children are sealed modules is tessellated by ``fk layout FILE MODULE
    --all`` (the territory path): the ground under its instance is hard for its children's
    frames, cliffs included (a Stack's cells are rigid)."""

    BASE = GEARS + """\
module Outer box (0,0) (59,29) {
  port fe : in iron-plate @(0, 15, w)
  port g  : out iron-gear-wheel @(59, 15, e)
  c = Gears @(12, 6)
  net a: fe -> c.fe
  net b: c.g -> g
}
inbox = Chest<requester, item=iron-plate, rate=1/s> @(1, 20)
m = Outer @(4, 4)
box = Chest<provider> @(70, 20)
net plates: inbox -> m.fe
net gear: m.g -> box
"""
    SURFACE = SURFACE.replace("48x26", "80x40")

    def test_children_keep_off_the_cliff_line(self):
        # through Outer at local x 24..25, every row (world 128..129)
        t = ground(cliff_line(128, 40, 100))
        g = Game(self, t, base=self.BASE, surface=self.SURFACE)
        lines, code = g.layout(module="Outer", all_=True, write=True)
        self.assertEqual(code, 0, lines)
        text = "\n".join(lines)
        self.assertIn("territories (", lines[0])
        self.assertRegex(text, r"ground map under 1 instance of Outer \(m\): \d+ of the frame's 1800 "
                               r"tiles blocked \(cliff \d+\)")
        self.assertIn("on-ground m/c: its frame at 12,6 covers ", text)
        self.assertIn("placed afresh", text)
        x, y, rot = (int(v) for v in g.flat().insts["m/c"].hints["at"])
        w, h = (24, 16) if rot % 2 == 0 else (16, 24)
        self.assertTrue(x + w <= 24 or x >= 26, (x, y, rot))

    def test_without_all_a_child_on_the_line_is_a_line(self):
        t = ground(cliff_line(128, 40, 100))
        g = Game(self, t, base=self.BASE.replace("c = Gears @(12, 6)", "c = Gears @(12, 6)\n  d = Gears"),
                 surface=self.SURFACE)
        lines, code = g.layout(module="Outer")
        self.assertEqual(code, 0, lines)
        self.assertIn("fixed by its hint (--all moves it)", "\n".join(lines))


class WorldPlacerTest(unittest.TestCase):
    """The world placer: a frame may take cliffs in (water stays hard); it says how many."""

    BASE = GEARS + """\
inbox = Chest<requester, item=iron-plate, rate=1/s> @(1, 12)
m = Gears
box = Chest<provider> @(46, 12)
net plates: inbox -> m.fe
net gear: m.g -> box
"""

    def test_a_frame_stands_over_a_cliff_line_not_over_water(self):
        # two cliff lines across the whole plot (plot x 20..21 and 34..35) and a lake over its
        # west part (x 0..12): the strips between are 7, 12 and 10 tiles wide, so a 24x16 frame,
        # turned or not, fits only over a cliff line (before 65-cliff: no-fit)
        lake = {(x, y) for x in range(100, 113) for y in range(50, 76)}
        t = ground(cliff_line(120, 40, 84) + cliff_line(134, 40, 84), lake)
        self.assertEqual({x - 100 for x, _y in t.cliff_tiles}, {20, 21, 34, 35})
        g = Game(self, t, base=self.BASE)
        lines, code = g.layout(write=True)
        self.assertEqual(code, 0, lines)
        text = "\n".join(lines)
        self.assertRegex(text, r"\n  m = Gears @\(\d+, \d+(, rot \d)?\)    \(\d+ cliff tiles in its frame\)")
        self.assertRegex(text, r"cliffs: \d+ cliff tiles are not hard for a frame \(water is\): \d+ "
                               r"of them in the frames placed")
        self.assertRegex(text, r"cell m: .* frame over \d+ cliff tiles")
        flat = g.flat()
        x, y, rot = (int(v) for v in flat.insts["m"].hints["at"])
        w, h = (24, 16) if rot % 2 == 0 else (16, 24)
        tiles = {(PLOT[0] + x + i, PLOT[1] + y + j) for j in range(h) for i in range(w)}
        self.assertTrue(tiles & t.cliff_tiles)
        self.assertFalse(tiles & lake)

    def test_ground_hard_is_blocked_without_the_cliffs(self):
        lake = {(105, 55)}
        t = ground(cliff_line(120, 40, 84), lake)
        g = Game(self, t, base=self.BASE)
        gr = territory.surface_ground(g.path, None)
        self.assertEqual(gr.hard, frozenset({(5, 5)}))
        self.assertTrue(gr.cliffs)
        self.assertEqual(gr.cliffs | gr.hard, gr.blocked)


if __name__ == "__main__":
    unittest.main()
