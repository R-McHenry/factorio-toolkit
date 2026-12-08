"""tools/fresh_vs_normal.py (SPEC U1): a build on its own history lays what a fresh build lays,
entity for entity, on a sample of the cases; and the one example where it does not, kept as an
expected failure so the day it is mended shows. The whole set is
``python tools/fresh_vs_normal.py`` (54 cases, ~30 s)."""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
_SPEC = importlib.util.spec_from_file_location("fresh_vs_normal",
                                               os.path.join(TOOLS, "fresh_vs_normal.py"))
fvn = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(fvn)

SAMPLE = ["example:gears", "example:smelting", "example:bus4", "example:steam",
          "bench:sealed_module", "bench:module_8ports", "bench:crossing"]


class FreshVsNormalTest(unittest.TestCase):
    def run_cases(self, names):
        got = fvn.build_cases.run_cases(names, jobs=4)
        return {c: fvn.judge(got[c]) for c in names}

    def test_a_build_on_its_history_lays_what_a_fresh_one_lays(self):
        """SPEC U1: reuse is invisible; a normal build and a fresh build do not differ."""
        for case, j in self.run_cases(SAMPLE).items():
            self.assertNotIn("error", j, case)
            self.assertEqual(j["codes"], [0, 0, 0], case)
            self.assertGreater(j["entities"], 0, case)
            self.assertEqual(j["second_vs_fresh"], [], case)
            self.assertEqual(j["first_vs_fresh"], [], case)

    def test_compact_keeps_its_seventh_pole_on_a_rebuild(self):
        """SPEC U1: example compact's second build laid six of its seven poles (the last cover
        pass's two poles inside the sealed unit's frame were offered to the unit as its own
        committed ones, and it dropped one of its own for them). A unit whose cover already
        stands keeps exactly that (cover.cover_power_units)."""
        j = self.run_cases(["example:compact"])["example:compact"]
        self.assertEqual(j["second_vs_fresh"], [])
        self.assertEqual(j["first_vs_fresh"], [])

    def test_differences_name_the_entity(self):
        a = {"t.fkp": {"m/a": "x 1,1 dir=0", "p/0": "pole 2,2 dir=None"}}
        b = {"t.fkp": {"m/a": "x 1,1 dir=4", "~n/b0": "belt 3,3 dir=2"}}
        d = fvn.differences(a, b)
        self.assertEqual([(f, k) for f, k, _x, _y in d],
                         [("t.fkp", "m/a"), ("t.fkp", "p/0"), ("t.fkp", "~n/b0")])
        self.assertEqual(fvn.differences(a, a), [])


if __name__ == "__main__":
    unittest.main()
