"""2.0.61: the speedrun planner (fkcore.sim). Offline: the playback script and the Lua; the game side
was checked on the laptop's own server with a real save (two runs of the same minute and two plays
of the same script from the same state gave the same game, plate for plate)."""
import os
import tempfile
import unittest

from fkcore import link, sim


class PlaybackTest(unittest.TestCase):
    def test_a_script_reads_in_order(self):
        steps = sim.play_lines("""
# a plan
from start
speed 100
place game/mine.fkp @0,0
at +1800
at 36000
paste game/smelt.fkp @40.5,-2
remove 0,0,10,10
decon -5,-5,5,5
run 3600
save after-smelt   # a comment
""")
        self.assertEqual([v for _i, v, _a in steps],
                         ["from", "speed", "place", "at", "at", "paste", "remove", "decon", "run",
                          "save"])
        self.assertEqual(steps[2][2], ["game/mine.fkp", (0.0, 0.0)])
        self.assertEqual(steps[3][2], [("+", 1800)])
        self.assertEqual(steps[4][2], [("=", 36000)])
        self.assertEqual(steps[5][2], ["game/smelt.fkp", (40.5, -2.0)])
        self.assertEqual(steps[6][2], [(0.0, 0.0, 10.0, 10.0)])
        self.assertEqual(steps[8][2], [3600])
        self.assertEqual(sim.play_lines(r"place game\mine.fkp @0,0")[0][2][0], r"game\mine.fkp")

    def test_a_paste_names_its_placement(self):
        # 3.7.1: `as NAME` names the paste engine's placement, so the next stage of one design
        # pasted under the same name moves what stands to it
        steps = sim.play_lines("paste out/base-s3.fkp @0,0 as base\nplace mine.fkp @2,3")
        self.assertEqual(steps[0][2], ["out/base-s3.fkp", (0.0, 0.0), "base"])
        self.assertEqual(steps[1][2], ["mine.fkp", (2.0, 3.0)])
        with self.assertRaises(sim.SimError) as cm:
            sim.play_lines("paste a.fkp @0,0 base")
        self.assertIn("as NAME", str(cm.exception))

    def test_a_paste_says_what_it_did_in_the_game(self):
        from fkcore.apply import ApplyReport
        rep = ApplyReport("nauvis", "player", False, (0, 0, 9, 9), pasted=12, decon=3,
                          upgraded=[("k", "assembling-machine-1", "assembling-machine-2")],
                          tick=3600)
        line = sim.Sim._said("base", 40, rep, False, None)
        self.assertEqual(line, "sim: paste base: 40 rows, 12 new ghosts, 1 upgraded, "
                               "3 ordered out (tick 3600)")
        again = ApplyReport("nauvis", "player", True, (0, 0, 9, 9), pasted=0)
        self.assertEqual(sim.Sim._said("mine", 8, again, True, "0"),
                         "sim: place mine: 8 rows, 0 new built")

    def test_refused(self):
        for text, why in (("jump 3", "one of"), ("speed", "takes 1"), ("place a.fkp 0,0", "@X,Y"),
                          ("remove 5,5,0,0", "X0,Y0,X1,Y1"), ("speed 2\nfrom start", "first")):
            with self.assertRaises(sim.SimError) as cm:
                sim.play_lines(text)
            self.assertIn(why, str(cm.exception))


class PasteOverTest(unittest.TestCase):
    """4.0.18: ``paste FILE @X,Y [as NAME] over`` pastes over what another placement has there."""

    def test_over_is_a_last_word(self):
        steps = sim.play_lines("paste a.fkp @1,2 as core over\npaste a.fkp @1,2 over\n"
                               "paste a.fkp @1,2 as core\npaste a.fkp @1,2")
        self.assertEqual([a[2:] for _i, _v, a in steps],
                         [["core", True], [None, True], ["core"], []])

    def test_another_word_is_refused(self):
        for line in ("paste a.fkp @1,2 as core under", "paste a.fkp @1,2 over as core"):
            with self.assertRaises(sim.SimError):
                sim.play_lines(line)

    def test_the_line_says_what_it_went_over(self):
        class Rep:
            pasted, upgraded, written, rotated, fresh, replaced = 5, [], [], [], [], []
            decon, refused, taken, tick, stock_lines = 3, [], [(1, 2), (3, 4)], 60, []
        line = sim.Sim._said("core", 9, Rep(), False, None)
        self.assertIn("2 pasted over what stood there", line)
        self.assertNotIn("held", line)


class TimeFormsTest(unittest.TestCase):
    def test_at_takes_ticks_and_times_with_units(self):
        # 4.0.13: ticks, or a time that carries its units
        steps = sim.play_lines("at 3600\nat +600\nat 3m20s\nat +3m\nat +1.5m\nrun 2m\nrun 90\n"
                               "at 1h5m\nrun 90s\nat 8h42m\nat +1h\nrun 45s\nat 0s")
        self.assertEqual([a[0] for _i, _v, a in steps],
                         [("=", 3600), ("+", 600), ("=", 12000), ("+", 10800), ("+", 5400),
                          7200, 90, ("=", 234000), 5400, ("=", 1879200), ("+", 216000), 2700,
                          ("=", 0)])
        self.assertEqual(sim.ticks_of("+3m"), ("+", 10800))
        self.assertEqual(sim.ticks_of("12000"), ("=", 12000))
        self.assertEqual(sim.ticks_of("90s"), ("=", 5400))

    def test_a_colon_time_is_refused_with_both_readings(self):
        # 4.0.13: two sessions wrote `at 3:20` and `at 1:30` meaning minutes:seconds and played
        # 3 h 20 min and 1 h 30 min of game time
        for text, line, rd in (("from start\nspeed 100\nat 3:20", 3, ("tick 720000", "write 3h20m",
                                                                       "tick 12000", "write 3m20s")),
                               ("at +1:30", 1, ("tick 324000", "write +1h30m", "tick 5400",
                                                "write +1m30s"))):
            with self.assertRaises(sim.SimError) as cm:
                sim.play_lines(text)
            msg = str(cm.exception)
            self.assertTrue(msg.startswith(f"line {line}: "), msg)
            self.assertIn("has two readings", msg)
            for bit in rd:
                self.assertIn(bit, msg)
            self.assertIn("write ticks (12000, +600) or a time with units", msg)
        self.assertEqual(str(self._err("at 3:20")),
                         "line 1: 3:20 has two readings: 3 h 20 min of game time (tick 720000, "
                         "write 3h20m) or 3 min 20 s (tick 12000, write 3m20s); a colon time is "
                         "not read, write ticks (12000, +600) or a time with units (3m20s, +3m, "
                         "1h5m, 90s)")
        with self.assertRaises(sim.SimError):
            sim.ticks_of("8:42")

    def _err(self, text):
        with self.assertRaises(sim.SimError) as cm:
            sim.play_lines(text)
        return cm.exception

    def test_other_bad_times(self):
        for bad in ("at 1:2:3", "at x", "run 3d", "at +m", "at 3s20m", "at h", "run -5", "at ",
                    "at 1.5"):
            if bad.strip() == "at":
                continue
            msg = str(self._err(bad))
            self.assertIn("ticks (12000, +600) or a time with units", msg, bad)

    def test_a_refused_play_runs_nothing(self):
        # the script is read whole before its first line acts
        calls = []

        class Nothing:
            def __getattr__(self, name):
                calls.append(name)
                raise AssertionError(name)
        with self.assertRaises(sim.SimError):
            sim.play(Nothing(), "from start\nspeed 100\nat 3:20\n", None)
        self.assertEqual(calls, [])

    def test_game_time(self):
        # 4.0.13: with its units, never a bare H:MM
        self.assertEqual(sim.hm(1879200), "8h42m")
        self.assertEqual(sim.hm(1879199), "8h41m59s")
        self.assertEqual(sim.hm(0), "0h00m")
        self.assertEqual(sim.hm(12000), "0h03m20s")
        self.assertEqual(sim.hm(36000 * 6 * 10 + 3600), "10h01m")


class EndLineTest(unittest.TestCase):
    """4.0.13: before it acts, a play says where its script ends, and the wall time it takes at
    the ticks per second measured before."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-end-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.s = sim.Sim(self.run, exe="none")
        os.makedirs(self.s.root)

    def test_the_end(self):
        steps = sim.play_lines("speed 100\nat 12000\nat +3m\nrun 600\npaste a.fkp @0,0")
        self.assertEqual(sim.plan_end(steps, 1000), (23400, [(11000, 100.0), (10800, 100.0),
                                                           (600, 100.0)]))
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_end(sim.play_lines("at 7200\nat 3600"), 0)
        self.assertIn("line 2: tick 3600 (0h01m) is past: the lines before it reach tick 7200", 
                      str(cm.exception))

    def test_no_rate_yet(self):
        steps = sim.play_lines("speed 100\nat 1h")
        line = sim.end_line(self.s, steps, 0, 1)
        self.assertEqual(line, "play: the script ends at tick 216000 (1h00m), 216000 ticks "
                               "(1h00m of game time) from tick 0; no wall-time estimate: no ticks "
                               "per second measured yet at speed 100 (a play measures one as it "
                               "runs)")

    def test_a_measured_rate(self):
        sim.record_rate(self.s, 100, 36000, 30.0)          # 1200 ticks a second
        sim.record_rate(self.s, 100, 600, 30.0)            # under a game minute: not kept
        self.assertEqual(sim.rates(self.s)["100"]["tps"], 1200.0)
        line = sim.end_line(self.s, sim.play_lines("speed 100\nat 1h"), 0, 1)
        self.assertTrue(line.endswith("; its ticks take about 3 min 00 s of wall time at the "
                                      "ticks per second measured before (loads and pastes "
                                      "besides)"), line)
        self.assertIn("no line moves time", sim.end_line(self.s, sim.play_lines("speed 5"), 0, 1))

    def test_play_prints_it_first(self):
        got = sim.play(FakeSim(self.run), "from tl-x\nat +2m\n", None, self.run)
        self.assertTrue(got[0].startswith("sim: running from save state tl-x"), got[0])
        self.assertTrue(got[1].startswith("play: the script ends at tick 1886400 (8h44m), 7200 "
                                          "ticks (0h02m of game time) from tick 1879200"), got[1])

class MinuteLineTest(unittest.TestCase):
    def test_the_line_from_a_probe(self):
        last = {"tick": 1879200 - 3600, "made": {"iron-plate": 1000, "copper-plate": 62,
                                                  "low-density-structure": 10}}
        p = {"tick": 1879200, "made": {"iron-plate": 1452, "copper-plate": 200,
                                       "low-density-structure": 10, "automation-science-pack": 7},
             "ghosts": 1, "gh": {"passive-provider-chest": 1}, "cbots": [0, 50],
             "lbots": [3, 50], "research": "low-density-structure", "progress": 0.514,
             "techs": 51, "stock": {}, "built": {}}
        self.assertEqual(sim.minute_line(p, last),
                         "8h42m tick 1879200 made[fe=452 cu=138 red=7] ghosts=1(passive-provider-chest=1) "
                         "cbots=0/50 lbots=3/50 research=low-density-structure 51% techs=51")
        # ghosts: the five most, the short names; nothing researching
        p2 = dict(p, ghosts=40, gh={"transport-belt": 20, "inserter": 9, "medium-electric-pole": 5,
                                    "assembling-machine-2": 3, "pipe": 2, "lab": 1},
                  research="", progress=0)
        line = sim.minute_line(p2, p)
        self.assertTrue(line.startswith("8h42m tick 1879200 made[] ghosts=40(belt=20 inserter=9 mpole=5 "
                                        "asm2=3 pipe=2) "), line)
        self.assertTrue(line.endswith("research= 0% techs=51"), line)

    def test_the_probe_is_safe_lua(self):
        link.assert_safe("/sc " + sim.LUA_PROBE)
        self.assertNotIn("script.on_", sim.LUA_PROBE)
        self.assertIn("prototypes.item[n]", sim.LUA_PROBE)      # a pack without an item reads on


class KeysTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fksim-keys-")
        with open(os.path.join(self.dir, "s1.bp"), "w") as fh:
            fh.write("one")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, True)

    SCRIPT = "from tl-x\nspeed 1000\nat +3m\npaste s1.bp @0,0 as base\nat +2m\nrun 600\n"

    def test_every_at_and_run_line_has_a_key(self):
        keys = sim.play_keys(self.SCRIPT, self.dir)
        self.assertEqual(sorted(keys), [3, 5, 6])
        self.assertTrue(all(k.startswith("play-") and len(k) == 17 for k in keys.values()))
        self.assertEqual(len(set(keys.values())), 3)
        # comments and spacing are not the plan
        same = sim.play_keys("# a plan\nfrom   tl-x\nspeed 1000  # fast\n\nat +3m\n"
                             "paste s1.bp @0,0 as base\nat +2m\nrun 600\n", self.dir)
        self.assertEqual(list(same.values()), list(keys.values()))

    def test_an_edited_line_keeps_the_keys_before_it(self):
        keys = sim.play_keys(self.SCRIPT, self.dir)
        edited = sim.play_keys(self.SCRIPT.replace("at +2m", "at +4m"), self.dir)
        self.assertEqual(edited[3], keys[3])
        self.assertNotEqual(edited[5], keys[5])
        self.assertNotEqual(edited[6], keys[6])

    def test_a_pasted_files_content_is_in_the_key(self):
        keys = sim.play_keys(self.SCRIPT, self.dir)
        with open(os.path.join(self.dir, "s1.bp"), "w") as fh:
            fh.write("two")
        again = sim.play_keys(self.SCRIPT, self.dir)
        self.assertEqual(again[3], keys[3])               # before the paste: still good
        self.assertNotEqual(again[5], keys[5])            # from the paste on: stale
        self.assertNotEqual(again[6], keys[6])
        os.remove(os.path.join(self.dir, "s1.bp"))
        gone = sim.play_keys(self.SCRIPT, self.dir)
        self.assertNotEqual(gone[5], again[5])

    def test_a_game_commands_file_is_in_the_key(self):
        game = os.path.join(self.dir, "game")
        os.makedirs(game)
        with open(os.path.join(game, "x.lua"), "w") as fh:
            fh.write("rcon.print(1)")
        text = "from start\ngame lua --file x.lua\nat +1m\n"
        a = sim.play_keys(text, self.dir, game)
        with open(os.path.join(game, "x.lua"), "w") as fh:
            fh.write("rcon.print(2)")
        self.assertNotEqual(sim.play_keys(text, self.dir, game)[3], a[3])


class FakeSim(sim.Sim):
    """The planner without a server: a tick, saves as files, a probe of canned numbers, and a
    paste that writes the paste engine's own record (what 3.7.1's engine keeps in sim\\out)."""

    def __init__(self, run):
        super().__init__(run, exe="none")
        os.makedirs(self.saves, exist_ok=True)
        self.t, self.up, self.calls = 0, False, []
        with open(self.save_path("tl-x"), "w") as fh:
            fh.write("1879200")

    def state(self):
        return {"save": "x"} if self.up else None

    def start(self, name="start", spectate=False):
        with open(self.save_path(name)) as fh:
            self.t = int(fh.read())
        self.up = True
        self.calls.append(("load", name))
        return f"sim: running from save state {name}, paused at tick {self.t}" + \
            self.restore_records(name)

    def load(self, name):
        return self.start(name)

    def tick(self):
        return self.t

    def speed(self, x):
        self.calls.append(("speed", x))
        return f"sim: speed {x}"

    def run(self, ticks=None, until=None, wait_s=None):
        n = ticks if ticks is not None else until - self.t
        self.t += n
        self.calls.append(("run", n))
        return self.t, f"sim: ran {n} ticks to tick {self.t} in 0.1 s"

    def save(self, name, records=False):
        with open(self.save_path(name), "w") as fh:
            fh.write(str(self.t))
        if records:
            self.keep_records(name)
        self.calls.append(("save", name))
        return f"sim: saved state {name} at tick {self.t}"

    def lua(self, text, timeout=30.0):
        import json
        m = self.t // 3600
        return json.dumps({"tick": self.t, "made": {"iron-plate": m * 100, "copper-plate": m * 7},
                           "stock": [], "ghosts": 0, "gh": [], "cbots": [0, 50],
                           "lbots": [0, 50], "built": [], "techs": 51,
                           "research": "low-density-structure", "progress": 0.5})

    def paste(self, path, at, cat, name=None):
        with open(path) as fh:
            body = fh.read()
        d = os.path.join(self.root, "out", "own")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "nauvis.json"), "w") as fh:
            fh.write(f"own after {body}")
        self.calls.append(("paste", body))
        return f"sim: paste {name}: {body}"


class HandsTest(unittest.TestCase):
    """4.0.8: a play that pastes a build's layout writes the force's hand sizes at that tick into
    the build's out\\force.json, where its next build reads them (Rory 11-14: hand size in the
    inserter throughput review; a plan build has no game link, so it counted every hand at 1)."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-hands-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.game = os.path.join(self.run, "plan", "s3", "game")
        os.makedirs(os.path.join(self.game, "out"))
        with open(os.path.join(self.game, "base.fkp"), "w") as fh:
            fh.write("fkp 1 factory base")

    def sim(self, hands=(3, 4)):
        s = FakeSim(self.run)
        s.hands = lambda: hands
        return s

    def force(self):
        import json
        with open(os.path.join(self.game, "out", "force.json")) as fh:
            return json.load(fh)

    def test_a_paste_of_a_builds_layout_writes_its_hands(self):
        got = sim.play(self.sim(), "from tl-x\nat +1m\npaste s3/game/base.fkp @0,0\n", None,
                       os.path.join(self.run, "plan"))
        self.assertEqual(self.force(), {"force": "player", "hand": 3, "bulk_hand": 4,
                                        "tick": 1879200 + 3600, "from": "fk sim play"})
        self.assertIn("hands 3, bulk 4 at 8h43m written to its build's out\\force.json", got[-1])

    def test_the_same_hands_again_write_nothing(self):
        text = "from tl-x\npaste s3/game/base.fkp @0,0\nat +1m\npaste s3/game/base.fkp @0,0\n"
        got = sim.play(self.sim(), text, None, os.path.join(self.run, "plan"))
        self.assertEqual(sum("written to its build's" in ln for ln in got), 1)

    def test_a_file_with_no_build_beside_it_is_left_alone(self):
        piece = os.path.join(self.run, "plan", "piece.fkp")
        with open(piece, "w") as fh:
            fh.write("fkp 1 factory piece")
        got = sim.play(self.sim(), "from tl-x\npaste piece.fkp @0,0\n", None,
                       os.path.join(self.run, "plan"))
        self.assertNotIn("written", got[-1])
        self.assertFalse(os.path.exists(os.path.join(self.game, "out", "force.json")))

    def test_the_build_reads_them(self):
        from fkcore import flow
        sim.play(self.sim(), "from tl-x\npaste s3/game/base.fkp @0,0\n", None,
                 os.path.join(self.run, "plan"))
        ctx = flow.Ctx(root=self.game, script="", cat=None, out=os.path.join(self.game, "out"))
        hand, bulk, note = flow._force_hands(ctx)
        self.assertEqual((hand, bulk), (3, 4))
        self.assertIn("in the plan's sim at tick 1879200", note)


class GameDirTest(unittest.TestCase):
    """4.0.9: a game command runs in the game folder `fk sim GAME` was given. The timeline drives
    its sim as `fk sim design play` with no game\\ beside sim\\, and `game research ...` ran with
    no folder at all: `no .surface file in .`."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-game-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.design = os.path.join(self.run, "design")
        os.makedirs(self.design)

    def test_the_given_folder(self):
        s = sim.Sim(self.run, exe="none", game=self.design)
        self.assertEqual(sim._game_dir(s), self.design)

    def test_the_sibling_game_folder_without_one(self):
        os.makedirs(os.path.join(self.run, "game"))
        self.assertEqual(sim._game_dir(sim.Sim(self.run, exe="none")),
                         os.path.join(self.run, "game"))
        self.assertIsNone(sim._game_dir(sim.Sim(os.path.join(self.run, "design"), exe="none")))

    def test_a_game_command_runs_there(self):
        from unittest import mock
        s = sim.Sim(self.run, exe="none", game=self.design)
        s.env = lambda: {}
        seen = {}

        def fake(cmd, cwd=None, **_kw):
            seen["cmd"], seen["cwd"] = cmd, cwd
            return mock.Mock(stdout="research: queued inserter-capacity-bonus-1", stderr="")
        with mock.patch.object(sim.subprocess, "run", fake):
            got = sim.game_command(s, ["research", "inserter-capacity-bonus-1"])
        self.assertEqual(seen["cwd"], self.design)
        self.assertEqual(seen["cmd"][-3:], ["research", ".", "inserter-capacity-bonus-1"])
        self.assertEqual(got, "game research: research: queued inserter-capacity-bonus-1")


class CheckpointTest(unittest.TestCase):
    SCRIPT = "from tl-x\nspeed 1000\nat +3m\npaste s1.bp @0,0 as base\nat +2m\n"

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-play-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.plan = os.path.join(self.run, "plan")
        os.makedirs(self.plan)
        self.stage("one")

    def stage(self, body):
        with open(os.path.join(self.plan, "s1.bp"), "w") as fh:
            fh.write(body)

    def own(self, s):
        p = os.path.join(s.root, "out", "own", "nauvis.json")
        if not os.path.exists(p):
            return None
        with open(p) as fh:
            return fh.read()

    def test_a_rerun_resumes_from_the_newest_good_checkpoint(self):
        s = FakeSim(self.run)
        first = sim.play(s, self.SCRIPT, None, self.plan)
        minutes = [ln for ln in first if ln[:1].isdigit()]
        self.assertEqual(minutes[0], "8h43m tick 1882800 made[fe=100 cu=7] ghosts=0() cbots=0/50 lbots=0/50 "
                                     "research=low-density-structure 50% techs=51")
        self.assertEqual([ln[:5] for ln in minutes], ["8h43m", "8h44m", "8h45m", "8h46m", "8h47m"])
        keys = sim.play_keys(self.SCRIPT, self.plan)
        self.assertIn(f"checkpoint {keys[3]}", "\n".join(first))
        self.assertTrue(first[-1].startswith("[  5]     8h45m tick  1890000  sim: ran 7200 ticks"))
        for k in keys.values():
            self.assertTrue(os.path.exists(s.save_path(k)))
            self.assertTrue(os.path.exists(s.records_path(k)))
        # the same script again: from line 5's checkpoint, nothing run, the same lines printed
        s2 = FakeSim(self.run)
        s2.up = True
        s2.lua = None                                    # no probe: nothing runs
        again = sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls, [("load", keys[5]), ("speed", "1000")])
        self.assertTrue(again[0].startswith(f"play: resumed from line 5's checkpoint {keys[5]} "
                                            "(tick 1897200)"))
        self.assertEqual([ln for ln in again if not ln.startswith("play:")],
                         [ln for ln in first if not ln.startswith("play:")])
        self.assertTrue(again[-1].startswith("play: the script ends at tick 1897200 (8h47m), 0 "
                                             "ticks"), again[-1])
        self.assertEqual(self.own(s2), "own after one")

    def test_an_edited_stage_file_replays_from_its_paste(self):
        s = FakeSim(self.run)
        sim.play(s, self.SCRIPT, None, self.plan)
        keys = sim.play_keys(self.SCRIPT, self.plan)
        # a later paste made the record something else: the checkpoint puts back its own
        with open(os.path.join(s.root, "out", "own", "nauvis.json"), "w") as fh:
            fh.write("somebody else's")
        with open(os.path.join(s.root, "out", "own", "lab.json"), "w") as fh:
            fh.write("{}")
        self.stage("two")
        s2 = FakeSim(self.run)
        s2.up = True
        got = sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls[0], ("load", keys[3]))
        self.assertIn(("paste", "two"), s2.calls)
        self.assertEqual([c for c in s2.calls if c[0] == "run"], [("run", 3600), ("run", 3600)])
        self.assertTrue(got[0].startswith(f"play: resumed from line 3's checkpoint {keys[3]}"))
        # line 3 came before any paste: its records are none, and none are put back
        self.assertIn("its paste records put back (0 files)", got[0])
        self.assertFalse(os.path.exists(os.path.join(s.root, "out", "own", "lab.json")))
        self.assertEqual(self.own(s2), "own after two")
        self.assertEqual(sum(1 for ln in got if ln[:1].isdigit()), 5)   # 3 kept + 2 played

    def test_fresh_and_no_from(self):
        s = FakeSim(self.run)
        sim.play(s, self.SCRIPT, None, self.plan)
        s2 = FakeSim(self.run)
        sim.play(s2, self.SCRIPT, None, self.plan, fresh=True)
        self.assertEqual(s2.calls[0], ("load", "tl-x"))
        # without a from line the script plays on the game as it stands: no checkpoints
        s3 = FakeSim(self.run)
        s3.up, s3.t = True, 3600
        got = sim.play(s3, "at +1m\n", None, self.plan)
        self.assertIn("no checkpoints", got[0])
        self.assertFalse([c for c in s3.calls if c[0] == "save"])

    def test_a_checkpoint_without_its_records_is_not_resumed(self):
        s = FakeSim(self.run)
        sim.play(s, self.SCRIPT, None, self.plan)
        keys = sim.play_keys(self.SCRIPT, self.plan)
        os.remove(s.records_path(keys[5]))
        s2 = FakeSim(self.run)
        s2.up = True
        sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls[0], ("load", keys[3]))

    def test_records_round_trip(self):
        s = FakeSim(self.run)
        for kind, body in (("own", "a\r\nb"), ("placements", "{\"p\": 1}\n")):
            d = os.path.join(s.root, "out", kind)
            os.makedirs(d)
            with open(os.path.join(d, "nauvis.json"), "w", newline="") as fh:
                fh.write(body)
        s.keep_records("k")
        kept = s.records()
        with open(os.path.join(s.root, "out", "own", "nauvis.json"), "w") as fh:
            fh.write("changed")
        self.assertIn("2 files", s.restore_records("k"))
        self.assertEqual(s.records(), kept)
        self.assertEqual(s.restore_records("no-such"), "")


class SimFilesTest(unittest.TestCase):
    def test_the_planner_lives_in_the_runs_sim_folder(self):
        run = tempfile.mkdtemp(prefix="fksim-")
        s = sim.Sim(run)
        self.assertEqual(s.root, os.path.join(run, "sim"))
        self.assertEqual(s.save_path("start"), os.path.join(run, "sim", "write", "saves",
                                                            "start.zip"))
        self.assertIsNone(s.state())
        self.assertEqual(s.names(), [])
        with self.assertRaises(sim.SimError) as cm:
            s.start("start")
        self.assertIn("fk sim fetch", str(cm.exception))
        with self.assertRaises(sim.SimError):
            s.save("two words")

    def test_a_packs_mods(self):
        # 3.0: a Sea Block run's planner loads Sea Block's mods, not this Factorio's defaults
        import json
        import shutil
        from unittest import mock
        run, src = tempfile.mkdtemp(prefix="fksim-"), tempfile.mkdtemp(prefix="fksim-mods-")
        self.addCleanup(shutil.rmtree, run, True)
        self.addCleanup(shutil.rmtree, src, True)
        with mock.patch.dict(os.environ, {"FK_PACK": "seablock", "FK_SIM_MODS": src}):
            with self.assertRaises(sim.SimError) as cm:
                sim.Sim(run)._mods()
            self.assertIn("no CircuitProcessing 2.0.0", str(cm.exception))
            with open(os.path.join(os.path.dirname(sim.__file__), "data", "packs", "seablock",
                                   "catalog.json"), encoding="utf-8") as fh:
                want = [m.rsplit(" ", 1) for m in json.load(fh)["mods"]]
            for n, ver in want:
                if n not in sim.BUILT_IN:
                    os.makedirs(os.path.join(src, f"{n}_{ver}"))
                    with open(os.path.join(src, f"{n}_{ver}", "info.json"), "w") as fh:
                        fh.write("{}")
            notes = sim.Sim(run)._mods()
        self.assertEqual(notes, ["pack seablock, 27 mods"])
        mods = os.path.join(run, "sim", "write", "mods")
        with open(os.path.join(mods, "mod-list.json"), encoding="utf-8") as fh:
            on = {m["name"]: m["enabled"] for m in json.load(fh)["mods"]}
        self.assertTrue(on["base"] and on["SeaBlock"] and on["angelsrefining"])
        self.assertFalse(on["space-age"] or on["quality"] or on["elevated-rails"])
        self.assertTrue(os.path.exists(os.path.join(mods, "SeaBlock_0.6.0", "info.json")))
        # 11-02: the live game's versions (fk sim fetch's live-mods.json) and its mod settings win
        # over the catalog's (a 0.2.1 sim against a 0.4.0 game ran its robots flat)
        for v in ("0.2.1", "0.4.0"):
            os.makedirs(os.path.join(src, f"fk-early-bots_{v}"), exist_ok=True)
        with open(os.path.join(run, "sim", "live-mods.json"), "w", encoding="utf-8") as fh:
            json.dump({"mods": ["fk-early-bots_0.4.0", "SeaBlock_0.6.0"]}, fh)
        with open(os.path.join(run, "sim", "mod-settings.dat"), "wb") as fh:
            fh.write(b"\x01")
        with mock.patch.dict(os.environ, {"FK_PACK": "seablock", "FK_SIM_MODS": src}):
            notes = sim.Sim(run)._mods()
        self.assertTrue(os.path.exists(os.path.join(mods, "fk-early-bots_0.4.0")))
        self.assertFalse(os.path.exists(os.path.join(mods, "fk-early-bots_0.2.1")))
        self.assertTrue(os.path.exists(os.path.join(mods, "mod-settings.dat")))
        self.assertIn("the live game's mod settings", notes)
        self.assertEqual(sim._mod_version("fk-early-bots_0.10.0.zip"), (0, 10, 0))
        with mock.patch.dict(os.environ, {"FK_PACK": ""}):
            self.assertEqual(sim.Sim(run)._mods(), [])          # the base game: Factorio's own
        self.assertFalse(os.path.exists(mods))
        self.assertTrue(os.path.exists(os.path.join(src, "SeaBlock_0.6.0", "info.json")))

    def test_the_lua_is_safe(self):
        for text in (sim._lua_fill((0, 0, 10, 10)), sim._lua_clear_marked((0, 0, 10, 10)),
                     sim._lua_tiles((0, 0, 10, 10))):
            link.assert_safe("/sc " + text)
            self.assertNotIn("script.on_", text)            # nothing registered, ever


if __name__ == "__main__":
    unittest.main()


class RelabelTest(unittest.TestCase):
    """4.0.13: a checkpoint written before 4.0.13 kept its lines with a bare H:MM; a rerun prints
    them in today's form, from their tick."""

    def test_old_lines(self):
        self.assertEqual(sim._relabel("0:05 made[fe=1] ghosts=0() cbots=0/50"),
                         "0h05m tick 18000 made[fe=1] ghosts=0() cbots=0/50")
        self.assertEqual(sim._relabel("[  4]   0:01 tick     5400  sim: paste f: 58 rows"),
                         "[  4]  0h01m30s tick     5400  sim: paste f: 58 rows")
        self.assertEqual(sim._relabel("1:30 probe: no answer"), "1h30m tick 324000 probe: no answer")
        for new in ("0h05m tick 18000 made[]", "[  4]     0h01m tick     3600  sim: x",
                    "play: resumed", "sim: running from save state start"):
            self.assertEqual(sim._relabel(new), new)

    def test_a_checkpoint_reads_relabelled(self):
        import json
        import shutil
        run = tempfile.mkdtemp(prefix="fksim-relabel-")
        self.addCleanup(shutil.rmtree, run, True)
        s = FakeSim(run)
        s.keep_records("play-old")
        with open(s.save_path("play-old"), "w") as fh:
            fh.write("7200")
        with open(sim._lines_path(s, "play-old"), "w") as fh:
            json.dump({"line": 3, "tick": 7200, "lines": ["0:02 made[] ghosts=0()"]}, fh)
        self.assertEqual(sim.checkpoint(s, "play-old")["lines"], ["0h02m tick 7200 made[] ghosts=0()"])


class PlaybackStateTest(unittest.TestCase):
    """4.0.13: a play runs in a runner of its own; play.json says where it is, read prints the
    lines since the last read, a dead runner never looks alive. Without a server: the runner side
    runs here on FakeSim, and the record is written by hand where a process would write it."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-pb-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.plan = os.path.join(self.run, "plan")
        os.makedirs(self.plan)
        self.script = os.path.join(self.plan, "p.sim")
        with open(self.script, "w") as fh:
            fh.write("from tl-x\nspeed 100\nat +3m\nat +2m\n")
        self.s = FakeSim(self.run)
        self.pb = sim.Playback(self.s)

    def record(self, **kw):
        info = {"status": "starting", "kind": "play", "script": self.script,
                "log": self.script[:-4] + ".log", "jsonl": self.script[:-4] + ".jsonl",
                "log_start": 0, "spawned": 1000.0, "pid": None, "tick": None, "end": None}
        info.update(kw)
        self.pb.write(info)
        return info

    def lines(self, **kw):
        out = []
        word = self.pb.follow(out.append, wait=0, **kw)
        return word, out

    def test_none(self):
        self.assertEqual(self.lines(), ("none", ["play: none has run in this planner"]))
        self.assertIsNone(self.pb.running())

    def test_the_runner_plays_and_reads_go_on_from_the_last(self):
        self.record(pid=os.getpid())
        self.assertEqual(sim.run_detached(self.s, self.script, None), 0)
        info = self.pb.info()
        self.assertEqual((info["status"], info["tick"], info["end"], info["pid"]),
                         ("done", 1879200 + 18000, 1879200 + 18000, os.getpid()))
        word, out = self.lines()
        self.assertEqual(word, "done")
        self.assertTrue(out[0].startswith("== p.sim "), out[0])
        self.assertTrue(out[1].startswith("sim: running from save state tl-x"))
        self.assertTrue(out[2].startswith("play: the script ends at tick 1897200 (8h47m)"), out[2])
        self.assertEqual(sum(1 for ln in out if ln[:1].isdigit()), 5)          # 5 minute lines
        self.assertTrue(out[-1].startswith("play: finished p.sim at tick 1897200 (8h47m)"), out[-1])
        # a second read: nothing new, the status line only
        self.assertEqual(self.lines()[1], [out[-1]])
        # --all: every line again
        self.assertEqual(self.lines(every=True)[1], out)
        with open(self.script[:-4] + ".jsonl") as fh:
            self.assertEqual(len(fh.read().splitlines()), 5)

    def test_a_part_read_and_the_rest(self):
        info = self.record(pid=os.getpid(), status="playing", tick=3600, end=36000,
                           began=__import__("time").time())
        with open(info["log"], "w") as fh:
            fh.write("one\ntwo\nthr")                   # a line being written is held back
        word, out = self.lines()
        self.assertEqual(word, "playing")
        self.assertEqual(out[:2], ["one", "two"])
        self.assertTrue(out[2].startswith("play: still playing p.sim at tick 3600 (0h01m) of "
                                          "36000 (0h10m), "), out[2])
        self.assertIn("fk sim read prints the lines since, fk sim stop ends it", out[2])
        with open(info["log"], "a") as fh:
            fh.write("ee\nfour\n")
        self.assertEqual(self.lines()[1][:2], ["three", "four"])
        with self.assertRaises(sim.SimError) as cm:
            self.pb.refuse_if_running("a play")
        self.assertIn("a play waits: a play is running (p.sim at tick 3600 (0h01m) of 36000",
                      str(cm.exception))

    def test_a_dead_runner_says_so(self):
        info = self.record(pid=99999999, status="playing", tick=7200, end=36000,
                           beat=__import__("time").time() - 5)
        with open(info["log"], "w") as fh:
            fh.write("0h02m tick 7200 made[]\n")
        with open(self.pb.runner_log, "w") as fh:
            fh.write("Traceback (most recent call last):\nKeyError: 'x'\n")
        self.assertIsNone(self.pb.running())
        word, out = self.lines()
        self.assertEqual(word, "dead")
        self.assertEqual(out[0], "0h02m tick 7200 made[]")
        self.assertTrue(out[1].startswith("play: NOT RUNNING: the runner of p.sim is gone (pid "
                                          "99999999), last at tick 7200 (0h02m), "), out[1])
        self.assertIn(" s ago; the last lines it wrote are in p.log", out[1])
        self.assertIn("KeyError: 'x'", out[1])
        # a runner that never wrote its pid is dead after SPAWN_S
        self.record(pid=None, spawned=__import__("time").time() - sim.SPAWN_S - 1)
        self.assertEqual(self.pb.health()[0], "dead")
        self.record(pid=None, spawned=__import__("time").time())
        self.assertEqual(self.pb.health()[0], "starting")

    def test_a_runner_that_ends_as_it_is_looked_at_finished(self):
        # 4.0.14: health read "playing", the runner wrote "done" and exited, then the pid check
        # found it gone: that read "NOT RUNNING ... is gone"; the record read again says finished
        import time
        from unittest import mock
        info = self.record(pid=424242, status="playing", tick=17000, end=18000,
                           began=time.time() - 30, beat=time.time())
        with open(info["log"], "w") as fh:
            fh.write("0h05m tick 18000 made[]\n")

        def ends_now(pid):
            self.pb.write(dict(info, status="done", tick=18000, ended=time.time()))
            return False
        with mock.patch.object(sim, "_alive", ends_now):
            word, out = self.lines(to_end=True)
        self.assertEqual(word, "done")
        self.assertEqual(out[0], "0h05m tick 18000 made[]")
        self.assertTrue(out[-1].startswith("play: finished p.sim at tick 18000 (0h05m) in "),
                        out[-1])
        # status and read afterwards say the same, the runner long gone
        with mock.patch.object(sim, "_alive", lambda pid: False):
            self.assertTrue(self.pb.status_line().startswith("play: finished p.sim at tick 18000"))
            self.assertEqual(self.lines(), ("done", [out[-1]]))
            # a runner gone with its record still playing is the dead one
            self.pb.write(dict(info, status="playing"))
            self.assertIn("NOT RUNNING", self.pb.status_line())

    def test_a_stall_is_named(self):
        import time
        self.record(pid=os.getpid(), status="playing", tick=7200, end=36000,
                    beat=time.time() - 300, began=time.time() - 400)
        line = self.pb.status_line()
        self.assertRegex(line, r"; no tick has moved for 30\d s; the planner's server is not "
                               "running;")
        self.s.up = True
        self.assertNotIn("server is not running", self.pb.status_line())

    def test_stop_asks_the_runner(self):
        # the runner ends at the next check once play.stop is there
        self.record(pid=os.getpid())
        n = [0]

        def halt():
            n[0] += 1
            return n[0] > 3
        self.s.halt = None
        with open(self.pb.stop_path, "w") as fh:
            fh.write("now")
        self.assertEqual(sim.run_detached(self.s, self.script, None), 0)
        info = self.pb.info()
        self.assertEqual(info["status"], "stopped")
        self.assertFalse(os.path.exists(self.pb.stop_path))
        word, out = self.lines()
        self.assertEqual(word, "stopped")
        # asked before its first line: it stops before the from line loads anything
        self.assertIn("play: stopped at tick 0 (0h00m) by fk sim stop", out)
        self.assertEqual(self.s.calls, [])
        self.assertEqual(out[-1], "play: stopped p.sim at tick 0 (0h00m) (fk sim stop)")
        self.s.up = True
        self.assertTrue(self.pb.status_line().endswith("(fk sim stop); the planner stays up, "
                                                       "paused there (fk sim stop again stops "
                                                       "it)"))
        # no checkpoint for a line that did not end
        self.assertFalse([n for n in self.s.names() if n.startswith("play-")])

    def test_a_failed_play(self):
        with open(self.script, "w") as fh:
            fh.write("from tl-x\nat 100\n")            # before the save's tick
        self.record(pid=os.getpid())
        self.assertEqual(sim.run_detached(self.s, self.script, None), 2)
        word, out = self.lines()
        self.assertEqual(word, "failed")
        self.assertIn("line 2: tick 100 (0h00m01s) is past", out[-1])
        self.assertEqual([c for c in self.s.calls if c[0] == "run"], [])   # nothing ran

    def test_the_runner_is_windowless_and_apart(self):
        from unittest import mock
        seen = {}

        def fake(args, **kw):
            seen["args"], seen["kw"] = args, kw
            return mock.Mock(pid=4242, poll=lambda: None)
        with mock.patch.object(sim.subprocess, "Popen", fake):
            self.pb.start(self.script, os.path.join(self.run, "game"), fresh=True)
        self.assertEqual(seen["args"][1:5], ["-m", "fkcore", "sim", os.path.join(self.run, "game")])
        self.assertEqual(seen["args"][5:], ["_runner", self.script, "play", "--fresh"])
        if os.name == "nt":
            f = seen["kw"]["creationflags"]
            self.assertTrue(f & sim.subprocess.DETACHED_PROCESS)
            self.assertTrue(f & sim.subprocess.CREATE_NO_WINDOW)
        self.assertEqual(self.pb.info()["status"], "starting")
        self.assertEqual(self.pb.health()[0], "starting")
        with self.assertRaises(sim.SimError):
            self.pb.start(self.script, os.path.join(self.run, "game"))

    def test_stop_kills_a_runner_that_does_not_end(self):
        from unittest import mock
        info = self.record(pid=4242, status="playing", tick=7200, end=36000)
        with open(info["log"], "w") as fh:
            fh.write("0h02m tick 7200 made[]\n")
        killed = []
        self.s.lua = lambda text, timeout=30.0: "7300"
        with mock.patch.object(sim, "_alive", lambda pid: pid == 4242 and not killed), \
                mock.patch.object(sim, "_kill", killed.append):
            out = []
            self.assertTrue(self.pb.stop(out.append, wait=0.3))
        self.assertEqual(killed, [4242])
        got = self.pb.info()
        self.assertEqual((got["status"], got["tick"], got["error"]),
                         ("stopped", 7300, "killed after 0 s"))
        self.assertEqual(out[0], "0h02m tick 7200 made[]")           # the lines are kept
        self.assertTrue(out[-1].startswith("play: stopped p.sim at tick 7300"), out[-1])
        self.assertFalse(self.pb.stop(out.append))                    # nothing runs now
