"""fkcore.hands (2.0.15): every short hand is the lowest rung, raised only where the flow needs one.

Rory, 2026-10-25: "The default should probably be lowest, and it would go higher if it senses a
bottleneck in thruput model at the inserter."

The model answers the question: ``fkcore.routed.required`` is the flow through every connector with
the machines at nominal rates and **no capacities**, so it does not depend on the hand that is laid,
and ``fkcore.lanes.inserter_rate`` gives each rung's rate (hand size, bulk, drop onto a belt). A
stone furnace takes 0.33/s all in: a plain inserter (0.86/s) is enough, and it stays plain. A gear
assembler takes 2 plates/s: no plain hand carries that, so those hands are raised.
"""
import os
import tempfile
import unittest

from fkcore import avail, hands, supply
from fkcore import build as fb, buildrun
from fkcore.catalog import Catalog
from fkcore.connect import REACH

CAT = Catalog.load()

SURFACE = """\
surface  small
mode     lab
terrain  none
catalog  base
place gear = main origin 0,0 rot 0 box 0,0 39,29
"""
ALLOW = ["inserter", "fast-inserter", "bulk-inserter"]


def SCRIPT(game, mode="minimize", allow=ALLOW, downgrade=False, hand="any"):
    """The build: ``mode``, ``allow`` and ``downgrade`` are the hands step's, ``hand`` the
    route step's."""
    d = fb.read_surface(game, "small", cat=CAT,
                        unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = fb.read_terrain(d, "none")
    d = fb.elaborate(d, sized=False)
    d = fb.place(d)
    d = fb.route(d, only="stale", effort="normal", hand=hand, ug="yellow")
    d = fb.hands(d, mode, allow=allow, downgrade=downgrade)
    d = fb.checks(d)
    return fb.write_layout(d)
#: each gear assembler: 2 plates in, 1 gear out a second. No plain hand carries 2/s.
GEARS = """\
plates = Chest<requester, item=iron-plate, rate=4/s> @(0, 4)
gears  = AsmRow<n=2, recipe=iron-gear-wheel{extra}>      @(4, 0)
box    = Chest<provider>                            @(0, 12)
net plates_: plates -> gears
net gear_:   gears -> box
"""
#: each stone furnace: 0.31 plates out, 0.31 ore and 0.02 coal in. A plain hand is enough.
SMELT = """\
iore   = Chest<requester, item=iron-ore, rate=0.6/s> @(0, 4)
icoal  = Chest<requester, item=coal, rate=0.1/s>    @(0, 10)
smelt  = SmelterRow<n=2, recipe=iron-plate{extra}, fuel=coal>   @(4, 0)
ibox   = Chest<provider>                            @(0, 16)
net iore_:   iore -> smelt
net ifuel:   icoal -> smelt
net iplates: smelt -> ibox
"""

_TMP = [0]


def tmp(prefix="fkhands-"):
    """A scratch dir made here: ``tempfile.mkdtemp()`` dirs are unwritable under the DSH file
    sandbox (the workspace's STATE.md says so)."""
    _TMP[0] += 1
    path = os.path.join(tempfile.gettempdir(), f"{prefix}{os.getpid()}-{_TMP[0]}")
    os.makedirs(path, exist_ok=True)
    return path


def gone(path):
    __import__("shutil").rmtree(path, ignore_errors=True)


def row(name, stock=0, enabled=True):
    return {"entity": name, "item": name, "stock": stock, "known": True, "enabled": enabled}


def supply_of(*rows):
    return supply.from_raw({"tick": 1, "force": "player", "surface": "nauvis", "networks": 1,
                            "entities": list(rows), "recipes": [], "research": {}})


def hands_in(lay, cat=CAT):
    """The short hands of a layout (reach 1: a long-handed inserter is the router's geometry)."""
    return {e.name for e in lay.entities.values()
            if cat.has_entity(e.name) and cat.kind(e.name) == "inserter"
            and REACH.get(e.name, 1) == 1}


class RungTest(unittest.TestCase):
    def test_the_lowest_rung_that_carries_the_flow(self):
        self.assertEqual(hands.choose(0.3, False)[0], "inserter")
        self.assertEqual(hands.choose(0.85, False)[0], "inserter")
        self.assertEqual(hands.choose(2.0, False)[0], "fast-inserter")
        name, rate = hands.choose(9.0, False)        # nothing carries it: the top rung says so
        self.assertEqual(name, "fast-inserter")
        self.assertAlmostEqual(rate, 2.5)

    def test_onto_a_belt_loses_nothing_at_hand_one(self):
        # a hand of 3 or more waits on the belt (lanes.inserter_rate)
        self.assertAlmostEqual(hands.choose(0.5, True, hand=1)[1],
                               hands.choose(0.5, False, hand=1)[1])
        self.assertLess(hands._rate("fast-inserter", 3, 1, True, CAT),
                        hands._rate("fast-inserter", 3, 1, False, CAT))


class Codebase:
    """One game codebase in a scratch dir, built through the real script."""

    def __init__(self, test, fk, rows=(), **how):
        self.dir = tmp()
        test.addCleanup(gone, self.dir)
        # 5.0: ``snapshot`` installs its rows as the process's availability (avail.save); the
        # one the test began with comes back, or every later module routes with this kit's hands
        test.addCleanup(lambda saved=(avail._snapshot, avail._notes):
                        setattr(avail, "_snapshot", saved[0]) or setattr(avail, "_notes", saved[1]))
        self.write("main.fk", fk)
        self.write("small.surface", SURFACE)
        self.how = how                  # SCRIPT's options
        self.last = None                # the last run's buildrun.BuildRun
        self.snapshot(*rows)

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def snapshot(self, *rows):
        avail.save(self.dir, supply_of(*rows), "test")

    def run(self, to=None, **how):
        """The build (``how``: SCRIPT's options from here on), ended after the step ``to``.
        -> (exit code, the last step's draft)"""
        if how:
            self.how = how
        got = self.last = buildrun.call(lambda game: SCRIPT(game, **self.how), self.dir,
                                        echo=lambda _l: None, resume=False, until=to)
        return got.code, (got.value if got.value is not None else got.load())

    def text(self, step):
        with open(os.path.join(self.dir, "out", f"{step}.txt"), encoding="utf-8") as fh:
            return fh.read()


KIT = (row("inserter", 60), row("fast-inserter", 200))


class GearsTest(unittest.TestCase):
    def setUp(self):
        self._saved = (avail._snapshot, avail._notes)
        self.code = Codebase(self, GEARS.format(extra=""), KIT)

    def tearDown(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []

    def test_a_gear_row_is_raised_to_fast_hands(self):
        """SPEC R1: the design names no hand; the toolkit chooses the type at each end."""
        code, ctx = self.code.run()
        self.assertEqual(code, 0)
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))
        txt = self.code.text("hands")
        self.assertIn("hand minimize", txt)
        self.assertIn("raised for the flow", txt)
        self.assertIn("gears/f0", txt)

    def test_the_lowest_rung_is_what_gets_laid_first(self):
        _code, ctx = self.code.run(to="place")
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})

    def test_maximize_takes_the_top_rung(self):
        _code, ctx = self.code.run(mode="maximize")
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"fast-inserter"})

    def test_a_net_setting_caps_the_rungs(self):
        """5.1.3 (exp10 12-10): ``settings NET: inserter only`` caps the hands step as it caps
        the router: the plate hands stay plain though the flow asks for fast ones
        (``test_a_gear_row_is_raised_to_fast_hands`` raises them without the setting)."""
        code = Codebase(self, GEARS.format(extra="") + "settings plates_: inserter only\n", KIT)
        _c, ctx = code.run(mode="minimize", allow=["inserter", "fast-inserter"])
        lay = ctx.layouts["gear"]
        by_net = {}
        for e in lay.entities.values():
            if e.name in ("inserter", "fast-inserter"):
                by_net.setdefault(e.attrs.get("net"), set()).add(e.name)
        self.assertEqual(by_net.get("plates_"), {"inserter"})
        self.assertIn("capped by their net's own settings", code.text("hands"))


class StarvedTest(unittest.TestCase):
    # 3.0 (the live run, ~7820k): B5's cable hand was left plain because the model saw no plastic
    # upstream and ran all of B5 at 0. A shortage upstream never shrinks a hand: the gears here get
    # 0.2 plates/s in the model, and their output hands are still sized for what they make when the
    # plates come (the hands off the requester carry what it is written to give, 0.2/s)
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []
        self.addCleanup(lambda: setattr(avail, "_snapshot", avail.Snapshot()))

    def test_a_starved_row_is_sized_for_its_inputs_arriving(self):
        code = Codebase(self, GEARS.format(extra="").replace("rate=4/s", "rate=0.2/s"), KIT)
        _c, ctx = code.run()
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))
        self.assertIn("raised for the flow: gears/o0", code.text("hands"))


class SmeltTest(unittest.TestCase):
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []
        self.addCleanup(lambda: setattr(avail, "_snapshot", avail.Snapshot()))

    def test_a_stone_furnace_row_stays_plain(self):
        code = Codebase(self, SMELT.format(extra=""), KIT)
        _c, ctx = code.run()
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})
        self.assertIn("0 changed", code.text("hands"))

    def test_a_named_hand_is_left_alone(self):
        """SPEC R4: a hand the designer names on their own row is honoured (a single machine's:
        ``SingleMachineTest``)."""
        code, ctx = Codebase(self, SMELT.format(extra=", inserter=fast-inserter"), KIT).run()
        self.assertEqual(code, 0)
        row_hands = {e.name for e in ctx.layouts["gear"].entities.values()
                     if e.owner == "smelt" and CAT.kind(e.name) == "inserter"
                     and REACH.get(e.name, 1) == 1}
        self.assertEqual(row_hands, {"fast-inserter"})     # the design named it: not touched
        taps = {e.name for e in ctx.layouts["gear"].entities.values()
                if e.owner.startswith("~") and CAT.kind(e.name) == "inserter"
                and REACH.get(e.name, 1) == 1}
        self.assertEqual(taps - {"inserter"}, set())        # its own taps: the lowest rung


class RouteHandTest(unittest.TestCase):
    # FRICTION 11-11 (the bootstrap stages): `route --hand inserter` fixes every tap, and the
    # hands step said "0 short hands" while one plain hand held a whole line
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []
        self.addCleanup(lambda: setattr(avail, "_snapshot", avail.Snapshot()))

    def test_a_hand_route_named_is_left_and_said_too_thin(self):
        code = Codebase(self, GEARS.format(extra=""), KIT)
        rc, ctx = code.run(mode="minimize", hand="inserter")
        self.assertEqual(rc, 0)
        txt = code.text("hands")
        self.assertIn("left as the design or `route(hand=...)` named them", txt)
        self.assertIn("carry less than their connector needs", txt)
        self.assertIn("`route(hand=\"any\")` lets this step raise them", txt)
        taps = {e.name for e in ctx.layouts["gear"].entities.values()
                if e.owner.startswith("~") and CAT.kind(e.name) == "inserter"}
        self.assertEqual(taps - {"inserter", "long-handed-inserter"}, set())   # not raised


class UnbuildableTest(unittest.TestCase):
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []

    def test_a_rung_the_network_cannot_build_is_skipped_and_says_so(self):
        rows = (row("inserter", 60), row("fast-inserter", 0, enabled=False))
        code = Codebase(self, GEARS.format(extra=""), rows)
        _c, ctx = code.run()
        self.assertNotIn("fast-inserter", hands_in(ctx.layouts["gear"]))   # a LOCKED ghost
        self.assertIn("fast-inserter is not buildable now", code.text("hands"))


class DowngradeTest(unittest.TestCase):
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []

    def test_a_standing_fast_hand_stays_unless_downgrade(self):
        code = Codebase(self, SMELT.format(extra=""), KIT, mode="maximize")
        code.run(mode="maximize")                       # fast hands stand, written to the .fkp
        _c, ctx = code.run(mode="minimize")             # the flow does not need them
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))
        self.assertIn("kept from the committed .fkp", code.text("hands"))
        _c, ctx = code.run(mode="minimize", downgrade=True)
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})


class ResearchReadTest(unittest.TestCase):
    """5.0.23 (exp10 12-09): a copy of a game folder has no ``out/`` (git keeps no reads). Its
    build raised 5 plain hands to fast that the original's availability read had kept plain, and
    said nothing. The hand step now says what it read, and without the read what the committed
    layout has stands."""

    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []
        self.addCleanup(lambda: setattr(avail, "_snapshot", avail.Snapshot()))

    LOCKED = (row("inserter", 60), row("fast-inserter", 0, enabled=False))

    def unread(self, code):
        os.remove(os.path.join(code.dir, "out", "avail.json"))

    def test_without_the_read_the_committed_hands_stand(self):
        code = Codebase(self, GEARS.format(extra=""), self.LOCKED)
        _c, ctx = code.run()
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})     # fast is locked
        self.assertIn("research: no hand sizes read", code.text("hands"))
        self.assertIn("what robots can build from out/avail.json (tick 1, test)", code.text("hands"))
        self.unread(code)
        _c, ctx = code.run()
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})     # not raised blind
        txt = code.text("hands")
        self.assertIn("no out/avail.json: what robots can build is not known", txt)
        self.assertIn("research not known:", txt)
        self.assertRegex(txt, r"keep the rung they have there \([1-9]\d* the flow would have "
                              r"changed\)")
        self.assertFalse([c for _s, c in ctx.found if c.code == "research-unknown"])

    def test_without_a_read_or_a_committed_layout_the_flow_rung_is_said(self):
        code = Codebase(self, GEARS.format(extra=""))
        self.unread(code)
        _c, ctx = code.run()
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))     # the source's own ask
        said = [c.msg for _s, c in ctx.found if c.code == "research-unknown"]
        self.assertEqual(len(said), 1, said)
        self.assertIn("research not known (no out/avail.json)", said[0])
        self.assertIn("fast-inserter", said[0])
        self.assertIn("whether robots can build them was not judged", said[0])

    def test_the_hand_sizes_file_and_its_tick_are_said(self):
        code = Codebase(self, SMELT.format(extra=""), KIT)
        code.write(os.path.join("out", "force.json"),
                   '{"force": "player", "hand": 1, "bulk_hand": 1, "tick": 0, '
                   '"from": "fk sim play"}\n')
        code.run()
        self.assertIn("research: hand sizes from out/force.json (tick 0, fk sim play)",
                      code.text("hands"))

    def test_a_downgrade_the_read_causes_is_counted(self):
        code = Codebase(self, GEARS.format(extra=""), KIT)
        _c, ctx = code.run()
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))
        code.snapshot(*self.LOCKED)
        _c, ctx = code.run(mode="minimize", downgrade=True)
        self.assertEqual(hands_in(ctx.layouts["gear"]), {"inserter"})
        self.assertRegex(code.text("hands"), r"\d+ hands? lowered from the committed fast-inserter "
                                             r"to inserter: the research read says")


class ArgsTest(unittest.TestCase):
    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []

    def test_a_long_hand_is_not_a_rung(self):
        code = Codebase(self, SMELT.format(extra=""), KIT)
        rc, _ctx = code.run(mode="minimize", allow=["inserter", "long-handed-inserter"])
        self.assertEqual(rc, 2)                               # a StepError
        self.assertIn("not a short hand", code.last.error)

    def test_a_bad_mode_is_a_script_error(self):
        code = Codebase(self, SMELT.format(extra=""), KIT)
        rc, _ctx = code.run(mode="faster")
        self.assertEqual(rc, 2, code.last.error)              # a StepError


class LiteralTest(unittest.TestCase):
    """A Literal is pinned as it is (``fkcore.tiers`` says so too): its hands are not the step's."""

    def setUp(self):
        avail._snapshot, avail._notes = avail.Snapshot(), []

    def test_a_literal_keeps_its_own_hand(self):
        fk = (SMELT.format(extra="")
              + 'part = Literal<file="part.json"> @(20, 20)\n')
        code = Codebase(self, fk, KIT)
        code.write("part.json", '[{"name": "fast-inserter", "x": 20.5, "y": 20.5}]')
        rc, ctx = code.run()
        self.assertEqual(rc, 0)
        self.assertIn("fast-inserter", hands_in(ctx.layouts["gear"]))   # the Literal's own
        self.assertIn("0 changed", code.text("hands"))


class SingleMachineTest(unittest.TestCase):
    """SPEC R4: ``inserter=`` on a single machine names the hand at each of its ends."""
    SRC = ("src = Chest<requester, item=iron-plate, rate=1/s> @(0, 0)\n"
           "gm  = Assembler<recipe=iron-gear-wheel{x}> @(21, 7)\n"
           "box = Chest<provider> @(40, 0)\n"
           "net a: src -> gm\nnet b: gm -> box\n")

    def build(self, extra):
        from fkcore import expand, lang, steps
        from fkcore.elaborate import elaborate
        f = lang.parse(self.SRC.format(x=extra), "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        lay, _notes = expand.expand_factory(flat, CAT)
        r = steps.route(flat, lay, CAT)
        got = steps.hands({"t": r.layout}, {"t": flat}, CAT, mode="minimize",
                          allow=["inserter", "fast-inserter", "bulk-inserter"])
        lay = got.layouts["t"]
        g = steps.lane_graph(lay, CAT).graph
        own = {k for k, e in lay.entities.items() if e.owner == "gm"}
        at = {k for k, n in g.nodes.items() if n.kind == "inserter" and own & (
            {d for d, _v in g.succ.get(k, ())} | {a for a, o in g.succ.items()
                                                 for b, _v in o if b == k})}
        return lay, at, got

    def test_its_short_hands_are_the_named_one_and_its_long_ones_are_said(self):
        lay, at, got = self.build(", inserter=bulk-inserter")
        short = {k for k in at if REACH.get(lay.entities[k].name, 1) == 1}
        longs = at - short
        self.assertTrue(short, "no short hand at the machine to name")
        self.assertEqual({lay.entities[k].name for k in short}, {"bulk-inserter"})
        said = [c.msg for c in got.checks if c.code == "named-hand"]
        self.assertEqual(len(said), len(longs), said)
        for k in longs:
            self.assertTrue(any(k in m for m in said), (k, said))
        # minimize alone lays the lowest rung that carries 1/s there: the name is what moved it
        plain, at0, _g = self.build("")
        self.assertNotIn("bulk-inserter", {plain.entities[k].name for k in at0})


if __name__ == "__main__":
    unittest.main()
