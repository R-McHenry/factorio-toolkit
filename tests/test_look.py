"""The look: an area drawn as text, the ground and what stands on one picture (X19). No game:
``tests._fake_link`` for the reading, a ``Terrain`` made here for the ground.
"""
import contextlib
import io
import unittest
from unittest import mock

from fk import cli
from fk.game import read as R, views as V
from fk.terrain.file import Terrain
from tests import _fake_link as F
from tests.test_game_compare import L
from tests.test_game_read import at, CAT


def scene():
    d = F.dump(at("wooden-chest", (2, 2)), at("transport-belt", (4, 2), 4),
               at("stone-furnace", (8, 1), g=True), tick=42)
    t = Terrain("nauvis", (0, 0, 15, 5),
                {"water": {(x, y) for x in range(12, 16) for y in range(0, 4)}},
                {"iron-ore": {(0, 5): 300, (1, 5): 200}}, cliffs={(10, 5)}, trees={(6, 4)})
    return R.from_rows(d, (0, 0, 15, 5), catalog=CAT), t


class LookTest(unittest.TestCase):
    def test_X19_the_ground_and_what_stands_on_one_picture(self):
        """X19: header, axes, rows by y downward, belt by direction, ghost, ground, legend of
        what appears; a layout's clashes are `!`; the wide form merges by precedence."""
        r, t = scene()
        lines = V.look(r, t, catalog=CAT).lines
        self.assertEqual(lines[0], "look 0,0,15,5 at tick 42: 1 character a cell; x across, "
                                   "y down")
        self.assertEqual(list(lines[1:3]), ["  0         10", "  |    '    |    '"])
        self.assertEqual(list(lines[3:9]), ["0 .......%%...~~~~",
                                            "1 .......%%...~~~~",
                                            "2 ..C.>.......~~~~",
                                            "3 ............~~~~",
                                            "4 ......t.........",
                                            "5 ii........#....."])
        legend = "\n".join(lines[9:])
        for want in ("  >  transport-belt 1 (moving east)", "  %  ghost: stone-furnace 1",
                     "  i  iron-ore 2 cells (500 units)", "  ~  water 16 cells",
                     "  t  tree 1 cell"):
            self.assertIn(want, legend)
        self.assertNotIn("  ?  ", legend)               # only what appears
        lay = L(("a", "wooden-chest", 2, 2, None, ()), ("b", "inserter", 4, 2, 4, ()),
                ("p", "pipe", 12, 0, None, ()), ("q", "pipe", 5, 0, None, ()))
        v = V.look(r, t, lay, catalog=CAT)
        self.assertIn("4 entities (1 already stands), 2 cells where it cannot stand (!)",
                      v.lines[0])
        self.assertEqual(v.lines[3][2:], ".....=.%%...!~~~")
        self.assertEqual(v.lines[5][2:], "..C.!.......~~~~")
        self.assertEqual([(c, why) for c, _n, why, _w in v.rows],
                         [((4, 2), "stands"), ((12, 0), "blocked")])
        wide = V.look(r, t, catalog=CAT, scale=4).lines
        self.assertIn("1 character = 4x4 cells", wide[0])
        self.assertEqual(list(wide[3:5]), ["0 C>%~", "4 it#."])


class LookCommandTest(unittest.TestCase):
    def test_X19_fk_look_reads_the_area_and_its_terrain(self):
        """X19: `fk look AREA` reads the reading and the terrain of that area."""
        r, t = scene()
        g = F.FakeGame(dump=F.dump(at("wooden-chest", (2, 2)), tick=42))
        self.addCleanup(g.cleanup)
        out = io.StringIO()
        with mock.patch.object(cli, "_game", return_value=g), \
                mock.patch("fk.terrain.read.read_terrain", return_value=t) as rt, \
                contextlib.redirect_stdout(out):
            code = cli.main(["look", "0,0,15,5"])
        self.assertEqual(code, cli.OK)
        self.assertEqual(rt.call_args[0][1], (0, 0, 15, 5))
        self.assertIn("local AREA = {{0, 0}, {16, 6}}", g.reads[0])
        self.assertTrue(out.getvalue().splitlines()[0].startswith("look 0,0,15,5 at tick"))


if __name__ == "__main__":
    unittest.main()
