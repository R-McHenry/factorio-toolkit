"""Power cover (SPEC part 16: Q1-Q4, Q6, Q9-Q12, M26, M31, Z5) on small layouts built directly.

Layouts are made with ``fk.layout.Layout`` and its ``entity``; no compile, no game. A 3x3 machine's
origin is its centre cell; a small pole (1x1) supplies the 5x5 cells round it and reaches 7.5.
"""
import math
import unittest

from fk.covers import place_poles, check_power, Cover
from fk.covers import areas as A
from fk.covers.result import UNSERVED, IDLE, SPLIT
from fk.facts.catalog import Catalog
from fk.facts import rates
from fk.geom import Node
from fk.layout import Layout, WireRec, dumps, loads
from fk.report import Misuse

CAT = Catalog.load()
ASM = "assembling-machine-1"
POLE = "small-electric-pole"


def layout(*rows, wires=()):
    """A layout from (key, name, x, y[, attrs]) rows."""
    base = Layout(name="t", node=Node("t"))
    ents = []
    for r in rows:
        key, name, x, y = r[:4]
        attrs = r[4] if len(r) > 4 else {}
        ents.append(base.entity(key, name, x, y, None, attrs))
    return base.with_entities(add=ents)._replace(wires=tuple(wires))


def merged(lay, cover):
    """The layout with the cover added, its copper wires too (Q2: what a script may do)."""
    return lay.with_entities(add=cover.layout.entities.values())._replace(
        wires=tuple(lay.wires) + tuple(cover.layout.wires))


def codes(findings, code=None):
    return [(f.code, f.where) for f in findings if code is None or f.code == code]


def centre(lay, key):
    e = lay.entities[key]
    c2 = A.entity_centre2(lay, e, CAT)
    return (c2[0] / 2, c2[1] / 2)


def dist(lay, a, b):
    (ax, ay), (bx, by) = centre(lay, a), centre(lay, b)
    return math.hypot(ax - bx, ay - by)


def supplies(lay, pole_key, target_key):
    return A.in_supply(lay, lay.entities[target_key], lay.entities[pole_key], CAT)


class CoverPowerTool(unittest.TestCase):

    def test_Q1_result_holds_only_its_own_poles_and_input_is_unchanged(self):
        """Q1: the cover is a layout of only its own entities; the layout it read is unchanged."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 10, 0), ("m/i", "inserter", 0, 3))
        before = dict(lay.entities)
        cov = place_poles(lay, catalog=CAT)
        self.assertIsInstance(cov, Cover)
        self.assertTrue(cov.layout.entities)
        for k, e in cov.layout.entities.items():
            self.assertTrue(k.startswith("+power/"), k)
            self.assertEqual(e.name, POLE)
        self.assertEqual(lay.entities, before)
        self.assertEqual(lay.wires, ())
        self.assertEqual(set(cov.served), {"m/a", "m/b", "m/i"})
        self.assertEqual(codes(cov.findings), [])

    def test_Q1_cover_takes_its_name_as_owner(self):
        """Q1 (L2): a cover named by the script owns its entities as +<name>."""
        lay = layout(("m/a", ASM, 0, 0))
        cov = place_poles(lay, name="grid", catalog=CAT)
        self.assertTrue(all(k.startswith("+grid/") for k in cov.layout.entities))
        self.assertEqual(cov.layout.covers, ("grid",))

    def test_Q4_only_electric_targets_are_served(self):
        """Q4: power serves every target that runs on electricity; a burner, a belt, a chest are no targets."""
        lay = layout(("m/a", ASM, 0, 0), ("m/f", "stone-furnace", 20, 0),
                     ("m/b", "transport-belt", 30, 0), ("m/c", "wooden-chest", 40, 0),
                     ("m/bi", "burner-inserter", 50, 0))
        cov = place_poles(lay, catalog=CAT)
        self.assertEqual(cov.served, ("m/a",))
        # every pole stands near the one electric machine, none out by the others
        for e in cov.layout.entities.values():
            self.assertLess(abs(cov.layout.xy(e)[0]), 6)

    def test_Q1_targets_limit_what_is_served(self):
        """Q1: the tool serves the targets it is given, not every electric entity."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 40, 0))
        cov = place_poles(lay, ["m/a"], catalog=CAT)
        self.assertEqual(cov.served, ("m/a",))
        self.assertEqual(codes(cov.findings), [])
        m = merged(lay, cov)
        self.assertFalse(any(supplies(m, k, "m/b") for k in cov.layout.entities))

    def test_Q4_every_target_is_in_a_supply_area(self):
        """Q4: after the cover every electric target has a pole whose supply area holds one of its cells."""
        rows = [(f"m/a{i}", ASM, 4 * i, 0) for i in range(6)]
        rows += [(f"m/i{i}", "inserter", 4 * i, 2) for i in range(6)]
        lay = layout(*rows)
        cov = place_poles(lay, catalog=CAT)
        m = merged(lay, cov)
        for k in lay.entities:
            self.assertTrue(any(supplies(m, p, k) for p in cov.layout.entities), k)

    def test_Q4_one_cell_in_the_supply_area_is_enough(self):
        """Q4: an entity is in a pole's supply area when one of its cells is (the cell test)."""
        # a pole at (0,0) supplies cells -2..2; a 3x3 at (3,3) covers 2..4: only its corner is in
        lay = layout(("p/0", POLE, 0, 0), ("m/a", ASM, 3, 3))
        self.assertEqual(check_power(lay, catalog=CAT), ())
        lay = layout(("p/0", POLE, 0, 0), ("m/a", ASM, 4, 3))
        self.assertIn((UNSERVED, "m/a"), codes(check_power(lay, catalog=CAT)))

    def test_Q4_misuse_names_a_pole_that_is_not_one(self):
        """Q1: a call with a pole kind that is not a pole, or a target not in the layout, raises."""
        lay = layout(("m/a", ASM, 0, 0))
        with self.assertRaises(Misuse):
            place_poles(lay, pole="wooden-chest", catalog=CAT)
        with self.assertRaises(Misuse):
            place_poles(lay, ["m/nope"], catalog=CAT)
        with self.assertRaises(Misuse):
            place_poles(lay, standing=["m/a"], catalog=CAT)

    def test_Q1_another_pole_kind_is_placed_when_named(self):
        """Q1 Q9: the pole kind is an input; the medium pole's larger supply area is used."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 6, 0))
        cov = place_poles(lay, pole="medium-electric-pole", catalog=CAT)
        self.assertTrue(cov.layout.entities)
        self.assertTrue(all(e.name == "medium-electric-pole" for e in cov.layout.entities.values()))
        self.assertEqual(codes(cov.findings), [])


class Connection(unittest.TestCase):

    def test_Q6_far_targets_of_one_id_are_one_network(self):
        """Q6: a gap wider than the wire reach is bridged: every pole of one id is one network."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 30, 0))
        cov = place_poles(lay, catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        self.assertEqual(len(cov.networks), 1)
        self.assertEqual(set(cov.networks[0]), set(cov.layout.entities))
        self.assertGreaterEqual(len(cov.layout.entities), 4)

    def test_Q6_Y13_copper_wires_join_poles_within_the_lesser_reach(self):
        """Q6 Y13: each copper wire of the cover joins two poles within the lesser of their wire reaches, as a tree."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 30, 0), ("m/c", ASM, 15, 12))
        cov = place_poles(lay, catalog=CAT)
        m = merged(lay, cov)
        poles = set(cov.layout.entities)
        copper = [w for w in cov.layout.wires if w.colour == "copper"]
        self.assertEqual(len(copper), len(poles) - 1)          # a spanning tree of one network
        for w in copper:
            self.assertIn(w.a, poles)
            self.assertIn(w.b, poles)
            self.assertLessEqual(dist(m, w.a, w.b), 7.5)
            self.assertEqual(w.net, "0")

    def test_Q6_poles_join_by_euclidean_distance(self):
        """Q6: two poles join when the straight-line distance between them is within the lesser wire reach."""
        def lay_at(dx, dy):
            return layout(("p/0", POLE, 0, 0), ("p/1", POLE, dx, dy),
                          ("m/a", "inserter", 1, 0), ("m/b", "inserter", dx + 1, dy))
        self.assertEqual(check_power(lay_at(7, 0), catalog=CAT), ())
        self.assertEqual(check_power(lay_at(5, 5), catalog=CAT), ())        # 7.07
        # 7.81 apart: Chebyshev 6 would join them, Euclid does not
        self.assertIn(SPLIT, [f.code for f in check_power(lay_at(5, 6), catalog=CAT)])
        self.assertIn(SPLIT, [f.code for f in check_power(lay_at(8, 0), catalog=CAT)])

    def test_Q6_the_lesser_of_two_reaches_counts(self):
        """Q6: a small pole (7.5) and a medium pole (9) 8 apart do not join."""
        lay = layout(("p/0", POLE, 0, 0), ("p/1", "medium-electric-pole", 8, 0),
                     ("m/a", "inserter", 1, 0), ("m/b", "inserter", 9, 0))
        self.assertIn(SPLIT, [f.code for f in check_power(lay, catalog=CAT)])
        lay = layout(("p/0", "medium-electric-pole", 0, 0), ("p/1", "medium-electric-pole", 8, 0),
                     ("m/a", "inserter", 1, 0), ("m/b", "inserter", 9, 0))
        self.assertEqual(check_power(lay, catalog=CAT), ())

    def test_Q10_split_network_lists_its_parts(self):
        """Q10: a cover that is not one network is reported with its parts listed."""
        lay = layout(("p/0", POLE, 0, 0), ("p/1", POLE, 20, 0),
                     ("m/a", "inserter", 1, 0), ("m/b", "inserter", 21, 0))
        f = [f for f in check_power(lay, catalog=CAT) if f.code == SPLIT]
        self.assertEqual(len(f), 1)
        self.assertIn("p/0", f[0].msg)
        self.assertIn("p/1", f[0].msg)
        self.assertIn("2 parts", f[0].msg)

    def test_Q11_check_reads_copper_wires_when_the_layout_has_them(self):
        """Q11: a layout with copper wires is joined by its wires, not by reach."""
        rows = (("p/0", POLE, 0, 0), ("p/1", POLE, 5, 0), ("m/a", "inserter", 1, 0),
                ("m/b", "inserter", 6, 0))
        wired = layout(*rows, wires=[WireRec("0", "copper", "p/0", "p/1")])
        self.assertEqual(check_power(wired, catalog=CAT), ())
        # one copper wire somewhere else: p/0 and p/1 are no longer joined by reach alone
        other = layout(*rows, ("p/2", POLE, 0, 3), ("m/c", "inserter", 0, 4),
                       wires=[WireRec("0", "copper", "p/0", "p/2")])
        self.assertIn(SPLIT, [f.code for f in check_power(other, catalog=CAT)])


class PowerNetIds(unittest.TestCase):

    def two_ids(self):
        lay = layout(("a/m0", ASM, 0, 0), ("a/m1", ASM, 4, 0),
                     ("b/m0", ASM, 0, 12), ("b/m1", ASM, 4, 12))
        ids = {"a/m0": "A", "a/m1": "A", "b/m0": "B", "b/m1": "B"}
        return lay, ids

    def test_M31_Q6_one_network_per_id_and_never_joined(self):
        """M31 Q6: the cover takes power net ids; it is one network for each, and poles of different ids are not joined."""
        lay, ids = self.two_ids()
        cov = place_poles(lay, ids=ids, catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        pid = {k: e.attr("power") for k, e in cov.layout.entities.items()}
        self.assertEqual(set(pid.values()), {"A", "B"})
        self.assertEqual(len(cov.networks), 2)
        for net in cov.networks:
            self.assertEqual(len({pid[k] for k in net}), 1)
        for w in cov.layout.wires:
            self.assertEqual(pid[w.a], pid[w.b])
            self.assertEqual(w.net, pid[w.a])

    def test_M31_a_target_is_served_by_a_pole_of_its_own_id(self):
        """M31 M26: no pole of one id has a machine of another id in its supply area."""
        lay, ids = self.two_ids()
        cov = place_poles(lay, ids=ids, catalog=CAT)
        m = merged(lay, cov)
        for pk, pe in cov.layout.entities.items():
            for t, tid in ids.items():
                if supplies(m, pk, t):
                    self.assertEqual(tid, pe.attr("power"), (pk, t))
        self.assertEqual(check_power(m, ids=ids, catalog=CAT), ())

    def test_M31_check_with_ids_refuses_a_pole_of_another_id(self):
        """M31 Q11: a target supplied only by a pole of another id is unserved."""
        lay = layout(("p/0", POLE, 0, 0, {"power": "B"}), ("m/a", "inserter", 1, 0))
        self.assertIn((UNSERVED, "m/a"), codes(check_power(lay, ids={"m/a": "A"}, catalog=CAT)))
        self.assertEqual(check_power(lay, ids={"m/a": "B"}, catalog=CAT), ())

    def test_Q6_poles_of_two_ids_in_reach_are_two_networks(self):
        """Q6 M26: poles of different ids within reach of each other are still two networks, not a split."""
        lay = layout(("p/0", POLE, 0, 0, {"power": "A"}), ("p/1", POLE, 4, 0, {"power": "B"}),
                     ("m/a", "inserter", 1, 0), ("m/b", "inserter", 5, 0))
        f = check_power(lay, ids={"m/a": "A", "m/b": "B"}, catalog=CAT)
        self.assertEqual(f, ())


class SwitchSides(unittest.TestCase):

    def switch_layout(self):
        # the switch between two fields: id A to the west, id B to the east
        lay = layout(("a/m", ASM, -8, 0), ("sw/sw", "power-switch", 0, 0), ("b/m", ASM, 8, 0))
        ids = {"a/m": "A", "b/m": "B"}
        switches = (("sw/sw", "left", "A"), ("sw/sw", "right", "B"))
        return lay, ids, switches

    def test_Q12_each_side_gets_a_copper_wire_from_a_pole_of_its_net(self):
        """Q12: a power port of a switch is served by a copper wire from a pole of that port's power net."""
        lay, ids, sw = self.switch_layout()
        cov = place_poles(lay, ids=ids, switches=sw, catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        pid = {k: e.attr("power") for k, e in cov.layout.entities.items()}
        ends = {}
        for w in cov.layout.wires:
            for end, other in ((w.a, w.b), (w.b, w.a)):
                if end.startswith("sw/sw."):
                    ends.setdefault(end, set()).add(pid[other])
        self.assertEqual(ends, {"sw/sw.left": {"A"}, "sw/sw.right": {"B"}})

    def test_Q12_Y13_the_two_sides_poles_are_not_joined(self):
        """Q12 Y13: no copper wire joins a pole of one side to a pole of the other."""
        lay, ids, sw = self.switch_layout()
        cov = place_poles(lay, ids=ids, switches=sw, catalog=CAT)
        pid = {k: e.attr("power") for k, e in cov.layout.entities.items()}
        for w in cov.layout.wires:
            if w.a in pid and w.b in pid:
                self.assertEqual(pid[w.a], pid[w.b])
        self.assertEqual(check_power(merged(lay, cov), ids=ids, switches=sw, catalog=CAT), ())

    def test_Q12_a_side_with_no_copper_wire_is_reported(self):
        """Q12 Q11: a switch side no pole of its net is wired to is reported, naming the connector."""
        lay, ids, sw = self.switch_layout()
        lay = lay.with_entities(add=[lay.entity("p/a", POLE, -5, 2, None, {"power": "A"}),
                                     lay.entity("p/b", POLE, 5, 2, None, {"power": "B"})])
        lay = lay._replace(wires=(WireRec("A", "copper", "p/a", "sw/sw.left"),))
        f = codes(check_power(lay, ids=ids, switches=sw, catalog=CAT), UNSERVED)
        self.assertEqual(f, [(UNSERVED, "sw/sw.right")])

    def test_Q12_a_side_with_no_target_still_gets_a_pole(self):
        """Q12: a switch side whose net has no target of its own is still served."""
        lay = layout(("a/m", ASM, -8, 0), ("sw/sw", "power-switch", 0, 0))
        sw = (("sw/sw", "left", "A"), ("sw/sw", "right", "B"))
        cov = place_poles(lay, ids={"a/m": "A"}, switches=sw, catalog=CAT)
        self.assertEqual(codes(cov.findings, UNSERVED), [])
        self.assertIn("B", {e.attr("power") for e in cov.layout.entities.values()})


class StandingAndInputs(unittest.TestCase):

    def test_Q3_a_standing_pole_serves_and_is_not_moved(self):
        """Q3: a standing pole is counted as serving: nothing is placed for what it supplies, and it is not in the cover."""
        lay = layout(("m/a", ASM, 0, 0), ("keep/p", POLE, 2, 2))
        cov = place_poles(lay, standing=["keep/p"], catalog=CAT)
        self.assertEqual(cov.layout.entities, {})
        self.assertIn("m/a", cov.served)
        self.assertIn("keep/p", lay.entities)
        self.assertEqual(codes(cov.findings), [])

    def test_Q6_two_standing_poles_in_reach_and_not_wired_get_a_wire(self):
        """Q6 Y13: reach is no wire in the game: standing poles the layout does not join are joined, those it does are not again."""
        rows = (("a/p", POLE, 0, 0), ("b/p", POLE, 5, 0), ("m/a", ASM, 2, 2))
        cov = place_poles(layout(*rows), standing=["a/p", "b/p"], catalog=CAT)
        self.assertEqual([(w.a, w.b) for w in cov.layout.wires], [("a/p", "b/p")])
        self.assertEqual(dict(cov.layout.entities), {})
        wired = layout(*rows, wires=[WireRec("0", "copper", "a/p", "b/p")])
        self.assertEqual(place_poles(wired, standing=["a/p", "b/p"], catalog=CAT).layout.wires, ())

    def test_Q3_Q6_new_poles_join_through_a_standing_pole(self):
        """Q3 Q6: poles of the cover join a standing pole into one network, and the standing pole is never moved."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 25, 0), ("keep/p", POLE, 2, 2))
        cov = place_poles(lay, standing=["keep/p"], catalog=CAT)
        self.assertEqual(codes(cov.findings), [])
        self.assertEqual(len(cov.networks), 1)
        self.assertIn("keep/p", cov.networks[0])
        self.assertNotIn("keep/p", cov.layout.entities)
        m = merged(lay, cov)
        self.assertEqual(m.xy(m.entities["keep/p"]), (2, 2))

    def test_Q3_no_pole_stands_on_an_entity(self):
        """Q3 S3: the cover works around the layout's entities: no pole on a cell of one."""
        rows = [(f"m/a{i}", ASM, 3 * i, 0) for i in range(5)]
        lay = layout(*rows)
        cov = place_poles(lay, catalog=CAT)
        taken = set()
        for e in lay.entities.values():
            taken |= lay.cells(CAT, e)
        for e in cov.layout.entities.values():
            self.assertFalse(cov.layout.cells(CAT, e) & taken)

    def test_Q3_equal_inputs_give_equal_covers(self):
        """Q3 U2: two calls with equal inputs give equal covers."""
        rows = [(f"m/a{i}", ASM, 5 * i, (i % 2) * 7) for i in range(6)]
        a = place_poles(layout(*rows), catalog=CAT)
        b = place_poles(layout(*rows), catalog=CAT)
        def plain(c):
            return {k: (e.name, c.layout.xy(e), c.layout.dir(e), e.attrs)
                    for k, e in c.layout.entities.items()}
        self.assertEqual(plain(a), plain(b))
        self.assertEqual(a.layout.wires, b.layout.wires)
        self.assertEqual(a.findings, b.findings)

    def test_Z5_no_pole_on_a_cell_to_stay_off(self):
        """Z5: no pole stands on a cell to stay off."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 20, 0))
        free = place_poles(lay, catalog=CAT)
        off = set()
        for e in free.layout.entities.values():
            off |= free.layout.cells(CAT, e)
        off |= {(x, y) for x in range(-6, 26) for y in (-2, 2)}
        cov = place_poles(lay, keep_off=frozenset(off), catalog=CAT)
        for e in cov.layout.entities.values():
            self.assertFalse(cov.layout.cells(CAT, e) & off)
        self.assertEqual(codes(cov.findings), [])

    def test_Q10_a_target_with_no_free_spot_is_reported_not_repaired(self):
        """Q10 Z5: a target no free spot reaches is reported unserved, and the cover still returns."""
        off = frozenset((x, y) for x in range(-8, 9) for y in range(-8, 9))
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 30, 0))
        cov = place_poles(lay, keep_off=off, catalog=CAT)
        self.assertIn((UNSERVED, "m/a"), codes(cov.findings))
        self.assertIn("m/b", cov.served)
        self.assertNotIn("m/a", cov.served)

    def test_Q10_a_gap_nothing_can_bridge_is_a_split(self):
        """Q10: two parts of one id that no chain of free spots can join are reported as a split, not repaired."""
        # a wall of cells to stay off, wider than a wire reaches, between the two machines
        off = frozenset((x, y) for x in range(5, 16) for y in range(-40, 41))
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 20, 0))
        cov = place_poles(lay, keep_off=off, catalog=CAT)
        self.assertEqual(set(cov.served), {"m/a", "m/b"})
        self.assertIn(SPLIT, [f.code for f in cov.findings])
        self.assertEqual(len(cov.networks), 2)


class Checks(unittest.TestCase):

    def test_Q11_the_check_reports_what_the_tool_reports(self):
        """Q11: the check reads the merged layout as it stands and finds what the tool found: here nothing."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 18, 6), ("m/i", "inserter", 2, 3))
        cov = place_poles(lay, catalog=CAT)
        self.assertEqual(cov.findings, ())
        self.assertEqual(check_power(merged(lay, cov), catalog=CAT), ())

    def test_Q11_a_kept_cover_that_no_longer_serves_is_reported(self):
        """Q11: a kept cover is reported on the check when a new target stands outside it."""
        lay = layout(("m/a", ASM, 0, 0))
        cov = place_poles(lay, catalog=CAT)
        grown = merged(lay, cov).with_entities(add=[lay.entity("m/new", ASM, 30, 0)])
        self.assertIn((UNSERVED, "m/new"), codes(check_power(grown, catalog=CAT)))

    def test_Q10_Q11_a_pole_that_serves_nothing_is_reported(self):
        """Q10 Q11: a pole that serves no target and joins nothing that serves is reported."""
        lay = layout(("p/0", POLE, 0, 0), ("m/a", "inserter", 1, 0), ("p/x", POLE, 6, 0))
        self.assertEqual(codes(check_power(lay, catalog=CAT)), [(IDLE, "p/x")])

    def test_Q10_a_pole_that_only_joins_is_not_idle(self):
        """Q10: a pole that serves nothing but holds two serving parts together is not reported."""
        lay = layout(("p/0", POLE, 0, 0), ("p/mid", POLE, 7, 0), ("p/1", POLE, 14, 0),
                     ("m/a", "inserter", -1, 0), ("m/b", "inserter", 15, 0))
        self.assertEqual(check_power(lay, catalog=CAT), ())

    def test_Q11_check_targets_limit_what_is_judged(self):
        """Q11: the check's targets limit what is judged."""
        lay = layout(("p/0", POLE, 0, 0), ("m/a", "inserter", 1, 0), ("m/b", "inserter", 20, 0))
        self.assertEqual(check_power(lay, ["m/a"], catalog=CAT), ())
        self.assertIn((UNSERVED, "m/b"), codes(check_power(lay, catalog=CAT)))


class DataOfACover(unittest.TestCase):

    def test_Q2_a_cover_is_a_layout_that_writes_and_reads_back(self):
        """Q2: a cover is data: it can be written as a layout of its own and read back the same."""
        lay = layout(("m/a", ASM, 0, 0), ("m/b", ASM, 20, 0))
        cov = place_poles(lay, catalog=CAT)
        back = loads(dumps(cov.layout, CAT))
        self.assertEqual({k: (e.name, back.xy(e)) for k, e in back.entities.items()},
                         {k: (e.name, cov.layout.xy(e)) for k, e in cov.layout.entities.items()})
        self.assertEqual(set(back.wires), set(cov.layout.wires))

    def test_Q2_a_cover_can_be_dropped_or_replaced_by_an_earlier_one(self):
        """Q2: what becomes of a cover is the script's: the layout it read is the same whichever cover is kept."""
        lay = layout(("m/a", ASM, 0, 0))
        first = place_poles(lay, catalog=CAT)
        second = place_poles(lay.with_entities(add=[lay.entity("m/b", ASM, 10, 0)]), catalog=CAT)
        kept = merged(lay, first)
        self.assertEqual(check_power(kept, catalog=CAT), ())
        self.assertEqual(set(kept.entities) - set(lay.entities), set(first.layout.entities))
        self.assertTrue(second.layout.entities)


class Areas(unittest.TestCase):

    def test_Q9_supply_areas_and_reaches_come_from_the_games_data(self):
        """Q9: supply areas and wire reaches are the game's figures for each pole."""
        for name, side, reach in (("small-electric-pole", 5, 7.5), ("medium-electric-pole", 7, 9),
                                  ("substation", 18, 18), ("big-electric-pole", 4, 32)):
            b = A.supply_box_at(CAT, name, (0, 0))
            self.assertEqual((b[2] - b[0] + 1, b[3] - b[1] + 1), (side, side), name)
            self.assertEqual(A.pole_reach(CAT, name), reach, name)
            self.assertEqual(A.pole_reach(CAT, name), rates.wire_reach(name, CAT))

    def test_G6_Q9_areas_are_worked_out_from_cell_size_and_direction(self):
        """G6 Q9: a 2x2 pole's supply area is centred on its four cells; a 1x2 entity turns its centre with it."""
        b = A.supply_box_at(CAT, "substation", (0, 0))
        cells = CAT.box("substation", (0, 0), 0)
        self.assertEqual(b[0] + b[2], cells[0] + cells[2])
        self.assertEqual(b[1] + b[3], cells[1] + cells[3])
        n = A.centre2_at(CAT, "decider-combinator", (0, 0), 0)
        e = A.centre2_at(CAT, "decider-combinator", (0, 0), 4)
        self.assertNotEqual(n, e)
        nb, eb = CAT.box("decider-combinator", (0, 0), 0), CAT.box("decider-combinator", (0, 0), 4)
        self.assertEqual(n, (nb[0] + nb[2] + 1, nb[1] + nb[3] + 1))
        self.assertEqual(e, (eb[0] + eb[2] + 1, eb[1] + eb[3] + 1))

    def test_Q6_poles_join_helper_is_euclidean(self):
        """Q6: areas.poles_join is the Euclidean test with the lesser reach."""
        lay = layout(("p/0", POLE, 0, 0), ("p/1", POLE, 5, 5), ("p/2", POLE, 5, 6),
                     ("p/3", "medium-electric-pole", 8, 0), ("p/4", "medium-electric-pole", 0, 9))
        e = lay.entities
        self.assertTrue(A.poles_join(lay, e["p/0"], e["p/1"], CAT))
        self.assertFalse(A.poles_join(lay, e["p/0"], e["p/2"], CAT))
        self.assertFalse(A.poles_join(lay, e["p/0"], e["p/3"], CAT))
        self.assertTrue(A.poles_join(lay, e["p/3"], e["p/4"], CAT) is (math.hypot(8, 9) <= 9))


if __name__ == "__main__":
    unittest.main()
