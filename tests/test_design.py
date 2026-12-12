"""3.0, the design database on disk (fkcore.design): the route step writes one file per net as
it lands, the next build starts from them, a held net stands as it is, and fk status reads them."""
import os
import re
import shutil
import tempfile
import unittest

from fkcore import build as fb, buildrun, design, fkp
from fkcore.catalog import Catalog

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "redgreen")
#: the route step of the game's build (games/redgreen/nauvis.build.py)
ROUTE = dict(only="stale", retry_failed="changed", failed="keep", effort="normal",
             group_budget=10, hand="any", ug="yellow")


def redgreen(game, route=None, ask=None):
    """The game's build (games/redgreen/nauvis.build.py) as calls, its route step given
    ``route``'s options beside its own; ``ask`` ((x, y), (x, y)): a route_try in place of the
    route step and what follows it, the try's draft returned."""
    d = fb.read_surface(game, "nauvis", cat=CAT,
                        unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = fb.stop_on(d, "invariant")
    d = fb.read_terrain(d, "none")
    d = fb.run_models(d)
    d = fb.elaborate(d)
    d = fb.size(d)
    d = fb.report_rates(d)
    d = fb.place(d)
    if ask is not None:
        return fb.route_try(d, *ask)
    d = fb.route(d, **dict(ROUTE, **(route or {})))
    d = fb.hands(d, "minimize", allow=["inserter", "fast-inserter", "bulk-inserter"])
    d = fb.tier(d, "minimize", allow=["yellow"])
    d = fb.cover_power(d, pole="medium-electric-pole")
    d = fb.cover_robots(d, "logistic")
    d = fb.floorplan(d)
    d = fb.checks(d)
    d = fb.report_bom(d)
    d = fb.write_layout(d)
    fb.report_rates(d, later=True)
    return d


class DesignFilesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkdesign-")
        self.out = os.path.join(self.dir, "out")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_a_net_file_round_trips(self):
        e = fkp.Layout("factory", "main").entity("~a|b/b0", "transport-belt", 1, 2, 4,
                                                 {"net": "a|b"})
        design.write_net(self.out, "main", "a|b", "unrouted", [e], "no way\npast x", 2.25, "k1")
        path = design.net_path(self.out, "main", "a|b")
        self.assertNotIn("|", os.path.basename(path))
        rec = design.read_net(path)
        self.assertEqual((rec["net"], rec["status"], rec["why"], rec["took"], rec["key"]),
                         ("a|b", "unrouted", "no way past x", 2.2, "k1"))
        self.assertEqual([(x.key, rec["lay"].xy(x)) for x in rec["ents"]], [("~a|b/b0", (1, 2))])
        design.write_net(self.out, "main", "mall/fe", "routed", [])
        self.assertTrue(os.path.exists(os.path.join(self.out, "design", "main", "nets", "mall",
                                                    "fe.net")))
        self.assertEqual(sorted(design.read_all(self.out, "main")), ["a|b", "mall/fe"])
        self.assertIsNotNone(design.set_status(self.out, "main", "a|b", "held"))
        self.assertEqual(design.read_net(path)["status"], "held")
        design.set_status(self.out, "main", "a|b", "unrouted", design.UNROUTED_BY_YOU)
        self.assertEqual(design.read_net(path)["ents"], [])
        lines = design.status_lines(self.out, "main")
        self.assertEqual(lines[0], "main: 2 nets: 1 routed, 1 unrouted")
        self.assertIn("unrouted a|b 2.2 s: unrouted by you", lines[1])


class DesignFlowTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkdesign-")
        for name in ("main.fk", "nauvis.surface"):
            shutil.copy(os.path.join(GAME, name), self.dir)
        self.out = os.path.join(self.dir, "out")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def build(self, to=None, echo=lambda _line: None, **kw):
        """The game's build, ended after the step ``to``; ``kw``: ``redgreen``'s.
        -> buildrun.BuildRun"""
        return buildrun.call(lambda game: redgreen(game, **kw), self.dir, echo=echo,
                             resume=False, until=to)

    def read(self, name):
        with open(os.path.join(self.dir, name), encoding="utf-8") as fh:
            return fh.read()

    def test_the_route_step_writes_a_file_per_net_and_starts_from_them(self):
        self.build(to="route")                         # no paste: no committed .fkp
        recs = design.read_all(self.out, "main")
        self.assertEqual(len(recs), 12)
        self.assertEqual({r["status"] for r in recs.values()}, {"routed"})
        self.assertIsNone(design.read_now(self.out, "main"))       # done: nothing in progress
        self.assertTrue(os.path.exists(os.path.join(self.out, "design", "main", "base.fkp")))
        # the next build keeps every one of them (it stopped before the paste)
        self.build(to="route")
        self.assertIn("0 routed, 12 kept", self.read("out/route.txt"))
        self.assertEqual({r["status"] for r in design.read_all(self.out, "main").values()},
                         {"kept"})

    def test_a_held_net_stands_as_it_is(self):
        self.build(to="route")
        gear = design.read_all(self.out, "main")["gear"]
        design.set_status(self.out, "main", "gear", "held")
        self.build(to="route")
        route_txt = self.read("out/route.txt")
        self.assertIn(f"main: held gear: {len(gear['ents'])} carriers stand as you hold them",
                      route_txt)
        rec = design.read_all(self.out, "main")["gear"]
        self.assertEqual((rec["status"], len(rec["ents"])), ("held", len(gear["ents"])))
        self.assertIn("held: gear", "\n".join(design.status_lines(self.out, "main")))

    def test_the_route_step_alone_lays_the_nets_named(self):
        # route --again NET (fk build --reroute NET): the nets named are laid again
        self.build(to="route")
        self.assertEqual(self.build(to="route", route={"again": ["gear"]}).code, 0)
        route_txt = self.read("out/route.txt")
        self.assertIn("main: 1 routed, 11 kept", route_txt)
        self.assertIn("stale     gear: routed again: asked", route_txt)

    def test_the_routing_library_pieces(self):
        # Rory, 11-01: no route --via in the language; a waypoint, a merge and a split are sealed
        # modules in the kickoff's routing.fk, placed and wired like any instance
        shutil.copy(os.path.join(os.path.dirname(__file__), "..", "kickoff", "template", "game",
                                 "routing.fk"), self.dir)
        fk = 'import Waypoint, Merge, Split from "routing.fk"\n' + self.read("main.fk")
        for old, new in (
                ("labs  = LabRow<n=10>",
                 "wp    = Waypoint<item=iron-gear-wheel>  @(8, 28)\n"
                 "mg    = Merge<a=automation-science-pack, b=logistic-science-pack>  @(4, 40)\n"
                 "sp    = Split<item=copper-plate>  @(4, 16)\n"
                 "labs  = LabRow<n=10>"),
                ("net gear:   gears -> red, belts, ins",
                 "net gear:   gears -> wp.i\nnet gear2:  wp.o -> red, belts, ins"),
                ("net copper: copper_smelt -> cable, red",
                 "net copper: copper_smelt -> sp.i\nnet cu_a: sp.a -> cable\nnet cu_b: sp.b -> red"),
                ("net packs:  red, green -> labs",
                 "net pk_r: red -> mg.a\nnet pk_g: green -> mg.b\nnet packs: mg.o -> labs")):
            self.assertIn(old, fk)
            fk = fk.replace(old, new)
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(fk)
        self.build(to="report_checks")
        route_txt = self.read("out/route.txt")
        self.assertRegex(route_txt, r"routed    wp/p: 1 -> 1, 3 belts")
        # 5.0's lane search joins the second driver by a side-load (it said "1 merges" before)
        self.assertRegex(route_txt, r"routed    mg/p: 2 -> 1, .*1 side-loads")
        self.assertRegex(route_txt, r"routed    sp/p: 1 -> 2, .*1 splitters")
        self.assertIn("main: 20 nets: 20 connected", self.read("out/report_checks.txt"))

    def pieces(self, *swaps):
        shutil.copy(os.path.join(os.path.dirname(__file__), "..", "kickoff", "template", "game",
                                 "routing.fk"), self.dir)
        fk = 'import Waypoint, Merge, Split from "routing.fk"\n' + self.read("main.fk")
        for old, new in (("labs  = LabRow<n=10>",
                          "wp    = Waypoint<item=iron-gear-wheel>  @(8, 28)\n"
                          "mg    = Merge<a=automation-science-pack, b=logistic-science-pack>  "
                          "@(4, 40)\n"
                          "sp    = Split<item=copper-plate>  @(4, 16)\n"
                          "labs  = LabRow<n=10>"),) + swaps:
            self.assertIn(old, fk)
            fk = fk.replace(old, new)
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(fk)

    def test_a_chained_net_goes_through_its_pieces(self):
        # 3.0 chained nets (Rory, 11-01): `net gear: gears -> wp -> red` is one net, laid as linked
        # segments; a branch line takes one way out of a split on to its own consumers
        self.pieces(("net gear:   gears -> red, belts, ins", "net gear:   gears -> wp -> red, belts, ins"),
                    ("net copper: copper_smelt -> cable, red",
                     "net copper: copper_smelt -> sp -> cable\n  sp.b -> red"))
        self.build(to="report_checks")
        route_txt = self.read("out/route.txt")
        self.assertIn("chain     gear: 2 segments (gear, gear@wp), all laid", route_txt)
        self.assertIn("chain     copper: 3 segments (copper, copper@sp.b, copper@sp.a), all laid",
                      route_txt)
        self.assertRegex(route_txt, r"routed    copper@sp.b: 1 -> 1, ")
        self.assertIn("main: 18 nets: 18 connected", self.read("out/report_checks.txt"))
        lines = design.status_lines(self.out, "main")
        self.assertIn("  chains: copper (3 segments), gear (2 segments)", lines)
        self.assertIn("  chain: gear (routed), gear@wp (routed)",
                      design.status_lines(self.out, "main", "gear@wp"))

    def test_a_chain_says_what_its_pieces_need(self):
        for swap, want in (
                (("net packs:  red, green -> labs", "net packs:  red, green -> mg -> labs"),
                 "mg is in a chain, so its module (Merge) needs inout ports"),
                (("net copper: copper_smelt -> cable, red", "net copper: copper_smelt -> sp -> wp -> cable, red"),
                 "sp has 2 ways out (a, b) and the next stage is a piece"),
                (("net copper: copper_smelt -> cable, red",
                  "net copper: copper_smelt -> sp -> cable, red\n  sp.i -> red"),
                 "branch sp.i: sp's ways out are a, b")):
            with self.subTest(want=want):
                shutil.copy(os.path.join(GAME, "main.fk"), self.dir)
                self.pieces(swap)
                said = []
                code = self.build(to="elaborate", echo=said.append).code
                self.assertNotEqual(code, 0)
                self.assertIn(want, " ".join(said))

    def test_a_net_routed_through_its_seed(self):
        # 3.0 `fk seed NET 'splitter X,Y S'`: the player pins a splitter of gear's; the router lays
        # the rest of gear through it, and later builds keep the seed
        from fkcore.__main__ import main
        self.build(to="route")
        # a splitter facing south on cells 8..9 of row 30: its origin cell is 8,30
        self.assertEqual(main(["seed", self.dir, "gear", "splitter 8,30 S"]), 0)
        rec = design.read_all(self.out, "main")["gear"]
        self.assertEqual((rec["status"], rec["seed"]), ("seeded", ["~gear/p0"]))
        self.assertEqual(self.build(to="route").code, 0)
        route_txt = self.read("out/route.txt")
        self.assertIn("stale     gear: routed again: seeded by you (fk seed)", route_txt)
        # (5.0: the seed is the net's standing tree and the lane search grows the rest over it)
        self.assertRegex(route_txt, r"routed    gear: 1 -> 3, through your seed, 1 carriers; \d+ carriers "
                                    r"by the lane search over it; .*off ~gear/p0's free output.*"
                                    r"gears\.out: .*into the back of ~gear/")
        rec = design.read_all(self.out, "main")["gear"]
        self.assertEqual((rec["status"], rec["seed"]), ("routed", ["~gear/p0"]))
        self.assertIn(("splitter", (8, 30)), {(e.name, rec["lay"].xy(e)) for e in rec["ents"]})
        self.build(to="report_checks")
        self.assertIn("12 nets: 12 connected", self.read("out/report_checks.txt"))
        self.assertEqual(design.read_all(self.out, "main")["gear"]["seed"], ["~gear/p0"])
        self.assertEqual(main(["seed", self.dir, "gear", "splitter nowhere"]), 2)

    def test_route_area_routes_the_nets_there_and_the_rest_stand(self):
        # route --area: pin everything outside an area, work within it
        from fkcore.__main__ import main
        self.build(to="route")
        before = {n: sorted(r["lay"].xy(e) for e in r["ents"])
                  for n, r in design.read_all(self.out, "main").items()}
        self.assertEqual(self.build(to="route", route={"area": (14, 20, 27, 33)}).code, 0)
        text = self.read("out/route.txt")
        m = re.search(r"route\(area=\(14,20,27,33\)\): (\d+) nets there routed again, (\d+) outside "
                      r"stand as they are", text)
        self.assertIsNotNone(m, text)
        inside, outside = int(m.group(1)), int(m.group(2))
        self.assertEqual(inside + outside, 12)
        self.assertIn("stale     gear: routed again: in the area (route(area=...))", text)
        recs = design.read_all(self.out, "main")
        stood = [n for n, r in recs.items() if r["status"] == "kept"]
        self.assertEqual(len(stood), outside)
        for n in stood:                                  # exactly as they were
            self.assertEqual(sorted(recs[n]["lay"].xy(e) for e in recs[n]["ents"]), before[n])
        bad = self.build(to="route", route={"area": (1, 2, 3)})    # a StepError: code 2
        self.assertEqual(bad.code, 2)
        self.assertIn("route(area=...)", bad.error)

    def test_a_net_that_fails_keeps_the_route_that_stands(self):
        # route --failed keep (the default): paste and fix after, without losing a working belt
        from unittest import mock
        from fkcore import route
        from fkcore.__main__ import main
        self.build(to="route")
        had = len(design.read_all(self.out, "main")["gear"]["ents"])
        real = route._route_in

        def no_gear(cat, job, *a, **k):
            return (None, "no way (test)") if job.net == "gear" else real(cat, job, *a, **k)
        with mock.patch.object(route, "_route_in", no_gear):
            self.assertEqual(self.build(to="route", route={"again": ["gear"]}).code, 0)
            self.assertIn(f"standing  gear: unrouted; its last route ({had} carriers) stands",
                          self.read("out/route.txt"))
            rec = design.read_all(self.out, "main")["gear"]
            self.assertEqual((rec["status"], len(rec["ents"])), ("unrouted", had))
            self.assertEqual(self.build(to="route", route={
                "again": ["gear"], "failed": "drop", "retry_failed": "always"}).code, 0)
        self.assertNotIn("standing  gear", self.read("out/route.txt"))
        self.assertEqual(design.read_all(self.out, "main")["gear"]["ents"], [])

    def test_route_try_asks_and_lays_nothing(self):
        # 3.0 `fk route --try A B`: a belt from A to B on the design as it stands; nothing changes
        from fkcore.__main__ import main
        self.build(to="route")
        before = {n: (r["status"], len(r["ents"])) for n, r in design.read_all(self.out, "main").items()}
        got = self.build(ask=((0, 52), (20, 52)))
        self.assertEqual(got.code, 0)
        text = "\n".join(got.value.report)
        self.assertRegex(text, r"main: try 0,52 -> 20,52: \d+ carriers, .*nothing laid")
        self.assertIn("transport-belt 0,52", text)                  # its origin cell
        after = {n: (r["status"], len(r["ents"])) for n, r in design.read_all(self.out, "main").items()}
        self.assertEqual(after, before)
        bad = self.build(ask=((0, 52), "x"))                  # a StepError: code 2
        self.assertEqual(bad.code, 2)
        self.assertIn("route_try(d, (x, y), (x, y))", bad.error)

    def test_unroute_routes_a_net_again(self):
        self.build(to="route")
        design.set_status(self.out, "main", "gear", "unrouted", design.UNROUTED_BY_YOU)
        self.build(to="route")
        self.assertIn("stale     gear: routed again: unrouted by you", self.read("out/route.txt"))
        self.assertEqual(design.read_all(self.out, "main")["gear"]["status"], "routed")


if __name__ == "__main__":
    unittest.main()
