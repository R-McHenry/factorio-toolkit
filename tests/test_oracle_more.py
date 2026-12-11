"""fkcore.oracle in a real game, beyond the core contract (tests/test_oracle.py): fluids, pair and
multi-item ports, pipe ends, modules, hands, settling. Skipped without the laptop's Factorio.

    python -m unittest tests.test_oracle_more -v

One oracle is shared by every layout here; the hands test starts its own two (a force's bonuses
are the oracle's).
"""
import math
import unittest

from fkcore import oracle
from tests.test_oracle import (HAVE_GAME, LUBET, MULTIT, PAIRT, PRODT, belt_line, gear_cell,
                               inserter_line, sealed_build, two_arms)


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class More(unittest.TestCase):
    """One shared oracle; each layout on its own spot."""

    @classmethod
    def setUpClass(cls):
        cls.o = oracle.Oracle(name="more").__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.o.__exit__(None, None, None)

    def test_fast_belt_carries_30(self):
        """The same on a fast belt: 30/s."""
        o = self.o
        p = o.place(belt_line(name="fast-transport-belt"), at=(0, 128))
        o.supply(p, "~iron/b0.in", item="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        got = {r.connection: r.got for r in rows}
        self.assertEqual(got["~iron/b9.out"], 30.0)

    def test_machine_end_two_products(self):
        """products_finished counts crafts, not items: copper cable (1 plate -> 2 cables) on an
        assembler 1 (speed 0.5) reads 2 cables/s from 1 plate/s."""
        o = self.o
        p = o.place(gear_cell("copper-cable", "assembling-machine-1", "copper-plate"),
                    at=(0, 384))
        o.feed(p)
        rows = o.measure(p, 3600, warm=600)
        got = {(r.connection, r.item): r.got for r in rows}
        one = 1 / 60
        self.assertAlmostEqual(got[("cell/m0", "copper-plate")], 1.0, delta=one)
        self.assertAlmostEqual(got[("cell/m0", "copper-cable")], 2.0, delta=2 * one)
        both = got[("dst/c0", "copper-cable")] + got[("dst/c1", "copper-cable")]
        self.assertAlmostEqual(both, 2.0, delta=3 * one)

    def test_fluid_ports(self):
        """Fluid ports: a pipe and a storage tank stand outside each port and the fluid segment
        is counted. LubeT's chemical plant makes 10 lubricant/s from 10 heavy oil/s: a rate of 8
        at lout gets 8, take-all 10, metered supply of 5 gives 5 through, intermittent lout
        proves connection with one unit's room a window."""
        o = self.o
        flat, lay = sealed_build("lubet", LUBET)
        p = o.place(lay, at=(192, 0), flat=flat)
        self.assertEqual({k: (e.kind, e.role) for k, e in p.connections.items() if e.open},
                         {"lubet/hin": ("fluid", "driver"), "lubet/lout": ("fluid", "consumer")})
        o.feed(p, asks={"lubet/lout": 8})
        rows = o.measure(p, 3600, warm=1800)
        got = {r.connection: r.got for r in rows}
        print("\n" + rows.table())
        self.assertAlmostEqual(got["lubet/lout"], 8.0, delta=0.05)
        o.sink(p, "lubet/lout", cap=math.inf)
        got = {r.connection: r.got for r in o.measure(p, 3600, warm=600)}
        self.assertEqual((got["lubet/hin"], got["lubet/lout"]), (10.0, 10.0))
        o.supply(p, "lubet/hin", rate=5)
        got = {r.connection: r.got for r in o.measure(p, 3600, warm=600)}
        self.assertEqual((got["lubet/hin"], got["lubet/lout"]), (5.0, 5.0))
        o.sink(p, "lubet/lout", intermittent=True)
        lout = [r for r in o.measure(p, 3600, warm=600) if r.connection == "lubet/lout"][0]
        self.assertEqual((lout.asked, lout.connected, lout.intermittent), (None, True, True))
        self.assertLessEqual(lout.got, 1 / 60 + 1e-9)

    def test_settle(self):
        """warm="settle": windows back to back until the mean of the last ``settle_n`` agrees
        with the mean of the ``settle_n`` before within 1% (or one item). A 40-tile belt line
        from empty (21 s for an item to cross at 1.875 tiles/s): the first 10 s windows see
        nothing or part of the flow; window against window (``settle_n=1``) 2.1.26 settles at
        the fifth window, with the default three after nine (the last three against the three
        before), at 15/s."""
        o = self.o
        p = o.place(belt_line(n=40), at=(256, 0))
        o.supply(p, "~iron/b0.in", item="iron-plate")
        o.sink(p, "~iron/b39.out", cap=math.inf)
        m = o.measure(p, 600, warm="settle", settle_n=1)
        self.assertEqual((m.settled, m.windows), (True, 5))
        self.assertEqual([r.got for r in m if r.connection == "~iron/b39.out"], [15.0])
        q = o.place(belt_line(n=40), at=(256, 8))
        o.supply(q, "~iron/b0.in", item="iron-plate")
        o.sink(q, "~iron/b39.out", cap=math.inf)
        m = o.measure(q, 600, warm="settle")
        self.assertEqual((m.settled, m.windows, m.ticks), (True, 9, 1800))
        self.assertEqual([r.got for r in m if r.connection == "~iron/b39.out"], [15.0])
        m = o.measure(p, 600, warm="settle", settle_max=600)
        self.assertEqual((m.windows, m.settled), (1, False))

    def test_settle_ignores_machine_rows(self):
        """A machine's own rows (crafts a window) step by whole crafts and never hold settling
        back: the gear cell (1.5 gears/s, 15 a 10 s window, so one craft is 7% of a window)
        settles on its chest rows."""
        o = self.o
        p = o.place(gear_cell(), at=(256, 32))
        o.feed(p)
        m = o.measure(p, 600, warm="settle", settle_max=12000)
        self.assertTrue(m.settled)
        self.assertLess(m.windows, 20)

    def test_feed_skips_ends_it_cannot_feed(self):
        """An end with no item to know is not fed and does not stop feed: a chest an arm picks
        from, with no item= and no request, is left ``open=False`` with a reason. asks rows may
        be dicts with a ``rate`` key, and None means intermittent at a consumer."""
        o = self.o
        lay = inserter_line("fast-inserter")
        del lay.entities["src/c0"].attrs["item"]
        p = o.place(lay, at=(256, 64))
        self.assertEqual(o.feed(p), {})
        src = p.connections["src/c0"]
        self.assertEqual((src.open, src.why[:15]), (False, "no item known t"))
        q = o.place(two_arms(), at=(256, 72))
        for tail in ("~a/b0_0.in", "~a/b4_0.in"):
            o.supply(q, tail, item="iron-plate")
        modes = o.feed(q, asks={"dst/c0": {"rate": None}})
        self.assertEqual(modes["dst/c0"], "intermittent")
        r = o.place(two_arms(), at=(256, 84))
        for tail in ("~a/b0_0.in", "~a/b4_0.in"):
            o.supply(r, tail, item="iron-plate")
        self.assertEqual(o.feed(r, asks={"dst/c0": {"rate": 6}})["dst/c0"], "cap 6/s")

    def test_pair_port(self):
        """A pair port (an item per lane): a lane end each (``pairt/pin.left``, ``.right``), a
        chest and loader side-loading the port's belt; rows under ``pairt/pin`` per item. The
        circuit assembler takes plates and cables 1:3 (0.650 and 1.900 a second here: the
        cable lane keeps the arm busy)."""
        o = self.o
        flat, lay = sealed_build("pairt", PAIRT)
        p = o.place(lay, at=(320, 0), flat=flat)
        self.assertEqual(p.groups, {"pairt/pin": ["pairt/pin.left", "pairt/pin.right"]})
        o.feed(p, asks={"pairt/cout": 10})
        rows = o.measure(p, 3600, warm="settle")
        got = {(r.connection, r.item): r.got for r in rows}
        plates, cables = got[("pairt/pin", "iron-plate")], got[("pairt/pin", "copper-cable")]
        self.assertGreater(plates, 0.3)
        self.assertAlmostEqual(cables / plates, 3.0, delta=0.15)

    def test_multi_item_port(self):
        """Two items on one lane: free supply fills the lane with whichever item the loader
        takes first (the cell stops); metered per item from asks[(end, item)], 0.5 plates and
        1.5 cables a second go through and make 0.5 circuits a second."""
        o = self.o
        flat, lay = sealed_build("multit", MULTIT)
        p = o.place(lay, at=(320, 32), flat=flat)
        asks = {"multit/cout": 10, ("multit/pin", "iron-plate"): 0.5,    # scan: a rate
                ("multit/pin", "copper-cable"): 1.5}
        self.assertEqual(o.feed(p, asks=asks)["multit/pin"], "meter 2/s")
        rows = o.measure(p, 3600, asks=asks, warm="settle")
        got = {(r.connection, r.item): r.got for r in rows}
        self.assertEqual((got[("multit/pin", "iron-plate")], got[("multit/pin", "copper-cable")],
                          got[("multit/cout", "electronic-circuit")]),
                         (0.5, 1.5, 0.5))    # scan: rates

    def test_pipe_ends_and_pipe_fed_machine(self):
        """Without the Flat: a pipe joined on one side only ends on the other (``<key>.<side>``),
        and a machine joined to pipes is a holder end by its fluid boxes (input: consumer,
        output: driver). LubeT's pipe ends are found, named and fed (a loose pipe end is no end
        of the contract: feed leaves it), its plant measured: 8/s through at a rate of 8. With
        the Flat the out port's pipe end is the port (``p.alias``)."""
        o = self.o
        flat, lay = sealed_build("lubet", LUBET)
        p = o.place(lay, at=(384, 0))
        self.assertEqual(p.connections["lubet/c/m0"].roles, {"driver", "consumer"})
        loose = {k: e.role for k, e in p.connections.items() if e.kind == "fluid" and e.feedable}
        self.assertEqual(loose, {"~lubet/h/p4.s": "driver", "~lubet/l/p0.e": "consumer"})
        self.assertEqual(o.feed(p), {})
        o.supply(p, "~lubet/h/p4.s")
        o.sink(p, "~lubet/l/p0.e", cap=8)
        rows = o.measure(p, 3600, warm="settle")
        got = {(r.connection, r.item): r.got for r in rows}
        self.assertAlmostEqual(got[("~lubet/l/p0.e", "lubricant")], 8.0, places=4)
        self.assertAlmostEqual(got[("lubet/c/m0", "lubricant")], 8.0, places=4)
        q = o.place(lay, at=(384, 64), flat=flat)
        self.assertEqual(q.alias.get("~lubet/l/p0.e"), "lubet/lout")

    def test_modules_and_beacons_are_put_in(self):
        """The paste's module requests are put in (no robots here): 4 productivity modules in an
        assembler 3, 2 speed modules in its beacon; the machine's rows count the productivity:
        products from products_finished (every set, bonus too), ingredients from the cycles."""
        flat, lay = sealed_build("prodt", PRODT)
        o = self.o
        p = o.place(lay, at=(448, 0), flat=flat)
        m = o.inspect(p, "prodt/a/m0")
        self.assertEqual(m["modules"], {"productivity-module-3": 4})
        self.assertAlmostEqual(m["productivity_bonus"], 0.4)
        self.assertEqual(o.inspect(p, "prodt/b/m0")["modules"], {"speed-module-3": 2})
        o.feed(p, asks={"prodt/gout": 10})
        rows = o.measure(p, 3600, warm="settle")
        print("\n" + rows.table())
        got = {(r.connection, r.item): r.got for r in rows}
        plates, gears = got[("prodt/a/m0", "iron-plate")], got[("prodt/a/m0", "iron-gear-wheel")]
        self.assertAlmostEqual(gears / (plates / 2), 1.4, delta=0.02)    # scan: a rate
        self.assertAlmostEqual(plates, got[("prodt/pin", "iron-plate")], delta=0.05)
        self.assertAlmostEqual(gears, got[("prodt/gout", "iron-gear-wheel")], delta=0.05)


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class Hands(unittest.TestCase):
    def onto_belt(self, **kw):
        """{inserter: (belt-out rate, Measurement.hands)} for a bulk and a stack inserter."""
        out = {}
        with oracle.Oracle(name="hands", **kw) as o:
            for k, ins in enumerate(("bulk-inserter", "stack-inserter")):
                p = o.place(inserter_line(ins), at=(0, 8 * k))
                o.feed(p)
                o.sink(p, "~iron/b9.out", cap=math.inf)
                rows = o.measure(p, 3600, warm=600)
                out[ins] = ([r.got for r in rows if r.connection == "~iron/b9.out"][0], rows.hands)
        return out

    def test_set_hands_measure_as_research(self):
        """Hands set directly on the force (``hands=``, ``belt_stack=``) measure the same as the
        research that gives them (2.1.26: all research gives hand 4, bulk 12, belt stack 4): a
        bulk inserter onto a yellow belt 6.917/s, a stack inserter 24/s (2.5 and 6.25 at hands
        1)."""
        researched = self.onto_belt(research="all")
        h = researched["bulk-inserter"][1]
        self.assertEqual(h, {"hand": 4, "bulk_hand": 12, "belt_stack": 4})
        direct = self.onto_belt(hands=(h["hand"], h["bulk_hand"]), belt_stack=h["belt_stack"])
        print(f"\nresearched {researched}\ndirect {direct}")
        self.assertEqual(researched, direct)


if __name__ == "__main__":
    unittest.main()
