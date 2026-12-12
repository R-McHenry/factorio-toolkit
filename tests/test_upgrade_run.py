"""kickoff/upgrade_run.py: it records the commit a tag names, refuses while the run is busy, and
never edits the run's own files."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "kickoff"))

import upgrade_run  # noqa: E402


def run_folder(d):
    os.makedirs(os.path.join(d, "bin"))
    with open(os.path.join(d, "run.json"), "w", encoding="utf-8") as fh:
        json.dump({"toolkit_sha": "old"}, fh)
    return d


class UpgradeTest(unittest.TestCase):
    def test_a_tag_names_its_commit(self):
        tag = subprocess.run(["git", "-C", ROOT, "describe", "--tags", "--abbrev=0"],
                             capture_output=True, text=True, check=True).stdout.strip()
        commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", f"{tag}^{{commit}}"],
                                capture_output=True, text=True, check=True).stdout.strip()
        with tempfile.TemporaryDirectory() as d:
            plan = upgrade_run.upgrade(run_folder(d), tag, dry=True, kernel=False)
        self.assertEqual(plan[0].rsplit(" ", 1)[1], commit)

    def test_the_runs_own_files_are_never_edited(self):
        with tempfile.TemporaryDirectory() as d:
            run_folder(d)
            game = os.path.join(d, "game")
            os.makedirs(game)
            old = ("from fkcore.build import *\n\n\ndef build(game):\n"
                   "    d = read_surface(game, 'nauvis')\n    d = elaborate(d)\n"
                   "    d = route(d, only='stale')\n    return floorplan(d)\n")
            with open(os.path.join(game, "nauvis.build.py"), "w", encoding="utf-8") as fh:
                fh.write(old)
            with open(os.path.join(d, "run.json"), "w", encoding="utf-8") as fh:
                json.dump({"toolkit_sha": "old", "prompt": "core-v1"}, fh)
            upgrade_run.upgrade(d, "HEAD", kernel=False, force=True)
            self.assertEqual(sorted(os.listdir(game)), ["nauvis.build.py"])
            with open(os.path.join(game, "nauvis.build.py"), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), old)

    def test_a_running_play_blocks_it(self):
        with tempfile.TemporaryDirectory() as d:
            run_folder(d)
            os.makedirs(os.path.join(d, "sim"))
            with open(os.path.join(d, "sim", "play.json"), "w", encoding="utf-8") as fh:
                json.dump({"status": "playing", "pid": os.getpid(), "script": "plan.sim"}, fh)
            self.assertIn((os.getpid(), "a play of plan.sim"), upgrade_run.busy(d))
            with open(os.path.join(d, "sim", "play.json"), "w", encoding="utf-8") as fh:
                json.dump({"status": "done", "pid": os.getpid(), "script": "plan.sim"}, fh)
            self.assertNotIn((os.getpid(), "a play of plan.sim"), upgrade_run.busy(d))

    @unittest.skipUnless(os.name == "nt", "the runs live on the laptop")
    def test_a_busy_fk_blocks_it(self):
        with tempfile.TemporaryDirectory() as d:
            run_folder(d)
            with open(os.path.join(d, "bin", "fk.py"), "w", encoding="utf-8") as fh:
                fh.write("import time\ntime.sleep(30)\n")
            p = subprocess.Popen([sys.executable, os.path.join(d, "bin", "fk.py"), "build"],
                                 creationflags=0x08000000)
            try:
                self.assertEqual([pid for pid, _c in upgrade_run.busy(d)], [p.pid])
                with self.assertRaises(SystemExit) as cm:
                    upgrade_run.upgrade(d, "HEAD", kernel=False)
                self.assertIn(f"pid {p.pid}", str(cm.exception))
            finally:
                p.kill()
                p.wait()
            self.assertEqual(upgrade_run.busy(d), [])


if __name__ == "__main__":
    unittest.main()
