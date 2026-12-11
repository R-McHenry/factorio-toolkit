"""agent/docs/examples/build-ladder.py (TOOLKIT.md, "The ladder"): a build script that climbs the
hands and tier --allow lists on what the judge reads as limited by setting. On belt-switch.fk
built fresh it ends with fewer nets limited by setting than it started with (~6 s)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")


class LadderScriptTest(unittest.TestCase):
    def test_it_climbs_belt_switch_to_fewer_nets_limited_by_setting(self):
        with tempfile.TemporaryDirectory() as d:
            for f in os.listdir(EX):
                if os.path.isfile(os.path.join(EX, f)):
                    shutil.copy(os.path.join(EX, f), d)
            with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8",
                      newline="\n") as fh:
                fh.write("surface nauvis\nterrain none\n"
                         "place belt-switch = belt-switch origin 0,0 rot 0 size 64x70\n")
            p = subprocess.run([sys.executable, "-m", "fkcore", "build", "build-ladder.py",
                                "--no-game"], cwd=d, env=dict(os.environ, PYTHONPATH=ROOT),
                               capture_output=True, text=True, timeout=300)
            out = p.stdout + p.stderr
            self.assertEqual(p.returncode, 0, out[-3000:])
            counts = [int(m.group(1)) for m in
                      re.finditer(r"^round \d+: .*?(\d+) limited by setting$", out, re.M)]
            self.assertGreaterEqual(len(counts), 2, out[-3000:])
            self.assertLess(counts[-1], counts[0], out[-3000:])


if __name__ == "__main__":
    unittest.main()
