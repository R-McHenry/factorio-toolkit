"""``scripts/author.py``: a module written from a recipe compiles complete, says what it takes and makes, and a recipe that
cannot be done is refused with a sentence that says why."""
import os
import subprocess
import sys
import tempfile
import unittest

from fk import force
from fk.api import Effort, Misuse, Options, Scoped, asks, elaborate, judge, route, standing_layout
from scripts import author as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KINDS = []


def kinds():
    if not _KINDS:
        _KINDS.append(A.Kinds())
    return _KINDS[0]


def write(recipe, rate, **kw):
    return A.author(recipe, rate, kinds=kinds(), **kw)


def compiled(m, params=None, tier="transport-belt"):
    """The written text compiled by itself, as a player would: its verdict."""
    with tempfile.TemporaryDirectory() as tmp:
        d = elaborate(m.write(os.path.join(tmp, "m.fk")), params, module=m.name)
    t = asks(d)
    r = route(d, standing_layout(d), t, options=Options(effort=Scoped(Effort(lanes=True, ground=True, inserters=m.plan.hands, tier=tier))))
    return judge(d, r.layout, t, routed=r)


class Author(unittest.TestCase):
    def setUp(self):
        force.clear()
        A._OWN[0] = None

    tearDownClass = classmethod(lambda cls: force.clear())

    def test_two_solids_share_a_belt_one_a_lane(self):
        m = write("logistic-science-pack", "15/min")
        self.assertEqual((m.count, m.machine, m.size), (3, "assembling-machine-1", (10, 7)))
        self.assertEqual({n: (e.item, e.out, e.side, round(e.rate * 60, 6)) for n, e in m.ports.items()},
                         {"transport_belt": ("transport-belt", False, "w", 15), "inserter": ("inserter", False, "w", 15),
                          "logistic_science_pack": ("logistic-science-pack", True, "e", 15)})
        self.assertIn("port transport_belt, inserter: in transport-belt | inserter @(0, 0, w)", m.text)
        self.assertTrue(compiled(m).verdict.complete)

    def test_the_number_of_machines_is_a_parameter(self):
        m = write("logistic-science-pack", "15/min")
        self.assertTrue(compiled(m, {"n": 7}).verdict.complete)

    def test_a_row_that_is_too_long_turns_back(self):
        m = write("electronic-circuit", "240/min", width=16)
        self.assertGreater(m.text.count("= Stack<"), 1)
        self.assertLessEqual(m.size[0], 20)
        self.assertTrue(compiled(m).verdict.complete)

    def test_a_burner_has_fuel_beside_its_ore(self):
        m = write("iron-plate", "30/min")
        self.assertEqual(m.machine, "stone-furnace")
        self.assertAlmostEqual(m.ports["coal"].rate, m.count * 90e3 / 4e6)
        self.assertEqual(write("iron-plate", "30/min", fuel="wood").plan.fuel, "wood")

    def test_fluids_in_and_a_solid_out(self):
        m = write("sulfur", "60/min")
        self.assertEqual({n for n, e in m.ports.items() if e.fluid}, {"water", "petroleum_gas"})
        self.assertTrue(compiled(m).verdict.complete)

    def test_by_products_each_leave_by_a_port(self):
        m = write("advanced-oil-processing", "60/min")
        self.assertEqual({e.item for e in m.ports.values() if e.out}, {"heavy-oil", "light-oil", "petroleum-gas"})
        m = write("uranium-processing", "0.05/min")
        self.assertEqual({e.item for e in m.ports.values() if e.out}, {"uranium-235", "uranium-238"})

    def test_an_item_taken_and_made_has_two_ports_and_the_rate_is_the_gain(self):
        m = write("kovarex-enrichment-process", "1/min")
        self.assertEqual(m.count, 1)
        self.assertAlmostEqual(m.ports["made_uranium_235"].rate - m.ports["uranium_235"].rate, 1 / 60)

    def test_where_hands_cannot_serve_a_machine_there_are_more_machines(self):
        m = write("iron-chest", "60/min")                       # one machine would take 8 plates a second
        self.assertGreater(m.count, 1)
        self.assertLess(m.plan.duty, 1)
        self.assertTrue(compiled(m).verdict.complete)

    def test_a_recycler_is_emptied_by_hands(self):
        m = write("iron-gear-wheel-recycling", "10/min")
        self.assertIn("stop = Literal", m.text)

    def test_what_is_researched_chooses_the_kinds(self):
        self.assertEqual(write("iron-gear-wheel", "60/min", research="all").machine, "assembling-machine-3")
        force.clear()
        force.force(["automation", "logistics"])                # the script's own statement holds
        self.assertEqual(write("iron-gear-wheel", "60/min").machine, "assembling-machine-1")

    def test_the_player_chooses_the_kinds(self):
        m = write("iron-gear-wheel", "60/min", machine="assembling-machine-2", belt="fast-transport-belt", inserter="fast-inserter")
        self.assertEqual((m.machine, m.plan.belt, m.plan.hands), ("assembling-machine-2", "fast-transport-belt", ("fast-inserter",)))

    def test_what_cannot_be_done_is_said(self):
        for (recipe, rate, kw), words in {
                ("gears", "1/min", ()): "no recipe is named gears",
                ("solid-fuel", "1/min", ()): "name one: solid-fuel-from-petroleum-gas",
                ("copper-cable", "4000/min", ()): "Ask for at most 450/min",
                ("processing-unit", "1/min", (("machine", "assembling-machine-1"),)): "assembling-machine-1 does not make processing-unit",
                ("processing-unit", "1/min", (("research", "none"),)): "is not researched",
                ("iron-plate", "1/min", (("fuel", "stone"),)): "does not burn stone",
                ("iron-plate-recycling", "1/min", ()): "gives nothing but what it takes",
                ("loader", "1/min", ()): "no technology gives loader",
                ("scrap-recycling", "1/min", ()): "13 belts of different things",
                ("iron-plate", "fast", ()): "write a number and a time"}.items():
            force.clear()
            with self.assertRaises(Misuse) as e:
                write(recipe, rate, **dict(kw))
            self.assertIn(words, str(e.exception))

    def test_the_make_script_compiles_the_file(self):
        env = {**os.environ, "PYTHONPATH": ROOT}
        with tempfile.TemporaryDirectory() as tmp:
            cmds = [["-m", "scripts.author", "logistic-science-pack", "15/min", "-o", "green.fk", "--make", "make_green.py"], ["make_green.py"]]
            said = [subprocess.run([sys.executable, *c], cwd=tmp, capture_output=True, text=True, timeout=60, env=env).stdout for c in cmds]
            self.assertIn("3 assembling-machine-1 in 10x7, 15 logistic-science-pack a minute, complete", said[0])
            self.assertIn("complete=True", said[1])
            self.assertTrue(os.path.isfile(os.path.join(tmp, "green.fkp")))

    def test_another_data_set(self):
        code = ("from scripts.author import author; m = author('bob-basic-circuit-board', '60/min'); "
                "print(sorted(e.item for e in m.ports.values()), m.plan.duty)")
        got = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60,
                             env={**os.environ, "FK_PACK": "bobang", "PYTHONPATH": ROOT})
        self.assertIn("bob-basic-circuit-board", got.stdout, got.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
