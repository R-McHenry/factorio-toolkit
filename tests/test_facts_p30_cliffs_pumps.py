"""Game facts pass 30, offline: what a cliff refuses to each kind and what an underground may
pass under (``fk.facts.cliff_blocks``), where an offshore pump may stand (``fk.facts.pumps``), the
read scripts' fitting (``tools/read_pump_rule.py``), and the writes that name a piece the game
refuses a player (R2, X10, X12) against a fake game. The live counterparts:
tests/test_game_live_p30.py."""
import json
import os
import sys
import unittest

from fk.facts import cliff_blocks as CB, cliffs as CL, pumps as PU
from fk.terrain import Terrain
from fk.game import write as W
from tests import _fake_link as F
from tests.test_game_read import CAT
from tests.test_game_write import L, GameCase, paste_reply

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "tools"))


def _covered(o, at=(0, 0)):
    return CL.cells("cliff", o, at)


class CliffBlocks(unittest.TestCase):

    def test_Z1_every_kind_collides_and_the_covered_cells_are_never_too_few(self):
        """Z1: for every kind measured but rails, wherever the game refuses its footprint the
        footprint touches a cell of ``fk.facts.cliffs`` (a terrain file's cliff cells); no kind
        passes a cliff (each refuses some placement)."""
        self.assertGreaterEqual(len(CB.kinds()), 35)
        for k in CB.kinds():
            rule = CB.occupied_rule(k)
            if k == "straight-rail":
                self.assertEqual(rule[0], "lax", k)
                continue
            self.assertIn(rule[0], ("exact", "strict"), k)
            self.assertTrue(CB.refused(k, "cliff", "west-to-east", (0, 0)), k)

    def test_Z1_kinds_differ_only_by_their_box(self):
        """Z1: belts, chests, pipes, walls, drills, tanks: the covered cells are exactly what the
        game refuses; poles, inserters, lamps and machines whose box sits 0.3 inside their
        footprint fit on 36 placements over the twenty orientations where a cliff only grazes a
        covered cell."""
        for k in ("transport-belt", "underground-belt", "splitter", "wooden-chest", "pipe",
                  "stone-wall", "electric-mining-drill", "storage-tank", "constant-combinator"):
            self.assertEqual(CB.occupied_rule(k), ("exact", 0), k)
        for k in ("small-electric-pole", "medium-electric-pole", "inserter", "small-lamp",
                  "assembling-machine-2", "stone-furnace", "beacon", "roboport"):
            self.assertEqual(CB.occupied_rule(k), ("strict", 36), k)

    def test_Z1_refused_cells_follow_the_cliff_and_belts_match_the_covered_cells(self):
        """Z1 G1: ``refused`` moves the offsets to the cliff's cell; for a belt they are the
        covered cells of every orientation; a pole's are a subset."""
        for o in CL.load()["cliff"]:
            belt = CB.refused("transport-belt", "cliff", o, (40, -8))
            self.assertEqual(belt, _covered(o, (40, -8)), o)
            pole = CB.refused("small-electric-pole", "cliff", o, (40, -8))
            self.assertLessEqual(pole, belt, o)
        self.assertIsNone(CB.refused("transport-belt", "cliff", "sideways", (0, 0)))
        self.assertIsNone(CB.refused("no-such-kind", "cliff", "west-to-east", (0, 0)))

    def test_Z1_other_planets_cliffs_refuse_as_the_nauvis_cliff(self):
        """Z1: cliff-fulgora, -gleba and -vulcanus were measured and refuse exactly as cliff."""
        same = CB.load()["same_as"]
        self.assertEqual(set(same), {"cliff-fulgora", "cliff-gleba", "cliff-vulcanus"})
        self.assertEqual(CB.refused("inserter", "cliff-gleba", "north-to-east", (3, 3)),
                         CB.refused("inserter", "cliff", "north-to-east", (3, 3)))

    def test_Z1_blocks_is_the_footprint_on_covered_cells(self):
        """Z1: ``blocks`` asks whether a kind's footprint (by its size and direction) touches a
        covered cell."""
        cov = _covered("west-to-east")              # x -2..1, y -1..1
        self.assertTrue(CB.blocks("transport-belt", (0, 0), cov))
        self.assertFalse(CB.blocks("transport-belt", (2, 0), cov))
        self.assertTrue(CB.blocks("assembling-machine-2", (2, -3), cov) is False)
        self.assertTrue(CB.blocks("assembling-machine-2", (-4, -3), cov))
        self.assertEqual(CB.size("splitter", 0), (2, 1))
        self.assertEqual(CB.size("splitter", 4), (1, 2))
        self.assertTrue(CB.blocks("splitter", (2, 1), cov, d=0) is False)
        self.assertTrue(CB.blocks("splitter", (1, 1), cov, d=0))

    def test_Z1_an_underground_span_crosses_a_cliff_within_its_reach(self):
        """Z1: an underground's span is never refused by a cliff: ends on free cells within the
        tier's reach cross (measured for every tier); a yellow one crosses the three-row band of
        a west-to-east cliff run, which the story's 7x7 margin would not let it."""
        self.assertEqual({k: CB.reach(k) for k in ("underground-belt", "fast-underground-belt",
                                                   "express-underground-belt",
                                                   "turbo-underground-belt", "pipe-to-ground")},
                         {"underground-belt": 5, "fast-underground-belt": 7,
                          "express-underground-belt": 9, "turbo-underground-belt": 11,
                          "pipe-to-ground": 10})
        cov = _covered("west-to-east")              # rows -1..1
        self.assertTrue(CB.span_crosses("underground-belt", (0, -2), (0, 2), cov))
        self.assertFalse(CB.span_crosses("underground-belt", (0, -1), (0, 3), cov))   # an end on it
        margin = {(x, y) for x in range(-3, 4) for y in range(-3, 4)}
        self.assertFalse(CB.span_crosses("underground-belt", (0, -4), (0, 4), margin))
        self.assertTrue(CB.span_crosses("express-underground-belt", (0, -4), (0, 4), margin))
        with self.assertRaises(ValueError):
            CB.span_crosses("underground-belt", (0, 0), (1, 1), cov)
        spans = CB.load()["spans"]["cliff"]
        for k, s in spans.items():
            self.assertEqual(s["as_expected"], s["tries"], k)
        self.assertEqual(spans["underground-belt"]["crossed"], 142)
        self.assertEqual(spans["fast-underground-belt"]["crossed"],
                         spans["fast-underground-belt"]["lines"])

    def test_Z1_cliffs_snap_to_the_four_tile_grid_but_the_crater(self):
        """Z1: every cliff prototype but the crater's stands at floor(q / 4) * 4 + (2, 2.5); the
        story's cliffs asked at y = 14 and -14 stand at 14.5 and -13.5."""
        self.assertEqual(CB.snap("cliff", 10, 14), (10, 14.5))
        self.assertEqual(CB.snap("cliff", -58, -14), (-58, -13.5))
        self.assertEqual(CB.snap("cliff-vulcanus", 0.3, 3.9), (2, 2.5))
        self.assertEqual(CB.snap("crater-cliff", 0.3, 3.9), (0.3, 3.9))
        self.assertIsNone(CB.grid("crater-cliff")["step"])


class PumpRule(unittest.TestCase):

    def test_Z1_the_rule_is_land_under_and_six_water_cells_ahead(self):
        """Z1: a pump facing north at (x, y) stands on land with water on (x-1..x+1, y-1..y-2);
        each direction is the same turned; fitted with no disagreement and checked on shores it
        was not fitted on; the same as the prototype's tile_buildability_rules."""
        doc = PU.load()
        self.assertEqual(doc["fit_disagreements"], 0)
        self.assertEqual(doc["check_disagreements"], 0)
        self.assertGreater(doc["checked_on"], 1000)
        wet, dry = PU.rule(0)
        self.assertEqual(set(wet), {(dx, dy) for dx in (-1, 0, 1) for dy in (-1, -2)})
        self.assertEqual(dry, ((0, 0),))
        for d, turn in ((4, lambda x, y: (-y, x)), (8, lambda x, y: (-x, -y)),
                        (12, lambda x, y: (y, -x))):
            self.assertEqual(set(PU.rule(d)[0]), {turn(*c) for c in wet}, d)
        area = doc["prototype_rules"][1]["area"]
        self.assertEqual(area, [-1, -2, 1, -1])

    def test_Z1_places_along_shores_inlets_and_ponds(self):
        """Z1: a straight shore takes a pump on every land cell along it; a one-tile inlet, a
        diagonal shore and a pond narrower than three or shallower than two take none."""
        R = range(-8, 9)
        shore = {(x, y) for x in R for y in R if y < 0}
        got = PU.places(shore, box=(-6, -8, 6, 8))
        self.assertEqual(got, [((x, 0), 0) for x in range(-6, 7)])
        inlet = {(0, y) for y in range(0, 6)}
        self.assertEqual(PU.places(inlet), [])
        self.assertEqual(PU.places({(x, y) for x in R for y in R if x + y < 0},
                                   box=(-5, -5, 5, 5)), [])
        self.assertEqual(PU.places({(x, y) for x in range(2) for y in range(2)}), [])
        self.assertEqual(PU.places({(x, y) for x in range(2) for y in range(3)}),
                         [((-1, 1), 4), ((2, 1), 12)])          # three tall: from the sides
        self.assertEqual(PU.places({(x, y) for x in range(3) for y in range(1)}), [])
        self.assertEqual(sorted(PU.places({(x, y) for x in range(3) for y in range(2)})),
                         [((1, -1), 8), ((1, 2), 0)])

    def test_Z1_land_is_where_known_and_water_cells_come_from_a_terrain(self):
        """Z1 Z4: ``land`` limits the cells a pump may stand on; ``water_cells`` reads the water
        tiles of a Terrain (shallow and deep water, not a lab tile)."""
        water = {(x, y) for x in range(-3, 4) for y in range(-3, 0)}
        self.assertTrue(PU.may_stand((0, 0), 0, water))
        self.assertFalse(PU.may_stand((0, 0), 0, water, land=set()))
        self.assertFalse(PU.may_stand((0, -1), 0, water))
        t = Terrain("nauvis", (0, 0, 9, 9), {"water": frozenset({(1, 1)}),
                                              "deepwater": frozenset({(2, 1)}),
                                              "water-shallow": frozenset({(3, 1)})}, {})
        self.assertEqual(PU.water_cells(t), {(1, 1), (2, 1), (3, 1)})
        self.assertIn("lava", PU.water_tiles())
        self.assertNotIn("lab-dark-1", PU.water_tiles())

    def test_Z1_Z3_B18_the_api_reads_pump_places_from_a_terrain(self):
        """Z1 Z3 B18: ``fk.api.pump_places`` takes a Terrain: water from its water tiles, land the
        cells of its box nothing blocks (a cliff cell takes no pump); the cliff and underground
        facts are calls of the API too."""
        import fk.api as api
        water = {(x, y) for x in range(0, 10) for y in range(0, 3)}
        t = Terrain("nauvis", (0, 0, 9, 9), {"water": frozenset(water)}, {},
                    cliffs=frozenset({(4, 3)}))
        got = api.pump_places(t)
        self.assertEqual(got, [((x, 3), 0) for x in range(1, 9) if x != 4])
        self.assertEqual(api.pump_places(water, box=(0, 3, 9, 3)),
                         [((x, 3), 0) for x in range(1, 9)])
        self.assertTrue(api.cliff_blocks("transport-belt", (4, 3), t.cliffs))
        self.assertTrue(api.underground_crosses("underground-belt", (4, 2), (4, 4), t.cliffs))
        for n in ("pump_places", "cliff_blocks", "underground_crosses"):
            self.assertIn(n, api.__all__)


class PumpFit(unittest.TestCase):

    def test_Z1_the_fit_recovers_a_rule_from_examples(self):
        """Z1: the read script's fit (literals true in every allowed placement) gives back a
        known rule from synthetic placements and checks it against them."""
        import read_pump_rule as RP
        true = {"0": {"water": [[0, -1]], "land": [[0, 0]]}, "4": {"water": [[1, 0]], "land": [[0, 0]]},
                "8": {"water": [[0, 1]], "land": [[0, 0]]}, "12": {"water": [[-1, 0]], "land": [[0, 0]]}}
        cases = []
        for water in list(RP.shapes().values())[:12]:
            xs = [c[0] for c in water]
            ys = [c[1] for c in water]
            box = (min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2)
            ex = [((x, y, d), (x, y) not in water and (x + true[str(d)]["water"][0][0],
                                                       y + true[str(d)]["water"][0][1]) in water)
                  for y in range(box[1], box[3] + 1) for x in range(box[0], box[2] + 1)
                  for d in RP.DIRS]
            cases.append((water, ex))
        rule = RP.fit(cases)
        self.assertEqual(RP.check(rule, cases), [])
        self.assertEqual(RP.check(true, cases), [])


class RefusedWrites(GameCase):

    def why_reply(self, *lines):
        def reply(code):
            if "Why the game refuses" in code:
                return json.dumps(list(lines))
            return ""
        return reply

    def test_X10_R2_a_piece_the_game_pastes_no_ghost_for_is_named_and_not_pasted(self):
        """X10 R2: the paste's refused pieces are findings ``paste-refused`` naming the piece, its
        cell and the game's reason, and they are not in ``pasted`` (nor the record)."""
        g = self.game(free=True, replies={
            "paste": paste_reply(refused=[{"n": "transport-belt", "x": 1.5, "y": 0.5, "d": 4}]),
            "other": self.why_reply("a cliff (west-to-east at 2,2.5) occupies it")})
        ch = W.paste(g, L(("s/c", "wooden-chest", 0, 0, None, ()),
                          ("~n/b", "transport-belt", 1, 0, 4, ())), catalog=CAT)
        f = [f for f in ch.findings if f.code == "paste-refused"]
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0].where, "1,0")
        self.assertIn("transport-belt", f[0].msg)
        self.assertIn("cliff", f[0].msg)
        self.assertFalse(f[0].warning)
        self.assertEqual([r[1] for r in ch.pasted], ["wooden-chest"])

    def test_X10_R2_cliffs_and_landfill_under_a_paste_are_said(self):
        """X10 R2: a cliff under a ghost (destroyed where free, ordered out otherwise) and water
        under one (landfill) are warnings naming the cells, not done silently."""
        for free, word in ((True, "destroyed"), (False, "ordered out")):
            g = self.game(free=free, replies={"paste": paste_reply(
                cliffs=[{"x": 2, "y": 2.5, "o": "west-to-east"}],
                landfill=[{"n": "landfill", "x": 0.5, "y": 0.5}])})
            ch = W.paste(g, L(("s/c", "wooden-chest", 0, 0, None, ())), catalog=CAT)
            codes = {f.code: f for f in ch.findings}
            self.assertIn(word, codes["paste-cliff"].msg)
            self.assertIn("west-to-east at 2,2.5", codes["paste-cliff"].msg)
            self.assertIn("0,0", codes["paste-landfill"].msg)
            self.assertTrue(codes["paste-cliff"].warning and codes["paste-landfill"].warning)

    def test_X12_R2_an_entity_the_game_refuses_a_player_is_a_finding_with_why(self):
        """X12 R2: the Lua of one entity's paste asks the game's check for a player's hand first; a
        refusal is ``paste-refused`` with the game's reason, nothing pasted."""
        g = self.game(free=True, replies={"paste_entity": {"ok": False, "refused": True},
                                          "other": self.why_reply("it stands on water at 0,0")})
        ch = W.paste_entity(g, "wooden-chest", (0, 0), catalog=CAT)
        self.assertEqual([f.code for f in ch.findings], ["paste-refused"])
        self.assertIn("water", ch.findings[0].msg)
        self.assertEqual(ch.pasted, ())
        code = g.sent_of("paste_entity")[-1]
        self.assertIn("build_check_type = B.manual", code)
        self.assertIn("B.manual_ghost", code)


if __name__ == "__main__":
    unittest.main()
