"""fkcore.robots: roboports over a factory's logistic chests, and the surface's no-robots check."""
import os
import shutil
import tempfile
import unittest

from fkcore import compose, expand, fkp, lang, robots
from fkcore import script as scriptmod
from fkcore import surface as surfacemod
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.transform import Transform

CAT = Catalog.load()
GEARS = """
inbox = Chest<requester, item=iron-plate, rate=1.25/s> @(2, 2)
gears = AsmRow<n=2, recipe=iron-gear-wheel>           @(6, 2)
box   = Chest<provider>                               @(2, 12)
net plates_in: inbox -> gears
net gear:      gears -> box
"""


def gears_layout():
    f = lang.parse(GEARS, "gears.fk")
    lay, _ = expand.expand_factory(elaborate(f, dict(f.modules), CAT, "gears"), CAT)
    lay.name = "gears"
    return lay


def surface(lay, at, kit=True):
    b = lay.box
    text = f"fkp 2 surface nauvis\nplot gears origin {at[0]},{at[1]} rot 0 box {b[0]},{b[1]} {b[2]},{b[3]}\n"
    if kit:
        text += "cover kit robots\ne kit/r0 roboport 8,8\n"
    return compose.compose(fkp.loads(text), {"gears": lay}, CAT)


class RobotsTest(unittest.TestCase):
    def test_one_roboport_covers_the_chests(self):
        lay, rep = robots.apply_robots(gears_layout(), CAT)
        ports = [e for e in lay.entities.values() if e.name == "roboport"]
        self.assertEqual(len(ports), 1)
        self.assertEqual((rep.chests, rep.covered, rep.checks), (2, 2, []))
        self.assertEqual(ports[0].key, "robots/r0")
        self.assertIn("robots", lay.covers)
        self.assertEqual(fkp.invariants(lay, CAT), [])
        again, _ = robots.apply_robots(lay, CAT)                  # a rerun replaces its own
        self.assertEqual(fkp.dumps(again), fkp.dumps(lay))

    def test_a_factory_in_reach_joins_the_kit_network(self):
        lay, _ = robots.apply_robots(gears_layout(), CAT)
        lines, checks = robots.check_surface(surface(lay, (14, -14)), CAT)
        self.assertEqual(checks, [], lines)
        self.assertIn("1 logistic network", lines[0])

    def test_a_factory_out_of_reach_is_reported(self):
        lay, _ = robots.apply_robots(gears_layout(), CAT)
        lines, checks = robots.check_surface(surface(lay, (200, -14)), CAT)
        self.assertTrue(any(c.code == "no-robots" for c in checks), lines)
        self.assertIn("2 logistic networks", lines[0])

    def test_no_kit_roboport_judges_nothing(self):
        lay, _ = robots.apply_robots(gears_layout(), CAT)
        lines, checks = robots.check_surface(surface(lay, (14, -14), kit=False), CAT)
        self.assertEqual(checks, [])
        self.assertIn("nothing to judge against", lines[0])


GATED = ("fkp 2 factory t\nbox 0,0 79,11\ninst m Literal origin 0,0 rot 0 sig -\n"
         "e m/c0 passive-provider-chest 2,2\n"
         "e m/i0 long-handed-inserter 2,3 N logistic=pipe<100\n"
         "e m/i1 long-handed-inserter 70,3 N logistic=iron-chest<20\n")


def lab_surface(lay):
    """``lay`` as the one plot of a surface with no roboport of its own (a lab slot)."""
    b = lay.box
    return compose.compose(fkp.loads(f"fkp 2 surface lab\nplot t origin 0,0 rot 0 box {b[0]},{b[1]} {b[2]},{b[3]}\n"),
                           {"t": lay}, CAT)


class LogisticGateTest(unittest.TestCase):
    """90-keep (11-22): a hand with a logistic condition reads the logistic network it stands in.
    In the lab Mall1's four capped hands more than 25 tiles from its one roboport had no network
    and stood disabled_by_control_behavior for good; with no roboport all eight did."""

    def test_cover_robots_covers_a_gate_like_a_chest(self):
        lay, rep = robots.apply_robots(fkp.loads(GATED), CAT)
        ports = [e for e in lay.entities.values() if e.name == "roboport"]
        self.assertEqual(len(ports), 2)                       # one by the chest, one by the far hand
        def at(e):                                            # the game's position of it
            return CAT.centre_of(e.name, lay.xy(e), lay.dir(e))
        for key in ("m/i0", "m/i1"):
            ex, ey = at(lay.entities[key])
            self.assertTrue(any(abs(ex - at(p)[0]) <= 25 and abs(ey - at(p)[1]) <= 25
                                for p in ports), key)
        self.assertEqual((rep.chests, rep.covered, rep.gates, rep.gates_covered, rep.checks),
                         (1, 1, 2, 2, []))
        self.assertIn("1/1 logistic chests inside a logistic area; 2/2 logistic= gates inside "
                      "one", rep.summary())

    def test_the_callers_gates_stand_in_for_the_attribute_and_dnp_asks_for_nothing(self):
        bare = GATED.replace(" logistic=pipe<100", "").replace(" logistic=iron-chest<20", "")
        _lay, rep = robots.apply_robots(fkp.loads(bare), CAT)
        self.assertEqual((len(rep.roboports), rep.gates), (1, 0))
        _lay, rep = robots.apply_robots(fkp.loads(bare), CAT, gates={"m/i1"})
        self.assertEqual((len(rep.roboports), rep.gates, rep.gates_covered), (2, 1, 1))
        _lay, rep = robots.apply_robots(fkp.loads(GATED), CAT, gates=set())   # the source has none
        self.assertEqual((len(rep.roboports), rep.gates), (1, 0))
        dnp = GATED.replace("logistic=iron-chest<20", "logistic=iron-chest<20 dnp=1")
        # a DNP gate is laid out for like a DNP chest (91-stage-cover): its roboport stands
        # where the full design has it, DNP while only DNP things need it, and no line is drawn
        lay, rep = robots.apply_robots(fkp.loads(dnp), CAT)
        self.assertEqual((len(rep.roboports), rep.dnp, rep.gates, rep.gates_covered, rep.checks),
                         (2, 1, 1, 1, []))
        full, _rep = robots.apply_robots(fkp.loads(GATED), CAT)
        where = lambda l: sorted(l.xy(e) for e in l.entities.values() if e.name == "roboport")
        self.assertEqual(where(lay), where(full))
        self.assertEqual(sorted(bool(e.attrs.get("dnp")) for e in lay.entities.values()
                                if e.name == "roboport"), [False, True])
        _lines, checks = robots.check_surface(lab_surface(fkp.loads(dnp)), CAT, free=True)
        self.assertEqual([c.where for c in checks], ["lab lab:t/m/i0"])    # the built one only
        _lay, rep = robots.apply_robots(fkp.loads(dnp), CAT, trim=False)
        self.assertEqual((len(rep.roboports), rep.dnp), (2, 0))

    def test_a_gate_no_spot_reaches_is_a_no_robots_line(self):
        every = {(x, y) for x in range(80) for y in range(12)}
        _lay, rep = robots.apply_robots(fkp.loads(GATED), CAT, keep_out=every)
        self.assertEqual((rep.gates, rep.gates_covered), (2, 0))
        msgs = {c.where: c.msg for c in rep.checks}
        self.assertEqual({c.where: c.code for c in rep.checks},
                         {"m/c0": "no-robots", "m/i0": "logistic-out-of-range",
                          "m/i1": "logistic-out-of-range"})
        self.assertIn("LOGISTIC OUT OF RANGE: its logistic condition reads no network, so it "
                      "never fires", msgs["m/i1"])
        self.assertNotIn("gate", msgs["m/c0"])

    def test_the_surface_check_names_a_gate_outside_every_logistic_area(self):
        one = fkp.loads(GATED + "e m/port roboport 6,6\n")       # as designed: one Roboport
        lines, checks = robots.check_surface(lab_surface(one), CAT, free=True)
        self.assertIn("nothing to judge against", lines[0])       # the chests, as before
        self.assertIn("  logistic= gates: 1/2 inside a logistic area of the design's 1 roboport; "
                      "LOGISTIC OUT OF RANGE: 1 never fire", lines)
        c, = checks
        self.assertEqual((c.code, c.where), ("logistic-out-of-range", "lab lab:t/m/i1"))
        self.assertIn("LOGISTIC OUT OF RANGE: long-handed-inserter at 70,3 has logistic=iron-chest<20 and is outside "
                      "every logistic area: it reads no network, so it never fires", c.msg)
        self.assertIn("put a `Roboport` in the design within 25 tiles", c.msg)

    def test_no_roboport_at_all_names_every_gate_and_a_second_roboport_clears_them(self):
        _lines, checks = robots.check_surface(lab_surface(fkp.loads(GATED)), CAT, free=True)
        self.assertEqual([c.where for c in checks], ["lab lab:t/m/i0", "lab lab:t/m/i1"])
        _lines, checks = robots.check_surface(lab_surface(fkp.loads(GATED)), CAT)
        self.assertIn("`cover robots` lays one for it", checks[0].msg)   # not a free surface
        two = fkp.loads(GATED + "e m/port roboport 6,6\ne m/port2 roboport 60,6\n")
        lines, checks = robots.check_surface(lab_surface(two), CAT, free=True)
        self.assertEqual(checks, [])
        self.assertIn("  logistic= gates: 2/2 inside a logistic area of the design's 2 roboports",
                      lines)

    def test_the_flow_covers_the_capped_hands_of_the_source_and_a_free_surface_gets_the_line(self):
        d = tempfile.mkdtemp(prefix="fkgates-")
        self.addCleanup(shutil.rmtree, d, True)
        src = ("gears = Assembler<recipe=iron-gear-wheel> @(61, 5)\n"
               "fein  = Chest<plain> @(56, 5)\nbox = Chest<plain> @(66, 5)\n"
               "far   = Chest<provider> @(2, 5)\n"
               "net fe: fein -> gears\nnet gear: gears -> box\n"
               "set gears.out: logistic=iron-gear-wheel<50\n")
        files = {"gears.fk": src,
                 "nauvis.surface": "surface nauvis\nterrain none\n"
                                   "place gears = gears origin 0,0 rot 0 box 0,0 79,15\n",
                 "nauvis.build.fkb": "unread hand=fast-inserter pole=medium-electric-pole\n"
                                     "read_surface nauvis\nread_terrain none\nelaborate\n"
                                     "place\nroute --ug yellow\ncover robots\nfloorplan\nreport_checks\n"}
        for name, text in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        script = os.path.join(d, "nauvis.build.fkb")
        code, ctx = scriptmod.run_fkb(script, cat=CAT, echo=lambda _l: None, resume=False)
        self.assertEqual(code, 0, ctx.log)
        with open(os.path.join(d, "out", "cover_robots.txt"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("2 roboports; 1/1 logistic chests inside a logistic area; 1/1 logistic= "
                      "gates inside one", text)
        self.assertEqual([c for _s, c in ctx.found
                          if c.code in ("no-robots", "logistic-out-of-range")], [])
        # the same design on a free surface: cover robots places nothing, the floorplan says so
        with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("surface nauvis\nfree\nterrain none\nplace gears = gears origin 0,0 rot 0 box 0,0 79,15\n")
        shutil.rmtree(os.path.join(d, "out"), True)
        for name in os.listdir(d):
            if name.endswith(".fkp"):
                os.remove(os.path.join(d, name))
        code, ctx = scriptmod.run_fkb(script, cat=CAT, echo=lambda _l: None, resume=False)
        self.assertEqual(code, 0, ctx.log)
        dead = [c for _s, c in ctx.found if c.code == "logistic-out-of-range"]
        self.assertEqual(len(dead), 1, dead)
        self.assertTrue(any("!! LOGISTIC OUT OF RANGE: 1 never fire" in ln for ln in ctx.log),
                        ctx.log)                                  # the step's one-line summary
        with open(os.path.join(d, "out", "report_checks.txt"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("!! LOGISTIC OUT OF RANGE: 1 logistic condition outside every logistic "
                      "area never fire", text)
        self.assertIn("  limit     gears ", text)
        self.assertIn("has logistic=iron-gear-wheel<50 and is outside every logistic area",
                      dead[0].msg)
        self.assertIn("put a `Roboport` in the design", dead[0].msg)


FAR = ("fkp 2 factory t\nbox 0,0 79,11\ninst m Literal origin 0,0 rot 0 sig -\n"
       "e m/c0 passive-provider-chest 2,2\n")


class PinnedRoboportsTest(unittest.TestCase):
    """1.7 (Rory, 2026-10-21: pin and patch): a rebuild keeps the roboports that stand, so the
    robot network doesn't move under a factory that only grew."""

    def own(self, lay):
        return {(e.key, e.name) + lay.xy(e) for e in lay.entities.values() if e.owner == "robots"}

    def test_a_pinned_roboport_and_its_chest_stay_and_new_ones_only_fill_gaps(self):
        first, _rep = robots.apply_robots(fkp.loads(FAR), CAT, storage="storage-chest")
        self.assertEqual({k for k, *_r in self.own(first)}, {"robots/r0", "robots/s0"})
        grown = fkp.loads(FAR + "e m/c1 passive-provider-chest 70,2\n")
        # the committed ones, brought into the new layout's node
        pinned = [grown.entity(e.key, e.name, *first.xy(e), attrs=dict(e.attrs))
                  for e in first.entities.values() if e.owner == "robots"]
        out, rep = robots.apply_robots(grown, CAT, storage="storage-chest", pinned=pinned)
        self.assertTrue(self.own(first) <= self.own(out))
        self.assertEqual({k for k, *_r in self.own(out)},
                         {"robots/r0", "robots/s0", "robots/r1", "robots/s1"})
        self.assertEqual((rep.pinned, rep.covered, rep.chests), (1, 2, 2))
        self.assertIn("2 roboports (1 kept where they stand), 2 storage chests", rep.summary())
        self.assertEqual(fkp.invariants(out, CAT), [])

    def test_a_pinned_roboport_that_reaches_no_chest_goes(self):
        lay = fkp.loads(FAR)
        far = [lay.entity("robots/r0", "roboport", 70, 6),
               lay.entity("robots/s0", "storage-chest", 67, 4)]
        out, rep = robots.apply_robots(lay, CAT, storage="storage-chest", pinned=far)
        port, = [e for e in out.entities.values() if e.name == "roboport"]
        self.assertLess(out.xy(port)[0], 30)                      # by the chest, laid anew
        self.assertEqual(rep.pinned, 0)
        self.assertNotIn(("robots/s0", "storage-chest", 67, 4), self.own(out))

    def test_a_pinned_roboport_under_a_new_entity_goes(self):
        first, _rep = robots.apply_robots(fkp.loads(FAR), CAT)
        port, = [e for e in first.entities.values() if e.name == "roboport"]
        px, py = first.xy(port)
        # an assembler over the roboport's middle (its origin cell, the roboport's sides even)
        over = fkp.loads(FAR + f"e m/a assembling-machine-1 {px - 1},{py - 1} "
                               "recipe=iron-gear-wheel\n")
        out, rep = robots.apply_robots(over, CAT, pinned=[over.entity(port.key, port.name, px, py)])
        self.assertEqual(rep.pinned, 0)
        self.assertNotIn((px, py), {out.xy(e) for e in out.entities.values()
                                    if e.name == "roboport"})
        self.assertEqual(fkp.invariants(out, CAT), [])


KIT = [fkp.Layout("surface", "nauvis").entity("kit/r0", "roboport", 8, 8)]


def places(at, rot=0, size=(14, 14)):
    """The gears plot whose box on the surface has ``at`` as its first cell: its area the
    factory's ``size`` columns and rows from its origin, the origin that far from ``at``."""
    area = (0, 0, size[0] - 1, size[1] - 1) if rot % 2 == 0 else (0, 0, size[1] - 1, size[0] - 1)
    low = Transform(0, 0, rot).box(area)
    return {"gears": surfacemod.Place("gears", "gears", at[0] - low[0], at[1] - low[1], area, rot)}


class SurfaceNetworkTest(unittest.TestCase):
    """1.2 (the 0534 run): cover robots counts the surface's network, as no-robots does. A factory
    whose chests the kit roboport already reaches got a roboport of its own (the stock held 4),
    so the player turned cover robots off."""

    def test_the_kit_network_serves_a_factory_in_its_square(self):
        lay = gears_layout()
        near = robots.served(places((14, -14)), KIT, {"gears": lay}, "gears", CAT)
        self.assertEqual(near, [(-6, 22, 25.0)])             # the kit's origin, in gears' frame
        out, rep = robots.apply_robots(lay, CAT, served=near, storage="storage-chest")
        self.assertEqual([e for e in out.entities.values() if e.owner == "robots"], [])
        self.assertEqual((rep.chests, rep.covered, rep.served), (2, 2, 2))
        self.assertIn("0 roboports; 2/2 logistic chests inside a logistic area (2 of them in "
                      "the surface network's)", rep.summary())

    def test_out_of_reach_a_roboport_and_a_storage_chest_beside_it(self):
        lay = gears_layout()
        near = robots.served(places((200, -14)), KIT, {"gears": lay}, "gears", CAT)
        self.assertEqual(near, [])
        out, rep = robots.apply_robots(lay, CAT, served=near, storage="storage-chest")
        port, = [e for e in out.entities.values() if e.name == "roboport"]
        chest, = [e for e in out.entities.values() if e.key == "robots/s0"]
        self.assertEqual(chest.name, "storage-chest")
        px, py = out.xy(port)
        ring = {(x, y) for x in range(px - 3, px + 3)
                for y in range(py - 3, py + 3)} - out.cells(CAT, port)
        self.assertIn(out.xy(chest), ring)                       # beside the roboport
        self.assertEqual(fkp.invariants(out, CAT), [])
        self.assertIn("1 roboports, 1 storage chests beside them", rep.summary())
        again, rep2 = robots.apply_robots(out, CAT, served=near, storage="storage-chest")
        self.assertEqual(fkp.dumps(again), fkp.dumps(out))      # a rerun replaces its own
        self.assertEqual(rep2.chests, 2)                         # its own chest is not a chest to serve

    def test_a_turned_plot_gets_the_square_in_its_own_frame(self):
        lay = gears_layout()
        for rot in range(4):
            where = places((14, -14), rot)
            (fx, fy, _r), = robots.served(where, KIT, {"gears": lay}, "gears", CAT)
            # a plot turns its factory about the plot's origin
            (x, y), _d = compose.place_piece(CAT, "roboport", (fx, fy), None,
                                             where["gears"].transform())
            self.assertEqual((x, y), (8, 8), rot)

    def test_the_flow_counts_the_kit_roboport_of_the_surface_fkp(self):
        d = tempfile.mkdtemp(prefix="fkrobots-")
        self.addCleanup(shutil.rmtree, d, True)
        files = {"gears.fk": GEARS,
                 "nauvis.surface": "surface nauvis\nterrain none\n"
                                   "place gears = gears origin 14,-14 rot 0 box 0,0 19,15\n",
                 "nauvis.fkp": "fkp 2 surface nauvis\ncover kit robots\ne kit/r0 roboport 8,8\n",
                 "nauvis.build.fkb": "unread hand=fast-inserter pole=medium-electric-pole\n"
                                     "read_surface nauvis\nread_terrain none\nelaborate\n"
                                     "place\nroute --ug yellow\ncover robots\nfloorplan\nreport_checks\n"}
        for name, text in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        script = os.path.join(d, "nauvis.build.fkb")

        def cover_txt():
            code, ctx = scriptmod.run_fkb(script, cat=CAT, echo=lambda _l: None, resume=False)
            self.assertEqual(code, 0, ctx.log)
            with open(os.path.join(d, "out", "cover_robots.txt"), encoding="utf-8") as fh:
                return fh.read(), ctx

        text, ctx = cover_txt()
        self.assertIn("0 roboports; 2/2 logistic chests inside a logistic area (2 of them in "
                      "the surface network's)", text)
        self.assertFalse([c for _s, c in ctx.found if c.code == "no-robots"])
        with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(files["nauvis.surface"].replace("14,-14", "200,-14"))
        text, ctx = cover_txt()
        self.assertIn("1 roboports; 2/2 logistic chests", text)     # 3.0 (U5): no storage chest
        self.assertNotIn("storage chests beside", text)


class OverStockTest(unittest.TestCase):
    """5.0.23 (exp10 12-09): a chest outside every logistic area made the robots step lay a sixth
    roboport on a kit of five, and the build report said nothing; the bill only set what was new
    against the committed layout (1) against the stock (5)."""

    def write(self, d, name, text):
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def game(self, stock, tick):
        d = tempfile.mkdtemp(prefix="fkover-")
        self.addCleanup(shutil.rmtree, d, True)
        # out of the kit roboport's reach: the step lays one roboport of its own
        files = {"gears.fk": GEARS,
                 "nauvis.surface": "surface nauvis\nterrain none\n"
                                   "place gears = gears origin 200,-14 rot 0 box 0,0 19,15\n",
                 "nauvis.fkp": "fkp 2 surface nauvis\ncover kit robots\ne kit/r0 roboport 8,8\n",
                 "nauvis.build.fkb": "unread hand=fast-inserter pole=medium-electric-pole\n"
                                     "read_surface nauvis\nread_terrain none\nelaborate\n"
                                     "place\nroute --ug yellow\ncover robots\nfloorplan\nreport_checks\n"
                                     "write_layout\n",
                 os.path.join("out", "stock.json"): (
                     '{"tick": %s, "networks": 1, "read_at": 0, "what": "test", "stock": %s}\n'
                     % ("null" if tick is None else tick, stock))}
        for name, text in files.items():
            self.write(d, name, text)
        return os.path.join(d, "nauvis.build.fkb")

    def build(self, script):
        said = []
        code, ctx = scriptmod.run_fkb(script, cat=CAT, echo=said.append, resume=False)
        self.assertEqual(code, 0, ctx.log)
        with open(os.path.join(os.path.dirname(script), "out", "cover_robots.txt"),
                  encoding="utf-8") as fh:
            return fh.read(), [c for _s, c in ctx.found if c.code == "over-stock"], said

    def test_a_roboport_past_the_kit_is_a_check_and_short_in_the_bill(self):
        text, over, said = self.build(self.game('{"roboport": 0}', 0))
        self.assertEqual(len(over), 1, over)
        self.assertEqual(over[0].where, "gears roboport")
        msg = ("cover robots: 1 roboport laid, stock 0: 1 over the kit (robots/r0 added for "
               "passive-provider-chest box/c0 at 2,12 (map 202,-2) outside every other "
               "logistic area, and 1 more)")
        self.assertIn(msg, over[0].msg)
        self.assertIn(msg, text)
        bill = "\n".join(said)
        self.assertIn("short[roboport=1] " + msg, bill)
        self.assertIn("the whole layout against the kit (the stock read at tick 0): short[", bill)

    def test_a_kit_that_holds_it_says_nothing(self):
        _text, over, said = self.build(self.game('{"roboport": 1}', 0))
        self.assertEqual(over, [])
        self.assertNotIn("short[roboport", "\n".join(said))

    def test_a_later_stock_counts_what_is_new_against_the_committed_layout(self):
        script = self.game('{"roboport": 0}', 9000)
        _text, over, _said = self.build(script)
        self.assertEqual(len(over), 1)                 # no committed layout: all of it is new
        self.assertIn("1 roboport new against the committed layout, stock 0: 1 over the stock",
                      over[0].msg)
        _text, over, _said = self.build(script)        # it stands as committed now
        self.assertEqual(over, [])

    def test_no_stock_read_counts_nothing(self):
        script = self.game('{}', 0)
        os.remove(os.path.join(os.path.dirname(script), "out", "stock.json"))
        _text, over, _said = self.build(script)
        self.assertEqual(over, [])


class StockOverTest(unittest.TestCase):
    """``stock.over``, as a script says it of ``robots.ports`` and ``power.poles``."""

    def test_the_tool_result_counted_against_the_kit(self):
        from fkcore import stock
        lay = gears_layout()
        got = robots.ports(lay, CAT)
        self.assertEqual(len(got.ports), 1)
        with_ = lay.with_(got)
        kit = stock.Stock({"roboport": 0}, tick=0)
        over = stock.over(with_, CAT, kit, laid=got.new)
        self.assertEqual([(o.item, o.count, o.stock, o.over) for o in over],
                         [("roboport", 1, 0, 1)])
        self.assertTrue(over[0].text("robots.ports").startswith(
            "robots.ports: 1 roboport laid, stock 0: 1 over the kit"))
        self.assertEqual(stock.over(with_, CAT, stock.Stock({"roboport": 1}, tick=0),
                                    laid=got.new), [])
        self.assertEqual(stock.over(with_, CAT, None, laid=got.new), [])
        # an item a partial read did not read is not called over
        self.assertEqual(stock.over(with_, CAT, stock.Stock({}, tick=0, partial=True),
                                    laid=got.new), [])
        # against a later stock, a committed roboport at the same spot is not new
        later = stock.Stock({"roboport": 0}, tick=600)
        self.assertEqual(stock.over(with_, CAT, later, laid=got.new, previous=with_), [])
        self.assertEqual(len(stock.over(with_, CAT, later, laid=got.new, previous=lay)), 1)

    def test_poles_too(self):
        from fkcore import power, stock
        lay = gears_layout()
        got = power.poles(lay, CAT)
        n = len(got.poles)
        self.assertGreater(n, 1)
        over = stock.over(lay.with_(got), CAT, {"medium-electric-pole": n - 1}, laid=got.new)
        # a plain dict is a stock of unknown tick: every row is new without a committed layout
        self.assertEqual([(o.item, o.over, o.basis) for o in over],
                         [("medium-electric-pole", 1, "new")])


def standing(x, y, powered=True):
    return robots.Standing("roboport", x, y, 25.0, 55.0, powered)


class StandingReportTest(unittest.TestCase):
    """3.1 (Rory 11-08): an agent that built too many roboports runs ``fk robots`` and sees how
    few would do. A pure read: the surface's roboports against the design's logistic chests."""
    CHESTS = [("nauvis:a/in/c0", "requester-chest", 10, 10),            # origin cells
              ("nauvis:a/out/c1", "passive-provider-chest", 40, 10),
              ("nauvis:b/in/c0", "requester-chest", 90, 10),
              ("nauvis:far/c0", "requester-chest", 300, 10)]
    # (a roboport's origin cell is its middle: its sides are even)
    # 20,10 and 30,10 both cover c0 and c1; 50,10 covers c1 only; 80,10 covers b/c0; 120,10
    # covers nothing but bridges 80,10 to 160,10, which covers nothing either; 300,10 has no power
    PORTS = [standing(20, 10), standing(30, 10), standing(50, 10), standing(80, 10),
             standing(120, 10), standing(160, 10), standing(300, 10, powered=False)]

    def test_coverage_redundancy_and_a_minimal_set(self):
        rep = robots.report(self.PORTS, self.CHESTS, CAT)
        self.assertEqual((len(rep.standing), len(rep.powered), len(rep.unpowered)), (7, 6, 1))
        self.assertEqual([c[0] for c in rep.uncovered], ["nauvis:far/c0"])    # no power there
        self.assertEqual(rep.networks, 1)
        # one of 20,10 / 30,10 goes, 50,10 goes (c1 has the other), 160,10 reaches no chest and
        # is a leaf; 120,10 would split nothing once 160,10 is gone, and reaches no chest either
        gone = {p.at for p in rep.redundant}
        self.assertEqual(len(rep.redundant), 4, gone)
        self.assertTrue(gone & {"20,10", "30,10"} and not gone >= {"20,10", "30,10"}, gone)
        self.assertTrue({"50,10", "160,10", "120,10"} <= gone, gone)
        self.assertNotIn("80,10", gone)                      # the only one reaching b/c0
        self.assertEqual(len(rep.minimal), 3)                # c0+c1 together, b/c0, far/c0
        lines = rep.lines("nauvis")
        self.assertIn("robots nauvis: 7 roboports stand (6 with power, 1 network); 4 logistic "
                      "chests in the design", lines[0])
        self.assertIn("covered: 3 of 4 chests inside a powered roboport's logistic square; "
                      "uncovered: far/c0 at 300,10", lines[1])
        self.assertIn("redundant: 4 of the 6 powered", lines[2])
        self.assertIn("2 of them reach no chest", lines[2])
        self.assertIn("minimal: 3 roboports would cover every chest", lines[3])
        self.assertIn("without power: 1 (they serve nothing): 300,10", lines[4])
        self.assertIn("nothing changed", lines[-1])

    def test_a_bridge_between_covering_roboports_is_not_redundant(self):
        # 20,10 covers c0; 120,10 covers a chest of its own; 70,10 covers nothing but joins them
        chests = [self.CHESTS[0], ("nauvis:b/c", "requester-chest", 130, 10)]
        rep = robots.report([standing(20, 10), standing(70, 10), standing(120, 10)], chests, CAT)
        self.assertEqual(rep.networks, 1)
        self.assertEqual(rep.redundant, [])
        self.assertEqual(len(rep.minimal), 2)

    def test_an_area_cuts_chests_and_the_roboports_that_serve_it(self):
        rep = robots.report(self.PORTS, self.CHESTS, CAT, area=(0, 0, 59, 19))
        self.assertEqual([c[0] for c in rep.chests], ["nauvis:a/in/c0", "nauvis:a/out/c1"])
        self.assertEqual({p.at for p in rep.standing}, {"20,10", "30,10", "50,10", "80,10"})
        self.assertEqual(rep.uncovered, [])
        self.assertIn("area 0,0,59,19", rep.lines("nauvis")[0])
        empty = robots.report(self.PORTS, self.CHESTS, CAT, area=(500, 0, 599, 19))
        self.assertIn("no logistic chest to cover here", empty.lines("nauvis")[1])
        self.assertEqual(empty.minimal, [])

    def test_the_read_rows_and_the_lua(self):
        rows = [["roboport", 8, 8, 25, 55, True], ["roboport", 60, 8, 0, 0, False], ["x"]]
        got = robots.standing_rows(rows, CAT)
        self.assertEqual([(p.at, p.lr, p.cr, p.powered) for p in got],
                         [("8,8", 25.0, 55.0, True), ("60,8", 25.0, 55.0, False)])  # catalog radii
        from fkcore import link
        lua = robots.lua_standing("nauvis", "player", "t")
        link.assert_safe(lua)
        for word in ("create_entity", "destroy", "order_deconstruction", "build_blueprint"):
            self.assertNotIn(word, lua)
        self.assertNotIn("area =", lua)
        self.assertIn("area = {{0, 0}, {10, 10}}",            # the box's cells, corner to corner
                      robots.lua_standing("nauvis", "player", "t", (0, 0, 9, 9)))


if __name__ == "__main__":
    unittest.main()
