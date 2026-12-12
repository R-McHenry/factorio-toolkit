"""SPEC Q1, Q4, Q8, Q10 for beacons: ``beacons.cover`` lays beacons so each machine is in the
effect area of the count the source asks for (``beacons=N``, ``beacon=MODULE``), as data; the
``cover beacons`` step puts them in the layout and names a machine left short."""
import json
import unittest

from fkcore import beacons, expand, fkp, lang, steps
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
SRC = """
inbox = Chest<requester, item=iron-plate> @(2, 2)
gears = AsmRow<n=2, recipe=iron-gear-wheel, beacons=BEACONS, beacon=speed-module> @(10, 10)
box   = Chest<provider> @(2, 30)
net a: inbox -> gears
net g: gears -> box
"""


def design(n=4, size=40):
    text = SRC.replace("BEACONS", str(n))
    f = lang.parse(text, "g.fk")
    flat = elaborate(f, dict(f.modules), CAT, "g")
    lay, _ = expand.expand_factory(flat, CAT)
    lay.name = "g"
    lay.size = (size, size)
    return flat, lay


def reached(lay, key):
    """How many beacons of ``lay`` have ``key``'s machine in their effect area."""
    box = beacons._box(lay, CAT, lay.entities[key])
    s = beacons.reach()
    n = 0
    for e in lay.entities.values():
        if e.name == "beacon":
            c2 = beacons._centre2(lay, CAT, e)
            if fkp_overlap(box, c2, 1.5 + s):
                n += 1
    return n


def fkp_overlap(box, c2, half):
    from fkcore.spots import overlap
    return overlap(box, c2[0], c2[1], half)


class CoverTest(unittest.TestCase):
    def test_the_source_asks_and_every_machine_gets_its_count(self):
        flat, lay = design(4)
        want = beacons.wants(flat)
        self.assertEqual(want, {"gears/m0": (4, ["speed-module", "speed-module"]),
                                "gears/m1": (4, ["speed-module", "speed-module"])})
        got = beacons.cover(lay, CAT, wants=want)
        self.assertEqual(got.missed, [])
        out = lay.with_(got)
        self.assertEqual(fkp.invariants(out, CAT), [])
        for key in want:
            self.assertGreaterEqual(reached(out, key), 4, key)
        self.assertLess(len(got.new), 8)                  # beacons between the two are shared
        items = json.loads(got.new[0].attrs["config"])["items"]
        self.assertEqual(items[0]["id"]["name"], "speed-module")

    def test_a_beacon_the_design_holds_counts(self):
        flat, lay = design(1)
        first = beacons.cover(lay, CAT, wants=beacons.wants(flat))
        out = lay.with_(first)
        self.assertEqual(beacons.cover(out, CAT, wants=beacons.wants(flat)).new, [])

    def test_no_room_is_a_shortfall_named_by_machine(self):
        flat, lay = design(4)
        every = {(x, y) for x in range(40) for y in range(40)}
        got = beacons.cover(lay, CAT, wants=beacons.wants(flat), keep_out=every)
        self.assertEqual([k for k, _w in got.missed], ["gears/m0", "gears/m1"])
        self.assertIn("0 of 4 beacons", got.missed[0][1])


class StepTest(unittest.TestCase):
    def test_the_step_lays_them_again_each_build_and_names_a_short_machine(self):
        flat, lay = design(4)
        laid = steps.cover_beacons({"g": lay}, {"g": flat}, CAT)
        out = laid.layouts["g"]
        mine = sorted(k for k in out.entities if k.startswith("beacons/"))
        self.assertTrue(mine)
        self.assertIn("2/2 machines reach their count", laid.lines[0])
        again = steps.cover_beacons({"g": out}, {"g": flat}, CAT).layouts["g"]
        self.assertEqual(fkp.dumps(again), fkp.dumps(out))
        every = {(x, y) for x in range(40) for y in range(40)}
        laid = steps.cover_beacons({"g": lay}, {"g": flat}, CAT, blocked={"g": every})
        self.assertEqual([c.code for c in laid.checks], ["beacons-short", "beacons-short"])

    def test_a_script_line_names_the_step(self):
        from fkcore import fkb
        line, = fkb.parse("cover beacons --beacon beacon\n")
        self.assertEqual((line.cmd, line.args), ("cover_beacons", ["--beacon", "beacon"]))

    def test_nothing_asked_lays_nothing(self):
        flat, lay = design(0)
        laid = steps.cover_beacons({"g": lay}, {"g": flat}, CAT)
        self.assertFalse([k for k in laid.layouts["g"].entities if k.startswith("beacons/")])
        self.assertEqual(laid.checks, [])


if __name__ == "__main__":
    unittest.main()
