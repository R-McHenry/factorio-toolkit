"""A build a step refuses ends with its verdict line, the reason in it, and leaves no verdict
file: the last build's out/judge.txt goes when a build starts, so nothing reads a stale one."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import buildrun  # noqa: E402


class StoppedBuildTest(unittest.TestCase):
    def test_a_refused_option_leaves_no_verdict_to_read(self):
        d = tempfile.mkdtemp(prefix="fkstop-")
        self.addCleanup(shutil.rmtree, d, True)
        for n in ("main.fk", "nauvis.surface", "nauvis.build.py"):
            shutil.copy(os.path.join(ROOT, "games", "redgreen", n), d)
        path = os.path.join(d, "nauvis.build.py")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("ug='yellow')", text)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace("ug='yellow')", "ug='yellow', cost={'pipe-to-ground': 200})"))
        os.makedirs(os.path.join(d, "out"))
        with open(os.path.join(d, "out", "judge.txt"), "w", encoding="utf-8") as fh:
            fh.write("verdict: complete (12 nets)\n")
        said = []
        got = buildrun.build(path, echo=said.append)
        self.assertEqual(got.code, 2)
        self.assertTrue(said[-1].startswith("verdict: none (the build stopped: route(cost=...)"),
                        said[-3:])
        self.assertIn("route(cost=...)", got.error)
        self.assertFalse(os.path.exists(os.path.join(d, "out", "judge.txt")))


if __name__ == "__main__":
    unittest.main()
