"""The designer's words and who owns a route piece (SPEC part 7): ``seed`` and ``unroute`` in
the ``.fk`` source and as script calls, ``hold``, ``route(skip=...)``, and ``design.owners``.

Offline on ``games/redgreen`` built to its route step (about a second a build); sized at about
fifteen seconds.
"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import buildrun, centres, design, fkp  # noqa: E402
from fkcore.build import (elaborate, hold, place, read_surface, read_terrain,  # noqa: E402
                          report_rates, route, run_models, seed, size, stop_on, unroute)
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
GAME = os.path.join(ROOT, "games", "redgreen")
PIECE = "splitter 8,30 S"              # its origin cell: it covers 8,30 and 9,30


def places(rec, ents=None):
    """(name, x, y, dir) of a net file's pieces, each by its origin cell in the file's layout."""
    lay = rec["lay"]
    return sorted((e.name, *lay.xy(e), lay.dir(e)) for e in (rec["ents"] if ents is None else ents))


class Case(unittest.TestCase):
    def setUp(self):
        self.scripts = {}

    def game(self):
        d = tempfile.mkdtemp(prefix="fkwords-")
        self.addCleanup(shutil.rmtree, d, True)
        for n in ("main.fk", "nauvis.surface"):
            shutil.copy(os.path.join(GAME, n), d)
        return d

    def script(self, d, before_route=(), route=None):
        """The game's build with calls before its route step ([(word, net, *pieces)]: seed,
        unroute, hold) and options on it."""
        self.scripts[d] = (tuple(before_route), dict(route or {}))

    def run_build(self, d):
        """The game's build (``games/redgreen``'s script) up to its route step. -> BuildRun"""
        words, options = self.scripts.get(d, ((), {}))

        def steps_(game):
            b = read_surface(game, "nauvis", cat=CAT,
                             unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
            b = stop_on(b, "invariant")
            b = read_terrain(b, "none")
            b = run_models(b)
            b = elaborate(b)
            b = size(b)
            b = report_rates(b)
            b = place(b)
            for word, net, *pieces in words:
                b = {"seed": seed, "unroute": unroute, "hold": hold}[word](b, net, *pieces)
            return route(b, **dict(dict(only="stale", retry_failed="changed", failed="keep",
                                        effort="normal", group_budget=10, hand="any",
                                        ug="yellow"), **options))
        return buildrun.call(steps_, d, echo=lambda _line: None, resume=False, until="route")

    def build(self, d):
        got = self.run_build(d)
        self.assertEqual(got.code, 0, got.error)
        with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
            return fh.read()

    def recs(self, d):
        return design.read_all(os.path.join(d, "out"), "main")

    def source(self, d, text):
        with open(os.path.join(d, "main.fk"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n" + text + "\n")


class OwnersTest(Case):
    """SPEC S1: every route piece has exactly one owner, the toolkit or the designer."""

    def test_every_status_is_an_owner_and_a_state(self):
        e = fkp.Layout("factory", "t").entity("~n/b0", "transport-belt", 0, 0, 4, {"net": "n"})
        for status in design.STATUSES:
            rec = {"status": status, "why": "", "ents": [e], "seed": []}
            owner, state = design.owner_state(rec)
            self.assertIn(owner, design.OWNERS, status)
            self.assertIn(state, design.STATES, status)
        by_you = {"status": "unrouted", "why": design.UNROUTED_BY_YOU + " (fk unroute)",
                  "ents": [], "seed": []}
        self.assertEqual(design.owner_state(by_you), ("toolkit", "waiting"))
        self.assertEqual(design.owner_state(dict(by_you, why="no way")), ("toolkit", "failed"))

    def test_each_piece_of_a_built_factory_has_one_owner(self):
        d = self.game()
        self.script(d, [("seed", "gear", PIECE), ("hold", "cable")])
        self.build(d)                      # cable has no route yet: held from the next build
        self.build(d)
        recs = self.recs(d)
        seen = 0
        for net, rec in recs.items():
            own = design.owners(rec)
            self.assertEqual(sorted(own), sorted(e.key for e in rec["ents"]), net)
            self.assertLessEqual(set(own.values()), set(design.OWNERS), net)
            seen += len(own)
        self.assertGreater(seen, 300)
        gear = design.owners(recs["gear"])
        self.assertEqual([k for k, o in gear.items() if o == "designer"], ["~gear/p0"])
        self.assertEqual(set(design.owners(recs["cable"]).values()), {"designer"})
        self.assertEqual(set(design.owners(recs["iron"]).values()), {"toolkit"})
        self.assertEqual(design.owner_state(recs["cable"]), ("designer", "routed"))
        # a piece a patch set is the designer's too
        e = recs["iron"]["ents"][0]
        e.attrs["patch"] = "p"
        self.assertEqual(design.owners(recs["iron"])[e.key], "designer")


class SeedTest(Case):
    """SPEC S4, S3: ``seed`` in the source and as a script call mean the same; the designer's
    piece stands and the toolkit completes the route around it."""

    def test_the_source_word_and_the_script_call_lay_the_same_route(self):
        a, b = self.game(), self.game()
        self.script(a, [("seed", "gear", PIECE)])
        self.source(b, f'seed gear "{PIECE}"')
        ta, tb = self.build(a), self.build(b)
        for txt in (ta, tb):
            self.assertIn("gear: 1 -> 3, through your seed, 1 carriers", txt)
        self.assertIn("source    main net gear: seeded with 1 pieces", tb)
        ra, rb = self.recs(a)["gear"], self.recs(b)["gear"]
        self.assertEqual(places(ra), places(rb))
        self.assertEqual((ra["seed"], rb["seed"]), (["~gear/p0"], ["~gear/p0"]))
        self.assertIn(("splitter", 8, 30, 8), places(ra))

    def test_the_seed_stands_in_every_later_build(self):
        d = self.game()
        self.source(d, f'seed gear "{PIECE}"')
        self.build(d)
        first = places(self.recs(d)["gear"])
        for _build in range(2):
            txt = self.build(d)
            self.assertIn("gear: its seed stands (1 pieces)", txt)
            self.assertNotIn("gear: routed again", txt)
            rec = self.recs(d)["gear"]
            self.assertEqual((places(rec), rec["seed"]), (first, ["~gear/p0"]))
        # and when the net is routed again, it is routed through the piece (S3)
        self.script(d, route={"again": ["gear"]})
        self.build(d)
        rec = self.recs(d)["gear"]
        self.assertIn(("splitter", 8, 30, 8), places(rec))
        self.assertEqual(design.owners(rec)["~gear/p0"], "designer")

    def test_a_seed_that_names_no_net_or_no_piece_is_a_finding(self):
        d = self.game()
        self.source(d, 'seed nonet "splitter 8,30 S"\nseed gear "splitter nowhere"\n'
                       "unroute nonet")
        ran = self.run_build(d)
        self.assertEqual(ran.code, 0, ran.error)
        got = sorted((c.code, c.where) for step, c in ran.found
                     if step == "route" and c.code in ("seed", "unroute"))
        self.assertEqual(got, [("seed", "main net gear"), ("seed", "main net nonet"),
                               ("unroute", "main net nonet")])
        self.script(d, [("seed", "gear")])                # a seed call that names no piece
        ran = self.run_build(d)
        self.assertEqual(ran.code, 2)
        self.assertIn("seed(d, 'gear'): name its pieces", ran.error)

    def test_seed_is_a_word_only_at_the_files_top_level(self):
        from fkcore import lang
        f = lang.parse('seed a "transport-belt 1,2 E", "splitter 3,4 S"\nunroute "m/b"\n',
                       "t.fk")
        self.assertEqual([(n, p) for n, p, _l in f.body.seeds],
                         [("a", ["transport-belt 1,2 E", "splitter 3,4 S"])])
        self.assertEqual([n for n, _l in f.body.unroutes], ["m/b"])
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse('module M {\n  seed a "transport-belt 1,2 E"\n}\n', "t.fk")
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse("seed a\n", "t.fk")


class UnrouteTest(Case):
    """SPEC S4: ``unroute`` discards the route, in the source and as a script call."""

    def test_both_discard_the_route_and_the_net_is_laid_again(self):
        for how in ("script", "source"):
            with self.subTest(how=how):
                d = self.game()
                self.build(d)
                self.assertNotIn("gear: routed again", self.build(d))
                if how == "script":
                    self.script(d, [("unroute", "gear")])
                else:
                    self.source(d, "unroute gear")
                txt = self.build(d)
                self.assertIn("gear: routed again: unrouted by you", txt)
                rec = self.recs(d)["gear"]
                self.assertEqual((rec["status"], rec["seed"]), ("routed", []))
                self.assertGreater(len(rec["ents"]), 10)

    def test_unroute_drops_a_seed_too(self):
        d = self.game()
        self.script(d, [("seed", "gear", PIECE)])
        self.build(d)
        self.script(d, [("unroute", "gear")])
        self.build(d)
        self.assertEqual(self.recs(d)["gear"]["seed"], [])


class HoldAndSkipTest(Case):
    """``hold`` (SPEC S5: it seeds the net's whole current route) and SPEC S6."""

    def test_a_held_route_stands_piece_for_piece(self):
        d = self.game()
        self.build(d)
        before = places(self.recs(d)["gear"])
        self.script(d, [("hold", "gear")], route={"again": ["gear"]})
        txt = self.build(d)
        # the count is the router's own (main's 69, the router branch's 53)
        self.assertIn(f"main: held gear: {len(before)} carriers stand as you hold them", txt)
        rec = self.recs(d)["gear"]
        self.assertEqual((places(rec), rec["status"]), (before, "held"))
        self.assertEqual(set(design.owners(rec).values()), {"designer"})

    def test_a_held_route_that_does_not_connect_is_completed_around_its_pieces(self):
        """SPEC S5, S3: ``hold`` seeds the whole current route. The designer cuts one belt out
        of gear's route and holds what is left: the route no longer connects, and the router
        lays the rest through the held pieces, which stand exactly as held; the net file keeps
        the held pieces (the designer's), the layout the completed route."""
        d = self.game()
        self.build(d)
        rec = self.recs(d)["gear"]
        belts = sorted((e for e in rec["ents"] if e.name == "transport-belt"),
                       key=lambda e: fkp.natural_key(e.key))
        cut = belts[len(belts) // 2]
        kept = [e for e in rec["ents"] if e.key != cut.key]
        want = places(rec, kept)
        design.write_net(os.path.join(d, "out"), "main", "gear", "held", kept)
        txt = self.build(d)
        self.assertRegex(txt, r"held\s+gear: its route does not connect .*: the router "
                              r"completed it around your \d+ pieces with \d+ of its own")
        self.assertNotRegex(txt, r"FAILED\s+gear")
        rec = self.recs(d)["gear"]
        self.assertEqual((places(rec), rec["status"]),
                         (want, "held"))
        lay = fkp.load(os.path.join(d, "out", "route", "main.fkp"))
        laid = {(e.name, *lay.xy(e), lay.dir(e)) for e in lay.entities.values()
                if e.owner == "~gear"}
        self.assertTrue(set(places(rec)) <= laid)
        self.assertGreater(len(laid), len(kept))

    def test_a_net_the_script_skips_is_left_entirely_alone(self):
        # SPEC S6: the designer skips it in the build script
        d = self.game()
        self.script(d, route={"skip": ["gear"]})
        txt = self.build(d)
        self.assertIn("manual    gear: the build script leaves it to you (route(skip=...))", txt)
        rec = self.recs(d).get("gear")
        self.assertTrue(rec is None or not rec["ents"])
        lay = fkp.load(os.path.join(d, "out", "route", "main.fkp"))
        self.assertEqual([e.key for e in lay.entities.values() if e.key.startswith("~gear/")],
                         [])
        self.assertTrue([e.key for e in lay.entities.values() if e.key.startswith("~iron/")])

    def test_a_net_seeded_with_its_whole_route_routes(self):
        """SPEC S4 (seed): a net seeded with every piece of its route is a route with nothing to
        add, and routes as itself: what S5's ``hold`` needs of the router once it is a seed of
        the whole route (the router before 5.0: "through your seed: no way out of the seed at
        16,34 to its consumers")."""
        d = self.game()
        self.build(d)
        before = places(self.recs(d)["gear"])
        design.seed(os.path.join(d, "out"), "main", "gear")
        self.build(d)
        rec = self.recs(d)["gear"]
        self.assertEqual(rec["status"], "routed")
        self.assertEqual(places(rec), before)


class SeedNotCompletedTest(unittest.TestCase):
    def test_a_seed_the_router_cannot_complete_is_reported_not_raised(self):
        """SPEC S5, S3, R2: a held or seeded piece walled in where no belt can reach it: the
        route step says why the net could not be laid through it, as a failed net, and raises
        nothing."""
        from fkcore import expand, lang, route
        from fkcore.elaborate import elaborate
        src = ("fe = Chest<requester, item=iron-plate, rate=2/s> @(0, 5)\n"
               "g  = Assembler<recipe=iron-gear-wheel> @(27, 5)\n"
               "net fe_: fe -> g\n")
        f = lang.parse(src, "t.fk")
        flat = elaborate(f, dict(f.modules), CAT, "t")
        lay = centres.enter(expand.expand_factory(flat, CAT)[0], CAT)     # the router's side
        seed = centres.Entity("~fe_/b0", "transport-belt", 15.5, 12.5, 4, {"net": "fe_"})
        r = route.route_layout(flat, lay, CAT, seeds={"fe_": [seed]},
                               blocked={(14, 12), (16, 12), (15, 11), (15, 13)})
        self.assertIn("through your seed", r.failed["fe_"])
        self.assertTrue(any(ln.startswith("FAILED    fe_: through your seed") for ln in r.lines))


if __name__ == "__main__":
    unittest.main()
