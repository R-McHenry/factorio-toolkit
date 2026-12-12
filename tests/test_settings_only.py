"""5.0.14 (exp10): a settings-only paste (``paste FILE @X,Y as base settings-only``) writes the
settings of the file's rows that stand as the file has them, and nothing else: no ghost, nothing
ordered out, no row of another placement or of the base that the file lacks touched, the own
record as it was but for the written rows' signatures. A later full paste of the base diffs
against what stands as before."""
import unittest
from unittest import mock

from fkcore import apply as applymod, codec, link, own, placements, settings as settingsmod
from fkcore import fkp, sim as simmod, stage
from tests.test_paste import CAT, FakeGame, PasteWorld


def setUpModule():
    global _no_wait
    _no_wait = mock.patch.object(link, "FILE_WAIT", 0.2)
    _no_wait.start()


def tearDownModule():
    _no_wait.stop()


ASM = {"src": "base/boot2/m0", "name": "assembling-machine-1", "x": 11.5, "y": 11.5,
       "direction": None, "attrs": {"recipe": "automation-science-pack"}}
CHEST = {"src": "base/boot2/rq", "name": "requester-chest", "x": 13.5, "y": 10.5,
         "direction": None,
         "attrs": {"config": '{"request_filters":{"sections":[{"index":1,"filters":[{"index":1,'
                             '"name":"copper-plate","count":50}]}]}}'}}
INS = {"src": "base/boot2/i0", "name": "inserter", "x": 9.5, "y": 11.5, "direction": 4,
       "attrs": {}}
BASE = [ASM, CHEST, INS]


def green(row):
    return dict(row, attrs={"recipe": "logistic-science-pack"})


def gear_request(row):
    return dict(row, attrs={"config": '{"bar":4,"request_filters":{"sections":[{"index":1,'
                                      '"filters":[{"index":1,"name":"iron-gear-wheel",'
                                      '"count":20}]}]}}'})


class SettingsWorld(PasteWorld):
    """PasteWorld whose paste also writes the settings of what stands (as the game's superforced
    paste does), and whose settings read answers with them."""

    def __init__(self, things=()):
        super().__init__(things)
        self.attrs = {}                                # (name, x, y) -> codec attrs written

    def paste(self, r, surface, force, bp, at):
        rows, _desc, _wires = codec.parse_blueprint(bp)
        self.pastes.append(rows)
        n = 0
        for row in rows:
            k = (row["name"], float(row["x"]), float(row["y"]))
            same = [t for t in self.things if (t["n"], t["x"], t["y"]) == k]
            if same:
                self.attrs[k] = dict(row.get("attrs") or {})
                same[0]["rc"] = (row.get("attrs") or {}).get("recipe")
                continue
            d = row["direction"] or 0
            tiles = set(CAT.cells(row["name"], CAT.origin_of(row["name"], float(row["x"]),
                                                              float(row["y"]), d), d))
            from fkcore import scene
            if any(set(map(tuple, scene.box_tiles(t["box"]))) & tiles for t in self.things):
                continue
            self.things.append(self.row(row["name"], row["x"], row["y"], row["direction"],
                                        rc=(row.get("attrs") or {}).get("recipe")))
            self.attrs[k] = dict(row.get("attrs") or {})
            n += 1
        return str(n)

    def read(self, r, surface, force, area, tag="settings", cat=None):
        rows = [{"src": f"w{i}", "name": t["n"], "x": t["x"], "y": t["y"], "direction": t["d"],
                 "attrs": self.attrs.get((t["n"], t["x"], t["y"]), {})}
                for i, t in enumerate(self.things) if not t["g"]]
        return {k: (fields, set()) for k, (fields, _w) in
                settingsmod.design(rows, type("S", (), {"wires": ()})()).items()}

    def patches(self):
        return super().patches() + [mock.patch.object(settingsmod, "read", self.read)]


def run(world, rows, own_rec, settings_only=True, pid="base", wires=()):
    r = FakeGame()
    stack = world.patches()
    for p in stack:
        p.start()
    try:
        rep, rec = applymod.paste_at(r, "nauvis", pid, [dict(x) for x in rows], CAT,
                                     (0, 0, 20, 20), force="player", own=own_rec,
                                     settings_only=settings_only, wires=wires)
    finally:
        for p in stack:
            p.stop()
    return r, rep, rec


def built_base():
    """The base pasted (full) and built: -> (world, own record)."""
    world = SettingsWorld()
    _r, _rep, rec = run(world, BASE, None, settings_only=False)
    for t in world.things:
        t["g"] = False
    return world, rec


class SettingsOnlyTest(unittest.TestCase):
    def test_writes_recipe_request_and_cap_on_standing_rows(self):
        world, rec = built_base()
        r, rep, rec2 = run(world, [green(ASM), gear_request(CHEST)], rec)
        self.assertEqual(world.attrs[("assembling-machine-1", 11.5, 11.5)]["recipe"],
                         "logistic-science-pack")
        self.assertIn("iron-gear-wheel",
                      world.attrs[("requester-chest", 13.5, 10.5)]["config"])
        self.assertEqual([k for k, _w in rep.written], ["boot2/m0", "boot2/rq"])
        line = rep.line("g1-settings.fkp")
        self.assertTrue(line.startswith("paste g1-settings.fkp as base settings-only: 2 settings "
                                        "written (boot2/m0 recipe automation-science-pack -> "
                                        "logistic-science-pack, boot2/rq "), line)
        self.assertIn("0 rows not standing", line)
        self.assertIn("recipe swapped in place on boot2/m0", line)
        self.assertEqual(rep.swapped, [("boot2/m0", "automation-science-pack",
                                        "logistic-science-pack")])
        # one paste, of the two rows that stand, no wires, nothing placed or ordered out
        (pasted,) = world.pastes[-1:]
        self.assertEqual(sorted(p["name"] for p in pasted),
                         ["assembling-machine-1", "requester-chest"])
        self.assertEqual((rep.placed, rep.marked), (0, 0))
        self.assertEqual(r.ordered, [])
        # the record: the same rows under the same keys, the written ones' signatures new
        self.assertEqual({k: (v.key, v.name, v.x, v.y, v.dir) for k, v in rec.items()},
                         {k: (v.key, v.name, v.x, v.y, v.dir) for k, v in rec2.items()})
        rq = own.at("requester-chest", 13, 10)                  # its origin cell
        self.assertNotEqual(rec[rq].sig, rec2[rq].sig)

    def test_a_row_that_does_not_stand_is_named_never_placed(self):
        world, rec = built_base()
        far = {"src": "base/boot3/m0", "name": "assembling-machine-1", "x": 4.5, "y": 4.5,
               "direction": None, "attrs": {"recipe": "logistic-science-pack"}}
        n = len(world.things)
        r, rep, _rec = run(world, [green(ASM), far], rec)
        self.assertEqual(len(world.things), n)
        self.assertEqual([p["name"] for p in world.pastes[-1]], ["assembling-machine-1"])
        self.assertEqual(rep.skipped, [("boot3/m0", applymod.NOT_STANDING)])
        self.assertIn("1 rows not standing (skipped: boot3/m0)", rep.line())
        self.assertEqual(r.ordered, [])

    def test_nothing_is_ordered_out_when_the_file_lacks_standing_rows(self):
        world, rec = built_base()
        r, rep, rec2 = run(world, [green(ASM)], rec)
        self.assertEqual(r.ordered, [])
        self.assertFalse(any("order_deconstruction" in c or "order_upgrade" in c
                             for c in r.calls))
        self.assertEqual(set(rec2), set(rec))           # the chest and the inserter stay base's
        self.assertEqual(len(world.things), 3)

    def test_what_stands_as_the_file_has_it_is_left_and_another_placement_s_row_too(self):
        world, rec = built_base()
        theirs = own.at("inserter", 9, 11)
        rec = dict(rec)
        rec[theirs] = own.Row("nauvis:paste/other/i0", "inserter", 9, 11, 4)
        _r, rep, _rec = run(world, [ASM, INS], rec)
        self.assertEqual(rep.same, ["boot2/m0"])
        self.assertEqual(rep.written, [])
        self.assertEqual(rep.skipped, [("boot2/i0", "stands, placement other's, not base's")])
        self.assertEqual(len(world.pastes), 1)           # only the base's full paste

    def test_a_turned_row_is_left_as_it_stands(self):
        world, rec = built_base()
        next(t for t in world.things if t["n"] == "inserter")["d"] = 8
        _r, rep, _rec = run(world, [dict(INS, attrs={"if": "iron-plate<5"})], rec)
        self.assertEqual(rep.skipped, [("boot2/i0", "stands facing another way")])
        self.assertEqual(len(world.pastes), 1)

    def test_a_later_full_paste_diffs_against_what_stands(self):
        world, rec = built_base()
        _r, _rep, rec = run(world, [green(ASM)], rec)
        # the next stage holds the switch: all the same, nothing placed, written or ordered out
        r, rep, rec2 = run(world, [green(ASM), CHEST, INS], rec, settings_only=False)
        self.assertEqual((rep.pasted, rep.written, rep.decon), (0, [], 0))
        self.assertEqual(rep.plan.line(), "paste: 3 same")
        self.assertEqual(r.ordered, [])
        # an old stage file pasted again writes its own recipe back, as any paste does
        r, rep, _rec = run(world, BASE, rec2, settings_only=False)
        self.assertEqual([k for k, _w in rep.written], ["nauvis:paste/base/boot2/m0"])
        self.assertEqual(rep.pasted, 0)

    def test_a_ghost_or_mark_the_game_left_is_taken_back(self):
        world, rec = built_base()

        def stray(r, surface, force, bp, at):
            SettingsWorld.paste(world, r, surface, force, bp, at)
            world.things.append(world.row("wooden-chest", 1.5, 1.5, ghost=True))
            return "1"
        r = FakeGame()
        stack = world.patches()
        for p in stack:
            p.start()
        try:
            with mock.patch.object(link, "paste", stray):
                rep, _rec = applymod.settings_at(r, "nauvis", "base", [green(ASM)], CAT,
                                                 (0, 0, 20, 20), force="player", own=rec)
        finally:
            for p in stack:
                p.stop()
        self.assertEqual(rep.placed, 1)
        self.assertTrue(any("ghost_name == t[1] then e.destroy()" in c for c in r.calls))
        self.assertIn("!! the paste placed 1 ghosts", rep.line())

    def test_circuit_wires_between_standing_rows_are_added_never_cut(self):
        world, rec = built_base()
        w = [fkp.Wire("sw", "red", "boot2/m0", "boot2/i0")]
        seen = {}

        def wire_pass(r, s, cat, area, poles=None, tag="wires", cut=True):
            seen.update(cut=cut, rows=[row["src"] for row in poles[0]], edges=poles[1])
            from fkcore import wires as wiresmod
            return wiresmod.Pass(added=1, want=1)
        with mock.patch.object(applymod.wiresmod, "run", wire_pass):
            stack = world.patches()[:-2] + world.patches()[-1:]
            for p in stack:
                p.start()
            try:
                rep, _rec = applymod.settings_at(FakeGame(), "nauvis", "base",
                                                 [green(ASM), dict(INS)], CAT, (0, 0, 20, 20),
                                                 force="player", own=rec, wires=w)
            finally:
                for p in stack:
                    p.stop()
        self.assertFalse(seen["cut"])
        self.assertEqual(seen["edges"], [])                 # no copper wire from the file
        self.assertEqual(sorted(seen["rows"]), ["nauvis:paste/base/boot2/i0",
                                                "nauvis:paste/base/boot2/m0"])
        self.assertIn("wires: 1 added, 0 cut (between rows that stand; none cut)", rep.line())


class WordsTest(unittest.TestCase):
    def test_the_play_line_and_its_trigger(self):
        (verb, args), = simmod.plan_parse("paste st/g1.fkp @0,0 as base settings-only")["stmts"][0]["acts"]
        self.assertEqual((verb, args[2], args[5]), ("paste", "base", True))
        acts = simmod.plan_parse(
            "on g1 when researched:logistic-science-pack do paste st/g1.fkp @0,0 as base "
            "settings-only")["stmts"][0]["acts"]
        self.assertEqual(acts, [("paste", ["st/g1.fkp", (0.0, 0.0), "base", False, None,
                                              True])])
        self.assertEqual(simmod._paste_words(["as", "base"]), ("base", False, None, False))
        self.assertIsNone(simmod._paste_words(["as", "base", "over", "settings-only"]))
        with self.assertRaises(simmod.SimError):
            simmod.plan_parse("place st/g1.fkp @0,0 as base settings-only")


class SettingsOfTest(unittest.TestCase):
    def test_the_makers_rows_and_their_wires(self):
        lay = fkp.loads("fkp 2 factory f\nbox 0,0 8,8\n"
                        "e boot2/m0 assembling-machine-1 2,2 recipe=logistic-science-pack\n"
                        "e boot2/i0 inserter 0,2 E\n"
                        "e boot3/m0 assembling-machine-1 6,2 recipe=iron-gear-wheel\n"
                        "e boot2/m1 assembling-machine-1 2,6 recipe=iron-gear-wheel dnp=1\n"
                        "w sw red boot2/m0 boot2/i0\n"
                        "w sw red boot2/m0 boot3/m0\n")
        got = stage.settings_of(lay, ["boot2"])
        self.assertEqual(sorted(got.entities), ["boot2/i0", "boot2/m0"])
        self.assertEqual([(w.a, w.b) for w in got.wires], [("boot2/i0", "boot2/m0")]
                         if got.wires and got.wires[0].a == "boot2/i0"
                         else [("boot2/m0", "boot2/i0")])
        self.assertEqual(sorted(lay.entities)[:1], ["boot2/i0"])        # the layout as it was
        self.assertEqual(len(lay.entities), 4)
        self.assertEqual(sorted(stage.settings_of(lay, ["boot2.m0"]).entities), ["boot2/m0"])


if __name__ == "__main__":
    unittest.main()
