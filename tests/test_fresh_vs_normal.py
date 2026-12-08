"""tools/fresh_vs_normal.py (SPEC U1): reuse is invisible, on a sample of the cases, in both
readings: the same sources and committed layouts built with the stores empty and warm; and a
build on its own history against a fresh one. The whole set is ``python
tools/fresh_vs_normal.py`` and ``--no-history`` (54 cases, ~45 s each)."""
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
    def run_cases(self, names, mode="history"):
        got = fvn.build_cases.run_cases(names, jobs=4, mode=mode)
        return {c: fvn.judge(got[c]) for c in names}

    def test_warm_stores_lay_what_empty_stores_lay(self):
        """SPEC U1: the same sources and the same committed layouts, built with ``out/`` empty
        and with it filled by an earlier build, lay the same entities."""
        for case, j in self.run_cases(SAMPLE + ["game:nauvis", "example:compact"],
                                      "stores").items():
            self.assertNotIn("error", j, case)
            self.assertEqual(j["codes"], [0, 0], case)
            self.assertGreater(j["entities"], 0, case)
            self.assertEqual(j["cold_vs_warm"], [], case)

    def test_shape_routes_its_gears_with_the_stores_empty(self):
        """SPEC U1: example shape's second step routes net gears through what module m left
        free with ``out/`` empty as with it warm. The hull a parent's nets keep out of is the
        one this build's route laid (``route.settle_hull``), not ``out/frames.json`` from the
        build before (with the file read, the net failed UNREACHED against m's whole frame
        on an empty ``out/``)."""
        j = self.run_cases(["example:shape"], "stores")["example:shape"]
        self.assertEqual(j["cold_vs_warm"], [])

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
