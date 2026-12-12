"""5.5.4 (exp11 friction 10): a build that a step refuses says why on its own lines, ends with
a verdict line, and marks an earlier build's out/judge.txt stale (its last line), so a script
reading the verdict does not take the last build's."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import script  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()


class StoppedBuildTest(unittest.TestCase):
    def test_a_refused_option_is_said_and_the_old_verdict_marked(self):
        d = tempfile.mkdtemp(prefix="fkstop-")
        self.addCleanup(shutil.rmtree, d, True)
        for n in ("main.fk", "nauvis.surface", "nauvis.build.fkb"):
            shutil.copy(os.path.join(ROOT, "games", "redgreen", n), d)
        fkb = os.path.join(d, "nauvis.build.fkb")
        with open(fkb, encoding="utf-8") as fh:
            text = fh.read()
        with open(fkb, "w", encoding="utf-8") as fh:
            fh.write("\n".join(l + " --cost pipe-to-ground=200" if l.startswith("route ") else l
                               for l in text.split("\n")))
        os.makedirs(os.path.join(d, "out"))
        with open(os.path.join(d, "out", "judge.txt"), "w", encoding="utf-8") as fh:
            fh.write("verdict: complete (12 nets)\n")
        said = []
        got = script.build(fkb, cat=CAT, echo=said.append)
        self.assertEqual(got.code, 2)
        self.assertTrue(said[-1].startswith("verdict: none (the build stopped: route --cost"),
                        said[-3:])
        self.assertTrue(any(l.startswith("error: route --cost") for l in said))
        with open(os.path.join(d, "out", "judge.txt"), encoding="utf-8") as fh:
            last = fh.read().splitlines()[-1]
        self.assertTrue(last.startswith("verdict: none (the build stopped"), last)
        self.assertIn("earlier build's", last)


if __name__ == "__main__":
    unittest.main()
