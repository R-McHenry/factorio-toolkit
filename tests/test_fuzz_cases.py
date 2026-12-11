"""5.0.1: the three fuzz designs 5.0.0 left with a failed net or a wrong lane (tools/fuzz_bench.py,
assessment-20261208\\fuzz): each routed and graded as the bench does it, in this process.

- z1_26 (SPEC J1): n3's own belt side-loaded onto n2's underground exit, a ride state its host's
  tunnel feeds too; the side-load's blocked lane was read off the tunnel's edge, so a second
  driver filled the lane the game stops there (WRONG-LANE).
- z3_5 (SPEC J2): n5 re-routed after a SPILL to one drop-fed belt whose front faced n2's belt,
  and a lone tile was never turned (``route._settle_leaves``): the net went unrouted.
- z3_43 (SPEC J3): m6 sits in the frame's corner with m1 and m3 against its other sides; no
  hand of n2 or n6 reaches a belt from it, and the judge says so as design-bound."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(1, os.path.join(ROOT, "tools"))
import fuzz_bench  # noqa: E402
import shortfall  # noqa: E402
from fkcore import connect, expand, lang, route, routed, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402
from fkcore.elaborate import elaborate  # noqa: E402

CAT = Catalog.load()
MODS = (connect, expand, lang, route, routed, elaborate, shortfall, steps)


def design(s, name):
    with open(os.path.join(ROOT, "tools", "fuzz", s + ".json"), encoding="utf-8") as fh:
        return next(d for d in json.load(fh) if d["name"] == name)


class FuzzCaseTest(unittest.TestCase):
    def test_a_side_load_onto_a_tunnelled_exit_keeps_off_its_closed_side(self):
        # SPEC J1: no lane carries items the game stops (the closed side of an underground)
        got = fuzz_bench.one(design("f1", "z1_26"), CAT, MODS)
        self.assertEqual(got["failed"], {})
        self.assertEqual([c for c in got["checks"] if c.startswith("WRONG-LANE")], [])

    def test_a_lone_drop_belt_facing_another_net_is_turned_not_failed(self):
        # SPEC J2: n5 routes; the repair's lone belt faces clear of n2's
        got = fuzz_bench.one(design("f3", "z3_5"), CAT, MODS)
        self.assertEqual(got["failed"], {})
        self.assertEqual(got["leaks"], [])

    def test_a_machine_boxed_in_by_its_placement_is_design_bound(self):
        # SPEC J3: a bound the design states (its placement in the frame) proves it
        got = fuzz_bench.one(design("f3", "z3_43"), CAT, MODS)
        self.assertEqual(got["classes"], {"design-bound": 2})
        self.assertIn("0 not routed, 2 design-bound", got["verdict"])

    def test_boxed_in_by_what_the_toolkit_placed_is_unresolved(self):
        """SPEC J3: boxed in by placement is design-bound only when the player pinned (a
        written @(x, y)) every instance that boxes it in; one the toolkit placed leaves it
        unresolved."""
        import copy
        import dataclasses
        d = design("f3", "z3_43")
        f = lang.parse(d["text"], d["name"] + ".fk")
        flat = elaborate(f, dict(f.modules), CAT, d["name"])
        lay, _n = expand.expand_factory(flat, CAT)
        r = steps.route(flat, lay, CAT, bounds=tuple(d["bounds"]) if d.get("bounds") else None)
        table = steps.asks(flat, CAT)
        j = steps.judge(flat, r.layout, CAT, table, failed=r.failed)
        bound = sorted(n for n, x in j.nets.items() if x.cls == "design-bound")
        self.assertEqual(len(bound), 2)
        for n in bound:
            self.assertTrue(j.nets[n].why.startswith("boxed in by its placement"), j.nets[n].why)
        # m6 as if the toolkit had placed it: the same layout, no written hint
        loose = copy.deepcopy(flat)
        m6 = loose.insts["m6"]
        loose.insts["m6"] = dataclasses.replace(
            m6, hints={k: v for k, v in m6.hints.items() if k != "at"})
        j = steps.judge(loose, r.layout, CAT, table, failed=r.failed)
        for n in bound:
            self.assertEqual((j.nets[n].status, j.nets[n].cls), ("short", "unresolved"))
            self.assertIn("not pinned by the player: m6", j.nets[n].why)
        self.assertEqual(j.verdict.design_bound, 0)


if __name__ == "__main__":
    unittest.main()
