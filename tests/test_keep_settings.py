"""5.0.16 (exp10): a keep-settings base paste (``paste FILE @X,Y as base keep-settings``) leaves
the settings of the base's rows that stand as the file has them as they stand, so a cumulative
stage file pasted after a settings-only trigger doesn't switch the trigger's maker back. Every
other row goes as in any paste: new rows with the file's settings, what the file lacks ordered
out. The own record keeps the settings that stand, so a later normal paste writes the file's."""
import unittest
from unittest import mock

from fkcore import apply as applymod, link, own, sim as simmod
from tests.test_paste import CAT, FakeGame
from tests.test_settings_only import (ASM, BASE, CHEST, INS, SettingsWorld, built_base,
                                     gear_request, green)


def setUpModule():
    global _no_wait
    _no_wait = mock.patch.object(link, "FILE_WAIT", 0.2)
    _no_wait.start()


def tearDownModule():
    _no_wait.stop()


#: a new maker the later stage adds
NEW = {"src": "base/boot3/m0", "name": "assembling-machine-1", "x": 4.5, "y": 4.5,
       "direction": None, "attrs": {"recipe": "iron-gear-wheel"}}
M0 = ("assembling-machine-1", 11.5, 11.5)
RQ = ("requester-chest", 13.5, 10.5)
#: the own record is indexed by origin cell (``own.at``)
RQ_CELL = ("requester-chest", 13, 10)


def run(world, rows, own_rec, **kw):
    r = FakeGame()
    stack = world.patches()
    for p in stack:
        p.start()
    try:
        rep, rec = applymod.paste_at(r, "nauvis", "base", [dict(x) for x in rows], CAT,
                                     (0, 0, 20, 20), force="player", own=own_rec, **kw)
    finally:
        for p in stack:
            p.stop()
    return r, rep, rec


def switched():
    """The base pasted and built on blue, then a settings-only trigger switched boot2/m0 to
    green and its requester to gears: -> (world, own record)."""
    world, rec = built_base()
    _r, _rep, rec = run(world, [green(ASM), gear_request(CHEST)], rec, settings_only=True)
    assert world.attrs[M0]["recipe"] == "logistic-science-pack"
    assert "iron-gear-wheel" in world.attrs[RQ]["config"]
    return world, rec


class KeepSettingsTest(unittest.TestCase):
    def test_a_standing_maker_keeps_its_switch_and_the_paste_says_so(self):
        world, rec = switched()
        r, rep, rec2 = run(world, BASE + [NEW], rec, keep_settings=True)
        # nothing written on the maker: it stays green, and the blueprint never had it
        self.assertEqual(world.attrs[M0]["recipe"], "logistic-science-pack")
        self.assertIn("iron-gear-wheel", world.attrs[RQ]["config"])
        pasted = [(p["name"], p["x"], p["y"]) for p in world.pastes[-1]]
        self.assertNotIn(M0, pasted)
        self.assertNotIn(RQ, pasted)
        self.assertEqual(rep.written, [])
        self.assertEqual(r.written, [])                    # no Lua settings writer either
        self.assertEqual(rep.plan.counts().get("settings"), None)
        self.assertFalse(any("recipe swapped" in n for n in rep.notes))
        self.assertFalse(any("boot2/m0" in h or "boot2/rq" in h for h in rep.hand))
        self.assertEqual([k for k, _h, _w in rep.kept], ["boot2/m0", "boot2/rq"])
        self.assertEqual(rep.kept[0], ("boot2/m0", "recipe logistic-science-pack",
                                       "automation-science-pack"))
        line = rep.keep_line()
        self.assertTrue(line.startswith(
            "keep-settings: 2 standing rows' settings left as they stand (boot2/m0 recipe "
            "logistic-science-pack, file has automation-science-pack; boot2/rq "), line)
        self.assertIn(f"  {line}", rep.lines())
        # the record keeps the settings that stand (the switch's signature), not the file's
        at = own.at(*RQ_CELL)
        self.assertIsNotNone(rec[at].sig)
        self.assertEqual(rec2[at].sig, rec[at].sig)
        self.assertEqual(rec2[at].key, rec[at].key)

    def test_new_rows_still_get_the_file_s_settings(self):
        world, rec = switched()
        _r, rep, rec2 = run(world, BASE + [NEW], rec, keep_settings=True)
        self.assertEqual(rep.pasted, 1)
        self.assertEqual(world.attrs[("assembling-machine-1", 4.5, 4.5)]["recipe"],
                         "iron-gear-wheel")
        self.assertEqual(rec2[own.at("assembling-machine-1", 4, 4)].key,
                         "nauvis:paste/base/boot3/m0")

    def test_ordering_out_and_placing_are_as_a_normal_paste(self):
        # the later stage drops the chest and adds a maker: the same orders and ghosts either way
        got = {}
        for keep in (False, True):
            world, rec = switched()
            r, rep, rec2 = run(world, [ASM, INS, NEW], rec, keep_settings=keep)
            got[keep] = (sorted(r.ordered), rep.pasted, rep.decon, sorted(rec2))
        self.assertEqual(got[True], got[False])
        self.assertEqual(got[True][0], [("requester-chest", 13.5, 10.5)])
        self.assertEqual(got[True][1], 1)

    def test_a_row_the_file_has_as_it_stands_is_pasted_as_before(self):
        # where the file already carries the switch, nothing differs and nothing is kept
        world, rec = switched()
        _r, rep, _rec = run(world, [green(ASM), gear_request(CHEST), INS], rec,
                            keep_settings=True)
        self.assertEqual((rep.kept, rep.written, rep.pasted), ([], [], 0))
        self.assertIsNone(rep.keep_line())
        self.assertEqual(rep.plan.line(), "paste: 3 same")

    def test_a_later_normal_paste_still_writes_the_file_s_settings(self):
        world, rec = switched()
        _r, _rep, rec = run(world, BASE + [NEW], rec, keep_settings=True)
        _r, rep, rec2 = run(world, BASE + [NEW], rec)
        self.assertEqual(world.attrs[M0]["recipe"], "automation-science-pack")
        self.assertNotIn("iron-gear-wheel", world.attrs[RQ]["config"])
        self.assertEqual([k for k, _w in rep.written],
                         ["nauvis:paste/base/boot2/m0", "nauvis:paste/base/boot2/rq"])
        at = own.at(*RQ_CELL)
        self.assertNotEqual(rec2[at].sig, rec[at].sig)

    def test_a_ghost_switched_before_robots_built_it_keeps_its_switch(self):
        world = SettingsWorld()
        _r, _rep, rec = run(world, BASE, None)
        for t in world.things:
            t["g"] = True                                          # ghosts, not built yet
        _r, _rep, rec = run(world, [green(ASM)], rec, settings_only=True)
        self.assertEqual(world.attrs[M0]["recipe"], "logistic-science-pack")
        _r, rep, _rec = run(world, BASE + [NEW], rec, keep_settings=True)
        self.assertEqual(world.attrs[M0]["recipe"], "logistic-science-pack")
        pasted = [(p["name"], p["x"], p["y"]) for p in world.pastes[-1]]
        self.assertEqual(pasted, [("assembling-machine-1", 4.5, 4.5)])
        self.assertEqual((rep.pasted, rep.written), (1, []))

    def test_with_settings_only_it_is_refused(self):
        world, rec = switched()
        with self.assertRaises(ValueError):
            run(world, BASE, rec, keep_settings=True, settings_only=True)


class WordsTest(unittest.TestCase):
    def test_the_play_line_the_trigger_and_fk_sim_paste(self):
        (verb, args), = simmod.plan_parse("paste st/s3.fkp @0,0 as base keep-settings")["stmts"][0]["acts"]
        self.assertEqual((verb, args[2], args[3], args[5], args[6]),
                         ("paste", "base", False, False, True))
        acts = simmod.plan_parse(
            "on s3 when researched:automation do paste st/s3.fkp @0,0 as base keep-settings"
        )["stmts"][0]["acts"]
        self.assertEqual(acts, [("paste", ["st/s3.fkp", (0.0, 0.0), "base", False, None,
                                              False, True])])
        self.assertEqual(simmod._paste_words(["as", "base", "keep-settings"], keep=True),
                         ("base", False, None, False, True))
        self.assertEqual(simmod._paste_words(["as", "base", "over", "keep-settings"], keep=True),
                         ("base", True, None, False, True))
        self.assertEqual(simmod._paste_words(["as", "base", "keep-settings", "over"], keep=True),
                         ("base", True, None, False, True))
        with self.assertRaises(simmod.SimError):
            simmod._paste_words(["as", "base", "settings-only", "keep-settings"], keep=True)
        with self.assertRaises(simmod.SimError) as got:
            simmod.plan_parse("paste st/s3.fkp @0,0 as base keep-settings settings-only")
        self.assertIn("line 1: keep-settings and settings-only contradict", str(got.exception))
        with self.assertRaises(simmod.SimError):
            simmod.plan_parse("place st/s3.fkp @0,0 as base keep-settings")


if __name__ == "__main__":
    unittest.main()
