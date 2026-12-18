"""Pass 33: circuit wires carried on the power poles that stand (Y9, Y18; Y3, Y6, Y13, Q11).

``place_wires(..., ride=True)`` places a wire pole to pole on the layout's power poles (the covers'
and the player's), within circuit reach, with wire-only poles only where they leave a gap;
``span={wire: poles}`` places it to every pole named as well, and ``power_poles`` names them.

The three uses the owner named, each a small worked design (what the script writes is in each
test's docstring):

- (a) a global signal on every pole of the factory's power network;
- (b) a signal on one power domain of a layout that has two;
- (c) a signal on the poles that serve one module instance.
"""
import math
import unittest

from fk.circuits import wires as WI
from fk.circuits.place import place_wires
from fk.circuits.ride import merges, power_poles
from fk.covers import areas as A
from fk.covers.power import check_power, place_poles
from fk.design import WireEnd, WireNet
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.geom import reach as R
from fk.layout import Layout, WireRec, dumps, loads
from fk.layout import blueprint as BP
from fk.layout.ops import merge
from fk.layout.text import split_end
from fk.report import Misuse

CAT = Catalog.load()


def layout(*rows, wires=()):
    base = Layout(name="t", node=Node("t"))
    ents = [base.entity(k, n, x, y, None, a[0] if a else {}) for k, n, x, y, *a in rows]
    return base.with_entities(add=ents)._replace(wires=tuple(wires))


class D:
    """A design as ``place_wires`` reads it: its wires by path."""
    def __init__(self, *nets):
        self.wires = {n.path: n for n in nets}


def wire(path, colour, drivers, readers):
    def end(t):
        k, _, c = t.partition(".")
        return WireEnd(k, c)
    return WireNet(path, colour, tuple(end(t) for t in drivers), tuple(end(t) for t in readers))


def row_of_machines(n=11, prefix="m", x0=0, y=3):
    return [(f"{prefix}/a{i}", "assembling-machine-1", x0 + 4 * i, y) for i in range(n)]


def powered(rows, ids=None, name="power"):
    lay = layout(*rows)
    return merge(lay, place_poles(lay, ids=ids, name=name, catalog=CAT).layout)


def poles_on(lay, path):
    """The keys of the poles a wire's rows touch."""
    out = set()
    for w in lay.wires:
        if w.net == path:
            for t in (w.a, w.b):
                k = split_end(t)[0]
                if A.is_pole(CAT, lay.entities[k].name):
                    out.add(k)
    return out


def joined(lay, path):
    """The connected sets of a wire's rows: [set of end texts]."""
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            a = parent[a]
        return a
    for w in lay.wires:
        if w.net == path:
            parent[find(w.a)] = find(w.b)
    groups = {}
    for t in list(parent):
        groups.setdefault(find(t), set()).add(t)
    return list(groups.values())


class Ride(unittest.TestCase):

    def setUp(self):
        self.lay = powered([("m/c", "constant-combinator", 0, 0), ("m/l", "small-lamp", 40, 0)]
                           + row_of_machines())
        self.d = D(wire("s", "red", ["m/c.circuit"], ["m/l.circuit"]))

    def test_Y9_the_default_is_today_s_wire_on_poles_of_its_own(self):
        """Y9: without ``ride`` the wire goes on ``=s`` poles of its own, exactly as before
        (``ride=False`` is the same layout)."""
        a = place_wires(self.d, self.lay, catalog=CAT)
        b = place_wires(self.d, self.lay, ride=False, span={}, catalog=CAT)
        self.assertEqual(dumps(a.layout), dumps(b.layout))
        self.assertTrue([k for k in a.layout.entities if k.startswith("=s/")])
        self.assertEqual(poles_on(a.layout, "s") - {k for k in a.layout.entities
                                                    if k.startswith("=")}, set())

    def test_Y18_a_riding_wire_places_no_pole_of_its_own_where_power_poles_reach(self):
        """Y18 Y9 Q9: ``ride=True``: no ``=`` pole; every segment within the lesser circuit reach
        of its two ends; the wire joins its driver to its reader."""
        w = place_wires(self.d, self.lay, ride=True, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertEqual([k for k in w.layout.entities if k.startswith("=")], [])
        self.assertTrue(poles_on(w.layout, "s"))
        self.assertTrue(all(k.startswith("+power/") for k in poles_on(w.layout, "s")))
        self.assertEqual(len(joined(w.layout, "s")), 1)
        self.assertTrue({"m/c", "m/l"} <= joined(w.layout, "s")[0])
        self.assert_in_reach(w.layout)
        self.assertIn("on ", w.lines[0])

    def test_Y18_a_riding_wire_keeps_off_the_poles_the_script_names(self):
        """Y18: ``ride_off`` names power poles a riding wire may not use: it goes round on the
        others, or on poles of its own; by wire path too; a span over a kept-off pole and a
        key that is no entity are Misuse."""
        free = place_wires(self.d, self.lay, ride=True, catalog=CAT)
        used = sorted(poles_on(free.layout, "s"))
        off = used[len(used) // 2]
        for arg in ([off], off, {"s": [off]}):
            w = place_wires(self.d, self.lay, ride=True, ride_off=arg, catalog=CAT)
            self.assertEqual(w.findings, ())
            self.assertNotIn(off, poles_on(w.layout, "s"))
            self.assertEqual(len(joined(w.layout, "s")), 1)
            self.assertTrue({"m/c", "m/l"} <= joined(w.layout, "s")[0])
            self.assert_in_reach(w.layout)
        with self.assertRaises(Misuse):
            place_wires(self.d, self.lay, span={"s": [off]}, ride_off=[off], catalog=CAT)
        with self.assertRaises(Misuse):
            place_wires(self.d, self.lay, ride=True, ride_off=["no/such"], catalog=CAT)
        with self.assertRaises(Misuse):
            place_wires(self.d, self.lay, ride=True, ride_off={"nowire": [off]}, catalog=CAT)

    def assert_in_reach(self, lay):
        for r in lay.wires:
            if r.colour == "copper":
                continue
            ea, eb = (lay.entities[split_end(t)[0]] for t in (r.a, r.b))
            self.assertTrue(R.within_wire(A.entity_centre2(lay, ea, CAT),
                                          A.entity_centre2(lay, eb, CAT),
                                          CAT.circuit_reach(ea.name), CAT.circuit_reach(eb.name)),
                            r)

    def test_Y18_Q11_Y13_the_power_check_and_the_copper_are_unchanged(self):
        """Q11 Y13: a power pole carrying a circuit wire is still the cover's power pole: the
        copper rows and the power check's findings are the same as with no wire at all."""
        w = place_wires(self.d, self.lay, ride=True, catalog=CAT).layout
        self.assertEqual([r for r in w.wires if r.colour == "copper"],
                         [r for r in self.lay.wires if r.colour == "copper"])
        self.assertEqual(check_power(w, catalog=CAT), check_power(self.lay, catalog=CAT))
        self.assertEqual({k for k, e in w.entities.items() if A.is_pole(CAT, e.name)},
                         {k for k, e in self.lay.entities.items() if A.is_pole(CAT, e.name)})

    def test_Y18_a_gap_in_the_power_poles_takes_the_fewest_wire_poles(self):
        """Y18: two powered rows 46 cells apart and a wire from one to the other: wire-only poles
        only across the gap, fewer than the wire's own chain of poles."""
        self.d = D(wire("s", "red", ["m/c.circuit"], ["n/l.circuit"]))
        rows = ([("m/c", "constant-combinator", 0, 0), ("n/l", "small-lamp", 74, 0)]
                + row_of_machines(4) + row_of_machines(4, "n", 60))
        # two power nets (M26), so the cover does not join the rows across the gap (Q6)
        lay = powered(rows, ids={k: k[0] for k, *_ in rows})
        own = place_wires(self.d, lay, catalog=CAT).layout
        rode = place_wires(self.d, lay, ride=True, catalog=CAT)
        self.assertEqual(rode.findings, ())
        n_own = sum(k.startswith("=s/") for k in own.entities)
        n_rode = sum(k.startswith("=s/") for k in rode.layout.entities)
        self.assertGreater(n_rode, 0)
        self.assertLess(n_rode, n_own)
        self.assertEqual(len(joined(rode.layout, "s")), 1)
        self.assert_in_reach(rode.layout)
        self.assertEqual(check_power(rode.layout, catalog=CAT), check_power(lay, catalog=CAT))

    def test_Y6_the_wire_s_drivers_and_readers_are_as_written(self):
        """Y6: riding changes no end: the design's wire checks are the same, each end's connector
        is on the wire (``d.out`` stays the output), and the ends are one network."""
        lay = powered([("m/d", "decider-combinator", 0, 0), ("m/l", "small-lamp", 40, 0),
                       ("m/k", "small-lamp", 20, -2)] + row_of_machines())
        d = D(wire("s", "red", ["m/d.out"], ["m/l.circuit", "m/k"]))
        self.assertEqual(WI.checks(d.wires), ())
        w = place_wires(d, lay, ride=True, catalog=CAT).layout
        texts = {t for r in w.wires if r.net == "s" for t in (r.a, r.b)}
        self.assertTrue({"m/d.out", "m/l", "m/k"} <= texts, texts)
        self.assertEqual(len(joined(w, "s")), 1)

    def test_Y13_L4_the_rows_ride_in_the_text_and_the_blueprint(self):
        """Y13 L4: a red wire between two power poles is a ``w`` row of the layout's text and a
        red connector pair (1, 1) in the blueprint's wires, so the paste carries it."""
        w = place_wires(self.d, self.lay, ride=True, catalog=CAT).layout
        self.assertEqual(loads(dumps(w)).wires, w.wires)
        pp = [r for r in w.wires if r.net == "s" and r.a.startswith("+") and r.b.startswith("+")]
        self.assertTrue(pp)
        bp = BP.to_blueprint(w, CAT)
        ents = bp.get("blueprint", bp)["entities"]
        num = {e["tags"]["src"]: e["entity_number"] for e in ents if "tags" in e}
        links = {tuple(x) for x in bp.get("blueprint", bp)["wires"]}
        a, b = sorted((num[pp[0].a], num[pp[0].b]))
        self.assertIn((a, 1, b, 1), links)

    def test_Y18_misuse(self):
        """B18: a ride or a span naming no wire, or a span pole that is no power pole, is Misuse."""
        with self.assertRaises(Misuse):
            place_wires(self.d, self.lay, ride=["nope"], catalog=CAT)
        with self.assertRaises(Misuse):
            place_wires(self.d, self.lay, span={"s": ["m/a0"]}, catalog=CAT)
        with self.assertRaises(Misuse):
            power_poles(self.lay, network="m/a0", catalog=CAT)


class ThreeUses(unittest.TestCase):

    def test_Y18_a_global_signal_on_every_pole(self):
        """(a) A global signal: one red wire from a constant combinator to a lamp, placed to every
        power pole of the factory, so anything later wired to any pole reads it. The script::

            lay = merge(lay, place_poles(lay, ...).layout)
            lay = place_wires(d, lay, span={"g": power_poles(lay)}).layout

        Every power pole carries the wire, no wire-only pole, every segment within reach."""
        rows = [("m/c", "constant-combinator", -2, 0), ("m/l", "small-lamp", 30, 10)]
        rows += [(f"m/a{i}_{j}", "assembling-machine-1", 4 * i, 4 * j) for i in range(8)
                 for j in range(3)]
        lay = powered(rows)
        allp = power_poles(lay, catalog=CAT)
        d = D(wire("g", "red", ["m/c"], ["m/l"]))
        w = place_wires(d, lay, span={"g": allp}, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertEqual(poles_on(w.layout, "g"), set(allp))
        self.assertEqual([k for k in w.layout.entities if k.startswith("=")], [])
        self.assertEqual(len(joined(w.layout, "g")), 1)
        Ride.assert_in_reach(self, w.layout)
        # a tree: one segment fewer than the things it joins
        n = len({t for r in w.layout.wires if r.net == "g" for t in (r.a, r.b)})
        self.assertEqual(sum(r.net == "g" for r in w.layout.wires), n - 1)

    def test_Y18_a_signal_on_one_power_domain(self):
        """(b) Per power domain: two power nets side by side (M26 ids ``a`` and ``b``, each its
        own network, Q6), and a green wire on every pole of net ``a`` only. The script::

            lay = place_wires(d, lay, span={"da": power_poles(lay, power="a")}).layout

        (``power_poles(lay, network=<a pole>)`` names the same poles by one of them.)"""
        rows = row_of_machines(5) + row_of_machines(5, "n", 20)
        rows += [("m/c", "constant-combinator", 0, 0), ("m/l", "small-lamp", 16, 0)]
        ids = {k: ("a" if k.startswith("m/") else "b") for k, *_ in rows}
        lay = powered(rows, ids=ids)
        pa, pb = power_poles(lay, power="a", catalog=CAT), power_poles(lay, power="b",
                                                                        catalog=CAT)
        self.assertTrue(pa and pb)
        self.assertEqual(power_poles(lay, network=pa[0], catalog=CAT), pa)
        d = D(wire("da", "green", ["m/c"], ["m/l"]))
        w = place_wires(d, lay, span={"da": pa}, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertEqual(poles_on(w.layout, "da"), set(pa))
        self.assertEqual(check_power(w.layout, ids=ids, catalog=CAT),
                         check_power(lay, ids=ids, catalog=CAT))

    def test_Y18_a_signal_on_the_poles_of_one_module(self):
        """(c) Per module: two instances ``m1`` and ``m2`` under one cover, and a red wire on the
        poles that serve ``m1`` (their supply area holds a cell of an entity of ``m1``, Q4). The
        script::

            lay = place_wires(d, lay, span={"m1/bus": power_poles(lay, serving="m1")}).layout

        Every pole serving m1 carries it; a pole serving only m2 does not (the m1 poles join)."""
        rows = row_of_machines(5, "m1") + row_of_machines(5, "m2", 24)
        rows += [("m1/c", "constant-combinator", 0, 0), ("m1/l", "small-lamp", 16, 0)]
        lay = powered(rows)
        p1 = power_poles(lay, serving="m1", catalog=CAT)
        p2 = power_poles(lay, serving="m2", catalog=CAT)
        only2 = set(p2) - set(p1)
        self.assertTrue(p1 and only2)
        d = D(wire("m1/bus", "red", ["m1/c"], ["m1/l"]))
        w = place_wires(d, lay, span={"m1/bus": p1}, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertTrue(set(p1) <= poles_on(w.layout, "m1/bus"))
        self.assertEqual(poles_on(w.layout, "m1/bus") & only2, set())


class OneColourOneNetwork(unittest.TestCase):

    def setUp(self):
        rows = row_of_machines() + [("m/c", "constant-combinator", 0, 0),
                                    ("m/l", "small-lamp", 40, 0),
                                    ("m/c2", "constant-combinator", 0, -2),
                                    ("m/l2", "small-lamp", 40, -2)]
        self.lay = powered(rows)

    def test_Y3_a_second_red_wire_keeps_off_the_first_s_poles(self):
        """Y3 Y7: two red wires that would ride the same row of poles: the second keeps off every
        pole the first is on (it places poles of its own where it must), so no pole carries two
        red wires and no ``wire-merged`` finding is made."""
        d = D(wire("r1", "red", ["m/c"], ["m/l"]), wire("r2", "red", ["m/c2"], ["m/l2"]))
        w = place_wires(d, self.lay, ride=True, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertEqual(poles_on(w.layout, "r1") & poles_on(w.layout, "r2"), set())
        self.assertTrue(poles_on(w.layout, "r1"))
        self.assertEqual(len(joined(w.layout, "r2")), 1)

    def test_Y3_a_red_and_a_green_wire_share_the_poles(self):
        """Y3: a red and a green wire are two networks on one pole: both ride the same poles."""
        d = D(wire("r1", "red", ["m/c"], ["m/l"]), wire("g1", "green", ["m/c2"], ["m/l2"]))
        w = place_wires(d, self.lay, ride=True, catalog=CAT)
        self.assertEqual(w.findings, ())
        self.assertTrue(poles_on(w.layout, "r1") & poles_on(w.layout, "g1"))
        self.assertEqual([k for k in w.layout.entities if k.startswith("=")], [])

    def test_Y3_Y10_a_span_over_a_pole_of_another_red_wire_is_a_finding(self):
        """Y3 Y10: two red wires each spanning every pole: the first is placed, the second is a
        ``wire-pole-taken`` finding naming the first and is not placed."""
        allp = power_poles(self.lay, catalog=CAT)
        d = D(wire("r1", "red", ["m/c"], ["m/l"]), wire("r2", "red", ["m/c2"], ["m/l2"]))
        w = place_wires(d, self.lay, span={"r1": allp, "r2": allp}, catalog=CAT)
        self.assertEqual(w.placed, ("r1",))
        self.assertEqual(w.failed, ("r2",))
        self.assertEqual([f.code for f in w.findings], ["wire-pole-taken"])
        self.assertIn("r1", w.findings[0].msg)
        self.assertEqual(poles_on(w.layout, "r2"), set())

    def test_Y3_two_wires_of_one_colour_on_one_pole_are_a_finding(self):
        """Y3: ``merges`` reads any layout: two red wire nets with rows on one pole are one
        network in the game: ``wire-merged`` names both and the pole."""
        lay = layout(("p", "small-electric-pole", 0, 0), ("a", "constant-combinator", 2, 0),
                     ("b", "small-lamp", -2, 0),
                     wires=[WireRec("x", "red", "a", "p"), WireRec("y", "red", "b", "p")])
        got = merges(lay)
        self.assertEqual([f.code for f in got], ["wire-merged"])
        self.assertIn("p", got[0].msg)
        self.assertIn("x", got[0].msg)
        lay2 = lay._replace(wires=(WireRec("x", "red", "a", "p"), WireRec("y", "green", "b", "p")))
        self.assertEqual(merges(lay2), ())


if __name__ == "__main__":
    unittest.main()
