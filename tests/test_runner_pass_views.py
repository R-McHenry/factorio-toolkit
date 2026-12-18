"""A read and the views without an area, a requester's requests in a reading and on its inspect
line, and a kept reading through ``fk.api`` (X1, X2). No game: ``tests._fake_link``.
"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from fk import api, cli
from fk.game import read as R, reading as RD, views as V
from fk.planner.plan import Action
from fk.planner.play import perform
from tests import _fake_link as F
from tests._fake_planner import FakePlanner
from tests.test_game_read import at, CAT

REQUESTS = {"sections": [{"index": 1, "filters": [
    {"index": 1, "name": "stone", "quality": "normal", "comparator": "=", "count": 80},
    {"index": 2, "name": "coal", "quality": "rare", "comparator": "=", "count": 5}]}]}


def base():
    """A requester chest asking for stone, an inserter, a furnace; a requester ghost."""
    return F.dump(
        at("requester-chest", (0, 0), req=[["stone", 80]], hold=[["chest", "stone", 50]]),
        at("inserter", (1, 0), 12),
        at("stone-furnace", (2, 0), bp={"recipe": "stone-brick"}),
        at("requester-chest", (9, 4), g=True, bp={"request_filters": REQUESTS}),
        tick=777)


class WholeSurfaceReadTest(unittest.TestCase):
    def test_X1_a_read_with_no_area_asks_for_everything_the_force_has(self):
        """X1: no area goes to the game, and the reading's area is the box the game found."""
        self.assertIn("local AREA = nil", R.lua_read("nauvis"))
        self.assertIn("local AREA = {{0, 0}, {10, 5}}", R.lua_read("nauvis", (0, 0, 9, 4)))
        d = base()
        d["area"] = [-3, -2, 12, 6]         # tile corners, the far one past the last cell (G7)
        g = F.FakeGame(dump=d)
        self.addCleanup(g.cleanup)
        r = R.read(g)
        self.assertIn("local AREA = nil", g.reads[0])
        self.assertEqual(tuple(r.area), (-3, -2, 11, 5))
        self.assertEqual(len(r.layout.entities), 4)

    def test_X1_the_area_of_a_whole_read_is_at_least_the_box_of_what_it_lists(self):
        """X1: an answer without its area (an older dump) takes the box of its entities."""
        r = R.from_rows(base(), catalog=CAT)
        self.assertEqual(tuple(r.area), tuple(r.layout.box(CAT)))
        self.assertEqual((r.area[0], r.area[2], r.area[3]), (0, 9, 4))
        self.assertEqual(tuple(R.from_rows(F.dump(), catalog=CAT).area), (0, 0, 0, 0))

    def test_X1_a_reading_carries_what_each_entity_asks_the_network_for(self):
        """X1: a standing chest's requests as the game lists them, a ghost's from its fields."""
        r = R.from_rows(base(), (0, 0, 9, 4), catalog=CAT)
        self.assertEqual(r.seen["?/0,0,requester-chest"].requests, (("stone", 80),))
        self.assertEqual(r.seen["?/9,4,requester-chest"].requests,
                         (("stone", 80), ("coal@rare", 5)))
        self.assertEqual(r.seen["?/1,0,inserter"].requests, ())

    def test_X1_a_kept_reading_loads_back_through_the_api(self):
        """X1 B18: `fk read -o FILE` then `fk.api.read_reading(FILE)`: the same reading, its
        layout what a compile keeps off and joins."""
        r = R.from_rows(base(), (0, 0, 9, 4), catalog=CAT)
        with tempfile.TemporaryDirectory() as d:
            path = RD.dump(r, os.path.join(d, "r.json"))
            back = api.read_reading(path)
        self.assertEqual((back.area, back.tick, back.seen), (r.area, r.tick, r.seen))
        self.assertEqual({k: (e.name, back.layout.xy(e), e.attrs)
                          for k, e in back.layout.entities.items()},
                         {k: (e.name, r.layout.xy(e), e.attrs)
                          for k, e in r.layout.entities.items()})
        self.assertEqual(back.seen["?/0,0,requester-chest"].requests, (("stone", 80),))
        self.assertIsInstance(back.layout, api.Layout)
        self.assertEqual(sorted(e.name for e in back.layout.entities.values()),
                         ["inserter", "requester-chest", "requester-chest", "stone-furnace"])
        self.assertIn("read_reading", api.__all__)


class ViewsTest(unittest.TestCase):
    def test_X2_an_inspect_line_shows_requests_beside_what_it_holds(self):
        """X2: `request stone=80 | chest stone=50`."""
        r = V.prepared(R.from_rows(base(), (0, 0, 9, 4), catalog=CAT), catalog=CAT)
        line = V.line_of(r, "?/0,0,requester-chest")
        self.assertTrue(line.endswith("| request stone=80 | chest stone=50"), line)
        ghost = V.line_of(r, "?/9,4,requester-chest")
        self.assertIn("ghost | request stone=80 coal@rare=5", ghost)

    def test_X2_an_inspect_line_shows_what_is_ordered_in_and_not_yet_there(self):
        """X1, X2: a carry in the robots have not brought reads `awaits ITEM=N`."""
        d = base()
        next(r for r in d["rows"] if r["n"] == "stone-furnace")["aw"] = [["coal", 5]]
        r = V.prepared(R.from_rows(d, (0, 0, 9, 4), catalog=CAT), catalog=CAT)
        key = next(k for k in r.seen if k.endswith("stone-furnace"))
        self.assertEqual(r.seen[key].awaits, (("coal", 5),))
        self.assertIn("| awaits coal=5", V.line_of(r, key))

    def run_cli(self, g, *args):
        out = io.StringIO()
        with mock.patch.object(cli, "_game", return_value=g), contextlib.redirect_stdout(out):
            code = cli.main(list(args))
        return code, out.getvalue().splitlines()

    def test_X2_the_view_commands_take_the_area_as_an_optional_word(self):
        """X2: without it each shows everything the force has on the surface."""
        for word in ("read", "inspect", "census", "stock"):
            g = F.FakeGame(dump=base())
            self.addCleanup(g.cleanup)
            code, lines = self.run_cli(g, word)
            self.assertEqual(code, cli.OK, (word, lines))
            self.assertIn("local AREA = nil", g.reads[0], word)
            self.assertTrue(lines, word)
            code, _ = self.run_cli(g, word, "0,0,9,4")
            self.assertEqual(code, cli.OK, word)
            self.assertIn("local AREA = {{0, 0}, {10, 5}}", g.reads[1], word)
        code, lines = self.run_cli(F.FakeGame(dump=base()), "inspect")
        self.assertEqual(lines[0], "inspect: 4 entities in 0,-1,9,4 at tick 777 (1 ghosts)")

    def test_X2_an_area_that_starts_below_zero_is_read_as_the_area(self):
        """X2: `fk inspect -3,-2,9,4` needs no `--` before the area, and options still follow."""
        for word in ("read", "inspect", "census", "stock"):
            g = F.FakeGame(dump=base())
            self.addCleanup(g.cleanup)
            code, lines = self.run_cli(g, word, "-3,-2,9,4")
            self.assertEqual(code, cli.OK, (word, lines))
            self.assertIn("local AREA = {{-3, -2}, {10, 5}}", g.reads[0], word)
        g = F.FakeGame(dump=base())
        self.addCleanup(g.cleanup)
        code, lines = self.run_cli(g, "inspect", "-3,-2,9,4", "--limit", "1")
        self.assertEqual(code, cli.OK, lines)
        code, lines = self.run_cli(F.FakeGame(dump=base()), "inspect")
        self.assertTrue(any("request stone=80 | chest stone=50" in x for x in lines), lines)

    def test_X2_a_view_command_on_the_planner_reads_a_save_state_with_from(self):
        """X2: `--sim --from SAVE` loads the save state before the read; the live game has
        none, so there it is refused."""
        import argparse
        from fk.report import Misuse
        g = mock.Mock()
        with mock.patch("fk.planner.game.attach", return_value=g):
            got = cli._game(argparse.Namespace(folder=".", sim=True, from_="power"))
        self.assertIs(got, g)
        g.load.assert_called_once_with("power")
        with self.assertRaises(Misuse):
            cli._game(argparse.Namespace(folder=".", sim=False, from_="power"))
        g2 = F.FakeGame(dump=base())
        self.addCleanup(g2.cleanup)
        self.assertEqual(self.run_cli(g2, "census", "--from", "power")[0], cli.OK)

    def test_X2_walk_takes_a_net_and_before_it_an_optional_area(self):
        """X2: `fk walk NET` and `fk walk AREA NET`."""
        d = F.dump(at("wooden-chest", (0, 0), hold=[["chest", "iron-plate", 50]]),
                   at("inserter", (1, 0), 12),
                   *[at("transport-belt", (x, 0), 4) for x in (2, 3, 4)])
        g = F.FakeGame(dump=d)
        self.addCleanup(g.cleanup)
        net = V.prepared(R.from_rows(d, catalog=CAT), catalog=CAT).nets[0].path
        code, lines = self.run_cli(g, "walk", net)
        self.assertIn("local AREA = nil", g.reads[0])
        self.assertTrue(lines[0].startswith(f"walk {net}:"), lines)
        code, lines2 = self.run_cli(g, "walk", "0,0,4,0", net)
        self.assertIn("local AREA = {{0, 0}, {5, 1}}", g.reads[1])
        self.assertEqual(lines2, lines)
        self.assertEqual(self.run_cli(g, "walk", "0,0,4,0", "1,1,2,2", net)[0], cli.MISUSE)

    def test_X2_K21_a_plans_view_takes_its_area_as_an_optional_word(self):
        """X2 K21: `read` and `walk NET` in a plan read everything the force has."""
        g = FakePlanner(dump=base())
        self.addCleanup(g.cleanup)
        r = perform(g, Action("read", (), text="read"))
        self.assertIn("local AREA = nil", g.reads[0])
        self.assertEqual(len(r.layout.entities), 4)
        perform(g, Action("read", ("0,0,3,3",), text="read 0,0,3,3"))
        self.assertIn("local AREA = {{0, 0}, {4, 4}}", g.reads[1])


if __name__ == "__main__":
    unittest.main()
