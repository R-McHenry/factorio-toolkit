"""``scripts/arrange.py``: recipes chosen from the raw things down, modules placed with roads between them, one `.fk` that compiles
complete, and a sentence where there is none."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from fk import force
from fk.api import Misuse, elaborate
from scripts import arrange as R
from scripts import author as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KINDS = []


def kinds():
    if not _KINDS:
        _KINDS.append(A.Kinds())
    return _KINDS[0]


def clear():
    force.clear()
    A._OWN[0] = None


class Choice(unittest.TestCase):
    setUp = staticmethod(clear)
    tearDownClass = classmethod(lambda cls: clear())

    def choose(self, goals, raw, **kw):
        return R.choose({g: A.rate_of(r) for g, r in goals.items()}, dict.fromkeys(raw, 1), kinds=kinds(), **kw)

    def test_the_things_a_goal_takes_and_how_much_of_each(self):
        _o, makings, takes, lean = self.choose({"logistic-science-pack": "60/min"}, ["iron-plate", "copper-plate"])
        self.assertEqual({p: round(m.rate * 60, 6) for p, m in makings.items()},
                         {"logistic-science-pack": 60, "inserter": 60, "transport-belt": 60, "electronic-circuit": 60, "copper-cable": 180,
                          "iron-gear-wheel": 90})
        self.assertEqual({i: round(v * 60, 6) for i, v in takes.items()}, {"iron-plate": 330, "copper-plate": 90})
        self.assertFalse(lean)

    def test_a_by_product_covers_a_later_need(self):
        _o, makings, _takes, lean = self.choose({"plastic-bar": "60/min", "lubricant": "600/min"}, ["crude-oil", "water", "coal"])
        self.assertEqual(set(lean), {"petroleum-gas"})
        self.assertNotIn("petroleum-gas", makings)
        self.assertEqual(makings["heavy-oil"].recipe, "advanced-oil-processing")
        _o, makings, _takes, lean = self.choose({"plastic-bar": "300/min", "lubricant": "60/min"}, ["crude-oil", "water", "coal"])
        self.assertFalse(lean)                          # too little of it: a module of its own
        self.assertIn("petroleum-gas", makings)

    def test_a_recipe_can_be_left_out(self):
        _o, makings, *_ = self.choose({"petroleum-gas": "60/min"}, ["crude-oil", "water"], avoid=["basic-oil-processing"])
        self.assertEqual(makings["petroleum-gas"].recipe, "advanced-oil-processing")

    def test_no_module_makes_more_than_its_roads_carry(self):
        goals = {"processing-unit": A.rate_of("10/min")}
        _o, makings, takes, _ = self.choose({"processing-unit": "10/min"}, ["iron-plate", "copper-plate", "coal", "petroleum-gas", "water", "sulfur"])
        outs = R.share_out(makings, goals, takes, 15.0, {"petroleum-gas", "water", "sulfuric-acid"})
        self.assertAlmostEqual(sum(r for _g, r in outs), goals["processing-unit"])
        for m in makings.values():
            for q, v in m.needs.items():
                if q in makings and q != "sulfuric-acid":
                    self.assertLessEqual(m.each * v / m.makes[m.item], makings[q].each * 1.001, (m.item, q))
            self.assertGreaterEqual(m.copies * m.each * 1.001, m.rate)


class Factory(unittest.TestCase):
    setUp = staticmethod(clear)
    tearDownClass = classmethod(lambda cls: clear())

    def test_one_belt_is_split_between_the_modules_that_take_from_it(self):
        m = R.arrange({"automation-science-pack": "12/min", "transport-belt": "30/min"}, {"iron-plate": 1, "copper-plate": 1}, (60, 34), kinds=kinds())
        self.assertTrue(m.complete, m.short[:3])
        iron = [r for r in m.roads if r.item == "iron-plate"]
        self.assertEqual(len(iron), 1)
        self.assertGreater(len(iron[0].dst), 1)
        with tempfile.TemporaryDirectory() as tmp:
            d = elaborate(m.write(os.path.join(tmp, "f.fk")))
        self.assertEqual({p for p in d.ports if p.startswith(".") and p != ".power"},
                         {".automation_science_pack", ".transport_belt", ".iron_plate_in", ".copper_plate_in"})

    def test_one_that_is_not_complete_says_what_is_short(self):
        with mock.patch.object(R, "compile_design", lambda *a, **kw: (["short x net x asked 2/s, the route can carry 1/s there"], None)):
            m = R.arrange({"iron-gear-wheel": "60/min"}, {"iron-plate": 1}, (30, 20), kinds=kinds(), tries=2)
        self.assertFalse(m.complete)
        self.assertTrue(m.text.startswith("# NOT complete, 1 problem:\n# short x net x asked 2/s"), m.text[:200])

    def test_what_cannot_be_done_is_said(self):
        two = {"iron-plate": 1, "copper-plate": 1}
        for goals, raw, area, words in (
                ({"logistic-science-pack": "200/min"}, two, None, "bring 2, or ask for less"),
                ({"logistic-science-pack": "15/min"}, {"iron-plate": 1}, None, "copper-ore is neither among them nor made"),
                ({"greens": "15/min"}, two, None, "nothing makes greens"),
                ({"automation-science-pack": "12/min"}, two, (10, 9), "Give it a larger area")):
            clear()
            with self.assertRaises(Misuse) as e:
                R.arrange(goals, raw, area, kinds=kinds(), tries=2)
            self.assertIn(words, str(e.exception))

    def test_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = subprocess.run([sys.executable, "-m", "scripts.arrange", "iron-gear-wheel=60/min", "--raw", "iron-ore", "--raw", "coal", "-o", "gears.fk"],
                                 cwd=tmp, capture_output=True, text=True, timeout=100, env={**os.environ, "PYTHONPATH": ROOT})
            self.assertIn("gears.fk: complete", got.stdout, got.stderr[-300:])


if __name__ == "__main__":
    unittest.main()
