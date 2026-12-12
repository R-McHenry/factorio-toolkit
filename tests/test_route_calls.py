"""SPEC B9: the router is called for a whole build, for one unit and for one net, the same way.

``steps.route`` (a whole factory), ``steps.route_unit`` and ``steps.route_net`` are one function
with ``only`` set: a call for one unit or one net routes those nets on the layout as it stands
and leaves every other net with nothing laid as it is. A whole build's routes are the unit calls
in ``route.unit_order``, each on the layout the one before returned. The table the router sizes
to is an argument (SPEC A3)."""
import dataclasses
import os
import unittest

from fkcore import expand, route, steps
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")

#: examples of sealed units: stack cells with pipes and twins, rows of cells, nested modules
#: (chosen at 0.1 to 0.5 s a whole route); power-shed: sealed units inside sealed units
UNITS = ("plastic-cell", "furnace-column", "beacon-cells", "library-lines", "blue6",
         "power-shed")


def placed(name):
    flat = elaborate_file(os.path.join(EX, name + ".fk"), CAT)
    return flat, expand.expand_factory(flat, CAT)[0]


def entities(lay):
    return sorted((e.key, e.name, lay.xy(e), lay.dir(e), e.owner, repr(sorted(e.attrs.items())))
                  for e in lay.entities.values())


def carriers(lay, net):
    return [e for e in lay.entities.values() if e.owner == "~" + net]


class UnitCalls(unittest.TestCase):
    def test_a_whole_route_is_its_units_routed_in_turn(self):
        """SPEC B9, U1: each example routed whole, and unit by unit (``route_unit`` for each
        unit of ``unit_order``, on the layout the call before returned), gives the same
        entities and the same failures. A unit the whole route laid as a twin of another is
        searched on its own by the unit calls, so a twin's routes are the routes its own
        search lays (U1: plastic-cell's line/2 took line/1's pipes where its own search lays
        others, until the fluid carriers at a unit's edge were part of its key)."""
        for name in UNITS:
            with self.subTest(name):
                flat, lay = placed(name)
                whole = steps.route(flat, lay, CAT)
                table = steps.asks(flat, CAT)
                cur, failed, order = lay, {}, route.unit_order(flat, lay)
                self.assertGreater(len(order), 1)
                done = {}
                for u in order:
                    r = steps.route_unit(flat, cur, CAT, u, asks=table, units=done)
                    cur = r.layout
                    failed.update(r.failed)
                    done.update(r.compiled)
                self.assertEqual(entities(whole.layout), entities(cur))
                self.assertEqual(whole.failed, failed)
                # SPEC B9, U2: each unit keys and settles its hull as the whole route did it,
                # its children's keys and hulls handed in (``units``), sealed units inside
                # sealed units (power-shed) included
                self.assertEqual({u: c["key"] for u, c in whole.compiled.items()},
                                 {u: done[u]["key"] for u in whole.compiled})
                self.assertEqual({u: c.get("hull") for u, c in whole.compiled.items()},
                                 {u: done[u].get("hull") for u in whole.compiled})

    def test_a_unit_call_leaves_the_other_units_nets(self):
        """SPEC B9: a call for one unit lays that unit's nets only; the others are in ``left``
        with a ``left`` line each, and none of them is a failure."""
        flat, lay = placed("furnace-column")
        u = route.unit_order(flat, lay)[0]
        r = steps.route_unit(flat, lay, CAT, u)
        laid = [n for n in r.routed if n not in r.passthrough]
        self.assertTrue(laid)
        self.assertTrue(all(n.startswith(u + "/") for n in laid), laid)
        self.assertTrue(r.left)
        self.assertFalse(set(r.left) & (set(r.routed) | set(r.failed)))
        for n in r.left:
            self.assertEqual(carriers(r.layout, n), [])
            self.assertTrue(any(ln.startswith("left ") and f" {n}:" in ln for ln in r.lines), n)
        self.assertEqual(r.failed, {})
        # a unit with a net left is not compiled: its key is the whole unit's
        self.assertTrue(all(c["from"] in ("routed", None) for c in r.compiled.values()))


class TwinsAreTheirOwnSearch(unittest.TestCase):
    # 12-12: ribbon-bus's four SmeltColumns key alike (``route.unit_parts``), so the whole route
    # lays cols/1..3 as twins of cols/0. cols/3's ore_out port is idle (nothing outside takes
    # from it; the ask table says ``idle``, owed connection only) where cols/0..2's are owed a
    # rate, and the search of cols/3 alone lays its net ``o`` differently (a belt and a hand
    # where the twin has a splitter's branch). The key leaves the figures at a unit's ports
    # out on purpose (``route._asks_part``: twins fed unevenly stay twins); whether a port is
    # owed a rate at all is an input of the search, and the key names a unit's idle ports
    def test_a_unit_laid_as_a_twin_is_laid_as_its_own_search_lays_it(self):
        """SPEC U1, B9: ribbon-bus routed whole, and unit by unit (each unit searched on its
        own), gives the same entities. cols/1 and cols/2, fed less than cols/0 but owed a rate
        at every port, are still its twins; cols/3 is not."""
        flat, lay = placed("ribbon-bus")
        whole = steps.route(flat, lay, CAT)
        self.assertEqual(whole.compiled["cols/1"]["from"], "twin cols/0")
        self.assertEqual(whole.compiled["cols/2"]["from"], "twin cols/0")
        self.assertNotEqual(whole.compiled["cols/3"]["key"], whole.compiled["cols/0"]["key"])
        flat, lay = placed("ribbon-bus")
        table = steps.asks(flat, CAT)
        cur = lay
        for u in route.unit_order(flat, lay):
            cur = steps.route_unit(flat, cur, CAT, u, asks=table).layout
        self.assertEqual(entities(whole.layout), entities(cur))


class NetCalls(unittest.TestCase):
    def test_one_net_is_routed_and_the_rest_left(self):
        """SPEC B9: ``route_net`` lays the one net on the ground as it stands; then the rest of
        the factory routes around it, and it stands as it was laid."""
        flat, lay = placed("gears")
        nets = sorted(n for n in flat.nets)
        whole = steps.route(flat, lay, CAT)
        net = next(n for n in whole.routed if carriers(whole.layout, n))
        one = steps.route_net(flat, lay, CAT, net)
        self.assertEqual(one.routed, [net])
        self.assertEqual(one.failed, {})
        self.assertEqual(sorted(one.left), sorted(n for n in nets if n != net
                                                   and n not in one.routed))
        mine = entities(one.layout)
        self.assertTrue(carriers(one.layout, net))
        rest = steps.route(flat, one.layout, CAT)
        self.assertEqual(rest.failed, {})
        self.assertIn(net, rest.kept)
        self.assertEqual([e for e in entities(rest.layout) if e[5] == "~" + net],
                         [e for e in mine if e[5] == "~" + net])

    def test_a_net_named_that_is_no_net_routes_nothing(self):
        flat, lay = placed("gears")
        r = steps.route_net(flat, lay, CAT, "no-such-net")
        self.assertEqual([n for n in r.routed if carriers(r.layout, n)], [])
        self.assertEqual(r.failed, {})


class AsksArgument(unittest.TestCase):
    def test_the_router_sizes_to_the_table_it_is_given(self):
        """SPEC A3: the route step's ask table is an argument. Given the table ``asks`` makes,
        the route is the one a call without it lays; given a table with one consumer's figure
        changed, the sizing it routed with has that figure."""
        flat, lay = placed("gears")
        table = steps.asks(flat, CAT)
        plain = steps.route(flat, lay, CAT)
        given = steps.route(flat, lay, CAT, asks=table)
        self.assertEqual(entities(plain.layout), entities(given.layout))
        self.assertEqual(given.sizing["need"], steps.need_of(table))
        row = next(r for r in table.rows if r.role == "consumer" and r.rate)
        rows = [dataclasses.replace(r, rate=r.rate / 2) if r is row else r for r in table.rows]
        other = steps.AskTable(rows, table.nets, table.basis)
        halved = steps.route(flat, lay, CAT, asks=other)
        self.assertAlmostEqual(halved.sizing["need"][(row.net, row.connection, "in")], row.rate / 2)


if __name__ == "__main__":
    unittest.main()
