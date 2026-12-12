import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import centres, connect, expand, fkp, lang, route, steps
from fkcore import buildrun
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate, elaborate_file

CAT = Catalog.load()
REDGREEN = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen", "main.fk")
SPM10 = os.path.join(os.path.dirname(__file__), "..", "games", "spm10", "main.fk")
LAB_KXM = os.path.join(os.path.dirname(__file__), "..", "games", "lab-kxm")

BASE = """
ore   = MinerRow<n=2, resource=iron-ore>  @(16, 6, rot 2)
coal  = MinerRow<n=1, resource=coal>      @(26, 3, rot 2)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
pipes = AsmRow<n=1, recipe=pipe>           @(6, 24)
net ore_: ore -> smelt
net fuel: coal -> smelt
"""


TWO_SMELTERS = """
ore    = MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)
coal   = MinerRow<n=1, resource=coal>       @(26, 3, rot 2)
smelt  = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
smelt2 = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(16, 12)
pipes  = AsmRow<n=1, recipe=pipe>           @(6, 24)
net ore_: ore -> smelt, smelt2
net fuel: coal -> smelt, smelt2
"""


def build(text):
    """(flat, the placed layout as the router holds it)."""
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, notes = expand.expand_factory(flat, CAT)
    assert fkp.invariants(lay, CAT) == [], fkp.invariants(lay, CAT)
    return flat, centres.enter(lay, CAT)


def invariants(r, nets=None):
    """``fkp.invariants`` of a routed layout, read back as cells."""
    return fkp.invariants(centres.leave(r.layout, CAT), CAT, nets=nets)


def dumps(r):
    """A routed layout's ``.fkp`` text."""
    return fkp.dumps(centres.leave(r.layout, CAT))


def judged(flat, r):
    rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
    return {n: x.status for n, x in rep.nets.items()}, rep


def connected(test, flat, r):
    """Every net routed and connected, no SPILL, no check line at all, a well-formed layout."""
    test.assertEqual(r.failed, {}, r.lines)
    test.assertEqual(invariants(r, flat.nets), [])
    status, rep = judged(flat, r)
    test.assertEqual(set(status.values()), {"connected"}, rep.lines())
    test.assertEqual(rep.leaks, [])
    test.assertEqual(rep.checks, [])
    return rep


def carriers(r, net):
    return [e for k, e in sorted(r.layout.entities.items()) if k.startswith(f"~{net}/")]


class SmallTest(unittest.TestCase):
    # (5.2.1: the splitter tests below route with the hands as carriers off, ``carry=off``: at
    # the default prices a hand off the belt is cheaper there; tests/test_inserter_moves.py)
    def test_paths(self):
        flat, lay = build(BASE + "net plate: smelt -> pipes\n")
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(sorted(r.routed), ["fuel", "ore_", "plate"])
        self.assertEqual(invariants(r), [])
        status, rep = judged(flat, r)
        self.assertEqual(set(status.values()), {"connected"}, rep.lines())
        self.assertEqual(rep.leaks, [])
        # every route carrier is keyed under its net and carries it
        for key, e in r.layout.entities.items():
            if key.startswith("~"):
                self.assertEqual(e.net, e.owner[1:], key)

    def test_a_split_and_a_merge(self):
        # ore and fuel feed two smelter rows (1 -> 2: a splitter); the two rows feed one pipe row
        # (2 -> 1: was grown from the consumer and laid reversed, its splitter a merge; 5.0: one
        # lane-state tree, the second row's belt side-loads onto the first's)
        flat, lay = build(TWO_SMELTERS + "net plate: smelt, smelt2 -> pipes\n")
        r = route.route_layout(flat, lay, CAT, costs="carry=off")
        self.assertEqual(r.failed, {}, r.lines)
        for net, k in (("ore_", 1), ("fuel", 1), ("plate", 0)):
            names = [e.name for k_, e in r.layout.entities.items() if k_.startswith(f"~{net}/")]
            self.assertEqual(names.count("splitter"), k, net)
        line = next(l for l in r.lines if " plate:" in l)
        self.assertIn("lane search (2 drivers on one tree: 1 side-loads", line)
        status, rep = judged(flat, r)
        self.assertEqual(set(status.values()), {"connected"}, rep.lines())
        self.assertEqual(rep.leaks, [])

    def test_several_drivers_and_consumers_merge_then_split(self):
        # was "reported, not routed", then (1.x to 3.9) every driver merged into one trunk by
        # splitters (a hub); 4.0: one lane-state tree, the second driver side-loads onto it
        flat, lay = build(TWO_SMELTERS + """
            sticks = AsmRow<n=1, recipe=iron-stick> @(16, 24)
            net plate: smelt, smelt2 -> pipes, sticks
        """)
        r = route.route_layout(flat, lay, CAT, costs="carry=off")
        line = next(l for l in r.lines if " plate:" in l)
        self.assertTrue(line.startswith("routed    plate: 2 -> 2,"), line)
        self.assertIn("1 splitters", line)
        self.assertIn("lane search (2 drivers on one tree", line)
        rep = connected(self, flat, r)
        self.assertEqual((rep.nets["plate"].pairs, rep.nets["plate"].reached), (8, 8))

    def test_an_unreachable_net_fails_with_a_reason(self):
        flat, lay = build(BASE + "net plate: smelt -> pipes\n")
        r = route.route_layout(flat, lay, CAT, bounds=(0, 0, 40, 23))   # pipes' head is outside
        self.assertIn("plate", r.failed)
        self.assertTrue(any(l.startswith("FAILED    plate:") for l in r.lines))
        self.assertEqual(sorted(r.routed), ["fuel", "ore_"])

    def test_laid_nets_are_kept(self):
        flat, lay = build(BASE + "net plate: smelt -> pipes\n")
        first = route.route_layout(flat, lay, CAT)
        again = route.route_layout(flat, first.layout, CAT)
        self.assertEqual(again.routed, [])
        self.assertEqual(sorted(again.kept), ["fuel", "ore_", "plate"])
        self.assertEqual(dumps(again), dumps(first))

    def test_blocked_ground_is_avoided(self):
        # terrain (water, cliffs) comes in as blocked tiles: the route goes round them
        flat, lay = build(BASE + "net plate: smelt -> pipes\n")
        first = route.route_layout(flat, lay, CAT)
        belts = sorted(k for k, e in first.layout.entities.items()
                       if k.startswith("~plate/b") and e.name == "transport-belt")
        e = first.layout.entities[belts[len(belts) // 2]]
        tile = (int(e.x), int(e.y))
        r = route.route_layout(flat, lay, CAT, blocked=[tile])
        self.assertEqual(r.failed, {}, r.lines)
        used = set()
        for k, x in r.layout.entities.items():
            if k.startswith("~"):
                used |= centres.tiles_of(CAT, x)
        self.assertNotIn(tile, used)
        status, rep = judged(flat, r)
        self.assertEqual(set(status.values()), {"connected"}, rep.lines())

    def test_a_fluid_net_goes_to_the_fluid_plug_in(self):
        # pipes are not belts: a fluid net is never laid as a belt route by this router
        flat, lay = build(BASE + """
            water = OffshorePump        @(30, 12)
            chem  = ChemPlant<recipe=sulfur> @(31, 21)
            net plate: smelt -> pipes
            net w: water -> chem
        """)
        self.assertEqual(route.fluid_nets(flat, CAT), {"w"})
        r = route.route_layout(flat, lay, CAT)
        self.assertIn("plate", r.routed)
        carriers = {e.name for k, e in r.layout.entities.items() if k.startswith("~w/")}
        self.assertLessEqual(carriers, {"pipe", "pipe-to-ground"})
        if route._fluid_plugin() is None:                  # until fkcore.fluid_route is built
            line = next(l for l in r.lines if " w:" in l)
            self.assertTrue(line.startswith("skipped   w: a fluid net"), line)

    def test_deterministic(self):
        flat, lay = build(BASE + "net plate: smelt -> pipes\n")
        a = route.route_layout(flat, lay, CAT)
        b = route.route_layout(flat, lay, CAT)
        self.assertEqual(dumps(a), dumps(b))


class SeveralDriversTest(unittest.TestCase):
    """k -> m nets (CORE: a route joins every driver to every consumer): merge, then split."""

    def test_three_drivers_two_consumers(self):
        flat, lay = build("""
            ore    = MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)
            coal   = MinerRow<n=1, resource=coal>       @(26, 3, rot 2)
            smelt  = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
            smelt2 = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(16, 12)
            smelt3 = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(26, 12)
            pipes  = AsmRow<n=1, recipe=pipe>           @(6, 24)
            sticks = AsmRow<n=1, recipe=iron-stick>     @(16, 24)
            net ore_:  ore -> smelt, smelt2, smelt3
            net fuel:  coal -> smelt, smelt2, smelt3
            net plate: smelt, smelt2, smelt3 -> pipes, sticks
        """)
        r = route.route_layout(flat, lay, CAT, costs="carry=off")
        line = next(l for l in r.lines if " plate:" in l)
        self.assertTrue(line.startswith("routed    plate: 3 -> 2,"), line)
        self.assertIn("lane search (3 drivers on one tree", line)
        rep = connected(self, flat, r)
        self.assertEqual((rep.nets["plate"].pairs, rep.nets["plate"].reached), (12, 12))
        # 4.0: the drivers side-load onto one tree; the one splitter is the fork to the consumers
        self.assertEqual(sum(e.name == "splitter" for e in carriers(r, "plate")), 1)

    def test_a_sushi_output_into_one_chest(self):
        # the mall's shape (CORE-V1 §11, mall.* -> mall_chest): every product into one chest
        flat, lay = build("""
            gears = Assembler<recipe=iron-gear-wheel> @(3, 3)
            pipes = Assembler<recipe=pipe>            @(11, 3)
            stick = Assembler<recipe=iron-stick>      @(19, 3)
            box   = Chest<provider>                   @(10, 14)
            net out: gears, pipes, stick -> box
        """)
        self.assertEqual(flat.nets["out"].items, ["iron-gear-wheel", "pipe", "iron-stick"])
        r = route.route_layout(flat, lay, CAT)
        line = next(l for l in r.lines if " out:" in l)
        self.assertTrue(line.startswith("routed    out: 3 -> 1,"), line)
        rep = connected(self, flat, r)
        self.assertEqual(rep.nets["out"].reached, 3)
        # fast hands (the rule), one a machine and one into the chest; the stick assembler
        # makes 4/s at full speed, more than one hand carries, and gets a long one beside it
        hands = sorted(e.name for e in carriers(r, "out") if CAT.kind(e.name) == "inserter")
        self.assertEqual(hands, ["fast-inserter"] * 4 + ["long-handed-inserter"])

    def test_machine_drivers(self):
        # a requester chest into two rows was a crash (one machine driver, several consumers);
        # chest -> chest went unrouted; chest -> assembler beside it is one inserter
        two_rows = build("""
            inbox = Chest<requester, item=iron-plate>   @(2, 8)
            gears = AsmRow<n=1, recipe=iron-gear-wheel> @(8, 2)
            pipes = AsmRow<n=1, recipe=pipe>            @(8, 12)
            net plates: inbox -> gears, pipes
        """)
        chest = build("""
            inbox = Chest<requester, item=iron-plate> @(2, 2)
            box   = Chest<provider>                   @(12, 9)
            net p: inbox -> box
        """)
        direct = build("""
            inbox = Chest<requester, item=iron-plate> @(2, 2)
            gear  = Assembler<recipe=iron-gear-wheel> @(5, 2)
            net plates: inbox -> gear
        """)
        for flat, lay in (two_rows, chest, direct):
            connected(self, flat, route.route_layout(flat, lay, CAT))
        r = route.route_layout(*direct, CAT)
        self.assertEqual([(e.name, e.x, e.y, e.dir) for e in carriers(r, "plates")],
                         [("fast-inserter", 3.5, 2.5, 12)])       # picks from the chest, west
        self.assertIn("1 inserter (direct insertion)", r.lines[0])

    def test_a_machine_hands_to_every_neighbour_by_an_inserter(self):
        # 1.3 (Rory, 2026-10-20: a mall placed with care): one machine driver, its consumers one
        # tile away each take from it by an inserter of their own; only the far one gets a belt
        near = build("""
            yb  = Assembler<recipe=transport-belt>        @(5, 5)
            yu  = Assembler<recipe=underground-belt>      @(5, 1)
            ys  = Assembler<recipe=splitter>              @(9, 5)
            rb  = Assembler<recipe=fast-transport-belt>   @(5, 9)
            ybc = Chest<provider, limit=2>                @(2, 5)
            net ybo: yb -> yu, ys, rb, ybc
        """)
        r = route.route_layout(*near, CAT)
        connected(self, near[0], r)
        self.assertEqual(sorted(e.name for e in carriers(r, "ybo")), ["fast-inserter"] * 4)
        self.assertIn("4 inserters (direct insertion)", r.lines[0])
        far = build("""
            yb  = Assembler<recipe=transport-belt>        @(5, 5)
            yu  = Assembler<recipe=underground-belt>      @(5, 1)
            far = Assembler<recipe=underground-belt>      @(15, 13)
            net ybo: yb -> yu, far
        """)
        r = route.route_layout(*far, CAT)
        connected(self, far[0], r)
        names = [e.name for e in carriers(r, "ybo")]
        self.assertIn("transport-belt", names)
        self.assertIn("1 inserter (direct insertion), then", r.lines[0])

    def test_direct_insertion_never_costs_a_net(self):
        # 1.4.1 (the router review): a net 1.3 routed with belts must still route. Here the direct
        # inserters took every side of the requester the belt tree needed (b2), and a direct
        # inserter stood on the net's own belt end into a row (a1); both nets failed in 1.4.
        b2 = build("""
            inbox = Chest<requester, item=iron-plate>   @(10, 10)
            a1    = Assembler<recipe=iron-gear-wheel>   @(10, 7)
            a2    = Assembler<recipe=iron-gear-wheel>   @(10, 13)
            a3    = Assembler<recipe=iron-gear-wheel>   @(7, 10)
            box   = Chest<provider>                     @(11, 10)
            a5    = Assembler<recipe=iron-gear-wheel>   @(21, 21)
            net p: inbox -> a1, a2, a3, a5
        """)
        connected(self, b2[0], route.route_layout(*b2, CAT))
        a1 = build("""
            s   = Assembler<recipe=transport-belt>        @(11, 11)
            m   = Assembler<recipe=splitter>              @(15, 11)
            row = AsmRow<n=1, recipe=underground-belt>    @(13, 9, rot 3)
            net x: s -> m, row
        """)
        connected(self, a1[0], route.route_layout(*a1, CAT))

    def test_the_early_mall_links_its_products_by_inserters(self):
        # agent/docs/examples/early-mall.fk (Rory, 2026-10-20): every product link one inserter,
        # belts only for the iron, copper and circuit feeds
        path = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                            "early-mall.fk")
        flat = elaborate_file(path, CAT)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        direct = {l.split()[1].rstrip(":") for l in r.lines if l.endswith("(direct insertion)")}
        products = {"ybo", "yuo", "yso", "rbo", "ruo", "rso", "inso", "finso", "linso", "asmo",
                    "drillo", "pipeo", "ptgo"}
        self.assertEqual(products - direct, set())
        belts = sum(1 for k, e in r.layout.entities.items()
                    if k.startswith("~") and e.name == "transport-belt")
        self.assertLessEqual(belts, 100)

    def test_the_compact_mall_packs_its_rows(self):
        # agent/docs/examples/compact-mall.fk (Rory, 2026-10-21): rows with no gap between chains
        # and a 1-tile gap inside one; every link between makers one inserter. One iron, one
        # copper and one products net into one chest, to save logistic chests (it took 8 provider
        # chests and 2 copper requesters with a chest per product)
        path = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                            "compact-mall.fk")
        flat = elaborate_file(path, CAT)
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        direct = {l.split()[1].rstrip(":") for l in r.lines if l.endswith("(direct insertion)")}
        # PLAN-ROUTER "Added 12-07 (Rory): no mall rule": the makers are sized from the chest's
        # rate like any machine, so fe feeds row B from both faces, and its branch to the south
        # face takes the one-tile gap between cb and kb (fe 94 + kbo 6 carriers, where fe with
        # kbo's hand in the gap is 115 + 1: step 4, the unit's negotiation keeps the cheaper).
        # A link between makers is one inserter unless another net's belt holds the gap between
        # its two machines, and then it is still met
        belted = set(flat.nets) - direct - {"fe", "cu", "products"}
        self.assertLessEqual(len(belted), 1, belted)
        short = {l.split()[1].split(":")[0] for l in r.lines if l.startswith("short")}
        for n in belted:
            (drv, _i), = flat.nets[n].drivers
            (con, _j), = flat.nets[n].consumers
            a, b = (centres.tiles_of(CAT, lay.entities[k]) for k in (drv, con))
            near = {(x + dx, y + dy) for x, y in a for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            gap = {(x + dx, y + dy) for x, y in b for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            gap &= near
            held = {e.owner for e in r.layout.entities.values() if e.owner.startswith("~")
                    and e.owner != f"~{n}" and "belt" in e.name and centres.tiles_of(CAT, e) & gap}
            self.assertTrue(held, n)
            self.assertNotIn(n, short)
        chests = [e for e in lay.entities.values() if e.name.endswith("-chest")]
        self.assertEqual(sorted(e.name for e in chests),
                         ["passive-provider-chest", "requester-chest", "requester-chest"])
        carriers = sum(1 for k, e in r.layout.entities.items()
                       if k.startswith("~") and e.name in ("transport-belt", "underground-belt",
                                                           "splitter"))
        self.assertLessEqual(carriers, 200)

    def test_rorys_bus_reads_as_one_literal(self):
        # agent/docs/examples/bus4.json: his demo as placed, splitter priorities kept
        from fkcore import literal
        path = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                            "bus4.json")
        rows, _wires = literal.read_entities(path)
        self.assertEqual(len(rows), 227)
        splitters = [r for r in rows if r[0] == "splitter"]
        self.assertEqual(len(splitters), 12)
        self.assertTrue(all("input_priority" in r[4].get("config", "") for r in splitters))

    def test_two_sushi_chests_into_two_chests(self):
        # the lab game's shape (games/lab-kxm): each consumer must get every driver's item
        flat, lay = build("""
            a = Chest<requester, item=iron-plate>   @(2, 2)
            b = Chest<requester, item=copper-plate> @(2, 10)
            x = Chest<provider> @(16, 3)
            y = Chest<provider> @(16, 11)
            net mix: a, b -> x, y
        """)
        rep = connected(self, flat, route.route_layout(flat, lay, CAT))
        self.assertEqual((rep.nets["mix"].pairs, rep.nets["mix"].reached), (4, 4))

    def test_deterministic(self):
        text = TWO_SMELTERS + """
            sticks = AsmRow<n=1, recipe=iron-stick> @(16, 24)
            net plate: smelt, smelt2 -> pipes, sticks
        """
        a = route.route_layout(*build(text), CAT)
        b = route.route_layout(*build(text), CAT)
        self.assertEqual(dumps(a), dumps(b))


class Spm10Test(unittest.TestCase):
    """games/spm10/main.fk has no placement: the instances on its iron net and the mall's sushi
    output are shelf-packed here (hints set on the netlist), then the router lays every net it
    can reach and connect judges the two."""

    @classmethod
    def setUpClass(cls):
        flat = elaborate_file(SPM10, CAT)
        mine = set()
        for net in ("iron_plate", "mall_out"):
            n = flat.nets[net]
            mine |= {flat.machines[k].inst for k, _i in n.drivers + n.consumers}
        for path, inst in flat.insts.items():
            inst.hints["at"] = (0, 0, 0)
        boxes = {p: expand.fragment_of(flat, p, CAT)[0].box for p in sorted(mine)}
        sizes = {p: (b[2] - b[0] + 1, b[3] - b[1] + 1) for p, b in boxes.items()}
        x, y, row = 5, 5, 0
        for p in sorted(mine, key=lambda p: (sizes[p][0] <= 3, p)):    # rows first, then cells
            w, h = sizes[p]
            if x + w + 5 > 140:
                x, y, row = 5, y + row + 5, 0
            # its area's first cell on (x, y): the origin that far from it
            flat.insts[p].hints["at"] = (x - boxes[p][0], y - boxes[p][1], 0)
            x, row = x + w + (5 if w > 3 else 3), max(row, h)
        for path, inst in flat.insts.items():
            if path not in mine and inst.module is None:
                del inst.hints["at"]
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)
        cls.flat = flat
        cls.r = route.route_layout(flat, lay, CAT)
        cls.rep = connect.connect(cls.r.layout, CAT, connect.endpoints(flat))

    def test_the_iron_net_and_the_mall_output_connect(self):
        # the `routed` line of each net (3.9.5: with its links sized, mall_out's ground may take
        # a `group` retry too, which says so on a line of its own)
        lines = {l.split(":")[0].split()[-1]: l for l in self.r.lines if l.startswith("routed ")}
        self.assertTrue(lines["iron_plate"].startswith("routed    iron_plate: 1 -> 26,"),
                        lines["iron_plate"])
        self.assertTrue(lines["mall_out"].startswith("routed    mall_out: 20 -> 1,"),
                        lines["mall_out"])
        iron, out = self.rep.nets["iron_plate"], self.rep.nets["mall_out"]
        self.assertEqual((iron.status, iron.reached, iron.pairs), ("connected", 608, 608))
        self.assertEqual((out.status, out.reached, out.pairs), ("connected", 20, 20))
        self.assertEqual(self.rep.leaks, [])
        self.assertEqual(invariants(self.r, self.flat.nets), [])
        # every net the router laid connects its placed ends; the open ones lack unplaced ends
        for name in self.r.routed:
            net = self.rep.nets[name]
            self.assertTrue(net.connected or net.missing or any(
                d not in self.r.layout.entities or c not in self.r.layout.entities
                for d, c in net.unreached), (name, net.unreached[:3]))


class LabKxmTest(unittest.TestCase):
    """games/lab-kxm, the k -> m game applied on the lab surface: its flow on paper (no game link)
    writes the committed layout, and the one sushi net connects every driver to every chest."""

    def test_the_flow_on_paper(self):
        with tempfile.TemporaryDirectory(prefix="fkkxm-") as d:
            for name in ("kxm.fk", "lab.surface", "lab.build.py"):
                shutil.copy(os.path.join(LAB_KXM, name), d)
            with mock.patch.dict(os.environ, {"FK_LINK": "off"}):
                got = buildrun.run(os.path.join(d, "lab.build.py"), echo=lambda _l: None,
                                   resume=False)
            self.assertEqual(got.code, 0, got.log)
            ctx = got.load()
            for name in ("kxm.fkp", "lab.fkp"):
                with open(os.path.join(d, name), encoding="utf-8") as a, \
                        open(os.path.join(LAB_KXM, name), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), name)
        rep = steps.connect_layout(ctx.layouts["kxm"], CAT, connect.endpoints(ctx.flats["kxm"]))
        mix = rep.nets["mix"]
        self.assertEqual((mix.status, mix.reached, mix.pairs), ("connected", 6, 6))
        self.assertEqual(rep.leaks, [])
        self.assertEqual(sorted(ctx.flats["kxm"].nets["mix"].items),
                         ["copper-ore", "iron-gear-wheel", "iron-ore"])


PLATES = """
ore   = MinerRow<n=2, resource=iron-ore>   @(16, 6, rot 2)
coal  = MinerRow<n=1, resource=coal>       @(26, 3, rot 2)
smelt = SmelterRow<n=2, recipe=iron-plate, fuel=coal> @(6, 12)
a1 = Assembler<recipe=iron-gear-wheel>     @(5, 25)
a2 = Assembler<recipe=iron-gear-wheel>     @(11, 25)
a3 = Assembler<recipe=iron-gear-wheel>     @(17, 25)
net ore_: ore -> smelt
net fuel: coal -> smelt
net plates: smelt -> a1, a2, a3
"""


def committed(r):
    """{net: carriers} of a routed layout: what the next build's ``patch`` gets."""
    out = {}
    for e in r.layout.entities.values():
        if e.owner.startswith("~"):
            out.setdefault(e.owner[1:], []).append(e)
    return out


def standing(r, net, old):
    """How many of ``old`` (a net's committed carriers) stand unchanged in ``r``."""
    now = {(e.name, e.x, e.y, e.dir) for k, e in r.layout.entities.items()
           if k.startswith(f"~{net}/")}
    return sum((e.name, e.x, e.y, e.dir) in now for e in old)


class PatchTest(unittest.TestCase):
    """2.0 (Rory, 2026-10-21): "Pin what stands and make patch changes rather than regenerating
    the base". A net with an end added keeps its route and gets only the new branch."""

    def test_an_assembler_added_keeps_every_carrier(self):
        flat, lay = build(PLATES)
        first = route.route_layout(flat, lay, CAT)
        connected(self, flat, first)
        old = committed(first)
        flat, lay = build(PLATES.replace("a3 = Assembler", "a4 = Assembler<recipe=iron-gear-"
                                         "wheel> @(23, 25)\na3 = Assembler")
                          .replace("-> a1, a2, a3", "-> a1, a2, a3, a4"))
        r = route.route_layout(flat, lay, CAT, patch=old)
        connected(self, flat, r)                        # every pair joined, no LEAK
        self.assertEqual((r.routed, r.kept, r.again), ([], ["fuel", "ore_"], {}))
        # all 18 committed carriers of plates stand (100%); the belt's end runs on by 6 belts
        # to an inserter into a4: 18 of the patched route's 25 carriers are the old ones
        self.assertEqual(standing(r, "plates", old["plates"]), len(old["plates"]))
        self.assertEqual(r.patched, {"plates": "1 -> 4, a4.in1: ~plates/b14 extended, 6 belts, "
                                               "1 inserter; 18 of 18 carriers kept"})
        self.assertEqual(len(carriers(r, "plates")), 25)
        self.assertIn("patched   plates: 1 -> 4, a4.in1:", r.lines[2])

    def test_a_dropped_end_takes_its_branch_up(self):
        flat, lay = build(PLATES)
        old = committed(route.route_layout(flat, lay, CAT))
        flat, lay = build(PLATES.replace("-> a1, a2, a3", "-> a1, a3"))
        r = route.route_layout(flat, lay, CAT, patch=old)
        connected(self, flat, r)
        self.assertEqual(r.patched["plates"], "1 -> 2, 1 carrier taken up (no end of the net "
                                              "needs it now); 17 of 18 carriers kept")
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual([k for k, _v in rep.graph.pred.get("a2/m0", ())], [])  # nothing feeds a2

    def test_a_lone_hand_grows_a_belt_to_a_far_consumer(self):
        # one inserter from the chest into a stands; b is far off. 5.0 step 3: the net grows by
        # its own lane job over what stands, so the hand into a is kept and the chest gets a
        # belt to b (the patcher had no branch to take from a lone hand: the net was laid again
        # whole, with the same carriers). Since target 3 (PLAN-ROUTER step 2, inserter options
        # searched; "Changed 12-06 evening", carriers): the chest's new hand is a long one, priced
        # against a short one and the belts, so the belt starts a tile further on (16 -> 14;
        # belts)
        src = ("src = Chest<requester, item=iron-plate, rate=1/s> @(0, 1)\n"
               "a   = Assembler<recipe=iron-gear-wheel>         @(3, 1)\n"
               "b   = Assembler<recipe=iron-gear-wheel>         @(15, 7)\n"
               "na  = Chest<provider, limit=10>                 @(6, 1)\n"
               "net ga: a -> na\n")
        flat, lay = build(src + "net p: src -> a\n")
        old = committed(route.route_layout(flat, lay, CAT))
        self.assertEqual([e.name for e in old["p"]], ["fast-inserter"])
        flat, lay = build(src + "net p: src -> a, b\n")
        r = route.route_layout(flat, lay, CAT, patch=old)
        connected(self, flat, r)
        self.assertEqual((r.routed, r.kept, r.again), ([], ["ga"], {}))
        self.assertEqual(r.patched["p"], "1 -> 2, b.in1: 13 belts, 2 inserters; 1 of 1 "
                                         "carriers kept")
        self.assertEqual(len(carriers(r, "p")), 16)
        # the kept hand into a, b's long hand off the belt (b is asked the chest's 1/s), and the
        # chest's long hand onto it
        self.assertEqual(sorted(e.name for e in carriers(r, "p") if "inserter" in e.name),
                         ["fast-inserter", "long-handed-inserter", "long-handed-inserter"])
        self.assertEqual([e.name for e in r.layout.entities.values() if e.key == old["p"][0].key],
                         ["fast-inserter"])

    def test_a_start_whose_leg_does_not_attach_is_not_the_last_word(self):
        # 5.0 step 3: a4 beside the trunk's down-run, no room for a hand between. The cheapest
        # leg cuts a splitter whose other half takes the very tile a4's hand needs, so it does
        # not attach; the search goes on from the next start (it failed the net here: "the
        # lanes break at a4/m0", 6 of 8 pairs, where the patcher laid a branch)
        flat, lay = build(PLATES)
        old = committed(route.route_layout(flat, lay, CAT, costs="carry=off"))
        flat, lay = build(PLATES.replace("a3 = Assembler", "a4 = Assembler<recipe=iron-gear-"
                                         "wheel> @(3, 19)\na3 = Assembler")
                          .replace("-> a1, a2, a3", "-> a1, a2, a3, a4"))
        r = route.route_layout(flat, lay, CAT, patch=old, costs="carry=off")
        connected(self, flat, r)
        self.assertEqual((r.routed, r.kept, r.again, r.failed), ([], ["fuel", "ore_"], {}, {}))
        self.assertRegex(r.patched["plates"], r"^1 -> 4, a4\.in1: a splitter in place of "
                                              r"~plates/b\d+, \d+ belts, (2 underground ends, )?1 "
                                              r"inserter; 17 of 18 carriers kept$")

    def test_a_hand_alone_off_what_stands(self):
        # 5.0 step 3: a new consumer within a hand's reach of the standing route gets one
        # inserter and no belt, before any splitter: a long hand off a belt three tiles away,
        # and a hand off an underground exit (growth cut a splitter and laid 2 to 8 belts for a
        # short hand in these, and took a standing belt up). The new end is asked 1/s, what a
        # long hand carries (a gear assembler at full speed takes 2/s, and is then given a
        # branch of its own)
        chest = ("src = Chest<requester, item=iron-plate, rate=2/s> @(0, 10)\n"
                 "a1 = Assembler<recipe=iron-gear-wheel>     @(5, 25)\n"
                 "a2 = Assembler<recipe=iron-gear-wheel>     @(11, 25)\n"
                 "a3 = Assembler<recipe=iron-gear-wheel>     @(17, 17)\n"
                 "net plates: src -> a1, a2, a3\n")
        flat, lay = build(chest)
        old = committed(route.route_layout(flat, lay, CAT, costs="carry=off"))
        for at, frm in (((3, 5), "b0"), ((7, 21), "b9"), ((7, 29), "u1")):
            with self.subTest(at=at):
                flat, lay = build(chest.replace("a3 = Assembler", "a4 = Assembler<recipe=iron-"
                                                f"gear-wheel> @({at[0]}, {at[1]})\na3 = Assembler")
                                  .replace("-> a1, a2, a3", "-> a1, a2, a3, a4 rate=1/s"))
                r = route.route_layout(flat, lay, CAT, patch=old, costs="carry=off")
                connected(self, flat, r)
                n = len(old["plates"])
                self.assertEqual(r.patched, {"plates": f"1 -> 4, a4.in1: an inserter from "
                                                       f"~plates/{frm} (~plates/i4); {n} of {n} "
                                                       f"carriers kept"})
                self.assertEqual(standing(r, "plates", old["plates"]), n)
                self.assertEqual(len(carriers(r, "plates")), n + 1)

    def test_a_patch_that_cannot_be_laid_routes_the_net_again(self):
        # 2.0.74 (the 10-30 run's MIL step: four mains re-laid, 549 belts short, the base
        # stopped): a BELT net whose new branch can't be laid is held, not laid again: its belts
        # stand as they are, only the new end fails, and again= lays it again on purpose
        flat, lay = build(PLATES)
        old = committed(route.route_layout(flat, lay, CAT))
        flat, lay = build(PLATES.replace("a3 = Assembler", "a4 = Assembler<recipe=iron-gear-"
                                         "wheel> @(23, 25)\na3 = Assembler")
                          .replace("-> a1, a2, a3", "-> a1, a2, a3, a4"))
        real = route._lane_job

        def no_growth(*a, **k):
            # 5.0 step 3: the lane job over what stands finds no way (the net's own job, routed
            # whole, is untouched)
            return (None, "no way") if k.get("standing") else real(*a, **k)
        with mock.patch.object(route, "_lane_job", side_effect=no_growth):
            r = route.route_layout(flat, lay, CAT, patch=old)
        self.assertEqual((r.routed, r.patched, r.again), ([], {}, {}))
        self.assertRegex(r.failed["plates"], r"^its standing route is kept as it is \((\d+) of "
                                             r"\1 carriers\), the new end is not joined: the "
                                             r"lane search does not join the new end to what "
                                             r"stands \(no way\); "
                                             r"to lay the net again whole: "
                                             r"route\(d, again=\['plates'\]\), or fk unroute "
                                             r"GAME plates$")
        now = {(e.name, e.x, e.y, e.dir) for e in r.layout.entities.values()
               if e.owner == "~plates"}
        self.assertEqual(now, {(e.name, e.x, e.y, e.dir) for e in old["plates"]})
        # FRICTION 11-11 (the bootstrap stages): `--retry-failed always` lays it again whole
        # rather than hold it (a port moved, and w_cu stood 1 of 4 pairs through every retry)
        with mock.patch.object(route, "_lane_job", side_effect=no_growth):
            r = route.route_layout(flat, lay, CAT, patch=old, retry="always")
        self.assertNotIn("plates", r.failed)
        self.assertIn("plates", r.routed)
        self.assertIn("patching it failed", r.again["plates"])


class RedgreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = elaborate_file(REDGREEN, CAT)
        lay, cls.notes = expand.expand_factory(cls.flat, CAT)
        lay = centres.enter(lay, CAT)
        # 3.0: redgreen is dense; its ins_ needs ~4-5 s of group work (its build script says so)
        cls.r = route.route_layout(cls.flat, lay, CAT, group_budget=10)
        cls.rep = connect.connect(cls.r.layout, CAT, connect.endpoints(cls.flat))

    def test_every_net_routes_and_connects_without_leak(self):
        self.assertEqual(self.notes, [])
        self.assertEqual(self.r.failed, {})
        self.assertEqual(len(self.r.routed), 12)
        self.assertEqual(invariants(self.r, self.flat.nets), [])
        self.assertEqual({x.status for x in self.rep.nets.values()}, {"connected"})
        self.assertEqual(self.rep.leaks, [])
        self.assertEqual(self.rep.checks, [])          # no UNROUTED, OPEN or LEAK

    def test_counts(self):
        routes = [e for k, e in self.r.layout.entities.items() if k.startswith("~")]
        self.assertEqual(len(self.r.layout.entities), 566 + len(routes))
        print(f"\nredgreen routed: {len(routes)} route carriers "
              f"({sum(e.name == 'transport-belt' for e in routes)} belts, "
              f"{sum(e.name == 'underground-belt' for e in routes)} underground ends, "
              f"{sum(e.name == 'splitter' for e in routes)} splitters), "
              f"{self.r.passes} passes; {self.rep.summary()}")


if __name__ == "__main__":
    unittest.main()
