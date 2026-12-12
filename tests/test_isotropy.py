"""SPEC G26: a design built at turns 0, 1, 2 and 3 gives four layouts that are exact rotations of one
another about its origin (entities, areas, ports, route cost, rates, checks). The builds are
``tools/isotropy.py``'s (``run_design``): each turn's build is turned back to rot 0 and compared
part by part, on a sealed design, a Stack, a design that stands in negative cells and exp10's iron
line sealed by a box behind its origin (``iron-box``).

A route may take other tiles at the same cost (``equal cost``): the router's equal-cost ties are
broken in the layout's coordinates. The cover is the one named remaining difference
(``test_the_cover_turns_with_the_design``, an expected failure): the pole and roboport placers
break ties between equal spots north, then west, in the layout's coordinates, so a turned design
gets a valid cover that is not the same cover turned (STATE.md, Open)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import isotropy  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
CASES = ("sealed-4", "stack", "negative", "iron-box")
#: the parts that are the same at every turn, and those a route's equal-cost ties may move
SAME = ("entities", "boxes", "frames", "ports", "judge", "rates")
EQUAL_COST = ("routes", "hull")
_RUNS = {}


def runs(name):
    """{label: {part: (verdict, lines)}} and the builds of suite case ``name``, built once."""
    if name not in _RUNS:
        n, path, opts = next(c for c in isotropy.suite() if c[0] == name)
        _ok, results, builds = isotropy.run_design(path, cat=CAT, echo=lambda _l: None, **opts)
        _RUNS[name] = (results, builds)
    return _RUNS[name]


def _cover_checks(lines):
    """The check lines that are the cover's own (cover_power, cover_robots, and the floorplan's
    power lines that follow from them)."""
    return [ln for ln in lines if "'cover_power'" in ln or "'cover_robots'" in ln
            or "NO_POWER" in ln or "no-robots" in ln]


class FourTurnsTest(unittest.TestCase):
    """SPEC G26."""

    def check(self, name):
        results, builds = runs(name)
        self.assertTrue(all(b.error is None for b in builds), [b.error for b in builds])
        self.assertEqual(sorted(results), [f"rot {r} at {builds[0].label.split(' at ')[1]}"
                                           for r in (1, 2, 3)])
        for label, parts in results.items():
            for part in SAME:
                self.assertEqual(parts[part][0], "same", (name, label, part, parts[part][1][:3]))
            for part in EQUAL_COST:
                self.assertIn(parts[part][0], ("same", "equal cost"),
                              (name, label, part, parts[part][1][:3]))
            # every check line is the same, but the cover's own (the remaining difference)
            verdict, lines = parts["checks"]
            self.assertEqual([ln for ln in lines if ln not in _cover_checks(lines)], [],
                             (name, label))

    def test_a_sealed_design(self):
        self.check("sealed-4")

    def test_a_stack(self):
        self.check("stack")

    def test_a_design_in_negative_cells(self):
        self.check("negative")

    def test_exp10s_iron_line_sealed_by_a_box_behind_its_origin(self):
        self.check("iron-box")

    @unittest.expectedFailure
    def test_the_cover_turns_with_the_design(self):
        # the named remaining difference: poles and roboports break their ties in the layout's
        # coordinates (sealed-4: 6 poles at rot 0, 7, 7 and 9 at rot 1 to 3)
        for name in CASES:
            results, _builds = runs(name)
            for label, parts in results.items():
                self.assertEqual(parts["cover"][0], "same", (name, label, parts["cover"][1]))


if __name__ == "__main__":
    unittest.main()
