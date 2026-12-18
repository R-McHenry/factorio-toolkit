"""A real game: the planner started in a private folder under ``C:\\fk\\.game`` (K10), written,
read and compared through the same calls as any game (K13, X1, X7, X10, X11, X17, X18), time moved
by the play (K11), save states (K12) and a short play (K6, K16, K18).

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, stopped in ``tearDownClass`` (and by ``start`` itself when it fails); about 15 s.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")


def layout(name, *rows):
    from fk.geom import Node
    from fk.layout import InstRec, Layout
    lay = Layout(name=name, node=Node(name), insts={"s": InstRec("s", "S", 0, 0)})
    return lay.with_entities(add=[lay.entity(*r) for r in rows])


def three(name="three"):
    """A chest, an inserter facing east into a stone furnace (origin: its higher x, y cell)."""
    return layout(name, ("s/c", "wooden-chest", 0, 0, None, ()),
                  ("s/i", "inserter", 1, 0, 4, ()),
                  ("s/f", "stone-furnace", 3, 0, None, ()))


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="test-live-", dir=game_root())
        cls.game = pgame.start(cls.folder, factorio=EXE)       # stops what it started on failure

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
        try:
            cls.game.stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):      # the game's files close a moment after
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    def read(self, box):
        from fk.game import read as gread
        return gread.read(self.game, box, catalog=self.cat)

    def names_at(self, reading):
        lay = reading.layout
        return sorted((tuple(lay.xy(e)), e.name) for e in lay.entities.values())

    def test_K10_K13_the_planner_is_a_free_lab_game(self):
        self.assertTrue(self.game.free)
        self.assertEqual(self.game.lua("rcon.print(game.forces['lab'] and game.get_surface('lab') "
                                       "and 'yes' or 'no')").strip(), "yes")

    def test_X10_X1_X7_a_pasted_layout_reads_back_and_compares_equal(self):
        from fk.game import compare as gcompare, record as grec, write as gwrite
        lay = three()
        ch = gwrite.paste(self.game, lay, (0, 0, 0), name="three", forced=True,
                          catalog=self.cat)
        self.assertEqual([f for f in ch.findings if not f.warning], [])
        rd = self.read((-1, -2, 5, 2))
        self.assertEqual(self.names_at(rd), [((0, 0), "wooden-chest"), ((1, 0), "inserter"),
                                             ((3, 0), "stone-furnace")])
        self.assertTrue(all(s.state == "standing" for s in rd.seen.values()))
        c = gcompare.compare(rd, lay, catalog=self.cat)
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()), c.lines)
        rec = grec.load(self.game.folder)
        self.assertEqual({r.by for r in rec.rows if r.cell[0] <= 3 and r.cell[1] == 0},
                         {"three"})

    def test_X18_robots_carry_coal_into_a_furnace(self):
        from fk.game import write as gwrite
        gwrite.paste(self.game, layout("f", ("s/f", "stone-furnace", 21, 1, None, ())),
                     (0, 0, 0), name="f", forced=True, catalog=self.cat)
        gwrite.lua(self.game, """
local s, f = game.get_surface('lab'), game.forces['lab']
local r = s.create_entity{name = 'roboport', position = {30, 10}, force = f}
s.create_entity{name = 'electric-energy-interface', position = {34, 10}, force = f}
s.create_entity{name = 'medium-electric-pole', position = {32, 12}, force = f}
local c = s.create_entity{name = 'storage-chest', position = {28, 12}, force = f}
r.insert{name = 'construction-robot', count = 10}
c.insert{name = 'coal', count = 50}
rcon.print('ok')""")
        ch = gwrite.carry(self.game, (21, 1), "coal", 5, "in")
        row = ch.changed[0]
        self.assertEqual((row[1], row[2], row[4]), ("stone-furnace", "carry in", ("coal", 5)))
        self.assertEqual(row[3][0], 5)                              # asked
        self.game.run_to(self.game.tick() + 1800)
        rd = self.read((20, 0, 21, 1))
        holds = [h for s in rd.seen.values() for h in s.holds]
        self.assertIn(("fuel", "coal", 5), holds)

    def test_X11_X17_remove_an_area_takes_it_away_and_out_of_the_record(self):
        from fk.game import record as grec, write as gwrite
        gwrite.paste(self.game, layout("c", ("s/c", "iron-chest", 0, 0, None, ())), (40, 0, 0),
                     name="c", forced=True, catalog=self.cat)
        self.assertEqual(self.names_at(self.read((40, 0, 40, 0))), [((40, 0), "iron-chest")])
        ch = gwrite.remove(self.game, area=(40, 0, 40, 0), catalog=self.cat)
        self.assertEqual(ch.removed, (((40, 0), "iron-chest"),))
        self.assertEqual(self.names_at(self.read((40, 0, 40, 0))), [])
        self.assertIsNone(grec.load(self.game.folder).at((40, 0), "iron-chest"))

    def test_K11_time_moves_only_by_run_to_and_by_the_ticks_asked(self):
        t = self.game.tick()
        self.assertEqual(self.game.tick(), t)                       # it stands still
        self.assertEqual(self.game.run_to(t + 120), t + 120)

    def test_K12_a_save_state_is_named_and_listed(self):
        self.game.save("live-test")
        self.assertIn("live-test", self.game.saves())

    def test_K6_K16_K18_a_short_play(self):
        from fk.layout import save
        from fk.planner import play as pplay
        save(layout("one", ("s/c", "wooden-chest", 0, 0, None, ())),
             os.path.join(self.folder, "one.fkp"), self.cat)
        start = self.game.tick()
        rec = pplay.play("[at +10s, p: paste one.fkp @60,0 force]\n[when built p, warn built]",
                         self.game, base_dir=self.folder)
        p = [r for r in rec.actions if r.name == "p"][0]
        self.assertEqual(p.done, start + 600)
        self.assertIsNotNone(p.built)
        self.assertEqual(rec.undone, ())
        self.assertEqual(rec.intervals[-1].tick, rec.ended)

    def test_X1_a_ghost_over_an_ordered_out_belt_reads_as_both(self):
        """A quarter turn pasted with ghosts pastes a ghost and orders the old belt out; both carry
        the key ~iron/b1 (the story's defect: the reading raised "duplicate key")."""
        from fk.game import write as gwrite
        a = layout("ta", ("~iron/b1", "transport-belt", 50, 5, 4, ()))
        b = layout("tb", ("~iron/b1", "transport-belt", 50, 5, 8, ()))
        gwrite.paste(self.game, a, (0, 0, 0), name="ta", forced=True, catalog=self.cat)
        ch = gwrite.paste(self.game, b, (0, 0, 0), name="tb", ghosts=True, catalog=self.cat)
        self.assertEqual(ch.ordered, (((50, 5), "transport-belt"),))
        rd = self.read((49, 4, 51, 6))
        lay = rd.layout
        got = sorted((rd.seen[k].state, lay.dir(e)) for k, e in lay.entities.items())
        self.assertEqual(got, [("ghost", 8), ("ordered-out", 4)])

    def test_X10_X11_K16_a_paste_that_upgrades_is_built_when_robots_swap_it(self):
        """The story's repro/upgrade plan: assembling-machine-2 pasted with ghosts over -1 is
        only marked for upgrade; built waits for the robots, and decon --dropped orders nothing
        out, so the machine is upgraded, not taken away."""
        from fk.game import write as gwrite
        from fk.layout import save
        from fk.planner import play as pplay
        gwrite.lua(self.game, """
local s, f = game.get_surface('lab'), game.forces['lab']
local r = s.create_entity{name = 'roboport', position = {80, 20}, force = f}
s.create_entity{name = 'electric-energy-interface', position = {84, 20}, force = f}
s.create_entity{name = 'medium-electric-pole', position = {82, 22}, force = f}
local c = s.create_entity{name = 'storage-chest', position = {78, 22}, force = f}
r.insert{name = 'construction-robot', count = 10}
c.insert{name = 'assembling-machine-2', count = 2}
rcon.print('ok')""")
        gear = (("recipe", "iron-gear-wheel"),)
        save(layout("m0", ("s/m", "assembling-machine-1", 0, 0, None, gear)),
             os.path.join(self.folder, "m0.fkp"), self.cat)
        save(layout("m1", ("s/m", "assembling-machine-2", 0, 0, None, gear)),
             os.path.join(self.folder, "m1.fkp"), self.cat)
        rec = pplay.play("[ a: paste m0.fkp @70,10 force\n  b: paste m1.fkp @70,10 ghosts\n"
                         "  when built:b\n  d: decon --dropped m1.fkp @70,10 ]",
                         self.game, base_dir=self.folder)
        rows = {r.name: r for r in rec.actions if r.name}
        self.assertEqual(rows["b"].changed.upgrading,
                         (((70, 10), "assembling-machine-1", "assembling-machine-2"),))
        self.assertGreater(rows["b"].built, rows["b"].done)
        self.assertEqual(rows["d"].changed.ordered, ())
        self.assertEqual(self.names_at(self.read((69, 9, 71, 11))),
                         [((70, 10), "assembling-machine-2")])
        self.assertEqual(rec.undone, ())

    def test_X13_X17_an_ordered_upgrade_moves_the_record_row_to_the_new_name(self):
        """write.upgrade on a pasted belt: the game takes the order and the record's row goes
        under the new name with its key."""
        from fk.game import record as grec
        from fk.game import write as gwrite
        gwrite.paste(self.game, layout("tu", ("~iron/u1", "transport-belt", 60, 5, 4, ())),
                     (0, 0, 0), name="tu", forced=True, catalog=self.cat)
        ch = gwrite.upgrade(self.game, (60, 5), "transport-belt", "fast-transport-belt")
        self.assertEqual(ch.findings, ())
        rec = grec.load(self.folder)
        self.assertIsNone(rec.at((60, 5), "transport-belt"))
        row = rec.at((60, 5), "fast-transport-belt")
        self.assertEqual((row.key, row.by), ("~iron/u1", "tu"))

    # -- a cover beacon pasted (Q1, M38, X10) --------------------------------------------
    def beacon_keys(self, rd):
        return [k for k, e in rd.layout.entities.items() if e.name == "beacon"]

    def test_Q1_M38_a_free_pasted_cover_beacon_holds_its_modules(self):
        from fk.game import write as gwrite
        lay, cov = beaconed("cb", self.cat)
        self.assertEqual(len(cov.layout.entities), 1)
        ch = gwrite.paste(self.game, lay, (100, 40, 0), name="cb", forced=True,
                          catalog=self.cat)
        self.assertEqual([f for f in ch.findings if not f.warning], [])
        rd = self.read((90, 30, 115, 50))
        keys = self.beacon_keys(rd)
        self.assertEqual(len(keys), 1)
        s = rd.seen[keys[0]]
        self.assertEqual(s.state, "standing")
        mods = [(h[1], h[2]) for h in s.holds if h[1] == "speed-module"]
        self.assertEqual(sum(c for _n, c in mods), 2, s.holds)

    def test_Q1_M38_a_ghost_pasted_cover_beacon_carries_the_item_requests(self):
        from fk.asks import nominal
        from fk.game import write as gwrite
        lay, _cov = beaconed("cg", self.cat)
        gwrite.paste(self.game, lay, (140, 40, 0), name="cg", ghosts=True, forced=True,
                     catalog=self.cat)
        rd = self.read((130, 30, 155, 50))
        keys = self.beacon_keys(rd)
        self.assertEqual(len(keys), 1)
        self.assertEqual(rd.seen[keys[0]].state, "ghost")
        e = rd.layout.entities[keys[0]]
        self.assertEqual(nominal._modules(e), ["speed-module", "speed-module"], e.attrs)
        import json
        slots = sorted((at["inventory"], at["stack"]) for req in json.loads(e.attr("items"))
                       for at in req["items"]["in_inventory"])
        self.assertEqual(slots, [(1, 0), (1, 1)])


def beaconed(name, cat):
    """An assembling machine 2 with one beacon placed by the beacon cover, holding two speed
    modules (the cover's ``items``, M38)."""
    from fk.covers import place_beacons
    gear = (("recipe", "iron-gear-wheel"),)
    base = layout(name, ("s/m", "assembling-machine-2", 0, 0, None, gear))
    cov = place_beacons(base, {"s/m": 1}, modules=("speed-module", "speed-module"), catalog=cat)
    return base.with_entities(add=cov.layout.entities.values()), cov


if __name__ == "__main__":
    unittest.main()
