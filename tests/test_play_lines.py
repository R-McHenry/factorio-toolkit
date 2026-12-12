"""A play's log lines: a game command's output keeps its lines (research's one line a refused
tech), and a paste names the instances whose rows it ordered out."""
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import placements, sim  # noqa: E402


class FakeSim:
    root = tempfile.gettempdir()


class GameLineTest(unittest.TestCase):
    def test_its_lines_as_written(self):
        said = "research: queued nothing new\n" + "".join(
            f"  not queued: tech-{k} (why)\n" for k in range(40))
        done = mock.Mock(stdout=said, stderr="")
        with mock.patch.object(sim, "game_argv", return_value=(["research", "."], ".")), \
                mock.patch.object(sim, "_game_env", return_value={}), \
                mock.patch.object(sim, "_game_dir", return_value="."), \
                mock.patch.object(sim.subprocess, "run", return_value=done):
            got = sim.game_command(FakeSim(), ["research", "automation"]).split("\n")
        self.assertEqual(got[0], "game research: research: queued nothing new")
        self.assertEqual(len(got), 41)
        self.assertEqual(got[-1], "  not queued: tech-39 (why)")


class OrderedOutTest(unittest.TestCase):
    def test_instances_most_first(self):
        head = placements.paste_head("nauvis", "world")
        keys = [f"{head}coal1/m{i}" for i in range(5)] + [f"{head}~fe1/b0", f"{head}fe1/m0"]
        self.assertEqual(sim.gone_instances(keys), ["coal1 5", "fe1 2"])
        many = [f"{head}i{k}/m0" for k in range(10)]
        self.assertEqual(sim.gone_instances(many, most=3)[-1], "+7 more")

    def test_paste_key_is_paste_heads_inverse(self):
        head = placements.paste_head("nauvis", "world")
        self.assertEqual(placements.paste_key(head + "coal1/m3"), ("nauvis", "world", "coal1/m3"))
        self.assertIsNone(placements.paste_key("world/coal1/m3"))


if __name__ == "__main__":
    unittest.main()
