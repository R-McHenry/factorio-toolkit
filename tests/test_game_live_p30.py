"""Game facts pass 30 against a private game: what a cliff refuses each kind and what an
underground passes under (Z1), where an offshore pump may stand (Z1), where the game puts a cliff,
and the toolkit's writes refusing what the game refuses a player (X10, X12, X13, R2).

Every check here is at a place, or on a shore, the facts were not read at. Skipped unless env
``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for the module, in a
folder ``tests30-live-*`` under ``C:\\fk\\.game``, stopped in ``tearDownClass``.
"""
import json
import os
import random
import shutil
import sys
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "tools"))

#: origins refused to kind n facing d (footprint w x h) round one cliff made at (x, y) in o,
#: with the cliff and not without it: "dx,dy" relative to the cliff's cell
REFUSED = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local n, d, w, h, x, y, o = %s, %d, %d, %d, %d, %d, %s
local M = defines.build_check_type.manual
local function ok(cx, cy)
  return s.can_place_entity{name = n, position = {cx + w / 2, cy + h / 2}, direction = d, force = f,
    build_check_type = M}
end
local e = s.create_entity{name = 'cliff', position = {x, y}, cliff_orientation = o}
local px, py = math.floor(e.position.x), math.floor(e.position.y)
local bad = {}
for cy = py - 10, py + 10 do for cx = px - 10, px + 10 do if not ok(cx, cy) then bad[#bad + 1] = {cx, cy} end end end
e.destroy()
local out = {}
for _, c in ipairs(bad) do if ok(c[1], c[2]) then out[#out + 1] = (c[1] - px) .. ',' .. (c[2] - py) end end
rcon.print(e and table.concat(out, ' ') or '')
"""

#: an underground pair of n (or pipe-to-ground) along a column, ends at rows y0 and y1, at x,
#: across a run of three west-to-east cliffs at y: "paired" | "unpaired" | "endrefused"
SPAN = r"""
local s, f = game.get_surface('lab'), game.forces['lab']
local n, x, y, y0, y1 = %s, %d, %d, %d, %d
local made = {}
for k = -1, 1 do made[#made + 1] = s.create_entity{name = 'cliff', position = {x + 4 * k, y}, cliff_orientation = 'west-to-east'} end
local pipe = prototypes.entity[n].type == 'pipe-to-ground'
local a = {name = n, position = {x + .5, y0 + .5}, direction = 8, force = f, build_check_type = defines.build_check_type.manual}
local b = {name = n, position = {x + .5, y1 + .5}, direction = 8, force = f, build_check_type = defines.build_check_type.manual}
if pipe then a.direction = 0 else a.type = 'input' b.type = 'output' end
local r
if not (s.can_place_entity(a) and s.can_place_entity(b)) then r = 'endrefused'
else
  a.build_check_type = nil b.build_check_type = nil
  local ea, eb = s.create_entity(a), s.create_entity(b)
  local p = pipe and ea.get_fluid_segment_id(1) == eb.get_fluid_segment_id(1) or (not pipe and ea.underground_belt_neighbour == eb)
  r = p and 'paired' or 'unpaired'
  ea.destroy() eb.destroy()
end
for _, c in ipairs(made) do c.destroy() end
rcon.print(r)
"""


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveFacts30(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests30-live-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)
        cls.game.lua("local s = game.get_surface('lab') "
                     "s.request_to_generate_chunks({1000, -1000}, 4) "
                     "s.request_to_generate_chunks({-1000, 1000}, 3) "
                     "s.force_generate_chunk_requests() rcon.print('ok')")

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
        try:
            cls.game.stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    # -- Z1 what a cliff refuses ------------------------------------------------------------------

    def test_Z1_each_kind_is_refused_where_the_facts_say_away_from_where_they_were_read(self):
        """Z1: for kinds of each box (a belt, a pole, an inserter, a chest, a 3x3 machine, a 2x2
        furnace, a splitter and a pipe-to-ground facing east) and eight orientations, the cells
        the game refuses a player round a cliff far from where the facts were read are the
        facts' ``refused`` cells, and inside the footprint-on-covered-cells rule."""
        from fk.facts import cliff_blocks as CB, cliffs as CL
        kinds = (("transport-belt", 0), ("small-electric-pole", 0), ("inserter", 0),
                 ("wooden-chest", 0), ("assembling-machine-2", 0), ("stone-furnace", 0),
                 ("splitter", 4), ("pipe-to-ground", 4))
        ors = ("west-to-east", "north-to-south", "west-to-north", "north-to-east",
               "east-to-none", "none-to-south", "south-to-west", "east-to-north")
        k = 0
        for n, d in kinds:
            w, h = CB.size(n, d)
            for o in ors:
                x, y = 960 + 24 * (k % 8), -1040 + 24 * (k // 8)
                k += 1
                got = self.game.lua(REFUSED % (json.dumps(n), d, w, h, x, y, json.dumps(o))).split()
                cx, cy = (int(v // 1) for v in CB.snap("cliff", x, y))
                game = {(cx + int(a), cy + int(b)) for a, b in (t.split(",") for t in got)}
                self.assertEqual(game, set(CB.refused(n, "cliff", o, (cx, cy), d)), (n, o))
                cov = CL.cells("cliff", o, (cx, cy))
                for c in game:
                    self.assertTrue(CB.blocks(n, c, cov, d), (n, o, c))

    def test_Z1_undergrounds_cross_a_cliff_run_the_seven_cell_margin_would_bar(self):
        """Z1: across a run of west-to-east cliffs (three rows covered, as the story's), a yellow
        underground with ends on the rows either side pairs; with its ends outside a 7x7 margin
        round each cliff cell (eight apart) it cannot, a blue one can; an end on a covered cell
        is refused."""
        from fk.facts import cliff_blocks as CB
        x, y = 1100, -1100                          # stands at (1102, -1097.5): rows -1099..-1097
        cy = int(CB.snap("cliff", x, y)[1] // 1)
        cases = (("underground-belt", cy - 2, cy + 2, "paired"),
                 ("underground-belt", cy - 4, cy + 4, "unpaired"),
                 ("express-underground-belt", cy - 4, cy + 4, "paired"),
                 ("pipe-to-ground", cy - 2, cy + 2, "paired"),
                 ("underground-belt", cy - 1, cy + 3, "endrefused"))
        for n, a, b, want in cases:
            got = self.game.lua(SPAN % (json.dumps(n), x + 2, y, a, b)).strip()
            self.assertEqual(got, want, (n, a, b))
            cov = {(x + 2, r) for r in range(cy - 1, cy + 2)}
            self.assertEqual(CB.span_crosses(n, (x + 2, a), (x + 2, b), cov), want == "paired")

    def test_Z1_a_cliff_stands_on_its_four_tile_grid(self):
        """Z1: a cliff asked at any position stands at floor(q / 4) * 4 + (2, 2.5) (``snap``)."""
        from fk.facts import cliff_blocks as CB
        rng = random.Random(30)
        pts = [(round(rng.uniform(-990, -900), 3), round(rng.uniform(1000, 1060), 3))
               for _ in range(40)]
        rows = ", ".join("{%r, %r}" % p for p in pts)
        got = self.game.lua("local s = game.get_surface('lab') local out = {} "
                            f"for _, p in ipairs({{{rows}}}) do "
                            "local e = s.create_entity{name = 'cliff', position = p, cliff_orientation = 'north-to-south'} "
                            "out[#out + 1] = e.position.x .. ',' .. e.position.y e.destroy() end "
                            "rcon.print(table.concat(out, ' '))").split()
        for p, g in zip(pts, got):
            self.assertEqual(tuple(float(v) for v in g.split(",")), CB.snap("cliff", *p), p)

    # -- Z1 where a pump may stand ----------------------------------------------------------------

    def test_Z1_pump_places_on_a_generated_shore_are_the_games(self):
        """Z1: on shores of water blobs from a seed the rule was not fitted or checked on, every
        cell and direction the game allows a player an offshore pump is one ``pump_places``
        gives, and no other."""
        import read_pump_rule as RP
        from fk.api import pump_places
        for i, (name, water) in enumerate(RP.blobs(2026, 3).items()):
            allowed, box = RP.try_shape(self.game, water, at=(-1000 + 40 * i, 1000))
            want = {((x, y), d) for x, y, d in allowed}
            got = set(pump_places(water, box=box))
            self.assertEqual(got, want, name)
            self.assertTrue(want, name)

    # -- X12 X10 X13 R2 the toolkit's writes ------------------------------------------------------

    def ground(self):
        """A cliff, a straight shore, a one-tile pond and a chest at x 1200.. y -1200.."""
        self.game.lua(r"""
local s, f = game.get_surface('lab'), game.forces['lab']
s.request_to_generate_chunks({1230, -1170}, 3)
s.force_generate_chunk_requests()
for _, e in pairs(s.find_entities{{1180, -1220}, {1280, -1120}}) do e.destroy() end
local t = {}
for x = 1180, 1280 do for y = -1220, -1120 do t[#t + 1] = {name = 'lab-dark-1', position = {x, y}} end end
s.set_tiles(t, false)
s.create_entity{name = 'cliff', position = {1202, -1198}, cliff_orientation = 'west-to-east'}
local w = {}
for x = 1230, 1245 do for y = -1186, -1181 do w[#w + 1] = {name = 'water', position = {x, y}} end end
w[#w + 1] = {name = 'water', position = {1260, -1200}}
s.set_tiles(w, false)
s.create_entity{name = 'wooden-chest', position = {1270.5, -1199.5}, force = f}
rcon.print('ok')""")

    def standing(self, name, cell):
        from fk.geom import boundary
        gx, gy = boundary.to_game(cell, self.cat.size(name))
        return int(self.game.lua(
            f"rcon.print(#game.get_surface('lab').find_entities_filtered{{position = {{{gx}, {gy}}}, "
            f"name = {json.dumps(name)}}} + #game.get_surface('lab').find_entities_filtered{{"
            f"position = {{{gx}, {gy}}}, ghost_name = {json.dumps(name)}}})").strip())

    def test_X12_R2_an_entity_one_tile_off_a_valid_cell_is_refused_with_why(self):
        """X12 R2: one entity's paste asks the game's check for a player's hand first: a belt on a
        cliff's cell, a chest on water, a drill with no ore, a pump one tile back from the shore
        or in a one-tile pond, a belt on a chest, a ghost belt on a cliff are each refused
        (``paste-refused`` naming why), nothing pasted; the pump on the shore is pasted. Before,
        ``create_entity`` built every one of them."""
        from fk.game import write as W
        self.ground()
        cases = (("transport-belt", (1202, -1197), False, "cliff"),
                 ("wooden-chest", (1260, -1200), False, "water"),
                 ("electric-mining-drill", (1210, -1160), False, "no resource"),
                 ("offshore-pump", (1235, -1179), False, "water edge"),
                 ("offshore-pump", (1261, -1200), False, "water edge"),
                 ("transport-belt", (1270, -1200), False, "wooden-chest"),
                 ("transport-belt", (1201, -1198), True, "cliff"))
        for name, cell, ghost, why in cases:
            self.game.free = not ghost
            try:
                ch = W.paste_entity(self.game, name, cell, 0, catalog=self.cat)
            finally:
                self.game.free = True
            self.assertEqual([f.code for f in ch.findings], ["paste-refused"], (name, cell))
            self.assertIn(why, ch.findings[0].msg, (name, cell))
            self.assertEqual(ch.pasted, ())
            self.assertEqual(self.standing(name, cell), 0, (name, cell))
        ch = W.paste_entity(self.game, "offshore-pump", (1238, -1180), 0, catalog=self.cat)
        self.assertEqual(ch.findings, ())
        self.assertEqual(self.standing("offshore-pump", (1238, -1180)), 1)

    def test_X10_R2_a_paste_names_what_the_game_refuses_and_what_it_clears(self):
        """X10 R2: a free paste and a ghost paste of a drill with no ore and a pump a tile back
        from the shore: each is ``paste-refused`` with why and not in ``pasted``; a belt over a
        cliff's cell says the cliff (``paste-cliff``: destroyed / ordered out) and a chest on water
        the landfill (``paste-landfill``); the rest is pasted."""
        from fk.game import write as W
        from tests.test_game_live import layout
        for ghosts in (False, True):
            self.ground()
            lay = layout("p30", ("s/b", "transport-belt", 0, 1, 4, ()),
                         ("s/c", "wooden-chest", 58, -2, None, ()),
                         ("s/d", "electric-mining-drill", 8, 38, None, ()),
                         ("s/p", "offshore-pump", 33, 19, 0, ()),
                         ("s/q", "offshore-pump", 36, 18, 0, ()))
            ch = W.paste(self.game, lay, (1202, -1198, 0), name="p30",
                         ghosts=True if ghosts else None, catalog=self.cat)
            refused = {f.where: f.msg for f in ch.findings if f.code == "paste-refused"}
            self.assertEqual(set(refused), {"1210,-1160", "1235,-1179"}, ghosts)
            self.assertIn("no resource", refused["1210,-1160"])
            self.assertIn("water edge", refused["1235,-1179"])
            self.assertEqual(sorted(r[1] for r in ch.pasted),
                             ["offshore-pump", "transport-belt", "wooden-chest"])
            codes = {f.code: f.msg for f in ch.findings}
            self.assertIn("destroyed" if not ghosts else "ordered out", codes["paste-cliff"])
            self.assertIn("1260,-1200", codes["paste-landfill"])
            cliffs = int(self.game.lua("rcon.print(#game.get_surface('lab').find_entities_filtered"
                                       "{area = {{1190, -1210}, {1215, -1185}}, type = 'cliff'})"))
            self.assertEqual(cliffs, 1 if ghosts else 0)

    def test_X13_R2_a_quarter_turn_of_a_pump_is_refused_a_half_turn_done(self):
        """X13 R2: set by script, a quarter turn of a 1x2 pump keeps its position, so its
        footprint straddles the tile grid (a player's rotate turns it half a turn): ``turn``
        refuses it (``turn-off-grid``) and leaves the pump; a half turn is done."""
        from fk.game import write as W
        self.ground()
        W.paste_entity(self.game, "pump", (1220, -1210), 0, catalog=self.cat)
        ch = W.turn(self.game, (1220, -1210), "pump", 4)
        self.assertEqual([f.code for f in ch.findings], ["turn-off-grid"])
        ch = W.turn(self.game, (1220, -1210), "pump", 8)
        self.assertEqual(ch.findings, ())
        self.assertEqual(ch.changed[0][3:], (0, 8))


if __name__ == "__main__":
    unittest.main()
