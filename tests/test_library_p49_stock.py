"""Pass 49: the library's stock modules (fk/library/stock.fk; SPEC part 17 M29, part 19 Y4-Y8).

Each module elaborates in a small design, its wires check, and placed into a blueprint its
combinators carry the settings written: the bill whole in the constant combinator, the deciders'
conditions with their networks, the gated hands' circuit conditions. What the combinators do in
a game is in ``test_game_live_p49.py``.
"""
import json
import os
import tempfile
import unittest

from fk.circuits.place import place_wires
from fk.design import elaborate
from fk.facts.catalog import Catalog
from fk.layout.blueprint import to_blueprint

CAT = Catalog.load()

BILL = ('[{index: 1, type: item, name: iron-plate, quality: normal, comparator: "=", count: 400}, '
        '{index: 2, type: item, name: iron-gear-wheel, quality: normal, comparator: "=", count: 100}]')

DESIGN = f"""\
import StockReader, Bill, Gate, Refill, Drain, Duty, NetMaker, NetTaker from "stock.fk"
rp = StockReader @(0, 0)
kit = Bill<bill={BILL}> @(4, 0)
g = Gate<item=iron-plate, limit=50, out=signal-A> @(10, 0)
gears = Refill<item=iron-gear-wheel, low=100, high=400> @(12, 0)
dr = Drain<item=iron-plate, low=200, high=800, out=signal-D> @(14, 0)
du = Duty<period=600, on=60, out=signal-U> @(16, 0)
mk = NetMaker<recipe=iron-gear-wheel, sig=signal-E, sigtype=virtual, cmp=">", limit=0> @(22, 0)
mk2 = NetMaker<recipe=iron-gear-wheel> @(26, 0)
tk = NetTaker<item=iron-plate, limit=500> @(30, 0)
wire stock red: rp.stock -> kit.stock, g.stock, gears.stock, dr.stock, mk2.gate, tk.gate
wire make red: gears.enable -> mk.gate
"""


def _design():
    d = tempfile.mkdtemp(prefix="p49-")
    path = os.path.join(d, "d.fk")
    with open(path, "w", encoding="utf-8") as f:
        f.write(DESIGN)
    return elaborate(path, catalog=CAT)


def _cb(design, key, field):
    return json.loads(design.layout.entities[key].attr(field))


class Stock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = _design()

    def test_M29_Y7_every_module_elaborates_without_a_finding(self):
        """M29 Y7: the eight modules elaborate in one design; the only report is the Duty
        clock's wire, which two drivers share by design (Y6)."""
        got = [f.text() for f in self.d.findings]
        self.assertEqual(len(got), 1, got)
        self.assertIn("du/tick", got[0])

    def test_Y8_stock_reader_reads_the_network(self):
        """Y8: the roboport reads the logistic network's items, robot counts off."""
        e = self.d.layout.entities["rp/c/port"]
        self.assertEqual(e.name, "roboport")
        self.assertEqual(e.attr("read_items_mode"), "1")
        self.assertEqual(e.attr("read_robot_stats"), "false")

    def test_Y8_bill_holds_the_bill_and_decides_go_and_short(self):
        """Y8: the constant combinator holds the bill whole; the arithmetic negates each; go is
        everything > -1, short is anything < 0, each putting its out signal at 1."""
        k = _cb(self.d, "kit/c/k", "sections")
        f = k["sections"][0]["filters"]
        self.assertEqual([(x["name"], x["count"], x["quality"]) for x in f],
                         [("iron-plate", 400, "normal"), ("iron-gear-wheel", 100, "normal")])
        neg = _cb(self.d, "kit/c/neg", "arithmetic_conditions")
        self.assertEqual((neg["first_signal"]["name"], neg["operation"], neg["second_constant"],
                          neg["output_signal"]["name"]), ("signal-each", "*", -1, "signal-each"))
        go = _cb(self.d, "kit/c/go", "decider_conditions")
        self.assertEqual(go["conditions"], [{"first_signal": {"type": "virtual",
                         "name": "signal-everything"}, "comparator": ">", "constant": -1}])
        self.assertEqual(go["outputs"], [{"signal": {"type": "virtual", "name": "signal-G"},
                                          "copy_count_from_input": False}])
        short = _cb(self.d, "kit/c/short", "decider_conditions")
        self.assertEqual(short["conditions"][0]["first_signal"]["name"], "signal-anything")
        self.assertEqual(short["outputs"][0]["signal"]["name"], "signal-S")

    def test_Y5_bill_wires_are_its_own(self):
        """Y5 Y6: the bill reaches both deciders on green through the negation; the stock wire
        from outside reaches both on red through the stock port."""
        w = self.d.wires
        less = w["kit/less"]
        self.assertEqual(less.colour, "green")
        self.assertEqual(sorted(e.entity for e in less.readers), ["kit/c/go", "kit/c/short"])
        stock = w["stock"]
        readers = sorted(e.entity for e in stock.readers)
        self.assertIn("kit/c/go", readers)
        self.assertIn("kit/c/short", readers)

    def test_Y8_refill_and_drain_are_one_decider_latches(self):
        """Y8: Refill is (item < low, red) or (out > 0, green and item < high, red); Drain the
        same the other way; each has its output wired back to its input on green."""
        r = _cb(self.d, "gears/c/d", "decider_conditions")["conditions"]
        self.assertEqual([(c["comparator"], c["constant"], c.get("compare_type", "or"),
                           c["first_signal_networks"]["green"]) for c in r],
                         [("<", 100, "or", False), (">", 0, "or", True), ("<", 400, "and", False)])
        dr = _cb(self.d, "dr/c/d", "decider_conditions")["conditions"]
        self.assertEqual([(c["comparator"], c["constant"]) for c in dr],
                         [(">", 800), (">", 0), (">", 200)])
        self.assertEqual(dr[1]["first_signal"]["name"], "signal-D")
        mem = self.d.wires["gears/memory"]
        self.assertEqual(mem.colour, "green")
        self.assertEqual([(e.entity, e.connector) for e in mem.drivers], [("gears/c/d", "out")])
        self.assertEqual([(e.entity, e.connector) for e in mem.readers], [("gears/c/d", "in")])

    def test_Y8_duty_counts_and_opens(self):
        """Y8: the clock passes its count (no copy flag: the game copies the input) under the
        period; the gate opens below on + 1."""
        c = _cb(self.d, "du/c/clock", "decider_conditions")
        self.assertEqual(c["conditions"][0]["constant"], 600)
        self.assertNotIn("copy_count_from_input", c["outputs"][0])
        g = _cb(self.d, "du/c/d", "decider_conditions")
        self.assertEqual(g["conditions"][0]["constant"], 61)

    def test_Y8_gated_hands(self):
        """Y8: NetMaker's hand runs while its product is under the limit by default, or obeys a
        signal given; NetTaker's while the item is over its floor; its chest asks the count."""
        def cond(key):
            e = self.d.layout.entities[key]
            self.assertEqual(e.attr("circuit_enabled"), "true")
            c = json.loads(e.attr("circuit_condition"))
            return c["first_signal"]["name"], c["first_signal"]["type"], c["comparator"], c["constant"]
        self.assertEqual(cond("mk2/c/take"), ("iron-gear-wheel", "item", "<", 100))
        self.assertEqual(cond("mk/c/take"), ("signal-E", "virtual", ">", 0))
        self.assertEqual(cond("tk/c/hand"), ("iron-plate", "item", ">", 500))
        req = _cb(self.d, "tk/c/req", "request_filters")
        self.assertEqual(req["sections"][0]["filters"][0]["count"], 50)

    def test_Y9_wires_place_and_the_blueprint_carries_the_settings(self):
        """Y9 Y8: every wire places; in the blueprint each combinator carries its setting in its
        control_behavior, and the latch's memory is green output to green input of one entity."""
        w = place_wires(self.d, self.d.layout, catalog=CAT)
        self.assertEqual([f.text() for f in w.findings], [])
        bp = to_blueprint(w.layout, CAT)
        bp = bp.get("blueprint", bp)
        by = {e["tags"]["src"] if "src" in e.get("tags", {}) else e["entity_number"]: e
              for e in bp["entities"]}
        go = next(e for k, e in by.items() if str(k).endswith("kit/c/go"))
        self.assertEqual(go["control_behavior"]["decider_conditions"]["conditions"][0]["constant"], -1)
        rp = next(e for k, e in by.items() if str(k).endswith("rp/c/port"))
        self.assertEqual(rp["control_behavior"]["read_items_mode"], 1)
        latch = next(e for k, e in by.items() if str(k).endswith("gears/c/d"))
        n = latch["entity_number"]
        self.assertIn([n, 2, n, 4], bp["wires"])


if __name__ == "__main__":
    unittest.main()
