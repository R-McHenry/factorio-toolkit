"""The ways to run a recipe (``scripts/ways.py``): what a player has, the sums of a way against the
core's (SPEC A2) and a search of every combination, prices, and what a mistake says."""
import itertools
import os
import subprocess
import sys
import unittest

from fk.api import Catalog, Misuse, beacon_share, machine_work
from scripts import ways as W

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Having(unittest.TestCase):
    def test_a_science_pack_opens_what_it_and_those_before_it_research(self):
        h = W.have(science="chemical")
        self.assertIn("processing-unit", h.recipes)
        self.assertIn("assembling-machine-2", h.machines)
        self.assertNotIn("assembling-machine-3", h.machines)            # production science
        self.assertEqual(h.beacons, ())
        self.assertEqual(h.qualities, ("normal", "uncommon", "rare"))   # quality-module's two
        self.assertIn("speed-module@rare", h.modules)
        self.assertNotIn("speed-module-2", {m.split("@")[0] for m in h.modules})

    def test_a_technology_brings_what_it_needs_first_and_a_level(self):
        h = W.have(technologies=["automation-2", "processing-unit-productivity=4"])
        self.assertIn("automation-science-pack", h.technologies)
        self.assertAlmostEqual(h.research["processing-unit"], 0.4)
        self.assertIn("electromagnetic-plant", h.machines)              # its packs need the plant

    def test_nothing_researched(self):
        h = W.have(technologies=())
        self.assertEqual(h.machines, ("stone-furnace",))
        self.assertEqual((h.modules, h.beacons, h.qualities), ((), (), ("normal",)))

    def test_things_named_in_place_of_technologies(self):
        h = W.have(modules=("speed-module-3@epic",), beacons=(), machines=("foundry",))
        self.assertEqual((h.modules, h.beacons, h.machines), (("speed-module-3@epic",), (), ("foundry",)))

    def test_a_mistake_names_what_is_meant(self):
        for call, word in ((lambda: W.have(science="cemical"), "no science pack cemical: one of"),
                           (lambda: W.have(technologies=["automatio"]), "did you mean automation"),
                           (lambda: W.have(quality="gold"), "no quality gold: one of normal"),
                           (lambda: W.have(science="automation", quality="rare"), "not unlocked"),
                           (lambda: W.have(modules=("sped-module",)), "did you mean speed-module"),
                           (lambda: W.ways("electronic-circut"), "did you mean electronic-circuit"),
                           (lambda: W.ways("molten-iron"), "these make it: "),
                           (lambda: W.ways("processing-unit", W.have(science="automation")), "is not open"),
                           (lambda: W.ways("iron-gear-wheel", W.have(machines=("foundry",), science="automation")),
                            "nothing you have crafts"),
                           (lambda: W.ways("iron-gear-wheel", prices={"gold": 1}), "no such thing"),
                           (lambda: W.ways("iron-gear-wheel", rate=0), "above 0")):
            with self.subTest(word=word), self.assertRaises(Misuse) as e:
                call()
            self.assertIn(word, str(e.exception))


class Sums(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = W.have(science=("chemical", "production"), quality="normal")
        cls.w = W.ways("processing-unit", cls.h)

    def test_A2_a_rows_figures_are_the_cores(self):
        """A2: the crafts, productivity and power of every row that has whole beacons round it."""
        full = W.ways("processing-unit", W.have(modules=("speed-module-3@rare", "productivity-module-3",
                                                         "efficiency-module-2@epic"),
                                                beacons=("beacon@rare",)))
        seen = 0
        for x in (*self.w.rows, *full.rows):
            if x.beacons != int(x.beacons) or x.held:
                continue
            fill = [m for m, k in x.modules for _ in range(k)]
            near = [(x.beacon, [m for m, k in x.beacon_modules for _ in range(k)])] * int(x.beacons)
            got = machine_work(x.machine, x.recipe, modules=fill, beacons=near,
                               research=0.1 if x in full.rows else 0.0)     # one level of its own
            self.assertAlmostEqual(x.crafts, got.crafts, places=9)
            self.assertAlmostEqual(x.productivity, got.productivity, places=9)
            q = 0.6666667 if x.beacon.endswith("@rare") else 1.0
            self.assertAlmostEqual(x.power_w, got.power_w + x.share * 480000 * q, delta=1)
            seen += 1
        self.assertGreaterEqual(seen, 4)

    def test_no_combination_of_all_is_cheaper(self):
        """The cheapest at six prices against every fill of the slots and every beacon, one by one: a
        fill of three sorts of module may win, by less than 2%."""
        h, price = self.h, self.w.prices
        plain = [m for m in h.modules if not m.startswith("quality")]
        cat, best = Catalog.load(), {}
        prices = [(1, 0.25, 0), (10, 0.25, 0), (1000, 0.25, 0), (10, 1.0, 0), (30, 0.025, 300), (300, 0.25, 30)]
        inputs = sum(i["amount"] * price(i["name"]) for i in cat.recipe("processing-unit")["ingredients"])
        for m in ("assembling-machine-2", "assembling-machine-3"):
            slots, tiles = {"assembling-machine-2": 2, "assembling-machine-3": 4}[m], 21
            fills = [f for n in range(slots + 1) for f in itertools.combinations_with_replacement(plain, n)]
            for f in fills:
                for lay, reach, share in W.layouts(3, 3, "beacon"):
                    for b in ((None,) if not reach else ("speed-module", "efficiency-module")):
                        got = machine_work(m, "processing-unit", modules=f,
                                           beacons=[("beacon", [b, b])] * reach if b else [])
                        makes = got.crafts * (1 + got.productivity)
                        cost = price(m) + sum(map(price, f)) \
                            + (share * (price("beacon") + 2 * price(b)) if b else 0)
                        for at in prices:
                            hours, energy, ground = at
                            each = (inputs * got.crafts + (got.power_w + share * 480000) / 1e6 * energy
                                    + (cost + (tiles + 9 * share) * ground) / hours / 3600) / makes
                            best[at] = min(best.get(at, 1e9), each)
        for (hours, energy, ground), each in best.items():
            with self.subTest(hours=hours, energy=energy, ground=ground):
                got = W.cheapest(self.w, hours=hours, energy=energy, ground=ground).each
                self.assertGreaterEqual(got, each - 1e-9)
                self.assertLess(got, each * 1.02)

    def test_a_row_is_within_near_of_the_cheapest_at_every_price(self):
        for hours, energy, ground in itertools.product((1, 30, 1000), (0.025, 1.0), (0, 300)):
            at = dict(hours=hours, energy=energy, ground=ground)
            rows = min(W.cost_of(x, self.w.prices, **at).each for x in self.w.rows)
            self.assertLess(rows, W.cheapest(self.w, **at).each * 1.02 + 1e-9)

    def test_whole_machines_for_a_rate(self):
        """At a rate, machines are counted whole: 1/s of gears from a machine that makes 1.5/s."""
        h = W.have(technologies=["automation-2"], modules=())
        c = W.cheapest(W.ways("iron-gear-wheel", h, rate=2.0))
        self.assertEqual(c.machines, 2)
        self.assertAlmostEqual(c.building, 2 * c.way.cost / (36000 * 2.0))

    def test_what_stands_for_a_way(self):
        x = next(x for x in self.w.rows if x.beacon)
        kept = x.stock
        self.assertEqual(kept[x.machine], 1.0)
        self.assertAlmostEqual(kept["beacon"], x.share)
        self.assertAlmostEqual(sum(v * self.w.prices(k) for k, v in kept.items()), x.cost)


class Beacons(unittest.TestCase):
    def test_the_layouts_as_counted_in_the_game(self):
        """How many machines one beacon reaches, how many beacons reach one machine of a row with
        beacons on both sides, and of one that stands alone: laid down and counted in the game."""
        for w, star, row, alone in ((3, 12, 8, 12), (4, 8, 8, 12), (5, 8, 26 / 3, 16), (9, 4, 12, 20)):
            got = W.layouts(w, w, "beacon")
            self.assertAlmostEqual(got[1][2], 1 / star)
            self.assertAlmostEqual(got[3][1], row)
            self.assertEqual((got[4][1], got[4][2]), (alone, alone))
        self.assertAlmostEqual(beacon_share(8) * 8, 2.828, places=3)


class Pricing(unittest.TestCase):
    def test_raw_units_as_the_bill_counts_them(self):
        from scripts.bill import item_value
        price = W.Prices(W.have())
        for item in ("iron-gear-wheel", "electronic-circuit", "assembling-machine-2", "beacon", "speed-module"):
            self.assertAlmostEqual(price(item), item_value(item), places=6, msg=item)

    def test_a_given_price_counts_in_what_is_made_of_it(self):
        h = W.have()
        a, b = W.Prices(h), W.Prices(h, {"iron-plate": 3})
        self.assertAlmostEqual(b("iron-gear-wheel"), 6)
        self.assertGreater(b("assembling-machine-2"), a("assembling-machine-2"))

    def test_a_better_thing_costs_a_loop_and_no_quality_module_means_none(self):
        price = W.Prices(W.have())
        self.assertGreater(price("beacon@rare"), 2 * price("beacon"))
        self.assertGreater(price("beacon@legendary"), price("beacon@rare"))
        none = W.Prices(W.have(modules=("speed-module",)))
        self.assertEqual(none("beacon@rare"), W.NEVER)


class CommandLine(unittest.TestCase):
    def run_it(self, *args, **env):
        return subprocess.run([sys.executable, "-m", "scripts.ways", *args], cwd=ROOT, text=True,
                              capture_output=True, timeout=60,
                              env=dict(os.environ, PYTHONPATH=ROOT, **env))

    def test_the_table_and_a_mistake(self):
        r = self.run_it("iron-gear-wheel", "--science", "logistic", "--rate", "3")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("cheapest over 10 hours: assembling-machine-2", r.stdout)
        r = self.run_it("iron-gear-wheel", "--price", "iron")
        self.assertEqual((r.returncode, r.stderr.strip()), (1, "ways: --price is THING=RAW, got iron"))

    def test_F3_another_data_set(self):
        """F3: Bob's and Angel's machines, modules and three beacons, by FK_PACK alone."""
        r = self.run_it("electronic-circuit", "--science", "logistic", FK_PACK="bobang")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("bob-electronics-machine-1", r.stdout)


if __name__ == "__main__":
    unittest.main()
