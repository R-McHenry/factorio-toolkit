"""The planned run's kickoff (kickoff/new_plan_run.py, kickoff/template-plan): its two example
designs build to a complete verdict on paper, and a run folder made from HEAD holds the plan brief,
the goal, the docs and no goal loop."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from kickoff import new_plan_run  # noqa: E402

EXAMPLES = os.path.join(ROOT, "kickoff", "template-plan", "docs", "examples")
TEMPLATE = os.path.join(ROOT, "kickoff", "template", "game")


def ore_ground(path, w=40, h=60):
    res = [[x, y, 2000] for x in range(w) for y in range(h)]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"fk_terrain": 2, "surface": "nauvis", "area": [0, 0, w - 1, h - 1], "tick": 0,
                   "resources": {"iron-ore": res},
                   "patches": {"iron-ore": [{"n": 1, "tiles": len(res), "amount": 2000 * len(res),
                                             "box": [0, 0, w - 1, h - 1]}]},
                   "water": [], "other": [], "cliffs": [],
                   "removable": {"trees": 0, "rocks": 0, "names": {}}, "removable_at": {},
                   "enemies": {}, "tiles": {}, "ungenerated": [], "entities": None, "blocked": []},
                  fh)


class PlanKickoffTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkplan-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def build(self, lab):
        game = os.path.join(self.dir, "game")
        shutil.copytree(EXAMPLES, game)
        ore_ground(os.path.join(game, "lab.terrain.json"))
        with open(os.path.join(TEMPLATE, "nauvis.surface"), encoding="utf-8") as fh:
            surface = fh.read().replace("terrain  map", "terrain  lab")
        with open(os.path.join(game, "nauvis.surface"), "w", encoding="utf-8") as fh:
            fh.write(surface)
        with open(os.path.join(TEMPLATE, "nauvis.build.py"), encoding="utf-8") as fh:
            steps = fh.read()
        self.assertIn('read_terrain(d, "map")', steps)
        steps = steps.replace('read_terrain(d, "map")', 'read_terrain(d, "lab")')
        with open(os.path.join(game, "nauvis.build.py"), "w", encoding="utf-8") as fh:
            fh.write(steps)
        with open(os.path.join(game, "nauvis.fk"), "w", encoding="utf-8") as fh:
            fh.write(f'import Lab from "{lab}"\n\nlab = Lab @(0, 0) box (0,0) (39,59)\n')
        got = subprocess.run([sys.executable, "-m", "fkcore", "build", "nauvis.build.py"],
                             cwd=game, capture_output=True, text=True, timeout=600,
                             env=dict(os.environ, PYTHONPATH=ROOT))
        return got.stdout.strip().splitlines()[-1] if got.stdout.strip() else got.stderr

    def test_the_lined_column_builds_complete(self):
        self.assertIn("verdict: complete", self.build("lined-column-lab.fk"))

    def test_the_boot_makers_build_complete(self):
        self.assertIn("verdict: complete", self.build("boot-makers-lab.fk"))

    def test_a_plan_run_holds_its_brief_goal_and_docs(self):
        run = os.path.join(self.dir, "run")
        cfg = new_plan_run.make(run, start=False, report=lambda *_: None)
        self.assertEqual((cfg["prompt"], cfg["overlay"], cfg["kind"]), ("plan-v1", "plan", "plan"))
        with open(os.path.join(run, "AGENTS.md"), encoding="utf-8") as fh:
            self.assertIn("speedrun planner", fh.read())
        with open(os.path.join(run, "GOAL.md"), encoding="utf-8") as fh:
            self.assertIn("flying robot frames", fh.read())
        for name in ("FACTS.md", "BASE.md", "PRACTICES.md", "TOOLKIT.md",
                     os.path.join("examples", "lined-column.fk")):
            self.assertTrue(os.path.exists(os.path.join(run, "docs", name)), name)
        self.assertFalse(os.path.exists(os.path.join(run, "play.cmd")))
        self.assertTrue(os.path.isdir(os.path.join(run, "game", "plan")))
        self.assertTrue(os.path.isdir(os.path.join(run, ".git")))

    def test_an_upgrade_keeps_a_plan_run_a_plan_run(self):
        """5.5.1: upgrade_run on a planned run keeps the plan's docs, CLAUDE.md and first message,
        brings no goal loop, and keeps its old toolkit out of the run's git."""
        from kickoff import upgrade_run
        run = os.path.join(self.dir, "run")
        new_plan_run.make(run, start=False, report=lambda *_: None)
        upgrade_run.upgrade(run, "HEAD")
        for name in ("FACTS.md", "BASE.md", "PRACTICES.md", "TOOLKIT.md",
                     os.path.join("examples", "lined-column.fk")):
            self.assertTrue(os.path.exists(os.path.join(run, "docs", name)), name)
        with open(os.path.join(run, "CLAUDE.md"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), new_plan_run.CLAUDE)
        with open(os.path.join(run, "launch.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {"first": new_plan_run.FIRST})
        self.assertFalse(os.path.exists(os.path.join(run, ".toolkit", "claude_loop.py")))
        with open(os.path.join(run, ".gitignore"), encoding="utf-8") as fh:
            self.assertIn(".upgrade-*/", fh.read().split())
        with open(os.path.join(run, "run.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["kind"], "plan")


if __name__ == "__main__":
    unittest.main()
