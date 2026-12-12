"""The one judge and the verdict (SPEC part 6): ``steps.judge`` grades a layout against the ask
table, classes a shortfall, and a build ends with one verdict line."""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fkcore import fkp, script, steps  # noqa: E402
from fkcore import script as scriptmod  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()

#: a chest of plates into two gear machines, their gears into a chest that asks OUT of them
BASE = ("src = Chest<requester, item=iron-plate, rate=%s/s> @(0, 0)\n"
        "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
        "out = Chest<provider, rate=%s/s> @(18, 4)\n"
        "net fe: src -> g\nnet gw: g -> out\n")


#: nine plates a second on offer and two gears a second asked: every machine at full speed
FULL = BASE % ("9", "2")


class _Case(unittest.TestCase):
    routed = {}

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkjudge-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def read(self, text, name="t"):
        path = os.path.join(self.dir, f"{name}.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        mods = [steps.Module(name, name, path)]
        return mods, steps.elaborate(mods, CAT).flats[name]

    def laid(self, text):
        """(flat, the routed layout, the route's failures), routed once for each text."""
        mods, flat = self.read(text)
        if text not in self.routed:
            lay = steps.place({"t": flat}, mods, CAT).layouts["t"]
            r = steps.route(flat, lay, CAT)
            self.routed[text] = (r.layout, dict(r.failed))
        return (flat,) + self.routed[text]

    def judged(self, laid_as, asked_as=None, **how):
        """The layout of ``laid_as`` graded against the table of ``asked_as`` (the same nets
        and ends, other figures)."""
        flat, lay, failed = self.laid(laid_as)
        if asked_as is not None:
            _mods, flat = self.read(asked_as, "asked")
        table = steps.asks(flat, CAT)
        return table, steps.judge(flat, lay, CAT, table, failed=failed, **how)


class OneJudge(_Case):
    """SPEC J1: one judge grades every route: connected, nothing leaking, the asks met."""

    def test_a_route_that_carries_its_asks_is_complete(self):
        table, j = self.judged(FULL)
        self.assertEqual({n: x.status for n, x in j.nets.items()},
                         {"fe": "complete", "gw": "complete"})
        self.assertEqual(j.checks, [])
        self.assertEqual(len(j.rows), len(table.rows))
        for r in j.rows:
            if r.role == "consumer":
                # SPEC A7: met at 99% of the figure
                self.assertTrue(r.met, r)
                self.assertGreaterEqual(r.got, r.asked * steps.ASK_TOLERANCE - 1e-9)
        self.assertTrue(j.verdict.complete)

    def test_an_ask_is_a_capacity_not_a_flow(self):
        """SPEC A1: the route must be able to carry the figure at the end, whatever flows."""
        # 0.01 plates/s reach the machines; the gears' net is still graded at the 2/s its
        # chest asks of machines that make it at full speed, and its route carries that
        table, j = self.judged(FULL, BASE % ("0.01", "2"))
        self.assertEqual(table.nets["fe"].total, 0.01)
        self.assertEqual(table.nets["gw"].total, 2.0)
        self.assertEqual(j.nets["gw"].status, "complete")
        self.assertAlmostEqual(j.nets["gw"].got, 2.0)

    def test_the_same_basis_alone_or_in_place(self):
        """SPEC A8: a net is graded the same whatever stands beyond its ends."""
        _t, fed = self.judged(FULL)
        _t, starved = self.judged(FULL, BASE % ("0.01", "2"))
        self.assertEqual([(r.asked, r.got, r.met) for r in fed.of("gw")],
                         [(r.asked, r.got, r.met) for r in starved.of("gw")])
        self.assertEqual(fed.nets["gw"], starved.nets["gw"])

    def test_each_end_alone_and_all_together(self):
        """SPEC A4: each end alone can carry its figure and all together the net's total."""
        # one chest of 1/s, two machines that would each take more: each is owed the whole
        # supply (P1 has no split), the net's total is the supply
        table, j = self.judged(BASE % ("1", "0.25"))
        take = [r for r in j.of("fe") if r.role == "consumer"]
        self.assertEqual([r.asked for r in take], [1.0, 1.0])
        self.assertEqual(table.nets["fe"].total, 1.0)
        self.assertEqual({r.why for r in take}, {"alone"})
        self.assertTrue(all(r.met for r in take))
        self.assertAlmostEqual(j.nets["fe"].got, 1.0)          # together: the total

    def test_a_driver_of_a_two_item_net_is_graded_on_its_own_item(self):
        """5.0.26 (exp10's sci_r/i): a requester of two items at a stated 1/s into two red
        science machines puts on what they take of each item, 0.2/s, and is met: the bar is
        its own item's demand, not the net's two items summed (0.4/s)."""
        text = ("req = Chest<requester, item=\"copper-plate,iron-gear-wheel\", rate=1/s> @(0, 0)\n"
                "a = AsmRow<n=2, recipe=automation-science-pack> @(8, 0)\n"
                "out = Chest<provider> @(18, 4)\n"
                "net i: req -> a\nnet o: a -> out\n")
        table, j = self.judged(text)
        self.assertEqual(table.nets["i"].items, {"copper-plate": (1.0, 0.2),
                                                 "iron-gear-wheel": (1.0, 0.2)})
        put = [r for r in j.of("i") if r.role == "driver"]
        self.assertEqual(len(put), 2)
        self.assertTrue(all(r.met for r in put), put)
        self.assertEqual(j.nets["i"].status, "complete", j.nets["i"].why)

    def test_the_route_step_carries_no_grade_of_its_own(self):
        """SPEC J1: one judge. The router's result has no max-flow grade of its own, and no
        router-side module calls flowcut's unit judge."""
        import dataclasses
        import inspect
        from fkcore import centres, route
        self.assertNotIn("maxflow", {f.name for f in dataclasses.fields(route.Routed)})
        for name in centres.ROUTER_SIDE:
            if name == "flowcut":
                continue
            mod = __import__(f"fkcore.{name}", fromlist=[name])
            self.assertNotIn("judge_unit", inspect.getsource(mod), name)

    def test_a_figure_with_no_connection_on_the_route_is_not_met(self):
        """SPEC J1, E1: a row with a figure whose end the route does not reach (here a machine
        left out at place: its instance stands, it has no entity) is graded as carrying
        nothing, not met, and the net is short; the end connect.connect leaves out is a finding
        of the judge."""
        # one plate a second, two machines each owed it alone: complete with both standing
        text = BASE % ("2", "1")
        flat, lay, failed = self.laid(text)
        table = steps.asks(flat, CAT)
        whole = steps.judge(flat, lay, CAT, table, failed=failed)
        self.assertEqual(whole.nets["fe"].status, "complete", whole.nets["fe"].why)
        lay2 = lay.copy()
        lay2.entities.pop("g/m1")
        j = steps.judge(flat, lay2, CAT, table, failed=failed)
        row = next(r for r in j.of("fe") if r.connection == "g/m1")
        self.assertEqual((row.got, row.met), (0.0, False))
        self.assertTrue(row.why.startswith("the connection was not found on the route"), row.why)
        self.assertIn("left out at place", row.why)
        self.assertEqual(j.nets["fe"].status, "short")
        self.assertIn("not found on the route", j.nets["fe"].why)
        self.assertFalse(j.verdict.complete)
        left = [c for c in j.checks if c.code == "left-out"]
        self.assertEqual(sorted(c.where for c in left), ["net fe", "net gw"])
        self.assertIn("g/m1", left[0].msg)


class Classes(_Case):
    """SPEC J3: a shortfall is reported in one of three classes."""

    #: nine plates a second on offer, asked of a layout routed for one a second: its hands
    #: carry less than the machines take at full speed (2/s each). (The router sizes from the
    #: table, so the layout of SLOW itself carries its asks.)
    SLOW = BASE % ("9", "0.25")
    THIN = BASE % ("1", "0.25")

    def test_unresolved_when_nothing_stated_proves_it(self):
        _t, j = self.judged(self.THIN, self.SLOW)
        self.assertEqual((j.nets["fe"].status, j.nets["fe"].cls), ("short", "unresolved"))
        self.assertEqual([c.code for c in j.checks], ["unresolved"])
        self.assertRegex(j.nets["fe"].why, r"g/m1 gets [\d.]+/s of 2/s iron-plate")
        self.assertEqual(j.nets["gw"].status, "complete")

    def test_limited_by_setting_when_the_build_caps_effort(self):
        _t, j = self.judged(self.THIN, self.SLOW, capped=["route --hand inserter"])
        self.assertEqual(j.nets["fe"].cls, "limited-by-setting")
        self.assertIn("route --hand inserter", j.nets["fe"].why)

    def test_an_allow_list_counts_where_its_kind_binds(self):
        """5.0.26: the tier and hands steps' --allow lists are settings the designer chose; a
        hand list caps a net whose hands are full, a tier list only one whose lanes are."""
        _t, j = self.judged(self.THIN, self.SLOW, capped=["hands --allow inserter"])
        self.assertEqual(j.nets["fe"].cls, "limited-by-setting")
        self.assertIn("hands --allow inserter", j.nets["fe"].why)
        _t, j = self.judged(self.THIN, self.SLOW, capped=["tier --allow yellow"])
        self.assertEqual(j.nets["fe"].cls, "unresolved")         # no lane of it is full

    def test_a_nets_own_setting_off_or_accepted_is_limited_by_setting_not_design(self):
        """SPEC J3, P2 (12-08): nothing climbs, so a shortfall behind a setting the designer
        turned off, fixed or accepted is the setting's: limited by setting, naming it, for that
        net only; never design-bound."""
        for words, says in ((("far off",), "far off"), (("accepted: count",), "accepted: count")):
            _t, j = self.judged(self.THIN, self.SLOW, settings={"fe": words})
            self.assertEqual(j.nets["fe"].cls, "limited-by-setting", words)
            self.assertIn(says, j.nets["fe"].why)
            _t, j = self.judged(self.THIN, self.SLOW, settings={"gw": words})
            self.assertEqual(j.nets["fe"].cls, "unresolved", words)

    def test_design_bound_on_a_stated_bound_whatever_the_settings(self):
        """SPEC J4: a setting never turns a shortfall into design-bound, nor out of it."""
        # the chest asks 5 gears/s of two machines that make 2 between them
        for capped in ((), ("route --hand inserter",)):
            t, j = self.judged(FULL, BASE % ("9", "5"), capped=capped)
            self.assertGreater(t.connection("gw", "out", "consumer").rate, t.nets["gw"].supply)
            self.assertEqual(j.nets["gw"].cls, "design-bound", capped)
            self.assertIn("drivers supply", j.nets["gw"].why)
        # and with no stated bound, a cap gives limited, never design-bound
        for capped in ((), ("x",)):
            _t, j = self.judged(self.THIN, self.SLOW, capped=capped)
            self.assertNotEqual(j.nets["fe"].cls, "design-bound")

    def test_a_net_not_routed_has_its_reason_and_is_no_error(self):
        """SPEC J2, R2: a net that cannot be routed is reported with a reason, never raised; the
        build goes on with what fits."""
        mods, flat = self.read(FULL)
        bare = steps.place({"t": flat}, mods, CAT).layouts["t"]
        table = steps.asks(flat, CAT)
        j = steps.judge(flat, bare, CAT, table, failed={"gw": "no way past the wall"})
        self.assertEqual({n: (x.status, x.cls) for n, x in j.nets.items()},
                         {"fe": ("not-routed", None), "gw": ("not-routed", None)})
        self.assertEqual(j.nets["gw"].why, "no way past the wall")
        self.assertEqual(j.nets["fe"].why, "no route")
        self.assertEqual([c.code for c in j.checks], ["not-routed", "not-routed"])
        self.assertEqual(j.verdict.not_routed, 2)


class ReachModes(_Case):
    """SPEC J1, J3, N3: a net that fails its reach mode is short, with a class: limited by
    setting where the player capped the effort that would fix it, else unresolved. The judge's
    row and the net's reason say which mode failed."""

    MODE = ("src = Chest<requester, item=iron-plate, rate=9/s> @(0, 0)\n"
            "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
            "out = Chest<provider, rate=2/s> @(18, 4)\n"
            "net fe %s: src -> g\nnet gw: g -> out\n")

    def test_a_mode_finding_grades_the_net_short(self):
        _t, j = self.judged(self.MODE % "width 2 reach lane")
        fe = j.nets["fe"]
        self.assertEqual((fe.status, fe.cls), ("short", "unresolved"))
        self.assertTrue(fe.why.startswith("its reach mode reach lane fails (one-lane): "), fe.why)
        self.assertIn("  net fe: unresolved: its reach mode reach lane fails", "\n".join(j.lines))
        self.assertEqual([c.code for c in j.checks if c.where == "net fe"], ["unresolved"])
        self.assertEqual(j.nets["gw"].status, "complete")
        self.assertEqual(j.verdict.unresolved, 1)

    def test_balance_names_its_mode(self):
        _t, j = self.judged(self.MODE % "width 2 balance lane")
        self.assertEqual(j.nets["fe"].cls, "unresolved")
        self.assertIn("balance lane fails (unbalanced, one-lane)", j.nets["fe"].why)

    def test_limited_by_setting_where_the_player_capped_the_fix(self):
        # one lane: reach lane asks both
        _t, j = self.judged(self.MODE % "reach lane")
        self.assertEqual(j.nets["fe"].cls, "limited-by-setting")
        self.assertTrue(j.nets["fe"].why.endswith("the settings cap it: width 1"), j.nets["fe"].why)
        # a routing setting of the net caps it; a hand cap does not
        _t, j = self.judged(self.MODE % "width 2 reach lane", settings={"fe": ("ground off",)})
        self.assertEqual(j.nets["fe"].cls, "limited-by-setting")
        self.assertIn("the settings cap it: ground off", j.nets["fe"].why)
        _t, j = self.judged(self.MODE % "width 2 reach lane", capped=("route --hand inserter",))
        self.assertEqual(j.nets["fe"].cls, "unresolved")

    def test_a_mode_is_never_design_bound(self):
        """SPEC J3, J4: no stated bound proves a reach mode."""
        for words in ("reach lane", "width 2 reach lane", "width 2 balance lane"):
            _t, j = self.judged(self.MODE % words, capped=("x",))
            self.assertNotEqual(j.nets["fe"].cls, "design-bound", words)


class SeedInTheWay(_Case):
    """SPEC J3: "a seed in the way" is design-bound, proved by a seed piece on a cell every path
    of the net needs; when that cannot be shown the net is not proved design-bound."""

    #: the requester is walled in two deep on its north, west and south by pinned chests; its
    #: hands reach the ground only eastward, over 6,5 and 7,5
    WALLED = ("src = Chest<requester, item=iron-plate, rate=1/s> @(5, 5)\n"
              "dst = Chest<provider, rate=1/s> @(20, 5)\n"
              + "".join(f"w{k} = Chest<provider> @({x}, {y})\n" for k, (x, y) in enumerate(
                  ((3, 5), (4, 5), (5, 3), (5, 4), (5, 6), (5, 7))))
              + "net fe: src -> dst\n")

    def placed(self, seed_at):
        mods, flat = self.read(self.WALLED)
        lay = steps.place({"t": flat}, mods, CAT).layouts["t"].copy()
        if seed_at is not None:
            lay.put("~x/p0", "transport-belt", *seed_at, 4, {"net": "x"})
        return flat, lay

    def judge(self, seed_at, seeds=("~x/p0",)):
        flat, lay = self.placed(seed_at)
        table = steps.asks(flat, CAT)
        return steps.judge(flat, lay, CAT, table, failed={"fe": "no way out"}, seeds=seeds)

    def test_a_seed_on_the_only_cell_at_a_connection_is_design_bound(self):
        j = self.judge((7, 5))
        fe = j.nets["fe"]
        self.assertEqual((fe.status, fe.cls), ("short", "design-bound"), fe.why)
        self.assertTrue(fe.why.startswith("a seed in the way: ~x/p0 stands on 7,5, a cell every "
                                          "path from src/c0 to dst/c0 needs"), fe.why)
        self.assertEqual(j.verdict.design_bound, 1)

    def test_without_a_proof_the_net_is_not_design_bound(self):
        # a seed off the only way out, the seeds not given, a seed of the net itself
        for at, seeds in (((12, 9), ("~x/p0",)), ((7, 5), None), ((7, 5), ())):
            fe = self.judge(at, seeds).nets["fe"]
            self.assertEqual((fe.status, fe.cls), ("not-routed", None), (at, seeds, fe.why))
        flat, lay = self.placed(None)
        lay.put("~fe/p0", "transport-belt", 7, 5, 4, {"net": "fe"})
        j = steps.judge(flat, lay, CAT, steps.asks(flat, CAT), failed={"fe": "no way out"},
                        seeds=("~fe/p0",))
        self.assertNotEqual(j.nets["fe"].cls, "design-bound", j.nets["fe"].why)


class VerdictLine(_Case):
    """SPEC J5: every build ends with one verdict line, complete or short with its counts."""

    def test_the_line_counts_the_classes(self):
        _t, j = self.judged(FULL)
        self.assertEqual(j.verdict.line, "verdict: complete (2 nets: every net connected, "
                                         "nothing leaking, every ask met)")
        _t, j = self.judged(BASE % ("1", "0.25"), BASE % ("9", "0.25"))
        self.assertEqual(j.verdict.line, "verdict: short (2 nets: 0 not routed, 0 design-bound, "
                                         "0 limited by setting, 1 unresolved)")
        self.assertEqual((j.verdict.complete, j.verdict.unresolved, j.verdict.nets),
                         (False, 1, 2))
        both = steps.Verdict.of(list(j.nets.values()) * 2)        # over two factories
        self.assertEqual((both.nets, both.unresolved), (4, 2))

    def build(self, out_rate, script_text):
        d = os.path.join(self.dir, "game")
        os.makedirs(d)
        with open(os.path.join(d, "t.fk"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(BASE % ("9", out_rate))
        with open(os.path.join(d, "nauvis.surface"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("surface nauvis\nterrain none\nplace t = t origin 0,0 rot 0 box 0,0 29,19\n")
        fkb = os.path.join(d, "nauvis.build.fkb")
        with open(fkb, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(script_text)
        said = []
        code, ctx = scriptmod.run_fkb(fkb, CAT, echo=said.append, resume=False)
        return d, fkb, code, ctx, said

    SCRIPT = ("unread hand=fast-inserter pole=medium-electric-pole\n"
              "read_surface nauvis\nread_terrain none\nelaborate\nsize\nasks\nplace\n"
              "route --store none --ug yellow\njudge --hand 1 --bulk-hand 1\n")

    def test_a_build_ends_with_it(self):
        d, fkb, code, ctx, said = self.build("2", self.SCRIPT)
        self.assertEqual(code, 0)
        self.assertTrue(ctx.verdict.complete)
        with open(os.path.join(d, "out", "judge.txt"), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        self.assertEqual(lines[-1], ctx.verdict.line)
        self.assertEqual(set(ctx.judged), {"t"})
        with open(fkb, encoding="utf-8") as fh:
            self.assertIn("b.judge(", script.to_python(fh.read(), fkb))

    def test_a_finding_of_the_judge_stops_no_build(self):
        """SPEC J6, R2 (for the judge's own findings): a short verdict is exit 0 unless the
        script's stop_on names a class."""
        d, _fkb, code, ctx, _said = self.build("5", self.SCRIPT)
        self.assertEqual(code, 0)
        self.assertFalse(ctx.verdict.complete)
        self.assertEqual(ctx.verdict.design_bound, 1)
        shutil.rmtree(d)
        _d, _fkb, code, ctx, _said = self.build("5", "stop_on design-bound\n" + self.SCRIPT)
        self.assertEqual(code, 1)


class EveryBuildIsJudged(unittest.TestCase):
    """SPEC J5: the shipped build scripts call ``asks`` and ``judge``, so a build ends with
    ``out/judge.txt`` and its verdict line."""

    def test_the_default_build_and_the_template_call_both(self):
        from fkcore import default_build
        path = os.path.join(ROOT, "kickoff", "template", "game", "nauvis.build.fkb")
        with open(path, encoding="utf-8") as fh:
            words = [(ln.split("#", 1)[0].split() or [""])[0] for ln in fh]
        with open(default_build.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertLess(words.index("asks"), words.index("route"))
        self.assertLess(words.index("tier"), words.index("judge"))
        self.assertLess(words.index("judge"), words.index("write_layout"))
        self.assertLess(src.index("b.asks("), src.index("b.route("))
        self.assertLess(src.index("b.tier("), src.index("b.judge("))
        self.assertLess(src.index("b.judge("), src.index("b.write_layout("))

    def test_a_paper_build_of_an_example_ends_with_its_verdict(self):
        from tests.test_examples_docs import paper_build
        code, _summary, _checks, folder = paper_build("gears")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertEqual(code, 0)
        with open(os.path.join(folder, "out", "judge.txt"), encoding="utf-8") as fh:
            lines = [ln.rstrip() for ln in fh if ln.strip()]
        verdict = [ln for ln in lines if ln.startswith("verdict: ")]
        self.assertEqual(len(verdict), 1)
        self.assertLess(lines.index(verdict[0]), lines.index("checks:")
                        if "checks:" in lines else len(lines))
        self.assertTrue(os.path.exists(os.path.join(folder, "out", "asks.txt")))
        # SPEC A5, P2: `hands minimize` sizes each hand to the ask table's figure, each end
        # alone included (A4): gears/m1's hand carries its 1.25/s and the build is complete.
        # Before 12-08 it was sized to the rate model's shared flow and read 0.857/s, unresolved
        self.assertNotIn("gears net plates_in: gears/m1 gets", " ".join(lines))
        self.assertTrue(verdict[0].startswith("verdict: complete"), verdict[0])
        self.assertFalse([ln for ln in lines if "caps effort" in ln])


class AgainstTheOracle(unittest.TestCase):
    """The judge against the game's own measurement, on corpus layouts the oracle admitted."""

    def test_admitted_hourglasses_and_the_stack(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import corpus as C
        want = ("hourglass-8to8", "hourglass-16to4", "hourglass-uneven", "smelter-stack")
        seen = 0
        for e in C.entries(which="all"):
            if e.name not in want or not e.admitted:
                continue
            o = C.judge_summary(e, CAT)
            self.assertTrue(o["complete"], (e.name, o["verdict"]))
            # the table worked from the design is the entry's asks.json
            self.assertEqual(o["table_vs_asks_json"][0], 0, e.name)
            # every consumer end within 5% of what the game measured
            self.assertEqual(o["oracle"]["gaps"], 0, e.name)
            self.assertGreater(o["oracle"]["connections"], 2, e.name)
            json.dumps(o)
            self.assertEqual(fkp.load(e.path("layout.fkp")).entities and True, True)
            seen += 1
        self.assertEqual(seen, len(want))


class PortLanes(unittest.TestCase):
    """SPEC J1, C5: a port's figure is offered on the lanes the belts before it carry it (the
    furnaces of a chain drop their plates on one lane), and in equal parts only where nothing
    in the layout feeds the port (its lane is free). Measured on chain-pmchain 12-08: with every
    belt yellow the game carries 7.5/s of copper plate on lane L of cua/0/p where the table
    asked 9.65/s; split in halves the judge read it met."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import corpus as C
        from fkcore import centres, lanes as lanesmod
        e = next(x for x in C.entries() if x.name == "chain-pmchain")
        cls.lay = fkp.load(e.path("layout.fkp"))
        cls.flat = C.elaborate(e, CAT, layout=cls.lay)
        cls.table = steps.asks(cls.flat, CAT)
        cls.force = steps.Force(*C.force_hands(e))
        # the lane graph and the end nodes are behind the router's door: its layout
        clay = centres.enter(cls.lay, CAT)
        lg = lanesmod.build(clay, CAT, hand=cls.force.hand, bulk_hand=cls.force.bulk_hand)
        nodes = steps._connection_nodes(cls.flat, clay, CAT, lg, cls.table)
        live = [r for r in cls.table.rows if r.rate is not None and not CAT.is_fluid(r.item)
                and (r.net, r.connection, r.role, r.item) in nodes]
        cls.lanes = steps._port_lanes(lg, nodes, live)

    def share(self, net, end):
        got = next(v for k, v in self.lanes.items() if k[0] == net and k[1] == end)
        return {n[1]: round(s, 6) for n, s in got.items()}

    def test_plates_cross_a_port_on_the_lane_they_were_dropped_on(self):
        self.assertEqual(self.share("pmchain/cu1", "pmchain/cua/0/pl_out"), {"L": 1.0, "R": 0.0})
        self.assertEqual(self.share("pmchain/cua/0/p", "pmchain/cua/0/pl_in"),
                         {"L": 1.0, "R": 0.0})

    def test_an_outer_port_keeps_the_equal_parts(self):
        self.assertFalse([k for k in self.lanes if k[1] == "pmchain/cu_in"])

    def yellow(self):
        lay = self.lay.copy()
        for k, e in list(lay.entities.items()):
            name = {f"{t}transport-belt": "transport-belt" for t in ("fast-", "express-")}.get(
                e.name) or {f"{t}underground-belt": "underground-belt"
                            for t in ("fast-", "express-")}.get(e.name) or {
                f"{t}splitter": "splitter" for t in ("fast-", "express-")}.get(e.name)
            if name:
                lay.entities[k] = e.__class__(**{**e.__dict__, "name": name})
        return lay

    def test_a_port_short_only_by_its_tier_is_the_tier_lists(self):
        """5.0.28: a port lane that carries its figure at red but was laid yellow is limited by
        the ``tier --allow`` list, never design-bound (the ladder climbs on it)."""
        j = steps.judge(self.flat, self.yellow(), CAT, self.table, force=self.force,
                        capped=("tier --allow yellow",))
        n = j.nets["pmchain/cu1"]
        self.assertEqual(n.cls, "limited-by-setting", n.why)
        self.assertIn("which its lanes carry at red; the settings cap it: tier --allow yellow",
                      n.why)
        self.assertEqual(j.verdict.design_bound, 0)

    def test_a_yellow_belt_short_of_one_lane_reads_short(self):
        lay = self.yellow()
        j = steps.judge(self.flat, lay, CAT, self.table, force=self.force)
        row = next(r for r in j.rows if r.net == "pmchain/cua/0/p" and r.role == "consumer")
        self.assertAlmostEqual(row.got, 7.5, places=3)
        self.assertFalse(row.met)


class TwoLanePortsShareTheBelt(unittest.TestCase):
    """SPEC A4, C5: a consumer on two lanes (a port's belt) takes its figure across both lanes
    together, at one sink both lanes hand to, so the ports after it on the belt get their
    share. chain-grnchain's ore net feeds three furnace columns' two-lane ports, 25.57/s in all:
    with each lane taking the whole figure the first port drew 12.78/s of its 7.14/s and the
    net read 19.92/s, no node of it full."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import corpus as C
        from fkcore import centres, lanes as lanesmod
        e = next(x for x in C.entries() if x.name == "chain-grnchain")
        lay = fkp.load(e.path("layout.fkp"))
        cls.flat = C.elaborate(e, CAT, layout=lay)
        cls.table = steps.asks(cls.flat, CAT)
        cls.force = steps.Force(*C.force_hands(e))
        cls.judged = steps.judge(cls.flat, lay, CAT, cls.table, force=cls.force)
        clay = centres.enter(lay, CAT)
        cls.lg = lanesmod.build(clay, CAT, hand=cls.force.hand, bulk_hand=cls.force.bulk_hand)
        cls.nodes = steps._connection_nodes(cls.flat, clay, CAT, cls.lg, cls.table)
        cls.rows = [r for r in cls.table.of("grnchain/fe") if r.rate is not None]

    def test_the_net_carries_its_total_and_each_port_its_figure(self):
        fe = self.judged.nets["grnchain/fe"]
        self.assertEqual(fe.status, "complete", fe.why)
        self.assertAlmostEqual(fe.got, fe.asked, places=3)
        for r in self.judged.of("grnchain/fe"):
            self.assertTrue(r.met, r)

    def test_a_ports_lanes_together_draw_at_most_its_figure(self):
        port = next(r for r in self.rows if r.connection == "grnchain/fe1/0/ore_in")
        k = (port.net, port.connection, port.role, port.item)
        self.assertEqual(len(self.nodes[k]), 2)
        _got, res = steps._ask_run(self.lg, self.nodes, self.rows)
        took = sum(t.get(port.item, 0.0) for n, t in res.delivered.items()
                   if n[0].startswith(steps._JOINT) and port.connection in n[0])
        self.assertLessEqual(took, port.rate + 1e-6)
        # each lane at the whole figure: the first port soaks up the surplus
        _got, res = steps._ask_run(self.lg, self.nodes, self.rows, joint=False)
        took = sum(res.delivered.get(n, {}).get(port.item, 0.0) for n in self.nodes[k])
        self.assertGreater(took, port.rate * 1.5)


class MixedLanes(unittest.TestCase):
    """SPEC J1, J5: a lane graded on what the lane trace puts on it, never on the net= labels.
    The two paired cells of test_paired_drivers as f5656f8 laid them (a held or hand-laid route
    that mixes the lanes). A lane carrying items the player did not put together is a leak: the
    net reads leaking, naming the end and the foreign item, and the verdict line counts it."""

    def judged(self, name, src):
        from tests.test_paired_drivers import flat_of
        flat = flat_of(src)
        lay = fkp.load(os.path.join(ROOT, "tests", "data", f"paired-mixed-f5656f8-{name}.fkp"))
        return steps.judge(flat, lay, CAT, steps.asks(flat, CAT))

    def test_makers_on_both_sides(self):
        from tests.test_paired_drivers import BOTH_SIDES
        j = self.judged("both", BOTH_SIDES)
        self.assertFalse(j.verdict.complete)
        for net, other in (("th/0/g", "copper-cable"), ("th/0/c", "iron-gear-wheel")):
            self.assertEqual((j.nets[net].status, j.nets[net].cls), ("leaking", None))
            self.assertIn(f"carries {other}: not {net}'s", j.nets[net].why)
            self.assertIn("a lane carries items the player did not put together", j.nets[net].why)
        self.assertGreaterEqual(j.verdict.leaking, 2)
        self.assertIn(f"; {j.verdict.leaking} leaking)", j.verdict.line)
        self.assertEqual({c.code for c in j.checks if c.where in ("net th/0/g", "net th/0/c")},
                         {"leak"})

    def test_makers_all_on_one_side(self):
        from tests.test_paired_drivers import ONE_SIDE
        j = self.judged("one", ONE_SIDE)
        self.assertFalse(j.verdict.complete)
        self.assertEqual({n: x.status for n, x in j.nets.items()},
                         {"pk/0/red": "short", "pk/0/grn": "leaking", "rl": "leaking",
                          "gl": "leaking"})
        # (pair-join: the cell's pk_in, the stack's chain end, brings nothing in, so the trace
        # no longer puts green packs on red's lane from it; the red packs the green makers' lane
        # carries are named at the green net's ends)
        self.assertIn("puts on the right lane", j.nets["pk/0/grn"].why)
        self.assertIn("carries automation-science-pack", j.nets["pk/0/grn"].why)


if __name__ == "__main__":
    unittest.main()
