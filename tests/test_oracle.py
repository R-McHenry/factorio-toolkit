"""fkcore.oracle in a real game (SPEC.md O1-O5). Needs the laptop's Factorio (FK_LAPTOP_FACTORIO,
default the Steam install); skipped without it.

    python -m unittest tests.test_oracle -v

Budget: about 30 s. One oracle is shared by the layout tests (boot is the cost, game time is
cheap); O1 and O4 start their own.
"""
import math
import os
import sys
import unittest

from fkcore import fkp, oracle
from fkcore.catalog import Catalog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

HAVE_GAME = os.path.isfile(oracle.EXE)
CAT = Catalog.load()


def belt_line(n=10, name="transport-belt"):
    """``n`` belts heading east on row 0, net iron: tail ``~iron/b0.in``, head ``~iron/b<n-1>.out``."""
    lay = fkp.Layout(level="factory", name=f"line-{name}", size=(n, 1))
    for i in range(n):
        lay.add(fkp.Entity(key=f"~iron/b{i}", name=name, x=i + 0.5, y=0.5, dir=4,
                           attrs={"net": "iron"}))
    return lay


def gear_cell(recipe="iron-gear-wheel", machine="assembling-machine-2", item="iron-plate",
              out_rate="4"):
    """A chest of plates -> two fast inserters -> an assembler -> two fast inserters -> a chest.
    The inserters face their pickup side (W: pick from the west, drop to the east)."""
    lay = fkp.Layout(level="factory", name=f"cell-{recipe}", size=(8, 3))
    lay.add(fkp.Entity("src/c0", "steel-chest", 0.5, 0.5, None, {"item": item}))
    lay.add(fkp.Entity("src/c1", "steel-chest", 0.5, 1.5, None, {"item": item}))
    lay.add(fkp.Entity("~in/i0", "fast-inserter", 1.5, 0.5, 12, {"net": "in"}))
    lay.add(fkp.Entity("~in/i1", "fast-inserter", 1.5, 1.5, 12, {"net": "in"}))
    lay.add(fkp.Entity("cell/m0", machine, 3.5, 1.5, 0, {"recipe": recipe}))
    lay.add(fkp.Entity("~out/i0", "fast-inserter", 5.5, 0.5, 12, {"net": "out"}))
    lay.add(fkp.Entity("~out/i1", "fast-inserter", 5.5, 1.5, 12, {"net": "out"}))
    lay.add(fkp.Entity("dst/c0", "steel-chest", 6.5, 0.5, None, {"rate": out_rate}))
    lay.add(fkp.Entity("dst/c1", "steel-chest", 6.5, 1.5, None, {"rate": out_rate}))
    return lay


GEART = """
module GearT size 8x6 {
  port pin  : in iron-plate @w2
  port gout : out iron-gear-wheel @e2
  a = Assembler<recipe=iron-gear-wheel> @(3, 1)
  net p: pin -> a
  net g: a -> gout
}
"""


LUBET = """
module LubeT size 10x8 {
  port hin  : in heavy-oil @w2
  port lout : out lubricant @e2
  c = ChemPlant<recipe=lubricant> @(3, 2)
  net h: hin -> c
  net l: c -> lout
}
"""

PAIRT = """
module PairT size 8x6 {
  port pin  : in iron-plate | copper-cable @w2
  port cout : out electronic-circuit @e2
  a = Assembler<recipe=electronic-circuit> @(3, 1)
  net p: pin -> a
  net c: a -> cout
}
"""
MULTIT = """
module MultiT size 8x6 {
  port pin  : in iron-plate, copper-cable @w2
  port cout : out electronic-circuit @e2
  a = Assembler<recipe=electronic-circuit> @(3, 1)
  net p: pin -> a
  net c: a -> cout
}
"""

def sealed_gear():
    """GearT built alone (fkcore.alone, offline): (flat, layout) of its lab wrap."""
    return sealed_build("geart", GEART)


def sealed_build(name, text):
    """A file defining one sealed module, built alone (fkcore.alone, offline): (flat, layout)."""
    import shutil
    import tempfile
    from fkcore import alone, flow
    run = tempfile.mkdtemp(prefix=f"fk-oracle-{name}-")
    try:
        game = os.path.join(run, "game")
        os.makedirs(game)
        with open(os.path.join(game, f"{name}.fk"), "w", encoding="utf-8") as fh:
            fh.write(text)
        ws, _plot = alone.prepare(game, name)
        script = os.path.join(ws, "lab.build.fkb")
        with open(script, encoding="utf-8") as fh:
            text = fh.read()
        with open(script, "w", encoding="utf-8") as fh:
            fh.write("\n".join(ln for ln in text.splitlines()
                               if not ln.startswith(("apply", "diff"))) + "\n")
        code, ctx = flow.run(script, echo=lambda _l: None)
        assert code == 0
        return ctx.flats[name], ctx.layouts[name]
    finally:
        shutil.rmtree(run, True)


def two_arms(ins="fast-inserter", rate="4"):
    """One chest between two belt lines heading east (net a, tails open), an inserter from each
    line into it; the chest's rate is ``rate``."""
    lay = fkp.Layout(level="factory", name="twoarms", size=(6, 5))
    for y in (0, 4):
        for i in range(6):
            lay.add(fkp.Entity(f"~a/b{y}_{i}", "transport-belt", i + 0.5, y + 0.5, 4,
                               {"net": "a"}))
    lay.add(fkp.Entity("dst/c0", "steel-chest", 3.5, 2.5, None, {"rate": rate}))
    lay.add(fkp.Entity("~a/i0", ins, 3.5, 1.5, 0, {"net": "a"}))
    lay.add(fkp.Entity("~a/i1", ins, 3.5, 3.5, 8, {"net": "a"}))
    return lay


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class O1StartStop(unittest.TestCase):
    def test_teardown_leaves_nothing(self):
        """O1: the game's folder is deleted and its process has exited when the block ends."""
        with oracle.Oracle(name="o1") as o:
            folder, proc = o.dir, o.proc
            self.assertTrue(os.path.isdir(folder))
            self.assertIsNone(proc.poll())
            self.assertEqual(o.version, "2.1.26" if "2.1.26" in o.game else o.version)
            print(f"\nO1: boot {o.boot_seconds:.1f} s, {o.game}, hands {o.hands}")
        self.assertIsNotNone(proc.poll(), "the game process outlived the oracle")
        self.assertFalse(os.path.exists(folder), "the oracle's folder outlived it")

    def test_error_inside_still_tears_down(self):
        """O1: an error inside the block still kills and deletes."""
        box = {}
        with self.assertRaises(oracle.OracleError):
            with oracle.Oracle(name="o1err") as o:
                box["dir"], box["proc"] = o.dir, o.proc
                o.place(fkp.Layout(level="factory", name="empty", size=(1, 1)))
        self.assertIsNotNone(box["proc"].poll())
        self.assertFalse(os.path.exists(box["dir"]))


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class Layouts(unittest.TestCase):
    """One shared oracle; each layout on its own spot, 64 tiles apart."""

    @classmethod
    def setUpClass(cls):
        cls.o = oracle.Oracle(name="layouts").__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.o.__exit__(None, None, None)

    def test_belt_ends_named(self):
        """B18: a belt line's ends are its tail's ``.in`` and its head's ``.out``."""
        p = self.o.place(belt_line(), at=(0, 64))
        self.assertEqual(sorted(p.ends), ["~iron/b0.in", "~iron/b9.out"])
        self.assertEqual(p.ends["~iron/b0.in"].roles, {"driver"})
        self.assertEqual(p.ends["~iron/b9.out"].roles, {"consumer"})
        self.assertTrue(all(e.open for e in p.ends.values()))

    def test_yellow_belt_carries_15(self):
        """O2/O5: a free supply into one yellow belt and a take-everything diagnostic sink at its
        head measure the belt's 15/s (2 lanes x 7.5), exactly, over 60 s."""
        o = self.o
        p = o.place(belt_line(), at=(0, 0))
        o.feed(p, items="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r.got for r in rows}
        self.assertEqual(got[("~iron/b9.out", "iron-plate")], 15.0)
        self.assertEqual(got[("~iron/b0.in", "iron-plate")], 15.0)
        self.assertEqual(rows.version, o.version)

    def test_fast_belt_carries_30(self):
        """The same on a fast belt: 30/s."""
        o = self.o
        p = o.place(belt_line(name="fast-transport-belt"), at=(0, 128))
        o.feed(p, items="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        got = {r.end: r.got for r in rows}
        self.assertEqual(got["~iron/b9.out"], 30.0)

    def test_intermittent_end_proves_connection_only(self):
        """Rory 12-07: an intermittent end (no rate; feed treats a None ask so) takes one item a
        window, draws nothing from the others, and reports connected."""
        o = self.o
        p = o.place(belt_line(), at=(0, 192))
        modes = o.feed(p, items="iron-plate")
        self.assertEqual(modes["~iron/b9.out"], "intermittent")
        rows = o.measure(p, 3600, warm=600)
        head = [r for r in rows if r.end == "~iron/b9.out"][0]
        self.assertIsNone(head.asked)
        self.assertTrue(head.intermittent)
        self.assertTrue(head.connected)
        self.assertAlmostEqual(head.got, 1 / 60)

    def test_capped_sink_takes_its_ask(self):
        """An ask caps the sink: a belt that carries 15/s gives a 6/s ask 6/s."""
        o = self.o
        p = o.place(belt_line(), at=(0, 256))
        o.feed(p, items="iron-plate", asks={"~iron/b9.out": 6})
        rows = o.measure(p, 3600, warm=600)
        head = [r for r in rows if r.end == "~iron/b9.out"][0]
        self.assertEqual((head.asked, head.got, head.connected, head.intermittent),
                         (6.0, 6.0, True, False))

    def test_machine_end(self):
        """A machine end: crafts finished x the recipe's amounts. An assembler 2 (speed 0.75) on
        gears (0.5 s, 2 plates -> 1 gear) makes 1.5 gears/s from 3 plates/s."""
        o = self.o
        p = o.place(gear_cell(), at=(0, 320))
        self.assertEqual(p.ends["cell/m0"].roles, {"driver", "consumer"})
        self.assertEqual(p.dark, 0)
        o.feed(p)
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r.got for r in rows}
        one = 1 / 60                                  # one craft over the 60 s window
        self.assertAlmostEqual(got[("cell/m0", "iron-plate")], 3.0, delta=2 * one)
        self.assertAlmostEqual(got[("cell/m0", "iron-gear-wheel")], 1.5, delta=one)
        both = got[("dst/c0", "iron-gear-wheel")] + got[("dst/c1", "iron-gear-wheel")]
        self.assertAlmostEqual(both, 1.5, delta=2 * one)

    def test_machine_end_two_products(self):
        """products_finished counts crafts, not items: copper cable (1 plate -> 2 cables) on an
        assembler 1 (speed 0.5) reads 2 cables/s from 1 plate/s."""
        o = self.o
        p = o.place(gear_cell("copper-cable", "assembling-machine-1", "copper-plate"),
                    at=(0, 384))
        o.feed(p)
        rows = o.measure(p, 3600, warm=600)
        got = {(r.end, r.item): r.got for r in rows}
        one = 1 / 60
        self.assertAlmostEqual(got[("cell/m0", "copper-plate")], 1.0, delta=one)
        self.assertAlmostEqual(got[("cell/m0", "copper-cable")], 2.0, delta=2 * one)
        both = got[("dst/c0", "copper-cable")] + got[("dst/c1", "copper-cable")]
        self.assertAlmostEqual(both, 2.0, delta=3 * one)

    def test_cap_holds_its_rate_with_two_arms(self):
        """The cap mechanism itself does not hold a consumer under its rate: one chest fed by two
        fast inserters from two full belts, capped at 4/s (10 items of room, drained every 120
        ticks), gets 4.000; take-all reads what the two arms can do (5.450)."""
        o = self.o
        p = o.place(two_arms(), at=(128, 0))
        o.feed(p, items="iron-plate")
        rows = o.measure(p, 3600, warm=600)
        self.assertEqual([r.got for r in rows if r.end == "dst/c0"], [4.0])
        census = o.census(p)
        self.assertEqual(sum(census["inserter"].values()), 2)
        chest = o.inspect(p, "dst/c0")
        self.assertEqual(chest["bar"], 1)
        arm = o.inspect(p, "~a/i0")
        self.assertEqual((arm["pickup"], arm["drop"]), ("~a/b0_3", "dst/c0"))
        self.assertEqual(len(o.inspect(p, "~a/b0_3")["lanes"]), 2)

    def test_metered_driver_is_not_starved_by_its_meter(self):
        """A driver metered at 2/s (4 items every 120 ticks) with one fast inserter out of it puts
        2.000/s on the belt; flow() counts the items entering two of its belt tiles exactly
        (pulse-reading belts into counting combinators), 2/s give or take the items in transit."""
        o = self.o
        lay = inserter_line("fast-inserter")
        lay.entities["src/c0"].attrs["rate"] = "2"
        p = o.place(lay, at=(128, 16))
        self.assertEqual(o.feed(p)["src/c0"], "meter 2/s")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        self.assertEqual({r.end: r.got for r in rows}, {"src/c0": 2.0, "~iron/b9.out": 2.0})
        flow = o.flow(p, ["~iron/b5", "~iron/b9"], 3600)
        for k in flow:
            self.assertAlmostEqual(flow[k]["iron-plate"], 2.0, delta=3 / 60)

    def test_fluid_ports(self):
        """Fluid ports: a pipe and a storage tank stand outside each port and the fluid segment
        is counted. LubeT's chemical plant makes 10 lubricant/s from 10 heavy oil/s: a rate of 8
        at lout gets 8, take-all 10, metered supply of 5 gives 5 through, intermittent lout
        proves connection with one unit's room a window."""
        o = self.o
        flat, lay = sealed_build("lubet", LUBET)
        p = o.place(lay, at=(192, 0), flat=flat)
        self.assertEqual({k: (e.kind, e.role) for k, e in p.ends.items() if e.open},
                         {"lubet/hin": ("fluid", "driver"), "lubet/lout": ("fluid", "consumer")})
        o.feed(p, asks={"lubet/lout": 8})
        rows = o.measure(p, 3600, warm=1800)
        got = {r.end: r.got for r in rows}
        print("\n" + rows.table())
        self.assertAlmostEqual(got["lubet/lout"], 8.0, delta=0.05)
        o.sink(p, "lubet/lout", cap=math.inf)
        got = {r.end: r.got for r in o.measure(p, 3600, warm=600)}
        self.assertEqual((got["lubet/hin"], got["lubet/lout"]), (10.0, 10.0))
        o.supply(p, "lubet/hin", rate=5)
        got = {r.end: r.got for r in o.measure(p, 3600, warm=600)}
        self.assertEqual((got["lubet/hin"], got["lubet/lout"]), (5.0, 5.0))
        o.sink(p, "lubet/lout", intermittent=True)
        lout = [r for r in o.measure(p, 3600, warm=600) if r.end == "lubet/lout"][0]
        self.assertEqual((lout.asked, lout.connected, lout.intermittent), (None, True, True))
        self.assertLessEqual(lout.got, 1 / 60 + 1e-9)

    def test_settle(self):
        """warm="settle": windows back to back until one is within 1% (or one item) of the one
        before. A 40-tile belt line from empty (21 s for an item to cross at 1.875 tiles/s): the
        first 10 s windows see nothing or part of the flow; 2.1.26 returns the fifth, settled,
        at 15/s."""
        o = self.o
        p = o.place(belt_line(n=40), at=(256, 0))
        o.feed(p, items="iron-plate")
        o.sink(p, "~iron/b39.out", cap=math.inf)
        m = o.measure(p, 600, warm="settle")
        self.assertTrue(m.settled)
        self.assertEqual(m.windows, 5)
        self.assertEqual([r.got for r in m if r.end == "~iron/b39.out"], [15.0])
        m = o.measure(p, 600, warm="settle", settle_max=600)
        self.assertEqual((m.windows, m.settled), (1, False))

    def test_feed_skips_ends_it_cannot_feed(self):
        """An end with no item to know is not fed and does not stop feed: a belt line with no
        item named leaves its tail ``open=False`` with a reason. asks rows may be dicts with a
        ``rate`` key, and None means intermittent at a consumer."""
        o = self.o
        p = o.place(belt_line(), at=(256, 64))
        self.assertEqual(o.feed(p, asks={"~iron/b9.out": {"rate": None}}), {})
        tail = p.ends["~iron/b0.in"]
        self.assertEqual((tail.open, tail.why[:15]), (False, "no item known t"))
        q = o.place(belt_line(), at=(256, 72))
        modes = o.feed(q, items="iron-plate", asks={"~iron/b9.out": {"rate": 6}})
        self.assertEqual(modes["~iron/b9.out"], "cap 6/s")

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
        got = {(r.end, r.item): r.got for r in rows}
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
        asks = {"multit/cout": 10, ("multit/pin", "iron-plate"): 0.5,
                ("multit/pin", "copper-cable"): 1.5}
        self.assertEqual(o.feed(p, asks=asks)["multit/pin"], "meter 2/s")
        rows = o.measure(p, 3600, asks=asks, warm="settle")
        got = {(r.end, r.item): r.got for r in rows}
        self.assertEqual((got[("multit/pin", "iron-plate")], got[("multit/pin", "copper-cable")],
                          got[("multit/cout", "electronic-circuit")]), (0.5, 1.5, 0.5))

    def test_pipe_ends_and_pipe_fed_machine(self):
        """Without the Flat: a pipe joined on one side only ends on the other (``<key>.<side>``),
        and a machine joined to pipes is a holder end by its fluid boxes (input: consumer,
        output: driver). LubeT's pipe ends are found and fed, its plant measured: 8/s through at
        a rate of 8. With the Flat the out port's pipe end is the port (``p.alias``)."""
        o = self.o
        flat, lay = sealed_build("lubet", LUBET)
        p = o.place(lay, at=(384, 0))
        self.assertEqual(p.ends["lubet/c/m0"].roles, {"driver", "consumer"})
        opened = {k: e.role for k, e in p.ends.items() if e.open}
        self.assertEqual(opened, {"~lubet/h/p4.s": "driver", "~lubet/l/p0.e": "consumer"})
        o.feed(p, asks={"~lubet/l/p0.e": 8})
        rows = o.measure(p, 3600, warm="settle")
        got = {(r.end, r.item): r.got for r in rows}
        self.assertAlmostEqual(got[("~lubet/l/p0.e", "lubricant")], 8.0, places=4)
        self.assertAlmostEqual(got[("lubet/c/m0", "lubricant")], 8.0, places=4)
        q = o.place(lay, at=(384, 64), flat=flat)
        self.assertEqual(q.alias.get("~lubet/l/p0.e"), "lubet/lout")

    def test_sealed_module_ports(self):
        """Port ends: with the Flat, a sealed module's open ports are named by their port key
        (``geart/pin``, ``geart/gout``) and fed at the edge (standin.feeds' tiles). GearT's
        assembler 1 makes 1 gear/s from 2 plates/s; a rate of 1/s at gout gets it, and with
        gout intermittent it proves connection with one gear a window (the machine then stops)."""
        o = self.o
        flat, lay = sealed_gear()
        p = o.place(lay, at=(64, 0), flat=flat)
        self.assertEqual(sorted(k for k, e in p.ends.items() if e.open),
                         ["geart/gout", "geart/pin"])
        self.assertEqual(p.end("~geart/p/b0.in").name, "geart/pin")
        o.feed(p, asks={"geart/gout": 1.0})
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r for r in rows}
        self.assertEqual(got[("geart/gout", "iron-gear-wheel")].got, 1.0)
        self.assertAlmostEqual(got[("geart/a/m0", "iron-plate")].got, 2.0, delta=2 / 60)
        o.sink(p, "geart/gout", intermittent=True)
        rows = o.measure(p, 3600, warm=600)
        gout = [r for r in rows if r.end == "geart/gout"][0]
        self.assertEqual((gout.asked, gout.connected, gout.intermittent), (None, True, True))
        self.assertLessEqual(gout.got, 1 / 60)


PRODT = """
module ProdT size 10x8 {
  port pin  : in iron-plate @w2
  port gout : out iron-gear-wheel @e2
  a = Assembler<recipe=iron-gear-wheel, entity=assembling-machine-3, modules=productivity-module-3> @(3, 1)
  b = Entity<name=beacon, modules=speed-module-3> @(3, 5)
  net p: pin -> a
  net g: a -> gout
}
"""


def inserter_line(ins):
    """A chest of plates, one ``ins`` dropping onto a belt line heading east: head ``~iron/b9.out``."""
    lay = fkp.Layout(level="factory", name=f"onto-{ins}", size=(10, 1))
    lay.add(fkp.Entity("src/c0", "steel-chest", 0.5, 0.5, None, {"item": "iron-plate"}))
    lay.add(fkp.Entity("~iron/i0", ins, 1.5, 0.5, 12, {"net": "iron"}))
    for i in range(2, 10):
        lay.add(fkp.Entity(f"~iron/b{i}", "transport-belt", i + 0.5, 0.5, 4, {"net": "iron"}))
    return lay


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class HandsAndModules(unittest.TestCase):
    def onto_belt(self, **kw):
        """{inserter: (belt-out rate, Measurement.hands)} for a bulk and a stack inserter."""
        out = {}
        with oracle.Oracle(name="hands", **kw) as o:
            for k, ins in enumerate(("bulk-inserter", "stack-inserter")):
                p = o.place(inserter_line(ins), at=(0, 8 * k))
                o.feed(p)
                o.sink(p, "~iron/b9.out", cap=math.inf)
                rows = o.measure(p, 3600, warm=600)
                out[ins] = ([r.got for r in rows if r.end == "~iron/b9.out"][0], rows.hands)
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

    def test_modules_and_beacons_are_put_in(self):
        """The paste's module requests are put in (no robots here): 4 productivity modules in an
        assembler 3, 2 speed modules in its beacon; the machine's rows count the productivity:
        products from products_finished (every set, bonus too), ingredients from the cycles."""
        flat, lay = sealed_build("prodt", PRODT)
        with oracle.Oracle(name="modules") as o:
            p = o.place(lay, flat=flat)
            m = o.inspect(p, "prodt/a/m0")
            self.assertEqual(m["modules"], {"productivity-module-3": 4})
            self.assertAlmostEqual(m["productivity_bonus"], 0.4)
            self.assertEqual(o.inspect(p, "prodt/b/m0")["modules"], {"speed-module-3": 2})
            o.feed(p, asks={"prodt/gout": 10})
            rows = o.measure(p, 3600, warm=600)
            print("\n" + rows.table())
            got = {(r.end, r.item): r.got for r in rows}
            plates, gears = got[("prodt/a/m0", "iron-plate")], got[("prodt/a/m0", "iron-gear-wheel")]
            self.assertAlmostEqual(gears / (plates / 2), 1.4, delta=0.02)
            self.assertAlmostEqual(plates, got[("prodt/pin", "iron-plate")], delta=0.05)
            self.assertAlmostEqual(gears, got[("prodt/gout", "iron-gear-wheel")], delta=0.05)


@unittest.skipUnless(HAVE_GAME, "no Factorio binary")
class O4Determinism(unittest.TestCase):
    def test_same_layout_twice(self):
        """O4: the hourglass 8to8, fed and measured the same way in two separate oracles, gives
        identical rows."""
        import hourglass
        m = hourglass.measure("8to8", CAT)
        runs = []
        for k in range(2):
            with oracle.Oracle(name=f"o4-{k}") as o:
                p = o.place(m["layout"], flat=m["flat"])
                o.feed(p)
                rows = o.measure(p, 120 * 60, warm=60 * 60)
                runs.append((list(rows), rows.start, rows.version))
        print("\n" + "\n".join(f"{r.end} {r.item} {r.asked} {r.got}" for r in runs[0][0]))
        self.assertEqual(runs[0], runs[1])
        # feed's default meters a driver with a stated rate at it: every requester puts 0.8/s
        for r in runs[0][0]:
            self.assertEqual(r.got, 0.8, r)


if __name__ == "__main__":
    unittest.main()
