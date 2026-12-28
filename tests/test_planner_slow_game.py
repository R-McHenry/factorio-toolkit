"""A planner on a busy computer runs slowly: it is waited for while it moves (K11)."""
import unittest
from unittest import mock

from fk.game import link
from fk.planner import game as G


class SlowGame(unittest.TestCase):

    def run_with(self, per_look, wait_s=None):
        """``run_to`` on a game that does ``per_look`` ticks in each 10 s of a made-up clock."""
        clock = {"t": 0.0, "left": 3600}
        g = G.PlannerGame.__new__(G.PlannerGame)
        g.tick = lambda: 3600 - clock["left"]
        g.wake = lambda: 100.0

        def lua(code):
            return str(clock["left"]) if "rcon.print(game.ticks_to_run)" in code else "ok"

        def sleep(_s):
            clock["t"] += 10
            clock["left"] = max(0, clock["left"] - per_look)

        g.lua = lua
        with mock.patch.object(G.time, "monotonic", lambda: clock["t"]), \
                mock.patch.object(G.time, "sleep", sleep):
            return g.run_to(3600, wait_s), clock["t"]

    def test_K11_a_slow_game_that_moves_is_waited_for(self):
        self.assertEqual(self.run_with(100), (3600, 360.0))

    def test_K11_a_game_that_stands_still_is_given_up(self):
        with self.assertRaises(link.LinkError):
            self.run_with(0)

    def test_K11_a_time_given_is_the_whole_time(self):
        with self.assertRaises(link.LinkError):
            self.run_with(100, wait_s=60)


if __name__ == "__main__":
    unittest.main()
