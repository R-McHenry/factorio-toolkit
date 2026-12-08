"""fkcore.oracle in a real game: the core contract (SPEC.md O1-O5, C3). Needs the laptop's
Factorio (FK_LAPTOP_FACTORIO, default the Steam install); skipped without it. The rest (fluids,
pairs, pipes, modules, hands, settling) is in tests/test_oracle_more.py.

    python -m unittest tests.test_oracle -v

Budget: 40 s. One oracle is shared by the layout tests (boot is the cost, game time is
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
        """SPEC O1: the game's folder is deleted and its process has exited when the block
        ends."""
        with oracle.Oracle(name="o1") as o:
            folder, proc = o.dir, o.proc
            self.assertTrue(os.path.isdir(folder))
            self.assertIsNone(proc.poll())
            self.assertEqual(o.version, "2.1.26" if "2.1.26" in o.game else o.version)
            print(f"\nO1: boot {o.boot_seconds:.1f} s, {o.game}, hands {o.hands}")
        self.assertIsNotNone(proc.poll(), "the game process outlived the oracle")
        self.assertFalse(os.path.exists(folder), "the oracle's folder outlived it")

    def test_error_inside_still_tears_down(self):
        """SPEC O1: an error inside the block still kills and deletes."""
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
        """B18: a belt line's loose ends are its tail's ``.in`` and its head's ``.out``. They are
        not ends of the contract (Rory 12-07): listed, not open, fed only when a test names
        them; feed leaves them alone."""
        p = self.o.place(belt_line(), at=(0, 64))
        self.assertEqual(sorted(p.ends), ["~iron/b0.in", "~iron/b9.out"])
        self.assertEqual(p.ends["~iron/b0.in"].roles, {"driver"})
        self.assertEqual(p.ends["~iron/b9.out"].roles, {"consumer"})
        self.assertTrue(all(not e.open and e.feedable and e.why == oracle.CONTRACT
                            for e in p.ends.values()))
        self.assertEqual(self.o.feed(p, items="iron-plate"), {})

    def test_yellow_belt_carries_15(self):
        """SPEC O5 C3: a free supply into one yellow belt and a take-everything diagnostic sink
        at its head measure the belt's 15/s (2 lanes x 7.5), exactly, over 60 s; the rows are
        (end, item, asked, got, connected, intermittent) and the Measurement records the game's
        version, mods and the force's hands."""
        o = self.o
        p = o.place(belt_line(), at=(0, 0))
        o.supply(p, "~iron/b0.in", item="iron-plate")
        o.sink(p, "~iron/b9.out", cap=math.inf)
        rows = o.measure(p, 3600, warm=600)
        print("\n" + rows.table())
        got = {(r.end, r.item): r.got for r in rows}
        self.assertEqual(got[("~iron/b9.out", "iron-plate")], 15.0)
        self.assertEqual(got[("~iron/b0.in", "iron-plate")], 15.0)
        self.assertEqual(rows.version, o.version)
        self.assertEqual(rows.version, "2.1.26" if "2.1.26" in o.game else rows.version)
        self.assertTrue(rows.game.startswith("base="))
        self.assertEqual(set(rows.hands), {"hand", "bulk_hand", "belt_stack"})
        self.assertEqual(rows[0]._fields,
                         ("end", "item", "asked", "got", "connected", "intermittent"))

    def test_intermittent_end_proves_connection_only(self):
        """SPEC O2: an intermittent end (no rate; feed treats a None ask so) takes one item a
        window, draws nothing from the others, and reports connected (Rory 12-07)."""
        o = self.o
        p = o.place(belt_line(), at=(0, 192))
        o.supply(p, "~iron/b0.in", item="iron-plate")
        self.assertEqual(o.sink(p, "~iron/b9.out", intermittent=True).mode, "intermittent")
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
        o.supply(p, "~iron/b0.in", item="iron-plate")
        o.sink(p, "~iron/b9.out", cap=6)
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

    def test_cap_holds_its_rate_with_two_arms(self):
        """The cap mechanism itself does not hold a consumer under its rate: one chest fed by two
        fast inserters from two full belts, capped at 4/s (10 items of room, drained every 120
        ticks), gets 4.000; take-all reads what the two arms can do (5.450)."""
        o = self.o
        p = o.place(two_arms(), at=(128, 0))
        for tail in ("~a/b0_0.in", "~a/b4_0.in"):     # first: the cap pads with their item
            o.supply(p, tail, item="iron-plate")
        o.feed(p)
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
        """SPEC O2: a driver metered at 2/s (4 items every 120 ticks) with one fast inserter out of it puts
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
class O4Determinism(unittest.TestCase):
    def test_same_layout_twice(self):
        """SPEC O4: the hourglass 8to8, fed and measured the same way in two separate oracles,
        gives identical rows."""
        import hourglass
        m = hourglass.measure("8to8", CAT)
        runs = []
        for k in range(2):
            with oracle.Oracle(name=f"o4-{k}") as o:
                p = o.place(m["layout"], flat=m["flat"])
                o.feed(p)
                # three minutes of warm-up: the 5.0 router's 8to8 is still filling c7's belt at 60 s
                # (95 of 96 plates in the first window after it)
                rows = o.measure(p, 120 * 60, warm=180 * 60)
                runs.append((list(rows), rows.start, rows.version))
        print("\n" + "\n".join(f"{r.end} {r.item} {r.asked} {r.got}" for r in runs[0][0]))
        self.assertEqual(runs[0], runs[1])
        # feed's default meters a driver with a stated rate at it: every requester puts 0.8/s
        for r in runs[0][0]:
            self.assertEqual(r.got, 0.8, r)


class O3OnlyTheOracleWritesLua(unittest.TestCase):
    def test_scripts_send_no_lua(self):
        """SPEC O3: a script using the oracle sends no Lua: the oracle's tools and its tests
        outside this one call no ``.lua(`` and name no RCON; all of it is in fkcore/oracle.py."""
        root = os.path.dirname(HERE)
        for rel in ("tools/hourglass_oracle.py", "tools/hourglass_live_oracle.py",
                    "tools/oracle_pool_bench.py", "tools/judge_vs_oracle.py",
                    "tools/measure_lanes_oracle.py", "tests/test_oracle_more.py"):
            with open(os.path.join(root, rel), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(".lua(", text, rel)
            self.assertNotIn("_lua(", text, rel)
            self.assertNotIn("rcon", text.lower(), rel)


if __name__ == "__main__":
    unittest.main()
