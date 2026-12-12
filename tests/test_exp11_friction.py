"""5.5.3: what exp11's player ran into (its FRICTION.md 1, 2, 3, 5 and 7), one promise each."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import __main__ as cli, fkp, probe, sim  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()


class FakeSim:
    root = tempfile.gettempdir()


class SpeedLineTest(unittest.TestCase):
    """1: a play at speed 1 says so before it acts, with the line that runs it fast."""

    def test_speed_1_is_said(self):
        with mock.patch.object(sim, "rates", return_value={}):
            slow = sim.end_line(FakeSim(), 13, 43200, 1)
            unset = sim.end_line(FakeSim(), 13, 43200, None)
            fast = sim.end_line(FakeSim(), 13, 43200, 100)
        for line in (slow, unset):
            self.assertIn("speed 1: the game runs at about real time", line)
            self.assertIn("`speed 100`", line)
        self.assertNotIn("about real time", fast)


class GameLineTest(unittest.TestCase):
    """2: a game command's line in a play's log is whole (research's refused techs)."""

    def test_not_cut_at_200(self):
        said = "research: queued nothing new " + "not queued: tech-%d (why); " * 40
        done = mock.Mock(stdout=said % tuple(range(40)), stderr="")
        with mock.patch.object(sim, "game_argv", return_value=(["research", "."], ".")), \
                mock.patch.object(sim, "_game_env", return_value={}), \
                mock.patch.object(sim, "_game_dir", return_value="."), \
                mock.patch.object(sim.subprocess, "run", return_value=done):
            line = sim.game_command(FakeSim(), ["research", "automation"])
        self.assertIn("tech-39", line)


class OrderedOutTest(unittest.TestCase):
    """5: a paste's line names the instances whose rows it ordered out."""

    def test_instances_most_first(self):
        keys = [f"nauvis:paste/world/coal1/m{i}" for i in range(5)] + ["world/~fe1/b0",
                                                                       "world/fe1/m0"]
        self.assertEqual(sim.gone_instances("world", keys), ["coal1 5", "fe1 2"])
        many = [f"world/i{k}/m0" for k in range(10)]
        self.assertEqual(sim.gone_instances("world", many, most=3)[-1], "+7 more")


class FarAreaTest(unittest.TestCase):
    """7: an empty area far out says the design's cells are offset, with the map's."""

    def test_world_cells_get_a_hint(self):
        self.assertIn("did you mean 2,33,7,40?", probe.far_hint((1002, 1033, 1007, 1040)))
        self.assertIsNone(probe.far_hint((2, 33, 7, 40)))
        lines = probe.lines({"rows": [], "tick": 5}, (1002, 1033, 1007, 1040), cat=CAT)
        self.assertIn("did you mean", lines[0])


class CutTest(unittest.TestCase):
    """3: fk cut writes the rows under some instances as a file of their own."""

    def test_cut_one_instance(self):
        d = tempfile.mkdtemp(prefix="fkcut-")
        self.addCleanup(shutil.rmtree, d, True)
        whole = os.path.join(ROOT, "corpus", "bay-redbay", "layout.fkp")
        part = os.path.join(d, "st", "c2.fkp")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["cut", whole, "bay_redbay.c2", "--to", part]), 0)
        keys = list(fkp.load(part).entities)
        self.assertTrue(keys)
        self.assertTrue(all(k.startswith("bay_redbay/c2/") for k in keys), keys[:5])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["cut", whole, "nosuch", "--to", part]), 2)
        self.assertIn("bay_redbay, power", err.getvalue())


if __name__ == "__main__":
    unittest.main()
