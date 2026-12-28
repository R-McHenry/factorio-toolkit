"""Gap pass 29, terrain: a cliff is the cells it covers, read per prototype and orientation from
the game (Z1, G1), and the terrain read from a game is a call of ``fk.api`` (Z2, B18)."""
import inspect
import os
import tempfile
import unittest

from fk.facts import cliffs as CL
from fk.terrain import read as TR
from tests.test_terrain_p26 import FakeGame


class CliffFacts(unittest.TestCase):

    def test_Z1_every_nauvis_orientation_has_its_measured_cells(self):
        """Z1: the facts hold the base cliff in all twenty orientations, each covering whole
        cells round its position's cell (2 to 5 a side, off by up to 4)."""
        rows = CL.load()["cliff"]
        self.assertEqual(len(rows), 20)
        for o, r in rows.items():
            xs = {c[0] for c in r["cells"]}
            ys = {c[1] for c in r["cells"]}
            self.assertTrue(r["cells"], o)
            self.assertTrue(all(isinstance(v, int) for c in r["cells"] for v in c), o)
            self.assertLessEqual(max(len(xs), len(ys)), 5, o)
            self.assertLessEqual(max(abs(v) for c in r["cells"] for v in c), 4, o)

    def test_Z1_cells_are_offsets_from_the_position_cell(self):
        """G1 Z1: ``cells`` moves the measured offsets to the cliff's cell; an unknown cliff is
        None."""
        got = CL.cells("cliff", "west-to-east", (100, 50))
        want = {(100 + dx, 50 + dy) for dx, dy in CL.load()["cliff"]["west-to-east"]["cells"]}
        self.assertEqual(got, frozenset(want))
        self.assertIsNone(CL.cells("cliff", "sideways", (0, 0)))
        self.assertIsNone(CL.cells("no-cliff", "west-to-east", (0, 0)))
        self.assertGreaterEqual(CL.reach(), 4)


    def test_Z1_a_crater_off_the_grid_takes_every_cell_it_touches(self):
        """Z1: a crater at a fraction of a cell, as Vulcanus has them, covers the cells its box
        reaches on both sides; a cliff where it was measured keeps its measured cells."""
        got = CL.cells("crater-cliff", "west-to-east", (136, 73), (136.8125, 73.86328125))
        box = {(x, y) for x in range(131, 143) for y in range(71, 76)}
        self.assertLessEqual(box, got)
        self.assertNotIn((143, 73), got)
        on = CL.cells("cliff", "west-to-east", (30, 1), (30.0, 1.5))
        self.assertEqual(on, CL.cells("cliff", "west-to-east", (30, 1)))


class ReadCliffs(unittest.TestCase):
    ITEMS = {"cliff": ["cliff north-to-east 10.0000 10.5000 9.1289 8.6914 13.3711 10.8086",
                       "odd-cliff west-to-east 20.0000 20.5000 18.0000 19.0000 22.0000 22.0000",
                       "cliff west-to-east 30.0000 1.5000 28.0000 0.0000 32.0000 3.0000"]}

    def test_Z1_a_cliff_read_from_a_game_is_the_cells_it_covers(self):
        """Z1 Z2: the read hands over each cliff's measured cells for its orientation; a cliff
        the facts do not hold is the cells its box overlaps."""
        t = TR.read_terrain(FakeGame(self.ITEMS), (0, 0, 31, 31))
        ne = CL.cells("cliff", "north-to-east", (10, 10))
        box = {(x, y) for x in range(18, 22) for y in range(19, 22)}
        we = CL.cells("cliff", "west-to-east", (30, 1))
        want = {c for c in ne | box | we if 0 <= c[0] <= 31 and 0 <= c[1] <= 31}
        self.assertTrue(len(ne) > 1 and ne <= t.cliffs)
        self.assertEqual(t.cliffs, frozenset(want))

    def test_Z1_cells_outside_the_box_are_not_kept(self):
        """Z1: the file is over its box: a cliff at the box's edge gives only its cells inside,
        and one standing outside that reaches in gives the cells it covers inside."""
        t = TR.read_terrain(FakeGame(self.ITEMS), (0, 0, 31, 31))
        self.assertTrue(all(0 <= x <= 31 and 0 <= y <= 31 for x, y in t.cliffs))
        we = CL.cells("cliff", "west-to-east", (30, 1))
        self.assertEqual({c for c in we if c[0] <= 31 and c[1] >= 0} & t.cliffs,
                         {c for c in we if c[0] <= 31 and c[1] >= 0})

    def test_Z2_the_cliff_lua_widens_its_area_and_changes_nothing(self):
        """Z2: the cliff question looks past the box by a cliff's reach and asks for each
        cliff's name, orientation and box; it changes nothing."""
        code = TR.lua_read("nauvis", (0, 0, 31, 31), "cliff")
        self.assertIn("cliff_orientation", code)
        self.assertIn(f"x0 - {CL.reach() + 1}", code)
        for word in ("create_entity", "destroy", "request_to_generate"):
            self.assertNotIn(word, code)


class InTheApi(unittest.TestCase):

    def test_Z2_B18_the_read_from_a_game_is_in_the_api(self):
        """Z2 B18: ``terrain_from_game(game, area, surface=)`` is in ``fk.api`` and gives what
        ``fk.terrain.read`` gives; ``write_terrain`` writes the file ``read_terrain`` reads."""
        import fk.api as api
        self.assertIn("terrain_from_game", api.__all__)
        self.assertIn("write_terrain", api.__all__)
        self.assertEqual(list(inspect.signature(api.terrain_from_game).parameters),
                         ["game", "area", "surface"])
        items = {"tree": ["5.5000 6.5000"], **ReadCliffs.ITEMS}
        t = api.terrain_from_game(FakeGame(items), (0, 0, 31, 31), surface="nauvis")
        self.assertEqual(t, TR.read_terrain(FakeGame(items), (0, 0, 31, 31), "nauvis"))
        with tempfile.TemporaryDirectory() as d:
            p = api.write_terrain(t, os.path.join(d, "g.txt"))
            self.assertEqual(api.read_terrain(p), t)

    def test_B18_the_api_document_names_them(self):
        """B18: docs/API.md, written from the code, lists both calls."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "docs", "API.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("### `terrain_from_game`", text)
        self.assertIn("### `write_terrain`", text)



class ReadASurface(unittest.TestCase):

    def test_Z2_the_command_reads_the_surface_it_names(self):
        """Z2: ``fk terrain read AREA --surface NAME`` asks the game for that surface, and
        without it for the game's own."""
        from unittest import mock
        from fk import cli
        asked = []

        class Game(FakeGame):
            def lua(self, code, *a, **k):
                asked.append("'vulcanus'" in code or '"vulcanus"' in code)
                return super().lua(code, *a, **k)

        with tempfile.TemporaryDirectory() as d, mock.patch.object(cli, "_game", lambda o: Game({})):
            out = os.path.join(d, "g.ground")
            words = ["read", "0,0,31,31", "-o", out]
            self.assertEqual(cli.cmd_terrain(words + ["--surface", "vulcanus"]), 0)
            self.assertTrue(asked and all(asked))
            with open(out, encoding="utf-8") as fh:
                self.assertTrue(fh.readline().startswith("terrain 1 vulcanus "))
            asked.clear()
            cli.cmd_terrain(words)
            self.assertFalse(any(asked))


if __name__ == "__main__":
    unittest.main()
