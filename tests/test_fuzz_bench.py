"""tools/fuzz_bench.py: two fuzz designs routed and graded by a worker process of this checkout,
one line each with the fields COMPARE.md's table reads, and the table made from them."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import fuzz_bench  # noqa: E402


class FuzzBenchTest(unittest.TestCase):
    def test_two_designs_routed_graded_and_tabled(self):
        d = tempfile.mkdtemp(prefix="fz-")
        self.addCleanup(shutil.rmtree, d, True)
        got = fuzz_bench.run(d, sets=("f1",), first=2, echo=lambda _s: None)["f1"]
        self.assertEqual([r["name"] for r in got], ["z1_0", "z1_1"])
        for r in got:
            self.assertEqual(r["outcome"], "routed", r)
            for key in ("secs", "hash", "n", "open", "leaks", "checks", "rates", "shorts",
                        "verdict"):
                self.assertIn(key, r)
            self.assertTrue(r["rates"])
        m = fuzz_bench.measures(got)
        self.assertEqual((m["designs"], m["routed whole"], m["nets failed"]), (2, 2, 0))
        self.assertGreater(m["delivered"], 0.5)
        lines = fuzz_bench.table(d)
        self.assertIn("| Designs routed whole | 2 of 2 |", lines)


if __name__ == "__main__":
    unittest.main()
