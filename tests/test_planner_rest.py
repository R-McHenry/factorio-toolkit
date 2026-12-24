"""The planner at rest while nothing moves its time (K11, ``fk.planner.rest``).

Offline: what a handle sends, and what the watching process does once the mover is gone. The last
class runs a real game (about 20 s), skipped unless env ``FK_FACTORIO`` names the game's
executable and ``FK_LIVE=1``.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from fk.game.server import image_of
from fk.planner import game as PG
from fk.planner import rest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Rcon:
    """Answers each command with the next of ``replies``, then with the last one."""

    def __init__(self, *replies):
        self.replies, self.sent, self.closed = list(replies), [], False

    def lua(self, code):
        self.sent.append(code)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]

    def close(self):
        self.closed = True


class RestTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-rest-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.root = os.path.join(self.dir, "planner")
        os.makedirs(self.root)
        with open(os.path.join(self.root, "rcon.pw"), "w") as f:
            f.write("pw")

    def state(self, **more):
        # the state names the executable its pid runs: this process stands in for the game
        with open(os.path.join(self.root, "state.json"), "w") as f:
            json.dump(dict(pid=os.getpid(), exe=image_of(os.getpid()), rcon_port=2, **more), f)

    def test_K11_time_is_moved_at_full_speed_and_a_watch_is_kept_from_before(self):
        self.state()
        g = PG.PlannerGame(Rcon("0"), self.dir)
        with mock.patch.object(rest, "mind", side_effect=lambda _r: self.assertFalse(
                [c for c in g.rcon.sent if "game.speed =" in c])) as mind:
            g.run_to(60)
            g.run_to(120)
        mind.assert_called_once_with(self.root)
        fast = next(i for i, c in enumerate(g.rcon.sent) if f"game.speed = {PG.MAX_SPEED}" in c)
        ticks = next(i for i, c in enumerate(g.rcon.sent) if "game.ticks_to_run =" in c)
        self.assertLess(fast, ticks)

    def test_K11_a_speed_that_was_set_is_the_one_the_next_process_moves_time_at(self):
        self.state()
        PG.PlannerGame(Rcon("8"), self.dir).speed(8)
        g = PG.PlannerGame(Rcon("0"), self.dir)
        with mock.patch.object(rest, "mind"):
            g.run_to(60)
        self.assertTrue([c for c in g.rcon.sent if "game.speed = 8 " in c])

    def watch(self, *replies):
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        at, r = os.getcwd(), Rcon(*replies)
        try:
            with mock.patch.object(rest.link, "connect", return_value=r):
                return rest.watch(self.root, gone.pid, look_s=0.01), r
        finally:
            os.chdir(at)

    def test_K11_the_watch_waits_for_the_last_ticks_then_says_what_it_found(self):
        self.state()
        got, r = self.watch("moving", "moving", "rest")
        self.assertEqual((got, len(r.sent), r.closed), ("rest", 3, True))
        self.assertIn(f"game.speed = {rest.REST_SPEED}", r.sent[-1])
        self.assertEqual(self.watch("another")[0], "another")

    def test_K11_the_watch_ends_where_the_planner_is_gone(self):
        got, r = self.watch("rest")
        self.assertEqual((got, r.sent), ("gone", []))


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveRestTest(unittest.TestCase):
    MOVES = ("import sys, time; from fk.planner import game; g = game.attach(sys.argv[1]); "
             "g.run_to(g.tick() + 600); print('moved', flush=True); time.sleep(60)")

    def test_K11_fast_while_a_process_moves_time_and_at_rest_once_it_is_killed(self):
        from fk.game.server import game_root
        os.makedirs(game_root(), exist_ok=True)
        folder = tempfile.mkdtemp(prefix="test-rest-", dir=game_root())
        self.addCleanup(shutil.rmtree, folder, True)
        g = PG.start(folder, factorio=EXE)
        self.addCleanup(g.stop)

        def speed():
            return float(g.lua("rcon.print(game.speed)"))
        self.assertEqual(speed(), rest.REST_SPEED)
        p = subprocess.Popen([sys.executable, "-c", self.MOVES, folder], cwd=HERE, text=True,
                             stdout=subprocess.PIPE)
        try:
            self.assertEqual(p.stdout.readline().strip(), "moved")
            self.assertEqual(speed(), PG.MAX_SPEED)
        finally:
            p.kill()
            p.wait()
            p.stdout.close()
        until = time.monotonic() + 15
        while speed() != rest.REST_SPEED and time.monotonic() < until:
            time.sleep(0.2)
        self.assertEqual(speed(), rest.REST_SPEED)


if __name__ == "__main__":
    unittest.main()
