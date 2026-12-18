"""Robot and beacon covers (SPEC part 16: Q1, Q3-Q5, Q7-Q11, Y12, Z5, G6) on small layouts.

A roboport (4x4) at origin (0, 0) has its centre at the corner between its four middle cells; its
logistic square reaches 25 cells each way and its construction square 55. A beacon (3x3) at
origin (0, 0) covers cells -1..1 and affects cells -4..4.
"""
import json
import unittest

from fk.covers import place_roboports, check_robots, place_beacons, check_beacons
from fk.covers import areas as A
from fk.covers.result import UNSERVED, IDLE, SPLIT
from fk.facts.catalog import Catalog
from fk.facts import rates
from fk.geom import Node
from fk.layout import Layout
from fk.report import Misuse

CAT = Catalog.load()
ASM = "assembling-machine-1"
CHEST = "passive-provider-chest"


def layout(*rows):
    base = Layout(name="t", node=Node("t"))
    ents = []
    for r in rows:
        key, name, x, y = r[:4]
        attrs = r[4] if len(r) > 4 else {}
        ents.append(base.entity(key, name, x, y, None, attrs))
    return base.with_entities(add=ents)


def merged(lay, cover):
    return lay.with_entities(add=cover.layout.entities.values())


def codes(findings, code=None):
    return [(f.code, f.where) for f in findings if code is None or f.code == code]


def cells_of(lay):
    out = set()
    for e in lay.entities.values():
        out |= lay.cells(CAT, e)
    return out


# -- robots ---------------------------------------------------------------------------------

class RobotModes(unittest.TestCase):

    def test_Q5_a_call_with_neither_mode_lists_both(self):
        """Q5: place_roboports with neither mode is an error that lists logistic and construction."""
        lay = layout(("c/a", CHEST, 0, 0))
        for bad in (None, "both", ""):
            with self.assertRaises(Misuse) as cm:
                place_roboports(lay, bad, catalog=CAT)
            self.assertIn("logistic", str(cm.exception))
            self.assertIn("construction", str(cm.exception))
        with self.assertRaises(Misuse):
            check_robots(lay, catalog=CAT)

    def test_Q4_logistic_serves_only_logistic_chests(self):
        """Q4: the logistic mode serves every logistic chest among the targets; a plain chest is none."""
        lay = layout(("c/a", CHEST, 0, 0), ("c/w", "wooden-chest", 200, 0), ("m/a", ASM, 300, 0))
        cov = place_roboports(lay, "logistic", catalog=CAT)
        self.assertEqual(cov.served, ("c/a",))
        self.assertEqual(len(cov.layout.entities), 1)
        self.assertEqual(codes(cov.findings), [])

    def test_Q4_construction_serves_every_target(self):
        """Q4: the construction mode puts every target in a roboport's construction area."""
        lay = layout(("c/w", "wooden-chest", 0, 0), ("m/a", ASM, 12, 0), ("c/a", CHEST, 0, 9))
        cov = place_roboports(lay, "construction", catalog=CAT)
        self.assertEqual(set(cov.served), {"c/w", "m/a", "c/a"})
        self.assertEqual(codes(cov.findings), [])
        self.assertEqual(check_robots(merged(lay, cov), "construction", catalog=CAT), ())

    def test_Q4_a_logistic_gate_is_a_target_like_a_chest(self):
        """Q4 Y12: an entity whose condition reads the logistic network is a target of the logistic mode."""
        lay = layout(("g/i", "inserter", 0, 0, {"connect_to_logistic_network": "true"}),
                     ("g/plain", "inserter", 100, 0))
        cov = place_roboports(lay, "logistic", catalog=CAT)
        self.assertEqual(cov.served, ("g/i",))

    def test_Y12_an_unserved_logistic_condition_is_reported_as_needing_cover(self):
        """Y12: an entity with a logistic condition, out of every logistic area, is reported as needing logistic cover."""
        lay = layout(("g/i", "inserter", 0, 0, {"connect_to_logistic_network": "true"}))
        f = [x for x in check_robots(lay, "logistic", catalog=CAT) if x.code == UNSERVED]
        self.assertEqual([x.where for x in f], ["g/i"])
        self.assertIn("Y12", f[0].msg)

    def test_Q4_robot_areas_use_the_centre_test(self):
        """Q4: an entity is in a roboport's area when its centre is, not when a cell overlaps."""
        def unserved(mode, x):
            lay = layout(("r/0", "roboport", 0, 0), ("c/a", CHEST, x, 0))
            return codes(check_robots(lay, mode, catalog=CAT), UNSERVED)
        self.assertEqual(unserved("logistic", 24), [])         # centre 24.5 <= 25
        self.assertEqual(unserved("logistic", 25), [(UNSERVED, "c/a")])   # cell touches, centre 25.5
        self.assertEqual(unserved("construction", 54), [])
        self.assertEqual(unserved("construction", 55), [(UNSERVED, "c/a")])

    def test_Q1_robot_cover_holds_only_roboports_and_leaves_the_input(self):
        """Q1: the robot cover is a layout of only its roboports, keyed +<name>; the layout read is unchanged."""
        lay = layout(("c/a", CHEST, 0, 0), ("c/b", CHEST, 3, 3))
        before = dict(lay.entities)
        cov = place_roboports(lay, "logistic", name="bots", catalog=CAT)
        self.assertTrue(cov.layout.entities)
        for k, e in cov.layout.entities.items():
            self.assertTrue(k.startswith("+bots/"))
            self.assertEqual(e.name, "roboport")
        self.assertEqual(lay.entities, before)
        self.assertFalse(cells_of(cov.layout) & cells_of(lay))


class RobotNetwork(unittest.TestCase):

    def two(self, dx, dy):
        return layout(("r/0", "roboport", 0, 0), ("r/1", "roboport", dx, dy),
                      ("c/a", CHEST, 3, 0), ("c/b", CHEST, dx + 3, dy))

    def test_Q7_squares_that_only_touch_are_joined(self):
        """Q7: two roboports join when their logistic squares touch: the gap is zero along x and y."""
        self.assertEqual(check_robots(self.two(50, 0), "logistic", catalog=CAT), ())
        self.assertIn(SPLIT, [f.code for f in check_robots(self.two(51, 0), "logistic",
                                                              catalog=CAT)])

    def test_Q7_the_join_is_chebyshev(self):
        """Q7: squares touching at a corner join (Chebyshev, not Euclid)."""
        self.assertEqual(check_robots(self.two(50, 50), "logistic", catalog=CAT), ())
        self.assertIn(SPLIT, [f.code for f in check_robots(self.two(50, 51), "logistic",
                                                              catalog=CAT)])

    def test_Q7_far_chests_get_one_network(self):
        """Q7: a robot cover of far chests is one logistic network, joined through its own roboports."""
        lay = layout(("c/a", CHEST, 0, 0), ("c/b", CHEST, 110, 0))
        cov = place_roboports(lay, "logistic", catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        self.assertEqual(len(cov.networks), 1)
        self.assertGreaterEqual(len(cov.layout.entities), 3)
        self.assertEqual(check_robots(merged(lay, cov), "logistic", catalog=CAT), ())

    def test_Q7_Q10_what_no_free_spot_joins_is_split(self):
        """Q7 Q10: two parts that no free spot can join are reported as a split with their parts."""
        off = frozenset((x, y) for x in range(30, 130) for y in range(-120, 121))
        lay = layout(("c/a", CHEST, 0, 0), ("c/b", CHEST, 160, 0))
        cov = place_roboports(lay, "logistic", keep_off=off, catalog=CAT)
        self.assertEqual(set(cov.served), {"c/a", "c/b"})
        split = [f for f in cov.findings if f.code == SPLIT]
        self.assertEqual(len(split), 1)
        self.assertIn("2 parts", split[0].msg)

    def test_Q10_a_roboport_that_serves_nothing_is_reported(self):
        """Q10 Q11: a roboport that serves no target and joins nothing that serves is reported."""
        lay = layout(("r/0", "roboport", 0, 0), ("r/x", "roboport", 30, 0), ("c/a", CHEST, -20, 0))
        self.assertEqual(codes(check_robots(lay, "logistic", catalog=CAT)), [(IDLE, "r/x")])

    def test_Q10_a_bridging_roboport_is_not_idle(self):
        """Q10: a roboport that serves nothing but joins two serving ones is not reported."""
        lay = layout(("r/0", "roboport", 0, 0), ("r/m", "roboport", 50, 0),
                     ("r/1", "roboport", 100, 0), ("c/a", CHEST, -20, 0), ("c/b", CHEST, 120, 0))
        self.assertEqual(check_robots(lay, "logistic", catalog=CAT), ())


class RobotStandingAndSpots(unittest.TestCase):

    def test_Q3_a_standing_roboport_serves_and_places_nothing(self):
        """Q3: a standing roboport is counted as serving: nothing is placed for chests it reaches."""
        lay = layout(("keep/r", "roboport", 0, 0), ("c/a", CHEST, 10, 0))
        cov = place_roboports(lay, "logistic", standing=["keep/r"], catalog=CAT)
        self.assertEqual(cov.layout.entities, {})
        self.assertIn("c/a", cov.served)
        self.assertEqual(codes(cov.findings), [])

    def test_Q3_Q7_new_roboports_join_a_standing_one(self):
        """Q3 Q7: roboports of the cover join a standing roboport into one network."""
        lay = layout(("keep/r", "roboport", 0, 0), ("c/a", CHEST, 10, 0), ("c/b", CHEST, 90, 0))
        cov = place_roboports(lay, "logistic", standing=["keep/r"], catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        self.assertEqual(len(cov.networks), 1)
        self.assertIn("keep/r", cov.networks[0])
        self.assertNotIn("keep/r", cov.layout.entities)

    def test_Q3_a_standing_entity_that_is_no_roboport_is_refused(self):
        """Q3: standing names roboports of the layout; anything else is a misuse."""
        lay = layout(("c/a", CHEST, 0, 0))
        with self.assertRaises(Misuse):
            place_roboports(lay, "logistic", standing=["c/a"], catalog=CAT)
        with self.assertRaises(Misuse):
            place_roboports(lay, "logistic", roboport="wooden-chest", catalog=CAT)

    def test_Z5_no_roboport_on_a_cell_to_stay_off(self):
        """Z5: no roboport stands on a cell to stay off."""
        lay = layout(("c/a", CHEST, 0, 0), ("c/b", CHEST, 6, 6))
        first = place_roboports(lay, "logistic", catalog=CAT)
        off = cells_of(first.layout) | {(x, y) for x in range(-10, 11) for y in range(-10, 11)}
        cov = place_roboports(lay, "logistic", keep_off=frozenset(off), catalog=CAT)
        self.assertTrue(cov.layout.entities)
        self.assertFalse(cells_of(cov.layout) & off)
        self.assertEqual(codes(cov.findings), [])

    def test_Q3_equal_inputs_give_equal_robot_covers(self):
        """Q3 U2: equal inputs give equal robot covers."""
        rows = [(f"c/{i}", CHEST, 37 * i, 11 * (i % 3)) for i in range(3)]

        def plain():
            c = place_roboports(layout(*rows), "logistic", catalog=CAT)
            return ({k: (e.name, c.layout.xy(e)) for k, e in c.layout.entities.items()},
                    c.findings)
        self.assertEqual(plain(), plain())

    def test_Q9_robot_areas_come_from_the_games_data(self):
        """Q9: the logistic and construction squares are the game's radii round the roboport's centre."""
        lay = layout(("r/0", "roboport", 0, 0))
        r = lay.entities["r/0"]
        self.assertEqual(A.entity_centre2(lay, r, CAT), (0, 0))
        self.assertEqual(A.logistic_box2(lay, r, CAT),
                         tuple(int(2 * v * rates.logistic_radius("roboport", CAT))
                               for v in (-1, -1, 1, 1)))
        self.assertEqual(A.construction_box2(lay, r, CAT), (-110, -110, 110, 110))
        self.assertEqual(rates.logistic_radius("roboport", CAT), 25)


# -- beacons --------------------------------------------------------------------------------

class Beacons(unittest.TestCase):

    def row(self, n=4):
        return layout(*[(f"m/{i}", ASM, 3 * i, 0) for i in range(n)])

    def counts(self, lay, wants):
        beacons = [e for e in lay.entities.values() if A.is_beacon(CAT, e.name)]
        return {k: sum(1 for b in beacons if A.in_effect(lay, lay.entities[k], b, CAT))
                for k in wants}

    def test_Q4_each_machine_gets_as_many_beacons_as_asked(self):
        """Q4: every target machine is in the effect area of as many beacons as the player asks."""
        lay = self.row()
        wants = {"m/0": 1, "m/1": 2, "m/2": 4, "m/3": 2}
        cov = place_beacons(lay, wants, catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        got = self.counts(merged(lay, cov), wants)
        for k, n in wants.items():
            self.assertGreaterEqual(got[k], n, k)
        self.assertEqual(set(cov.served), set(wants))
        self.assertEqual(check_beacons(merged(lay, cov), wants, catalog=CAT), ())

    def test_Q1_beacon_cover_holds_only_beacons_off_the_entities(self):
        """Q1: the beacon cover is a layout of its beacons only, on no cell of the layout."""
        lay = self.row()
        cov = place_beacons(lay, {"m/1": 2}, catalog=CAT)
        self.assertTrue(cov.layout.entities)
        self.assertTrue(all(k.startswith("+beacons/") and e.name == "beacon"
                            for k, e in cov.layout.entities.items()))
        self.assertFalse(cells_of(cov.layout) & cells_of(lay))

    def test_Q4_one_cell_in_the_effect_area_is_enough(self):
        """Q4: a machine is in a beacon's effect area when one of its cells is."""
        near = layout(("b/0", "beacon", 0, 0), ("m/a", ASM, 5, 0))     # cells 4..6, area to 4
        far = layout(("b/0", "beacon", 0, 0), ("m/a", ASM, 6, 0))
        self.assertEqual(check_beacons(near, {"m/a": 1}, catalog=CAT), ())
        self.assertEqual(codes(check_beacons(far, {"m/a": 1}, catalog=CAT)),
                         [(UNSERVED, "m/a"), (IDLE, "b/0")])

    def test_Q3_a_standing_beacon_counts_toward_the_number_asked(self):
        """Q3: a standing beacon counts toward the number asked, and is not in the cover."""
        lay = layout(("m/a", ASM, 0, 0), ("keep/b", "beacon", 3, 0))
        cov = place_beacons(lay, {"m/a": 1}, standing=["keep/b"], catalog=CAT)
        self.assertEqual(cov.layout.entities, {})
        self.assertEqual(cov.served, ("m/a",))
        cov = place_beacons(lay, {"m/a": 2}, standing=["keep/b"], catalog=CAT)
        self.assertEqual(len(cov.layout.entities), 1)
        self.assertEqual(codes(cov.findings), [])

    def test_Q8_beacons_have_no_connection_rule(self):
        """Q8: beacons far apart raise no finding about a network."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 200, 0))
        cov = place_beacons(lay, {"m/a": 1, "m/b": 1}, catalog=CAT)
        self.assertEqual(cov.findings, ())
        self.assertEqual(cov.networks, ())
        f = check_beacons(merged(lay, cov), {"m/a": 1, "m/b": 1}, catalog=CAT)
        self.assertNotIn(SPLIT, [x.code for x in f])

    def test_Q10_no_room_is_a_shortfall_named_by_machine(self):
        """Q10 Z5: a machine with no room for the beacons asked is reported by name with the count it got."""
        lay = layout(("m/a", ASM, 0, 0))
        off = frozenset((x, y) for x in range(-10, 11) for y in range(-10, 11))
        cov = place_beacons(lay, {"m/a": 2}, keep_off=off, catalog=CAT)
        f = [x for x in cov.findings if x.code == UNSERVED]
        self.assertEqual([x.where for x in f], ["m/a"])
        self.assertIn("0 of 2", f[0].msg)
        self.assertEqual(cov.served, ())

    def test_Z5_no_beacon_on_a_cell_to_stay_off(self):
        """Z5: no beacon stands on a cell to stay off."""
        lay = layout(("m/a", ASM, 0, 0))
        off = frozenset((x, y) for x in range(-10, 11) for y in range(-10, 11) if y < 2)
        cov = place_beacons(lay, {"m/a": 2}, keep_off=off, catalog=CAT)
        self.assertEqual(len(cov.layout.entities), 2)
        self.assertFalse(cells_of(cov.layout) & off)
        self.assertEqual(codes(cov.findings), [])

    def test_Q10_Q11_a_beacon_that_reaches_nothing_asked_is_reported(self):
        """Q10 Q11: the check reports a beacon that reaches no machine asked for beacons."""
        lay = layout(("m/a", ASM, 0, 0), ("b/0", "beacon", 3, 0), ("b/x", "beacon", 30, 0))
        self.assertEqual(codes(check_beacons(lay, {"m/a": 1}, catalog=CAT)), [(IDLE, "b/x")])

    def test_Q4_nothing_asked_places_nothing(self):
        """Q4: a machine asked for no beacons gets none."""
        lay = self.row()
        cov = place_beacons(lay, {"m/0": 0}, catalog=CAT)
        self.assertEqual(cov.layout.entities, {})
        self.assertEqual(cov.findings, ())

    def test_Q1_the_modules_named_ride_on_each_beacon(self):
        """Q1: a beacon carries the modules the call names."""
        lay = self.row(1)
        cov = place_beacons(lay, {"m/0": 1}, modules=("speed-module", "speed-module"),
                            catalog=CAT)
        want = CAT.module_requests("beacon", ["speed-module", "speed-module"])
        self.assertTrue(all(json.loads(e.attr("items")) == want
                            for e in cov.layout.entities.values()))

    def test_Q1_misuse_of_beacon_cover(self):
        """Q1: a machine not in the layout, a beacon kind that is none, a standing non-beacon: each a misuse."""
        lay = self.row(1)
        with self.assertRaises(Misuse):
            place_beacons(lay, {"m/zz": 1}, catalog=CAT)
        with self.assertRaises(Misuse):
            place_beacons(lay, {"m/0": 1}, beacon="wooden-chest", catalog=CAT)
        with self.assertRaises(Misuse):
            place_beacons(lay, {"m/0": 1}, standing=["m/0"], catalog=CAT)

    def test_Q9_effect_area_comes_from_the_games_data(self):
        """Q9: a beacon's effect area is its cells grown by the game's effect distance."""
        d = rates.beacon_effect_area("beacon", CAT)
        cells = CAT.box("beacon", (0, 0), 0)
        self.assertEqual(A.effect_box_at(CAT, "beacon", (0, 0)),
                         (cells[0] - d, cells[1] - d, cells[2] + d, cells[3] + d))


if __name__ == "__main__":
    unittest.main()
