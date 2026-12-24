"""The ask table: nominal machine rates, the automatic ask, the asks step (SPEC parts 5 and 11).

P1's rules are checked on ``policy.automatic`` with nets built by hand; the step is checked on
small designs written inline, where figures pass through ports at which nets meet.
"""
import os
import tempfile
import unittest

from fk.asks import AskTable, asks
from fk.asks import nominal, policy
from fk.asks.table import JOINING, POLICY, PORT, WRITTEN
from fk.design import edit, elaborate
from fk.design import model as M
from fk.facts.catalog import Catalog
from fk.geom import Node
from fk.layout.record import Layout

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(src, params=None):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return elaborate(p, params, catalog=cat())


def net(*conns):
    """A net from (port, role, rate[, intermittent]) tuples."""
    return M.Net("n", connections=tuple(
        M.Connection(c[0], c[1], ("x",), c[2], c[3] if len(c) > 3 else False) for c in conns))


def own_of(n):
    return {c.port: c.rate for c in n.connections}


D, C = M.DRIVER, M.CONSUMER


class Automatic(unittest.TestCase):
    """P1: the automatic ask, on one net."""

    def test_P1_net_total_is_the_lesser_of_supply_and_need(self):
        """P1: a net's total is the lesser of what its drivers supply and what its consumers need."""
        n = net(("a", D, 4.0), ("b", D, 2.0), ("x", C, 1.0), ("y", C, 10.0))
        got = policy.automatic(n, own_of(n))
        self.assertEqual((got["supply"], got["need"], got["total"]), (6.0, 11.0, 6.0))
        n = net(("a", D, 9.0), ("x", C, 3.0))
        self.assertEqual(policy.automatic(n, own_of(n))["total"], 3.0)

    def test_P1_consumer_figure_is_the_lesser_of_its_need_and_the_supply(self):
        """P1: a consumer's figure is the lesser of its own need and the net's supply."""
        # P1 is for a connection with no stated rate: y's need of 10 is its machine's (own)
        n = net(("a", D, 4.0), ("b", D, 2.0), ("x", C, 1.0), ("y", C, None))
        f = policy.automatic(n, {"a": 4.0, "b": 2.0, "x": 1.0, "y": 10.0})["figures"]
        self.assertEqual(f["x"][0], 1.0)
        self.assertEqual(f["y"][0], 6.0)

    def test_A5_a_written_consumer_rate_is_not_cut_to_the_supply(self):
        """A5: rate= on a consumer is its figure, whatever the drivers supply."""
        n = net(("a", D, 4.0), ("b", D, 2.0), ("x", C, 1.0), ("y", C, 10.0))
        f = policy.automatic(n, own_of(n))["figures"]
        self.assertEqual(f["y"][0], 10.0)

    def test_P1_driver_figure_is_the_lesser_of_its_output_and_the_need(self):
        """P1: a driver's figure is the lesser of its own output and the net's need."""
        n = net(("a", D, 4.0), ("b", D, 2.0), ("x", C, 3.0))
        f = policy.automatic(n, own_of(n))["figures"]
        self.assertEqual((f["a"][0], f["b"][0]), (3.0, 2.0))

    def test_P1_no_fixed_split_between_consumers_or_drivers(self):
        """P1: there is no fixed split: two consumers needing 4 each on a supply of 5 are each owed 4."""
        n = net(("a", D, 5.0), ("x", C, 4.0), ("y", C, 4.0))
        got = policy.automatic(n, own_of(n))
        self.assertEqual((got["figures"]["x"][0], got["figures"]["y"][0]), (4.0, 4.0))
        self.assertEqual(got["total"], 5.0)
        n = net(("a", D, 4.0), ("b", D, 4.0), ("x", C, 5.0))
        f = policy.automatic(n, own_of(n))["figures"]
        self.assertEqual((f["a"][0], f["b"][0]), (4.0, 4.0))

    def test_P1_end_of_line_chest_is_owed_the_supply(self):
        """P1: a consumer with no need of its own, alone on its net, is owed the net's supply."""
        n = net(("a", D, 3.0), ("x", C, None))
        got = policy.automatic(n, own_of(n))
        self.assertEqual(got["figures"]["x"], (3.0, POLICY))
        self.assertEqual(got["total"], 3.0)

    def test_P1_source_with_no_rate_supplies_the_need(self):
        """P1: a source with no rate supplies the net's need."""
        n = net(("a", D, None), ("x", C, 2.0), ("y", C, 1.5))
        got = policy.automatic(n, own_of(n))
        self.assertEqual(got["figures"]["a"], (3.5, POLICY))
        self.assertIsNone(got["supply"])
        self.assertEqual(got["total"], 3.5)

    def test_A6_intermittent_connection_states_its_rate_and_is_left_out(self):
        """A6: an intermittent connection is owed its rate alone and left out of the total and the others' test."""
        n = net(("a", D, 5.0), ("x", C, 2.0), ("y", C, 4.0, True))
        got = policy.automatic(n, own_of(n))
        self.assertEqual(got["figures"]["y"], (4.0, WRITTEN))
        self.assertEqual((got["need"], got["total"]), (2.0, 2.0))
        # the driver supplies what the others need or the intermittent rate, whichever is more
        self.assertEqual(got["figures"]["a"][0], 4.0)

    def test_A9_unrated_consumer_beside_others_is_owed_joining_only(self):
        """A9: a consumer with no figure that shares its net with other consumers is owed joining only."""
        n = net(("a", D, 5.0), ("x", C, 2.0), ("y", C, None))
        got = policy.automatic(n, own_of(n))
        self.assertEqual(got["figures"]["y"], (0.0, JOINING))
        self.assertEqual(got["joining_only"], ("y",))
        self.assertEqual(got["total"], 2.0)


SRC = '''
import Chest, Assembler from "machines.fk"
s1 = Chest @(0, 0)
s2 = Chest @(0, 2)
k1 = Chest @(9, 0)
k2 = Chest @(9, 2)
module U box (0, 0) (3, 0) {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w) rate=3/s
  net n: i -> k.fill
}
module V box (0, 0) (3, 0) {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill rate=2/s
}
u = U @(0, 10)
v = V @(0, 14)
a = Assembler<recipe=iron-gear-wheel> @(20, 20)
net a: s1.take rate=4/s, s2.take rate=2/s -> k1.fill rate=1/s, k2.fill rate=10/s
net b: s1.take rate=3/s -> k1.fill
net c: s1.take -> k1.fill rate=2/s
net d: s1.take rate=5/s -> k1.fill rate=2/s, k2.fill
net e: s1.take rate=5/s -> k1.fill rate=2/s, k2.fill rate=4/s intermittent
net f: s1.take -> u.i rate=5/s
net h: s2.take -> v.i
net z: s1.take rate=5/s -> k1.fill rate=0/s
net g: a.take duty=0.5 -> k2.fill
net p: s2.take -> a.feed
'''

_T = []


def table():
    if not _T:
        d = compile(SRC)
        _T.append((d, asks(d, catalog=cat())))
    return _T[0]


def fig(t, n, port):
    return t.of(n, port).figure


class Step(unittest.TestCase):
    """A1-A9: the asks step on a design."""

    def test_A3_one_table_a_row_for_each_connection_and_a_total_for_each_net(self):
        """A3, A6: the table holds a figure for every connection and a total for every net."""
        d, t = table()
        self.assertIsInstance(t, AskTable)
        want = {(n.path, c.port) for n in d.nets.values() for c in n.connections}
        self.assertEqual({(r.net, r.port) for r in t.rows}, want)
        self.assertEqual(len(t.rows), len(want))
        self.assertEqual({n.net for n in t.nets}, set(d.nets))
        self.assertEqual(t.net("a").total, 6.0)
        self.assertEqual({r.port for r in t.rows_of("b")}, {"s1.take", "k1.fill"})
        self.assertIsNone(t.of("b", "k2.fill"))

    def test_A3_U4_the_table_is_a_function_of_the_design(self):
        """A3, U4: the table is computed from the design alone: twice gives the same table."""
        from fk.compile.content import key
        d, t = table()
        self.assertEqual(key(asks(d, catalog=cat())), key(t))

    def test_A1_figure_does_not_change_with_what_else_is_in_the_design(self):
        """A1: a figure is a requirement on capacity; another net beside it changes nothing."""
        d, t = table()
        d2 = edit.add_net(d, "more", ["k1.take"], ["s1.fill"])
        t2 = asks(d2, catalog=cat())
        for n in d.nets:
            self.assertEqual(t2.rows_of(n), t.rows_of(n), n)
            self.assertEqual(t2.net(n), t.net(n))

    def test_A5_rate_on_a_consumer_is_its_figure_and_on_a_driver_what_it_supplies(self):
        """A5, P1: rate= on a consumer is its figure; on a driver it is what that connection supplies."""
        _, t = table()
        self.assertEqual((fig(t, "a", "k1.fill"), fig(t, "a", "k2.fill")), (1.0, 10.0))
        self.assertEqual((fig(t, "a", "s1.take"), fig(t, "a", "s2.take")), (4.0, 2.0))
        self.assertEqual(t.of("a", "k1.fill").source, WRITTEN)
        self.assertEqual((fig(t, "b", "k1.fill"), fig(t, "c", "s1.take")), (3.0, 2.0))

    def test_A5_each_side_of_a_module_crossing_keeps_its_own_figure(self):
        """A5: where a net crosses into a module the port on each side has its own figure; none is reconciled."""
        _, t = table()
        self.assertEqual(fig(t, "f", "u.i"), 5.0)            # written on the connection outside
        self.assertEqual(fig(t, "u/n", "u.i"), 3.0)          # written on the port inside
        self.assertEqual(t.of("u/n", "u.i").source, PORT)
        self.assertEqual(fig(t, "u/n", "u/k.fill"), 3.0)

    def test_A6_intermittent_connection_is_outside_the_total(self):
        """A6, M25: an intermittent connection is owed its rate alone and is outside the net's total."""
        _, t = table()
        row = t.of("e", "k2.fill")
        self.assertTrue(row.intermittent)
        self.assertEqual(row.figure, 4.0)
        self.assertEqual(t.net("e").total, 2.0)

    def test_A6_rate_zero_owes_joining_only(self):
        """A6: rate=0 means only joining is owed."""
        _, t = table()
        self.assertEqual(fig(t, "z", "k1.fill"), 0.0)
        self.assertEqual(t.net("z").total, 0.0)

    def test_A9_unrated_consumer_beside_others_is_reported_with_rate_advice(self):
        """A9: the report names the consumer that has no figure beside other consumers and advises rate=."""
        _, t = table()
        self.assertEqual(t.of("d", "k2.fill").figure, 0.0)
        self.assertEqual(t.of("d", "k2.fill").source, JOINING)
        f = [x for x in t.findings if x.code == "no-rate"]
        self.assertEqual([x.where for x in f], ["k2.fill"])
        self.assertIn("rate=", f[0].advice)
        self.assertIn("k2.fill", f[0].advice)
        self.assertTrue(f[0].warning)

    def test_A9_lone_unrated_consumer_is_not_reported(self):
        """A9, P1: a consumer with no figure alone on its net is owed the supply and not reported."""
        _, t = table()
        self.assertEqual(fig(t, "b", "k1.fill"), 3.0)
        self.assertNotIn("k1.fill", {x.where for x in t.findings if x.code == "no-rate"})

    def test_A2_M20_port_on_a_machine_asks_at_nominal_speed_times_duty(self):
        """A2, M20: a connection on a machine asks the machine's nominal rate of its items, times duty=."""
        _, t = table()
        self.assertAlmostEqual(fig(t, "g", "a.take"), 0.75)          # 1.5/s gears at duty 0.5
        self.assertEqual(t.of("g", "a.take").source, PORT)
        self.assertAlmostEqual(t.of("g", "a.take").own, 0.75)
        self.assertAlmostEqual(fig(t, "g", "k2.fill"), 0.75)         # the end chest: the supply
        self.assertAlmostEqual(fig(t, "p", "a.feed"), 3.0)
        self.assertAlmostEqual(fig(t, "p", "s2.take"), 3.0)          # the unrated source: the need

    def test_T2_a_scripts_own_policy_replaces_the_default_and_nothing_else(self):
        """T2: a script's policy replaces the automatic ask; the rows, roles and items stay."""
        d, t = table()

        def flat(n, own):
            return {"total": 99.0, "supply": None, "need": None,
                    "figures": {c.port: (7.0, POLICY) for c in n.connections}}
        t2 = asks(d, policy=flat, catalog=cat())
        self.assertEqual([(r.net, r.port, r.role, r.items) for r in t2.rows],
                         [(r.net, r.port, r.role, r.items) for r in t.rows])
        self.assertTrue(all(r.figure == 7.0 for r in t2.rows))
        self.assertTrue(all(n.total == 99.0 for n in t2.nets))
        self.assertEqual(asks(d, catalog=cat()).rows, t.rows)


class PassThrough(unittest.TestCase):
    """P1 at joined ports: a port where nets meet passes on what stands behind it."""

    def test_P1_consumer_port_passes_on_the_need_of_the_net_it_drives(self):
        """P1: a module port consumed outside has the need of the net it drives inside; the source supplies it."""
        _, t = table()
        self.assertEqual(fig(t, "h", "v.i"), 2.0)
        self.assertEqual(fig(t, "h", "s2.take"), 2.0)
        self.assertEqual(fig(t, "v/n", "v.i"), 2.0)

    def test_P1_stack_whose_product_leaves_by_its_last_cell_every_take_and_mate_has_a_figure(self):
        """P1: in a Stack whose product leaves by its last cell, each take and each mate has its figure."""
        d = compile('''
import Assembler, Chest from "machines.fk"
module GCell box (-1, -1) (1, 2) {
  a = Assembler<recipe=iron-gear-wheel> @(0, 0)
  port g_in: in iron-gear-wheel @(-1, 2, w)
  port g_out: out iron-gear-wheel @(1, 2, e)
  net g: g_in, a.take -> g_out
}
s = Stack<cell=GCell, n=3> @(20, 0)
k = Chest @(40, 2)
net out: s[-1].g_out -> k.fill
''')
        t = asks(d, catalog=cat())
        for k in range(3):
            self.assertAlmostEqual(fig(t, f"s/{k}/g", f"s/{k}/a.take"), 1.5)
            self.assertAlmostEqual(fig(t, f"s/{k}/g", f"s/{k}.g_out"), 1.5 * (k + 1))
        self.assertAlmostEqual(fig(t, "s/mate0.0", "s/1.g_in"), 1.5)
        self.assertAlmostEqual(fig(t, "s/mate0.1", "s/2.g_in"), 3.0)
        self.assertAlmostEqual(fig(t, "out", "k.fill"), 4.5)
        self.assertAlmostEqual(t.net("out").total, 4.5)

    def test_P1_stack_fed_by_its_first_cell_passes_need_upstream(self):
        """P1: a Stack fed through its first cell asks of its source what every cell's machine needs."""
        d = compile('''
import Assembler, Chest from "machines.fk"
module Cell box (-1, -1) (1, 2) {
  a = Assembler<recipe=iron-gear-wheel> @(0, 0)
  port i: in iron-plate @(-1, 2, w)
  port o: out iron-plate @(1, 2, e)
  net feed: i -> o, a.feed
}
s = Stack<cell=Cell, n=3> @(10, 0)
src = Chest @(0, 2)
net plates: src.take -> s[0].i
''')
        t = asks(d, catalog=cat())
        self.assertAlmostEqual(fig(t, "plates", "src.take"), 9.0)
        self.assertAlmostEqual(fig(t, "s/mate0.0", "s/1.i"), 6.0)
        self.assertAlmostEqual(fig(t, "s/mate0.1", "s/2.i"), 3.0)

    def test_P1_module_port_nothing_outside_feeds_brings_nothing(self):
        """P1 (NOTES): a module's own edge port that nothing outside feeds brings 0 to the net inside."""
        d = compile('''
import Chest from "machines.fk"
module V box (0, 0) (3, 0) {
  k = Chest @(3, 0)
  port i: in iron-plate @(0, 0, w)
  net n: i -> k.fill rate=2/s
}
v = V @(0, 14)
''')
        t = asks(d, catalog=cat())
        self.assertEqual(fig(t, "v/n", "v.i"), 0.0)
        self.assertEqual(t.net("v/n").total, 0.0)


class Nominal(unittest.TestCase):
    """A2, Q4, M20: what a machine needs and makes at nominal speed."""

    def setUp(self):
        self.lay = Layout(name="t", node=Node("t"))

    def rates(self, name, attrs, extra=(), duty=None):
        e = self.lay.entity("m", name, 0, 0, None, attrs)
        return nominal.machine_rates(self.lay.with_entities(add=[e, *extra]), e, cat(), duty)

    def test_A2_full_speed_of_the_recipe(self):
        """A2: an assembling-machine-2 on gears takes 3 plates/s and makes 1.5 gears/s."""
        r = self.rates("assembling-machine-2", {"recipe": "iron-gear-wheel"})
        self.assertAlmostEqual(r["iron-plate"], -3.0)
        self.assertAlmostEqual(r["iron-gear-wheel"], 1.5)

    def test_A2_times_duty(self):
        """A2: the nominal rate times duty= where the player wrote one."""
        r = self.rates("assembling-machine-2", {"recipe": "iron-gear-wheel"}, duty=0.5)
        self.assertAlmostEqual(r["iron-gear-wheel"], 0.75)
        self.assertAlmostEqual(r["iron-plate"], -1.5)

    def test_A2_modules_change_speed_and_productivity(self):
        """A2: speed modules raise both sides; productivity modules slow the machine and add to what it makes."""
        r = self.rates("assembling-machine-2",
                       {"recipe": "iron-gear-wheel", "modules": "speed-module|speed-module"})
        self.assertAlmostEqual(r["iron-gear-wheel"], 1.5 * 1.4)
        p = self.rates("assembling-machine-2", {"recipe": "iron-gear-wheel",
                                                "modules": "productivity-module|productivity-module"})
        self.assertAlmostEqual(p["iron-plate"], -3.0 * 0.9)
        self.assertAlmostEqual(p["iron-gear-wheel"], 1.5 * 0.9 * 1.08)

    def test_A2_modules_past_the_slots_count_for_nothing(self):
        """A2: a machine takes only as many modules as it has slots (assembling-machine-1 has none)."""
        r = self.rates("assembling-machine-1",
                       {"recipe": "iron-gear-wheel", "modules": "productivity-module"})
        self.assertAlmostEqual(r["iron-gear-wheel"], 1.0)

    def test_Q4_A2_beacons_share_their_modules_over_the_square_root_of_their_count(self):
        """Q4, A2: a machine in two beacons' areas gets the sum of their modules times the game's
        share for two (0.7071)."""
        e = self.lay.entity("m", "assembling-machine-2", 0, 0)
        b1 = self.lay.entity("b1", "beacon", 3, 0, None, {"modules": "speed-module|speed-module"})
        b2 = self.lay.entity("b2", "beacon", -3, 0, None, {"modules": "speed-module|speed-module"})
        far = self.lay.entity("b3", "beacon", 30, 0, None, {"modules": "speed-module|speed-module"})
        one = nominal.beacon_effect(self.lay.with_entities(add=[e, b1]), e, cat())
        two = nominal.beacon_effect(self.lay.with_entities(add=[e, b1, b2]), e, cat())
        self.assertAlmostEqual(one["speed"], 0.6)                    # 2 x 0.2 x 1.5 effectivity
        self.assertAlmostEqual(two["speed"], 1.2 * 0.7071)
        self.assertEqual(nominal.beacon_effect(self.lay.with_entities(add=[e, far]), e, cat()), {})
        r = self.rates("assembling-machine-2", {"recipe": "iron-gear-wheel"}, extra=[b1])
        self.assertAlmostEqual(r["iron-gear-wheel"], 1.5 * 1.6)

    def test_A2_stone_furnace_on_coal_burns_0_0225_per_second(self):
        """A2: a stone furnace on coal burns 90 kW over 4 MJ: 0.0225 coal/s, beside 0.3125 ore/s."""
        r = self.rates("stone-furnace", {"recipe": "iron-plate", "fuel": "coal"})
        self.assertAlmostEqual(r["coal"], -0.0225)
        self.assertAlmostEqual(r["iron-ore"], -0.3125)
        self.assertAlmostEqual(r["iron-plate"], 0.3125)

    def test_A2_a_fuel_of_the_wrong_kind_raises(self):
        """A2: a fuel of a category the burner does not take, or a thing that is no fuel, raises; never a silent zero."""
        for fuel in ("uranium-fuel-cell", "iron-plate"):
            with self.subTest(fuel=fuel), self.assertRaises(ValueError) as cm:
                self.rates("stone-furnace", {"recipe": "iron-plate", "fuel": fuel})
            self.assertIn(fuel, str(cm.exception))

    def test_A2_mining_drill_mines_its_resource(self):
        """A2: an electric drill on iron ore mines 0.5/s at its speed."""
        self.assertAlmostEqual(self.rates("electric-mining-drill", {"resource": "iron-ore"})["iron-ore"], 0.5)

    def test_A2_things_with_no_rate(self):
        """A2: a chest is no machine and a crafter with no recipe has no rate."""
        self.assertFalse(nominal.is_machine("iron-chest", cat()))
        self.assertTrue(nominal.is_machine("assembling-machine-1", cat()))
        self.assertEqual(self.rates("iron-chest", {}), {})
        self.assertEqual(self.rates("assembling-machine-2", {}), {})

    def test_M20_port_rate_is_the_machines_rate_of_the_ports_items(self):
        """M20: a port on a machine carries the machine's rate of its items; a port on none has no rate."""
        d, _ = table()
        self.assertAlmostEqual(nominal.port_rate(d, d.ports["a.take"], cat()), 1.5)
        self.assertAlmostEqual(nominal.port_rate(d, d.ports["a.feed"], cat()), 3.0)
        self.assertIsNone(nominal.port_rate(d, d.ports["k1.fill"], cat()))


if __name__ == "__main__":
    unittest.main()
