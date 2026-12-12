"""2.0.61: the speedrun planner (fkcore.sim). Offline: the playback script and the Lua; the game side
was checked on the laptop's own server with a real save (two runs of the same minute and two plays
of the same script from the same state gave the same game, plate for plate)."""
import os
import tempfile
import unittest

from fkcore import script as scriptmod
from fkcore import link, sim


def played(calls):
    """A fake planner's calls less the play's own checkpoint saves."""
    return [c for c in calls if not (c[0] == "save" and str(c[1]).startswith("play-"))]


def acts(text):
    """The actions of a plan's statements, in order: [(verb, args)]."""
    return [a for s in sim.plan_parse(text)["stmts"] for a in s["acts"]]


class PlaybackTest(unittest.TestCase):
    def test_a_plan_reads_its_statements(self):
        plan = sim.plan_parse("""
# a plan
from start
end 10h
speed 100
place game/mine.fkp @0,0
[ at +1800
  paste game/smelt.fkp @40.5,-2
  remove 0,0,9,9, decon -5,-5,4,4 ]
save after-smelt   # a comment
""")
        self.assertEqual((plan["from"], plan["end"]), ("start", ("=", 2160000)))
        self.assertEqual([(s["path"], s["kind"]) for s in plan["stmts"]],
                         [("1", "act"), ("2", "act"), ("3.1", "at"), ("3.2", "act"),
                          ("3.3", "act"), ("3.4", "act"), ("4", "act")])
        a = [s["acts"][0] for s in plan["stmts"] if s["acts"]]
        self.assertEqual(a[1], ("place", ["game/mine.fkp", (0.0, 0.0)]))
        self.assertEqual(plan["stmts"][2]["at"], ("+", 1800))
        self.assertEqual(a[2], ("paste", ["game/smelt.fkp", (40.5, -2.0)]))
        self.assertEqual(a[3], ("remove", [(0.0, 0.0, 10.0, 10.0)]))
        self.assertEqual(a[5], ("save", ["after-smelt"]))
        self.assertEqual(acts(r"place game\mine.fkp @0,0")[0][1][0], r"game\mine.fkp")

    def test_a_paste_names_its_placement(self):
        # 3.7.1: `as NAME` names the paste engine's placement, so the next stage of one design
        # pasted under the same name moves what stands to it
        got = acts("paste out/base-s3.fkp @0,0 as base\nplace mine.fkp @2,3")
        self.assertEqual(got[0][1], ["out/base-s3.fkp", (0.0, 0.0), "base"])
        self.assertEqual(got[1][1], ["mine.fkp", (2.0, 3.0)])
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_parse("paste a.fkp @0,0 base")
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
        for text, why in (("jump 3", "a plan is"), ("speed", "takes 1"),
                          ("place a.fkp 0,0", "@X,Y"), ("remove 5,5,0,0", "X0,Y0,X1,Y1"),
                          ("speed 2\nfrom start", "first"), ("end 1h\nend 2h", "one end"),
                          ("[ end 1h ]", "top of the plan")):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(text)
            self.assertIn(why, str(cm.exception), text)


class PlanTest(unittest.TestCase):
    """12-12 (Rory: "the only staged execution is what is explicitly written"): every statement
    starts when the play does, as a trigger; [ ] runs its items one after another, ( ) together;
    commas are newlines; a wait that holds nothing is refused; with no end line the play ends
    once every statement is done."""

    BASE = 1879200

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-plan-")
        self.addCleanup(shutil.rmtree, self.run, True)
        for n in ("a", "b"):
            with open(os.path.join(self.run, f"{n}.bp"), "w") as fh:
                fh.write(n)

    def sim(self):
        base = self.BASE

        class Game(FakeSim):
            """Ghosts fall from 10 by one every 10 game seconds."""
            def when_state(self, tests):
                return {"tick": self.t, "ghosts": max(0, 10 - (self.t - base) // 600),
                        "stock": {}, "tech": {}, "made": {}}
        return Game(self.run)

    def ticks(self, s, verb="paste"):
        return [(c[1], t) for c, t in zip(s.calls, s.at) if c[0] == verb and c in played([c])]

    def play(self, text):
        s = self.sim()
        s.at = []
        calls = s.calls

        class Log(list):
            def append(self, c):
                s.at.append(s.t)
                super().append(c)
        s.calls = Log(calls)
        return s, sim.play(s, text, None, self.run)

    def test_every_statement_starts_at_once(self):
        # SPEC K1, K6
        s, got = self.play("from tl-x\npaste a.bp @0,0 as a\non t when time>=8h42m20s do save t\n"
                           "paste b.bp @0,0 as b\n")
        self.assertEqual(self.ticks(s), [("a", self.BASE), ("b", self.BASE)])
        self.assertEqual(self.ticks(s, "save")[-1], ("t", self.BASE + 1200))
        # no end line: the play ends at the look that finds every statement done
        self.assertEqual(s.t, self.BASE + 1200)
        self.assertIn("play: statements at the end: 3 of 3 done", got)

    def test_a_square_block_waits_for_the_item_before_it(self):
        # SPEC K2
        # the ( ) block is done once both its items are: b waits for the trigger, not for a
        s, got = self.play("from tl-x\n[ (paste a.bp @0,0 as a\n"
                           "   on t when ghosts<=7 do save t)\n  paste b.bp @0,0 as b ]\n")
        self.assertEqual(self.ticks(s), [("a", self.BASE), ("b", self.BASE + 1800)])
        self.assertEqual(self.ticks(s, "save")[-1], ("t", self.BASE + 1800))

    def test_a_when_joins_the_block_before_it(self):
        # SPEC K4
        # a trigger in a [ ] block acts once the item before is done and its own condition holds
        s, _got = self.play("from tl-x\n[ at +1m, on t when time>=8h42m30s do save t ]\n"
                            "[ at +10s, on u when time>=8h42m30s do save u ]\n")
        self.assertEqual(dict(self.ticks(s, "save")), {"t": self.BASE + 3600,
                                                       "u": self.BASE + 1800})

    def test_commas_are_newlines_and_a_condition_keeps_its_parentheses(self):
        # SPEC K2
        plan = sim.plan_parse("[ paste a.bp @0,0, on t when (ghosts<=1 or ghosts>=9) do save x ],"
                              " save y")
        block, last = plan["root"]["items"]
        self.assertEqual([s["text"] for s in block["items"]],
                         ["paste a.bp @0,0", "on t when (ghosts<=1 or ghosts>=9) do save x"])
        self.assertEqual(last["text"], "save y")
        self.assertEqual(sim.plan_parse('save x, warn "a, b"')["stmts"][1]["acts"],
                         [("warn", ["a, b"])])
        for text, why in (("[ save x", "never closed"), ("[ save x )", "closes the `[`"),
                          ("save x ]", "closes no block")):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(text)
            self.assertIn(why, str(cm.exception), text)

    def test_a_wait_that_holds_nothing_is_refused(self):
        # SPEC K5
        for text in ("at 3m", "when ghosts<=0", "[ save x, at +1m ]", "( at +1m, save x )",
                     "[ save x, ( at +1m ) ]"):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(text)
            self.assertIn("nothing waits on it", str(cm.exception), text)
        # held: by a later item, directly or through a ( ) block in a [ ] block
        sim.plan_parse("[ (at +1m, save x), save y ]")

    def test_an_old_plan_says_what_to_write(self):
        # SPEC K5
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_parse("from start\nat 1m\npaste a.bp @0,0")
        self.assertIn("line 2: `at 1m` is a wait", str(cm.exception))
        self.assertIn("[ at 1m, paste ... ]", str(cm.exception))
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_parse("[ run 600, save x ]")
        self.assertIn("a wait is `at +600`", str(cm.exception))
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_parse("[ when ghosts<=0 by 46m, save x ]")
        self.assertIn("when ghosts<=30 or time>=46m", str(cm.exception))

    def test_an_end_line_runs_on_to_it(self):
        # SPEC K6
        s, _got = self.play("from tl-x\nend +2m\nsave x\n")
        self.assertEqual(s.t, self.BASE + 7200)

    def test_what_never_started_names_what_it_waits_on(self):
        # SPEC K9
        s, got = self.play("from tl-x\nend +1m\n[ when ghosts>=99\n  save x ]\n")
        self.assertIn("sim: line 3 never done: when ghosts>=99; at 8h43m it waited on: "
                      "ghosts>=99 (4)", got)
        self.assertIn("sim: line 4 never done: save x; it never started: it waits on line 3", got)


class PasteOverTest(unittest.TestCase):
    """4.0.18: ``paste FILE @X,Y [as NAME] over`` pastes over what another placement has there."""

    def test_over_is_a_last_word(self):
        got = acts("paste a.fkp @1,2 as core over\npaste a.fkp @1,2 over\n"
                   "paste a.fkp @1,2 as core\npaste a.fkp @1,2")
        self.assertEqual([a[1][2:] for a in got], [["core", True], [None, True], ["core"], []])

    def test_another_word_is_refused(self):
        for line in ("paste a.fkp @1,2 as core under", "paste a.fkp @1,2 over as core"):
            with self.assertRaises(sim.SimError):
                sim.plan_parse(line)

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
        plan = sim.plan_parse("[ at 3600, at +600, at 3m20s, at +3m, at +1.5m, at 1h5m, at 8h42m,"
                              " at +1h, at 0s, save x ]")
        self.assertEqual([s["at"] for s in plan["stmts"] if s["kind"] == "at"],
                         [("=", 3600), ("+", 600), ("=", 12000), ("+", 10800), ("+", 5400),
                          ("=", 234000), ("=", 1879200), ("+", 216000), ("=", 0)])
        self.assertEqual(sim.plan_parse("end +90s")["end"], ("+", 5400))
        self.assertEqual(sim.ticks_of("+3m"), ("+", 10800))
        self.assertEqual(sim.ticks_of("12000"), ("=", 12000))
        self.assertEqual(sim.ticks_of("90s"), ("=", 5400))

    def test_a_colon_time_is_refused_with_both_readings(self):
        # 4.0.13: two sessions wrote `at 3:20` and `at 1:30` meaning minutes:seconds and played
        # 3 h 20 min and 1 h 30 min of game time
        for text, line, rd in (("from start\nspeed 100\n[ at 3:20, save x ]", 3,
                                ("tick 720000", "write 3h20m", "tick 12000", "write 3m20s")),
                               ("[ at +1:30, save x ]", 1, ("tick 324000", "write +1h30m",
                                                            "tick 5400", "write +1m30s"))):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(text)
            msg = str(cm.exception)
            self.assertTrue(msg.startswith(f"line {line}: "), msg)
            self.assertIn("has two readings", msg)
            for bit in rd:
                self.assertIn(bit, msg)
            self.assertIn("write ticks (12000, +600) or a time with units", msg)
        self.assertEqual(str(self._err("end 3:20")),
                         "line 1: 3:20 has two readings: 3 h 20 min of game time (tick 720000, "
                         "write 3h20m) or 3 min 20 s (tick 12000, write 3m20s); a colon time is "
                         "not read, write ticks (12000, +600) or a time with units (3m20s, +3m, "
                         "1h5m, 90s)")
        with self.assertRaises(sim.SimError):
            sim.ticks_of("8:42")

    def _err(self, text):
        with self.assertRaises(sim.SimError) as cm:
            sim.plan_parse(text)
        return cm.exception

    def test_other_bad_times(self):
        for bad in ("at 1:2:3", "at x", "end 3d", "at +m", "at 3s20m", "at h", "end -5",
                    "at 1.5"):
            msg = str(self._err(f"[ {bad}, save x ]" if bad.startswith("at") else bad))
            self.assertIn("ticks (12000, +600) or a time with units", msg, bad)

    def test_a_refused_play_runs_nothing(self):
        # the plan is read whole before its first statement acts
        calls = []

        class Nothing:
            def __getattr__(self, name):
                calls.append(name)
                raise AssertionError(name)
        with self.assertRaises(sim.SimError):
            sim.play(Nothing(), "from start\nspeed 100\n[ at 3:20, save x ]\n", None)
        self.assertEqual(calls, [])

    def test_game_time(self):
        # 4.0.13: with its units, never a bare H:MM
        self.assertEqual(sim.hm(1879200), "8h42m")
        self.assertEqual(sim.hm(1879199), "8h41m59s")
        self.assertEqual(sim.hm(0), "0h00m")
        self.assertEqual(sim.hm(12000), "0h03m20s")
        self.assertEqual(sim.hm(36000 * 6 * 10 + 3600), "10h01m")


class EndLineTest(unittest.TestCase):
    """4.0.13: before it acts, a play says where its plan ends, and the wall time it takes at
    the ticks per second measured before."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-end-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.s = sim.Sim(self.run, exe="none")
        os.makedirs(self.s.root)

    def test_the_end(self):
        self.assertEqual(sim.plan_end_tick(sim.plan_parse("end 12000"), 1000), 12000)
        self.assertEqual(sim.plan_end_tick(sim.plan_parse("end +3m"), 1000), 11800)
        self.assertIsNone(sim.plan_end_tick(sim.plan_parse("save x"), 1000))
        self.assertTrue(sim.end_line(self.s, 0, None, 1).startswith(
            "play: no end line: the play ends once every statement is done"))

    def test_no_rate_yet(self):
        line = sim.end_line(self.s, 0, 216000, 100)
        self.assertEqual(line, "play: the plan ends at tick 216000 (1h00m), 216000 ticks "
                               "(1h00m of game time) from tick 0; no wall-time estimate: no ticks "
                               "per second measured yet at speed 100 (a play measures one as it "
                               "runs)")

    def test_a_measured_rate(self):
        sim.record_rate(self.s, 100, 36000, 30.0)          # 1200 ticks a second
        sim.record_rate(self.s, 100, 600, 30.0)            # under a game minute: not kept
        self.assertEqual(sim.rates(self.s)["100"]["tps"], 1200.0)
        line = sim.end_line(self.s, 0, 216000, 100)
        self.assertTrue(line.endswith("; its ticks take about 3 min 00 s of wall time at the "
                                      "ticks per second measured before (loads and pastes "
                                      "besides)"), line)

    def test_play_prints_it_first(self):
        got = sim.play(FakeSim(self.run), "from tl-x\nend +2m\n", None, self.run)
        self.assertTrue(got[0].startswith("sim: running from save state tl-x"), got[0])
        self.assertTrue(got[1].startswith("play: the plan ends at tick 1886400 (8h44m), 7200 "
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
    """12-12: a checkpoint's key is the plan as far as it had started, and the files of what had
    acted: an edit to what had not started keeps it."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fksim-keys-")
        with open(os.path.join(self.dir, "s1.bp"), "w") as fh:
            fh.write("one")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.dir, True)

    SCRIPT = "from tl-x\nspeed 1000\n[ at +3m, paste s1.bp @0,0 as base, save x ]\n"
    START = {"1": {"done": True, "fired": 1}}                      # speed acted, the at waits
    PASTED = {"1": {"done": True, "fired": 1}, "2.1": {"done": True, "fired": 1},
              "2.2": {"done": True, "fired": 1}}

    def key(self, rec, text=None, game=None):
        return sim.plan_key(sim.plan_parse(text or self.SCRIPT), rec, self.dir, game)

    def test_what_had_not_started_is_not_in_it(self):
        # SPEC K8
        k = self.key(self.START)
        self.assertEqual(len(k), 40)
        self.assertEqual(self.key(self.START, self.SCRIPT.replace("@0,0", "@1,1")), k)
        self.assertNotEqual(self.key(self.START, self.SCRIPT.replace("+3m", "+4m")), k)
        self.assertNotEqual(self.key(self.PASTED, self.SCRIPT.replace("@0,0", "@1,1")),
                            self.key(self.PASTED))
        # comments, spacing and the end line are not the plan
        self.assertEqual(self.key(self.START, "# a plan\nfrom   tl-x\nend 9h\nspeed 1000  # fast\n"
                                              "[ at +3m\n  paste s1.bp @0,0 as base, save x ]"), k)

    def test_a_pasted_files_content_is_in_it_once_pasted(self):
        # SPEC K8
        start, pasted = self.key(self.START), self.key(self.PASTED)
        with open(os.path.join(self.dir, "s1.bp"), "w") as fh:
            fh.write("two")
        self.assertEqual(self.key(self.START), start)
        self.assertNotEqual(self.key(self.PASTED), pasted)

    def test_a_game_commands_file_is_in_it(self):
        game = os.path.join(self.dir, "game")
        os.makedirs(game)
        with open(os.path.join(game, "x.lua"), "w") as fh:
            fh.write("rcon.print(1)")
        text, rec = "from start\ngame lua --file x.lua\n", {"1": {"done": True, "fired": 1}}
        a = self.key(rec, text, game)
        with open(os.path.join(game, "x.lua"), "w") as fh:
            fh.write("rcon.print(2)")
        self.assertNotEqual(self.key(rec, text, game), a)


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
        got = sim.play(self.sim(), "from tl-x\n[ at +1m, paste s3/game/base.fkp @0,0 ]\n", None,
                       os.path.join(self.run, "plan"))
        self.assertEqual(self.force(), {"force": "player", "hand": 3, "bulk_hand": 4,
                                        "tick": 1879200 + 3600, "from": "fk sim play"})
        self.assertTrue(any("hands 3, bulk 4 at 8h43m written to its build's out\\force.json" in ln
                            for ln in got), got)

    def test_the_same_hands_again_write_nothing(self):
        text = "from tl-x\n[ paste s3/game/base.fkp @0,0, at +1m, paste s3/game/base.fkp @0,0 ]\n"
        got = sim.play(self.sim(), text, None, os.path.join(self.run, "plan"))
        self.assertEqual(sum("written to its build's" in ln for ln in got), 1)

    def test_a_file_with_no_build_beside_it_is_left_alone(self):
        piece = os.path.join(self.run, "plan", "piece.fkp")
        with open(piece, "w") as fh:
            fh.write("fkp 1 factory piece")
        got = sim.play(self.sim(), "from tl-x\npaste piece.fkp @0,0\n", None,
                       os.path.join(self.run, "plan"))
        self.assertFalse(any("written" in ln for ln in got))
        self.assertFalse(os.path.exists(os.path.join(self.game, "out", "force.json")))

    def test_the_build_reads_them(self):
        sim.play(self.sim(), "from tl-x\npaste s3/game/base.fkp @0,0\n", None,
                 os.path.join(self.run, "plan"))
        force = scriptmod.read_force(self.game)
        self.assertEqual((force.hand, force.bulk_hand), (3, 4))
        self.assertIn("in the plan's sim at tick 1879200", force.note)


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


class GameVerbTest(unittest.TestCase):
    """92-sim-cli: `python -m fkcore sim GAME game CMD ARGS...` runs any game command on the
    planner (it answered `fk sim game: start, stop, ...`, and a hand-made wrapper that evaluated
    `fk sim GAME env` stood in for it)."""

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-verb-")
        self.addCleanup(shutil.rmtree, self.run, True)
        self.game = os.path.join(self.run, "game")
        os.makedirs(self.game)
        os.makedirs(os.path.join(self.run, "tools"))
        self.s = sim.Sim(self.run, exe="none", game=self.game)
        self.s.env = lambda: {"FK_RCON_PORT": "1"}
        self.s.explore_game = lambda args: self.told.append(list(args))
        self.told = []

    def run_game(self, args, code=0, cwd=None):
        from unittest import mock
        seen = {}

        def fake(cmd, cwd=None, env=None, **kw):
            seen.update(cmd=cmd, cwd=cwd, env=env, kw=kw)
            return mock.Mock(stdout="", stderr="", returncode=code)
        with mock.patch.object(sim.subprocess, "run", fake):
            seen["code"] = sim.game_run(self.s, args, cwd=cwd or self.run)
        return seen

    def test_the_command_gets_the_game_folder_the_link_and_its_exit_code(self):
        got = self.run_game(["tech", "oil-processing"], code=3)
        self.assertEqual(got["cmd"][1:], ["-m", "fkcore", "tech", ".", "oil-processing"])
        self.assertEqual(got["cwd"], self.game)
        self.assertEqual(got["env"]["FK_LINK"], "on")
        self.assertEqual(got["env"]["FK_RCON_PORT"], "1")
        self.assertEqual(got["code"], 3)
        self.assertNotIn("capture_output", got["kw"])          # its output is its own, in full
        self.assertEqual(self.run_game(["lab", "mall", "--measure", "60"])["cmd"][3:],
                         ["lab", ".", "mall", "--measure", "60"])
        self.assertEqual(self.run_game(["say", "hello"])["cmd"][3:], ["say", "hello"])

    def test_no_command_says_what_it_takes(self):
        with self.assertRaisesRegex(sim.SimError, "fk sim GAME game CMD ARGS"):
            sim.game_run(self.s, [])

    def test_a_relative_file_is_the_game_folders_then_the_callers(self):
        for folder in (self.game, os.path.join(self.run, "tools")):
            with open(os.path.join(folder, "q.lua" if folder == self.game else "t.lua"), "w") as fh:
                fh.write("rcon.print(1)")
        argv, cwd = sim.game_argv(self.s, ["lua", "--file", "q.lua"], cwd=self.run)
        self.assertEqual(argv, ["lua", ".", "--file", os.path.join(self.game, "q.lua")])
        self.assertEqual(cwd, self.game)
        # one that is not in game\\ and is where the caller stands
        argv, _ = sim.game_argv(self.s, ["lua", "--file", os.path.join("tools", "t.lua")],
                                cwd=self.run)
        self.assertEqual(argv[-1], os.path.join(self.run, "tools", "t.lua"))
        # in neither: the game folder's path, as a play script's line reads it
        argv, _ = sim.game_argv(self.s, ["lua", "--file", "none.lua"], cwd=self.run)
        self.assertEqual(argv[-1], os.path.join(self.game, "none.lua"))
        absolute = os.path.join(self.run, "tools", "t.lua")
        self.assertEqual(sim.game_argv(self.s, ["lua", "--file", absolute])[0][-1], absolute)

    def test_what_only_reads(self):
        for args in (["tech", "oil-processing"], ["recipes", "requester-chest"], ["stock"],
                     ["stats", "--items", "iron-plate"], ["look", "--source", "world"],
                     ["robots"], ["measure", "--area", "0,0,9,9"], ["research"],
                     ["lab", "mall", "--measure", "60"], ["alone", "--list"],
                     ["walk", "112,40"], ["inspect", "0,0,9,9", "--count"],
                     ["research", "--packs", "red,green"], ["research", "--packs=red"]):
            self.assertTrue(sim.game_reads(args), args)
        for args in (["research", "logistics"], ["research", "--first", "logistics"],
                     ["lab", "mall"], ["alone", "mall", "--surface", "lab"],
                     ["standin", "mall", "supply"], ["lua", "rcon.print(1)"],
                     ["request", "0,0", "iron-plate", "5"], ["decon", "--area", "0,0,9,9"], []):
            self.assertFalse(sim.game_reads(args), args)

    def test_explore_mode_hears_what_changed_the_game(self):
        self.run_game(["research", "logistics"])
        self.run_game(["research"])                             # a read
        self.run_game(["lua", "game.print(1)"], code=2)         # it failed
        self.assertEqual(self.told, [["research", "logistics"]])

    def test_the_verb_from_the_command_line(self):
        """`fk sim GAME game ...` reaches game_run; a write waits while a play runs, a read and
        lua go through."""
        import contextlib
        import io
        from unittest import mock
        from fkcore import __main__ as cli
        calls, running = [], [None]

        def fake_run(s, rest, cwd=None):
            calls.append(list(rest))
            return 5
        info = {"script": "plan.sim", "tick": 600, "end": 7200, "status": "playing"}
        with mock.patch.object(sim, "game_run", fake_run), \
                mock.patch.object(sim.Playback, "running", lambda self: running[0]), \
                mock.patch.object(sim.Playback, "where", staticmethod(lambda i: "plan.sim")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(cli.main(["sim", self.game, "game", "tech", "oil-processing"]), 5)
                running[0] = info
                self.assertEqual(cli.main(["sim", self.game, "game", "tech", "x"]), 5)
                self.assertEqual(cli.main(["sim", self.game, "game", "research", "x"]), 2)
                self.assertIn("fk sim game research waits: a play is running", err.getvalue())
                self.assertEqual(cli.main(["sim", self.game, "game", "lua", "rcon.print(1)"]), 5)
                self.assertIn("this Lua runs on its game", err.getvalue())
        self.assertEqual(calls, [["tech", "oil-processing"], ["tech", "x"],
                                 ["lua", "rcon.print(1)"]])


class CheckpointTest(unittest.TestCase):
    SCRIPT = "from tl-x\nspeed 1000\nend +5m\n[ at +3m, paste s1.bp @0,0 as base ]\n"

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

    @staticmethod
    def saved(lines):
        """[(checkpoint name, tick)] as the play's lines name them."""
        import re
        return [(m.group(1), int(m.group(2))) for m in
                (re.match(r"^play: checkpoint (\S+) at tick (\d+)", ln) for ln in lines) if m]

    def test_a_rerun_resumes_from_the_newest_good_checkpoint(self):
        # SPEC K8
        s = FakeSim(self.run)
        first = sim.play(s, self.SCRIPT, None, self.plan)
        minutes = [ln for ln in first if ln[:1].isdigit()]
        self.assertEqual(minutes[0], "8h43m tick 1882800 made[fe=100 cu=7] ghosts=0() cbots=0/50 "
                                     "lbots=0/50 research=low-density-structure 50% techs=51")
        self.assertEqual([ln[:5] for ln in minutes], ["8h43m", "8h44m", "8h45m", "8h46m", "8h47m"])
        cps = self.saved(first)
        # the speed at the first look, the stage at 3 min, and the end (the stage's state, so
        # the same key: its checkpoint moves on to the end)
        self.assertEqual([t for _n, t in cps], [1879200, 1890000, 1897200])
        self.assertEqual(cps[1][0], cps[2][0])
        for k, _t in cps:
            self.assertTrue(os.path.exists(s.save_path(k)))
            self.assertTrue(os.path.exists(s.records_path(k)))
        # the same plan again: from the end's checkpoint, nothing run, the same lines printed
        s2 = FakeSim(self.run)
        s2.up = True
        s2.lua = None                                    # no probe: nothing runs
        again = sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls, [("load", cps[2][0]), ("speed", "1000")])
        self.assertTrue(again[0].startswith(f"play: resumed from the checkpoint {cps[2][0]} at "
                                            "tick 1897200"), again[0])
        self.assertEqual([ln for ln in again if not ln.startswith("play:")],
                         [ln for ln in first if not ln.startswith("play:")])
        self.assertEqual(self.own(s2), "own after one")

    def test_an_edited_stage_file_replays_from_before_its_paste(self):
        s = FakeSim(self.run)
        cps = self.saved(sim.play(s, self.SCRIPT, None, self.plan))
        # a later paste made the record something else: the checkpoint puts back its own
        with open(os.path.join(s.root, "out", "own", "nauvis.json"), "w") as fh:
            fh.write("somebody else's")
        with open(os.path.join(s.root, "out", "own", "lab.json"), "w") as fh:
            fh.write("{}")
        self.stage("two")
        s2 = FakeSim(self.run)
        s2.up = True
        got = sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls[0], ("load", cps[0][0]))
        self.assertIn(("paste", "two"), s2.calls)
        self.assertEqual([c for c in s2.calls if c[0] == "run"], [("run", 3600)] * 5)
        # the first look came before any paste: its records are none, and none are put back
        self.assertIn("its paste records put back (0 files)", got[0])
        self.assertFalse(os.path.exists(os.path.join(s.root, "out", "own", "lab.json")))
        self.assertEqual(self.own(s2), "own after two")

    def test_an_edited_later_stage_keeps_what_came_before_it(self):
        # SPEC K8
        text = "from tl-x\nend +5m\nsave x\n[ at +3m, paste s1.bp @0,0 as base ]\n"
        cps = self.saved(sim.play(FakeSim(self.run), text, None, self.plan))
        s2 = FakeSim(self.run)
        s2.up = True
        sim.play(s2, text.replace("@0,0", "@1,1"), None, self.plan)
        self.assertEqual(s2.calls[0], ("load", cps[0][0]))
        # the at line is in the first checkpoint's key: an edit there plays from the top
        s3 = FakeSim(self.run)
        s3.up = True
        sim.play(s3, text.replace("+3m", "+2m"), None, self.plan)
        self.assertEqual(s3.calls[0], ("load", "tl-x"))

    def test_fresh_and_no_from(self):
        s = FakeSim(self.run)
        sim.play(s, self.SCRIPT, None, self.plan)
        s2 = FakeSim(self.run)
        sim.play(s2, self.SCRIPT, None, self.plan, fresh=True)
        self.assertEqual(s2.calls[0], ("load", "tl-x"))
        # without a from line the plan plays on the game as it stands: no checkpoints
        s3 = FakeSim(self.run)
        s3.up, s3.t = True, 3600
        got = sim.play(s3, "end +1m\nsave x\n", None, self.plan)
        self.assertIn("no checkpoints", got[0])
        self.assertEqual([c for c in s3.calls if c[0] == "save"], [("save", "x")])

    def test_a_checkpoint_without_its_records_is_not_resumed(self):
        s = FakeSim(self.run)
        cps = self.saved(sim.play(s, self.SCRIPT, None, self.plan))
        os.remove(s.records_path(cps[2][0]))
        s2 = FakeSim(self.run)
        s2.up = True
        sim.play(s2, self.SCRIPT, None, self.plan)
        self.assertEqual(s2.calls[0], ("load", cps[0][0]))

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
            self.assertIn("no CircuitProcessing 2.1.0", str(cm.exception))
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
        self.assertTrue(os.path.exists(os.path.join(mods, "SeaBlock_0.7.0", "info.json")))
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
        self.assertTrue(os.path.exists(os.path.join(src, "SeaBlock_0.7.0", "info.json")))

    def test_the_lua_is_safe(self):
        for text in (sim._lua_tiles((0, 0, 10, 10)),):
            link.assert_safe("/sc " + text)
            self.assertNotIn("script.on_", text)            # nothing registered, ever



class SmoothTest(unittest.TestCase):
    """4.0.20: a fresh play on a spectate server is for someone watching: time runs through the
    minutes and a when line's looks, and no checkpoint is saved."""

    BASE = 1879200

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-smooth-")
        self.addCleanup(shutil.rmtree, self.run, True)

    def sim(self, spectate=True):
        base = self.BASE

        class Watched(FakeSim):
            """A spectate server: 100 ghosts, one fewer every game second; the game moves 100
            ticks between two looks of ``run_through``."""
            def state(self):
                return {"save": "x", "spectate": spectate} if self.up else None

            def when_state(self, tests):
                return {"ghosts": max(0, 100 - (self.t - base) // 60), "stock": {}, "tech": {},
                        "made": {}}

            def run_through(self, n, each=None, wait_s=None):
                self.calls.append(("through", n))
                end = self.t + n
                while self.t < end:
                    self.t = min(end, self.t + 100)
                    if self.t < end and each and each(self.t):
                        break
                return self.t, f"sim: ran {n} ticks to tick {self.t} in 0.1 s"
        s = Watched(self.run)
        s.up = True
        return s

    def test_time_is_one_run_with_its_minute_lines(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\nend +3m\n", None, self.run, fresh=True)
        self.assertEqual([c for c in s.calls if c[0] in ("run", "through")], [("through", 10800)])
        self.assertEqual(s.t, self.BASE + 10800)
        self.assertIn("someone is watching", "\n".join(got))
        self.assertEqual(len([ln for ln in got if " made[" in ln]), 3)       # 8h43m, 8h44m, 8h45m
        self.assertEqual([c for c in s.calls if c[0] == "save"], [])

    def test_a_wait_stops_the_one_run_where_it_holds(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\nend +10m\n[ when ghosts<=40, save done ]\n", None, self.run,
                       fresh=True)
        # ghosts are 40 at 3600 ticks in; looked at every 600 ticks while the run goes on
        self.assertEqual([c for c in s.calls if c[0] in ("run", "through")],
                         [("through", 36000), ("through", 32400)])
        self.assertIn("sim: when ghosts<=40: holds, 0h01m after it started; ghosts 40",
                      [ln for ln in got if "when ghosts" in ln][0])
        self.assertIn(("save", "done"), s.calls)

    def test_only_a_fresh_play_on_a_spectate_server(self):
        for spectate, fresh in ((False, True), (True, False)):
            import shutil
            self.run = tempfile.mkdtemp(prefix="fksim-smooth-")
            self.addCleanup(shutil.rmtree, self.run, True)
            s = self.sim(spectate=spectate)
            got = sim.play(s, "from tl-x\nend +2m\nsave x\n", None, self.run, fresh=fresh)
            self.assertEqual([c for c in s.calls if c[0] in ("run", "through")],
                             [("run", 3600), ("run", 3600)])
            self.assertTrue(any(ln.startswith("play: checkpoint play-") for ln in got))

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
            json.dump({"tick": 7200, "state": {}, "lines": ["0:02 made[] ghosts=0()"]}, fh)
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
            fh.write("from tl-x\nspeed 100\nend +5m\n")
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
        self.assertTrue(out[2].startswith("play: the plan ends at tick 1897200 (8h47m)"), out[2])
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

    def test_read_until_grep_stop(self):
        """exp10: read --until T holds to tick T, --grep keeps the lines it finds, --stop ends
        the play there."""
        import re
        import time
        from unittest import mock
        info = self.record(pid=os.getpid(), status="playing", tick=7200, end=36000, began=time.time())
        with open(info["log"], "w") as fh:
            fh.write("0h01m tick 3600 made[]\n[ 3]  0h02m tick 7200 game capital: working 26%\n"
                     "0h02m tick 7200 made[]\n")
        word, out = self.lines(until=3600, grep=re.compile("game capital"))
        self.assertEqual(word, "playing")
        self.assertEqual(out[0], "[ 3]  0h02m tick 7200 game capital: working 26%")
        self.assertEqual(len(out), 2)
        self.assertTrue(out[1].startswith("play: still playing p.sim at tick 7200"), out[1])
        # not there yet within the wait: said so
        word, out = self.lines(until=36000)
        self.assertEqual(out[0], "play: not yet at tick 36000 (0h10m) after 0 s")
        # --stop: the play is ended once there
        with mock.patch.object(self.pb, "stop", lambda o: self.record(
                pid=os.getpid(), status="stopped", tick=7200, ended=time.time())) as _:
            word, out = self.lines(until=7200, stop=True)
        self.assertEqual(word, "stopped")
        self.assertTrue(out[-1].startswith("play: stopped p.sim at tick 7200"), out[-1])

    def test_read_table(self):
        """exp10: read --table FIELDS: the minute lines as one table, --every a row every N
        ticks, --grep lines printed before it."""
        import re
        import time
        info = self.record(pid=os.getpid(), status="done", tick=10800, end=10800, began=time.time(),
                           ended=time.time())
        with open(info["log"], "w") as fh:
            fh.write("0h01m tick 3600 made[fe=10 red=5] ghosts=7(belt=4 inserter=3) cbots=2/50 "
                     "lbots=0/50 research=automation 40% techs=1\n"
                     "[ 1]     0h01m tick     3600  game capital: working capital 20%\n"
                     "0h02m tick 7200 made[red=6 green=2] ghosts=0() cbots=0/50 lbots=0/50 "
                     "research= 0% techs=2\n"
                     "0h03m tick 10800 made[] ghosts=3(inserter=3) cbots=1/50 lbots=0/50 "
                     "research=logistics 5% techs=2\n")
        word, out = self.lines(table=["red", "green", "research", "ghosts:belt", "ghosts"],
                               grep=re.compile("game capital"))
        self.assertEqual(out[:5], [
            "[ 1]     0h01m tick     3600  game capital: working capital 20%",
            "time   red  green  research        ghosts:belt  ghosts",
            "0h01m  5    0      automation 40%  4            7",
            "0h02m  6    2      - 0%            -            0",
            "0h03m  0    0      logistics 5%    -            3"])
        self.assertTrue(out[5].startswith("play: finished p.sim"), out[5])
        word, out = self.lines(every=True, table=["red"], step=7200)
        self.assertEqual(out[:2], ["time   red", "0h02m  6"])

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
        # no checkpoint: the play stopped before its first look
        self.assertFalse([n for n in self.s.names() if n.startswith("play-")])

    def test_a_failed_play(self):
        with open(self.script, "w") as fh:
            fh.write("from tl-x\nend 100\n")           # before the save's tick
        self.record(pid=os.getpid())
        self.assertEqual(sim.run_detached(self.s, self.script, None), 2)
        word, out = self.lines()
        self.assertEqual(word, "failed")
        self.assertIn("the end line's tick 100 (0h00m01s) is past", out[-1])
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
        else:                                   # 5.0.11: its own session, niced (test_sim_posix)
            self.assertTrue(seen["kw"]["start_new_session"])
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


class WhenTest(unittest.TestCase):
    """4.0.19: ``when TEST ... [by TIME]`` moves the game on until it is in a state, not until a
    time, and an ``at`` after it means "not before"."""

    BASE = 1879200                                   # the fake save's tick, 8h42m

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-when-")
        self.addCleanup(shutil.rmtree, self.run, True)

    def sim(self):
        base = self.BASE

        class Falling(FakeSim):
            """100 ghosts, one fewer every game second; an inserter every ten; a technology
            researched half a minute in."""
            def when_state(self, tests):
                dt = self.t - base
                return {"ghosts": max(0, 100 - dt // 60), "stock": {"inserter": dt // 600},
                        "tech": {"automation-2": dt >= 1800}, "made": {"iron-plate": dt // 6}}
        return Falling(self.run)

    def test_the_words(self):
        plan = sim.plan_parse("[ when ghosts<=30\n"
                              "  when assembling-machine-2>=10 researched:automation-2, save x ]")
        self.assertEqual([s["cond"] for s in plan["stmts"][:2]],
                         [("leaf", ("ghosts", "<=", 30)),
                          ("and", [("leaf", ("stock", "assembling-machine-2", ">=", 10)),
                                   ("leaf", ("tech", "automation-2"))])])
        for line, why in (("when", "when takes a condition"), ("when ghosts=3", "a test is"),
                          ("when ghosts<=3 by 3m", "no `by`"), ("when researched:", "a test is")):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(f"[ {line}\n save x ]")
            self.assertIn(why, str(cm.exception), line)

    def test_it_holds_its_block_until_it_holds(self):
        # SPEC K3
        s = self.sim()
        got = sim.play(s, "from tl-x\n[ when ghosts<=40 inserter>=7, save done ]\n", None, self.run)
        # ghosts are 40 a minute in; the seventh inserter comes at 70 s: looked at every 10 s
        self.assertEqual(s.t, self.BASE + 4200)
        self.assertEqual([c for c in s.calls if c[0] == "run"], [("run", 600)] * 7)
        self.assertIn("[  2]  8h43m10s tick  1883400  sim: when ghosts<=40 and inserter>=7: holds, "
                      "0h01m10s after it started; ghosts 30, inserter 7", got)
        self.assertEqual(played(s.calls)[-1], ("save", "done"))
        self.assertIn("8h43m tick 1882800 made", "\n".join(got))            # the minute line still comes

    def test_made_in_the_last_minute(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\n[ when made:iron-plate>=700, save x ]\n", None, self.run)
        self.assertEqual(s.t, self.BASE + 4200)
        self.assertTrue(any("when made:iron-plate>=700: holds, 0h01m10s after it started; "
                            "iron-plate 700 made a minute" in ln for ln in got), got)
        self.assertIn("get_flow_count", link.lua_when("nauvis", "player", made=["iron-plate"]))

    def test_a_negative_stock_is_none_in_stock(self):
        # 4.0.21: a network reads -1 while more is promised than stored; only false is "no such item"
        self.assertEqual(sim._when_reads([("stock", "roboport", ">=", 2)], {"stock": {"roboport": -1}}),
                         (False, "roboport 0"))
        self.assertEqual(sim._when_reads([("stock", "roboport", "<=", 0)], {"stock": {"roboport": -1}})[0], True)
        with self.assertRaises(sim.SimError) as cm:
            sim._when_reads([("stock", "robotport", ">=", 2)], {"stock": {"robotport": False}})
        self.assertIn("no item robotport", str(cm.exception))
        self.assertIn("n = false", link.lua_when("nauvis", "player", items=["roboport"]))

    def test_a_state_that_holds_runs_nothing(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\n[ when ghosts<=100, save x ]\n", None, self.run)
        self.assertEqual([c for c in s.calls if c[0] == "run"], [])
        self.assertTrue(any("holds, 0h00m after it started; ghosts 100" in ln for ln in got))

    def test_an_at_after_it_means_not_before(self):
        # SPEC K3
        s = self.sim()
        got = sim.play(s, "from tl-x\n[ when researched:automation-2, at 8h42m10s, save x ]\n",
                       None, self.run)
        self.assertTrue(any("sim: at 8h42m10s: done, the game 0h00m20s past it when it started"
                            in ln for ln in got), got)
        self.assertEqual((s.t, played(s.calls)[-1]), (self.BASE + 1800, ("save", "x")))

    def test_a_rerun_resumes_from_its_checkpoint(self):
        script = "from tl-x\n[ when ghosts<=70, paste s1.bp @0,0 as base ]\n"
        with open(os.path.join(self.run, "s1.bp"), "w") as fh:
            fh.write("one")
        s = self.sim()
        first = sim.play(s, script, None, self.run)
        (name, tick), = CheckpointTest.saved(first)
        self.assertEqual(tick, self.BASE + 1800)
        s2 = self.sim()
        s2.up = True
        again = sim.play(s2, script, None, self.run)
        self.assertEqual(s2.calls, [("load", name)])
        self.assertTrue(again[0].startswith(f"play: resumed from the checkpoint {name} at tick "
                                            "1881000"), again[0])

    def test_a_name_the_game_does_not_have(self):
        class Bare(FakeSim):
            def when_state(self, tests):
                return {"ghosts": 0, "stock": {"insreter": False}, "tech": {}}
        with self.assertRaises(sim.SimError) as cm:
            sim.play(Bare(self.run), "from tl-x\n[ when insreter>=3, save x ]\n", None, self.run)
        self.assertIn("the game has no item insreter", str(cm.exception))
        with self.assertRaises(sim.SimError) as cm:
            sim.play(Bare(self.run), "from tl-x\n[ when researched:robots, save x ]\n", None,
                     self.run, fresh=True)
        self.assertIn("the game has no technology robots", str(cm.exception))

    def test_the_lua_reads_only(self):
        lua = link.lua_when("nauvis", "player", ["inserter"], ["automation-2"])
        self.assertIn("count_entities_filtered{type = 'entity-ghost', force = f}", lua)
        self.assertIn("net.get_item_count(it)", lua)
        self.assertIn("tech.researched", lua)
        for word in ("create_entity", "insert(", "destroy", "research_all", ".enabled =",
                     "researched ="):
            self.assertNotIn(word, lua)


class TriggerTest(unittest.TestCase):
    """4.0.22: ``on NAME [repeat TIME] when COND do ACTION [; ACTION]``: triggers that fire on
    their own conditions while time runs, none waiting on another or on the script's lines."""

    BASE = 1879200

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-on-")
        self.addCleanup(shutil.rmtree, self.run, True)
        for n in ("a", "b", "c"):
            with open(os.path.join(self.run, f"{n}.bp"), "w") as fh:
                fh.write(n)

    def sim(self):
        base = self.BASE

        class Game(FakeSim):
            """Idle construction robots fall by one every game second from 50; iron made in all
            grows 10 a second; the maker at 5.5,6.5 finishes its first item a minute in;
            a placement gets 10 of its 100 rows built a minute after it is pasted."""
            pasted = {}

            def paste(self, path, at, cat, name=None):
                self.pasted[name] = self.t
                return super().paste(path, at, cat, name)

            def when_state(self, tests):
                dt = self.t - base
                places = {}
                for n, t0 in self.pasted.items():
                    built = min(100, (self.t - t0) // 360)
                    places[n] = {"rows": 100, "built": built, "need": 100 - built,
                                 "have": (100 - built) // 2}
                return {"tick": self.t, "ghosts": 0, "stock": {}, "tech": {}, "made": {},
                        "total": {"iron-plate": dt // 6},
                        "bots": {"cbots": 50, "cbots_idle": max(0, 50 - dt // 60),
                                 "cbots_active": min(50, dt // 60)},
                        "finished": {"5.5,6.5": dt // 3600}, "places": places}
        return Game(self.run)

    def test_the_words(self):
        s, = sim.plan_parse(
            "on t1 repeat 5m when cbots_idle>=40 and (total:iron-plate>=600 or not fired:t0) "
            "do paste a.bp @0,0 as r1 ; game research automation")["stmts"]
        a = [s["name"], s["repeat"], s["cond"], s["acts"]]
        self.assertEqual((s["kind"], a[0], a[1]), ("on", "t1", 18000))
        self.assertEqual(a[2], ("and", [("leaf", ("bots", "cbots_idle", ">=", 40)),
                                        ("or", [("leaf", ("total", "iron-plate", ">=", 600)),
                                                ("not", ("leaf", ("fired", "t0")))])]))
        self.assertEqual([x[0] for x in a[3]], ["paste", "game"])
        self.assertEqual(sim._cond_text(a[2]),
                         "cbots_idle>=40 and (total:iron-plate>=600 or not fired:t0)")
        got = sim.plan_parse("on u when finished@5.5,6.5>=1 time>2h built:r1>=90% "
                             "stocked:r1<100% do decon 0,0,1,1")["stmts"][0]["cond"]
        self.assertEqual(got, ("and", [("leaf", ("finished", (5.5, 6.5), ">=", 1)),
                                       ("leaf", ("time", ">", 432000)),
                                       ("leaf", ("built", "r1", ">=", 90)),
                                       ("leaf", ("stocked", "r1", "<", 100))]))
        for line, why in (("on t1 when ghosts<=3", "on NAME"),
                          ("on t1 when ghosts<=3 do at 2h", "not at"),
                          ("on t1 when ghosts<=3 do", "do takes an action"),
                          ("on t1 when (ghosts<=3 do save x", "no `)`"),
                          ("on t1 when ghosts<=3 or do save x", "ends too soon"),
                          ("on t1 when built:r1>=x do save x", "a number"),
                          ("on t1 when ghosts<=3 do save x\non t1 when ghosts<=3 do save y",
                           "already")):
            with self.assertRaises(sim.SimError) as cm:
                sim.plan_parse(line)
            self.assertIn(why, str(cm.exception), line)

    def test_triggers_fire_on_their_own(self):
        s = self.sim()
        script = ("from tl-x\n"
                  "on late when time>=8h44m do paste c.bp @0,0 as late\n"
                  "on low when cbots_idle<=45 and finished@5.5,6.5>=1 do paste a.bp @0,0 as r1\n"
                  "on iron when total:iron-plate>=300 do paste b.bp @0,0 as r2\n"
                  "on next when fired:low and built:r1>=50% do save mid\n"
                  "end 8h52m\n")
        got = sim.play(s, script, None, self.run)
        fires = [ln for ln in got if " fires" in ln]
        # iron at 30 s, the maker's first item at 60 s (robots already low), late at 2 min,
        # r1 half built 5 min after its paste
        self.assertEqual([ln.split("sim: on ")[1].split(" ")[0] for ln in fires],
                         ["iron", "low", "late", "next"])
        self.assertIn("8h42m30s", fires[0])
        self.assertIn("8h43m", fires[1])
        self.assertIn("8h44m", fires[2])
        self.assertIn("8h48m", fires[3])
        self.assertIn("r1 50% built (50 of 100)", fires[3])
        self.assertEqual([c for c in s.calls if c[0] == "paste"],
                         [("paste", "b"), ("paste", "a"), ("paste", "c")])
        self.assertIn(("save", "mid"), s.calls)
        self.assertEqual(s.t, self.BASE + 10 * 3600)
        self.assertIn("play: statements at the end: 4 of 4 done", got)

    def test_repeat_and_never(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\non r repeat 2m when cbots_active>=1 do save x\n"
                          "on no when stocked:zz>=10% do save y\nend +5m\n", None, self.run)
        fires = [ln for ln in got if " fires" in ln]
        self.assertEqual(len(fires), 3)                 # 1 min, 3 min, 5 min
        self.assertIn("(time 3)", fires[-1])
        self.assertIn("never done: no", got[-2])
        self.assertEqual(got[-1], "sim: on no never fired; at 8h47m it waited on: "
                                  "stocked:zz>=10% (not pasted)")

    def test_a_wait_holds_on_a_trigger(self):
        s = self.sim()
        got = sim.play(s, "from tl-x\non go when finished@5.5,6.5>=2 do save done\n"
                          "[ when fired:go, save after ]\n", None, self.run)
        self.assertEqual(s.t, self.BASE + 7200)
        self.assertIn("when fired:go: holds", [ln for ln in got if ln.startswith("[")][-2])
        self.assertEqual(played(s.calls)[-1], ("save", "after"))

    def test_a_rerun_keeps_what_fired(self):
        script = "from tl-x\nend +4m\non once when cbots_active>=1 do paste a.bp @0,0 as r1\n"
        s = self.sim()
        sim.play(s, script, None, self.run)
        self.assertEqual([c for c in s.calls if c[0] == "paste"], [("paste", "a")])
        s2 = self.sim()
        s2.up = True
        sim.play(s2, script, None, self.run)
        self.assertEqual([c for c in s2.calls if c[0] == "paste"], [])   # fired before the checkpoint

    def test_the_lua_reads_only(self):
        lua = link.lua_when("nauvis", "player", total=["iron-plate"], bots=True,
                            machines=[(5.5, 6.5)], places={"r1": [["inserter", 1.5, 2.5]]})
        for word in ("get_input_count", "available_construction_robots", "products_finished",
                     "items_to_place_this", "find_entity("):
            self.assertIn(word, lua)
        for word in ("create_entity", "insert(", "destroy", ".enabled =", "researched =",
                     "set_stack"):
            self.assertNotIn(word, lua)


class FreeStockTest(unittest.TestCase):
    """exp10 (12-09): ``free:ITEM>=N``, the network's stock less what the surface's ghosts and
    item-request proxies owe, and claims within one look (two pieces fired at tick 0 on the
    same 3 assemblers, which the boot's ghosts were about to take)."""

    BASE = 1879200
    AM = "assembling-machine-1"

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-free-")
        self.addCleanup(shutil.rmtree, self.run, True)
        for n in ("a", "b"):
            with open(os.path.join(self.run, f"{n}.bp"), "w") as fh:
                fh.write(n)

    def sim(self):
        base, am = self.BASE, self.AM

        class Game(FakeSim):
            """No assemblers until 30 s in, then 3, and 6 from 90 s; each paste places 3
            assembler ghosts that stay unbuilt (they owe 3)."""
            reads = 0
            ghosts = 0

            def paste(self, path, at, cat, name=None):
                self.ghosts += 3
                return super().paste(path, at, cat, name)

            def when_state(self, tests):
                self.reads += 1
                dt = self.t - base
                stock = 0 if dt < 1800 else 3 if dt < 5400 else 6
                return {"tick": self.t, "ghosts": self.ghosts, "stock": {am: stock}, "tech": {},
                        "free": {am: {"stock": stock, "owed": self.ghosts}}}
        return Game(self.run)

    def test_the_words(self):
        t = sim._test_word("free:assembling-machine-1>=3")
        self.assertEqual(t, ("free", self.AM, ">=", 3))
        self.assertEqual(sim._leaf_text(t), "free:assembling-machine-1>=3")
        for w in ("free:<3", "free:X>=3", "free:inserter"):
            with self.assertRaises(sim.SimError):
                sim._test_word(w)
        s, = sim.plan_parse(f"on h when fired:b and free:{self.AM}>3 do paste a.bp @0,0")["stmts"]
        self.assertEqual(s["cond"], ("and", [("leaf", ("fired", "b")),
                                        ("leaf", ("free", self.AM, ">", 3))]))
        self.assertEqual(sim.plan_parse("[ when free:inserter<=0, save x ]")["stmts"][0]["cond"],
                         ("leaf", ("free", "inserter", "<=", 0)))

    def test_free_is_stock_less_owed(self):
        state = {"free": {self.AM: {"stock": 3, "owed": 2}}, "stock": {self.AM: 3}}
        self.assertEqual(sim._leaf(("free", self.AM, ">=", 1), state),
                         (True, "free:assembling-machine-1 1 (stock 3, owed 2)"))
        self.assertEqual(sim._leaf(("free", self.AM, ">=", 2), state)[0], False)
        # owed above stock: free below 0, and the plain test still reads the stock
        state = {"free": {self.AM: {"stock": 3, "owed": 5}}, "stock": {self.AM: 3}}
        self.assertEqual(sim._leaf(("free", self.AM, "<", 0), state),
                         (True, "free:assembling-machine-1 -2 (stock 3, owed 5)"))
        self.assertEqual(sim._leaf(("stock", self.AM, ">=", 3), state),
                         (True, "assembling-machine-1 3"))
        with self.assertRaises(sim.SimError) as cm:
            sim._leaf(("free", "zz", ">=", 1), {"free": {"zz": False}})
        self.assertIn("the game has no item zz", str(cm.exception))

    def test_the_lua_counts_ghosts_and_proxies(self):
        lua = link.lua_when("nauvis", "player", free=[self.AM])
        for word in ("type = 'entity-ghost', force = f", "type = 'tile-ghost', force = f",
                     "type = 'item-request-proxy', force = f", "items_to_place_this",
                     "g.insert_plan", "p.insert_plan", "in_inventory", "grid_count",
                     "assembling-machine-1"):
            self.assertIn(word, lua)
        for word in ("create_entity", "insert(", "destroy", ".enabled =", "set_stack",
                     "insert_plan ="):
            self.assertNotIn(word, lua)

    def test_the_first_claims_and_the_second_waits(self):
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when free:{self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on two when free:{self.AM}>=3 do paste b.bp @0,0 as b\nend +2m\n",
                       None, self.run)
        fires = [ln for ln in got if " fires" in ln]
        self.assertEqual(len(fires), 2, got)
        # both hold at 30 s on one read; one fires and the game is read again for two
        self.assertIn("on one fires", fires[0])
        self.assertIn("8h42m30s", fires[0])
        self.assertIn("free:assembling-machine-1 3 (stock 3, owed 0)", fires[0])
        waits = [ln for ln in got if " waits on free stock" in ln]
        self.assertEqual(len(waits), 1, waits)       # said once, not at every look
        self.assertIn("on two waits", waits[0])
        self.assertIn("8h42m30s", waits[0])
        self.assertIn("free:assembling-machine-1 0 (stock 3, owed 3); "
                      "fired before it at this tick: one", waits[0])
        # two waits for more: it fires at 90 s, once 6 stand against the 3 one's ghosts owe
        self.assertIn("on two fires", fires[1])
        self.assertIn("8h43m30s", fires[1])
        self.assertIn("free:assembling-machine-1 3 (stock 6, owed 3)", fires[1])
        self.assertEqual([c for c in s.calls if c[0] == "paste"], [("paste", "a"), ("paste", "b")])

    def test_one_read_a_look_without_a_claim(self):
        s = self.sim()
        sim.play(s, f"from tl-x\non one when {self.AM}>=3 do save x\n"
                    f"on two when free:{self.AM}>=9 do save y\nend +20s\n", None, self.run)
        # a look at the start, at 10 s and at 20 s, each one read for both
        self.assertEqual(s.reads, 3)

    def test_a_look_reads_what_an_action_in_it_placed(self):
        # SPEC K7
        # the paste's 3 ghosts are there for the wait read after it in the same look
        s = self.sim()
        got = sim.play(s, "from tl-x\npaste a.bp @0,0 as a\n[ when ghosts>=3, save seen ]\n",
                       None, self.run)
        self.assertIn(f"[  3]     8h42m tick  {self.BASE}  sim: saved state seen at tick "
                      f"{self.BASE}", got)
        self.assertEqual(s.t, self.BASE)

    def test_plain_stock_is_unchanged(self):
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when {self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on two when {self.AM}>=3 do paste b.bp @0,0 as b\nend +1m\n",
                       None, self.run)
        fires = [ln for ln in got if " fires" in ln]
        self.assertEqual(len(fires), 2)
        for ln in fires:
            self.assertIn("8h42m30s", ln)
            self.assertIn("assembling-machine-1 3", ln)


class UnfiredTest(unittest.TestCase):
    """exp10 (12-09): at a play's end each trigger that never fired says which of its tests
    failed at its last look, and with what value; the runner keeps the same in play.json."""

    BASE = FreeStockTest.BASE
    AM = FreeStockTest.AM

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-unfired-")
        self.addCleanup(shutil.rmtree, self.run, True)
        with open(os.path.join(self.run, "a.bp"), "w") as fh:
            fh.write("a")

    def sim(self):
        return FreeStockTest.sim(self)

    def never(self, lines):
        return [ln for ln in lines if " never fired;" in ln and ln.startswith("sim: on ")]

    def test_one_fires_one_never_does(self):
        # SPEC K9
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when free:{self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on two when {self.AM}>=9 and fired:one do save y\nend +1m\n",
                       None, self.run)
        self.assertIn("play: statements at the end: 1 of 2 done; never done: two", got)
        self.assertEqual(self.never(got), [
            "sim: on two never fired; at 8h43m it waited on: assembling-machine-1>=9 (3); "
            "held: fired:one (true)"])
        self.assertEqual(got[-1], self.never(got)[0])

    def test_an_or_and_a_not(self):
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when free:{self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on o when {self.AM}>=9 or (ghosts>=5 and fired:one) do save z\n"
                          f"on n when not fired:one do save w\nend +1m\n", None, self.run)
        # n fired at its arming (one had not), so only o is named
        self.assertEqual(self.never(got), [
            "sim: on o never fired; at 8h43m it waited on: assembling-machine-1>=9 (3) or "
            "ghosts>=5 (3)"])
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when free:{self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on two when fired:one do save x\n"
                          f"on n when ghosts>=1 and not (fired:one or {self.AM}>=9) do save w\n"
                          "end +1m\n", None, self.run)
        self.assertEqual(self.never(got), [
            "sim: on n never fired; at 8h43m it waited on: not fired:one (true); "
            "held: ghosts>=1 (3)"])

    def test_a_free_test(self):
        s = self.sim()
        got = sim.play(s, f"from tl-x\non one when free:{self.AM}>=3 do paste a.bp @0,0 as a\n"
                          f"on f when free:{self.AM}>=4 do save w\nend +1m\n", None, self.run)
        self.assertEqual(self.never(got), [
            "sim: on f never fired; at 8h43m it waited on: free:assembling-machine-1>=4 "
            "(0: stock 3, owed 3)"])

    def test_an_error_ends_the_play_with_the_lines_too(self):
        s = self.sim()
        said = []
        with self.assertRaises(sim.SimError):
            # the when line's test reads an item the game hasn't: an error 20 s in
            sim.play(s, f"from tl-x\non f when free:{self.AM}>=4 do save w\n"
                        "[ at +20s, when zz>=1, save q ]\n", None, self.run, say=said.append)
        self.assertEqual(self.never(said), [
            "sim: on f never fired; at 8h42m20s it waited on: free:assembling-machine-1>=4 "
            "(0: stock 0, owed 0)"])

    def test_the_runner_keeps_them_in_play_json(self):
        plan = os.path.join(self.run, "plan")
        os.makedirs(plan)
        script = os.path.join(plan, "p.sim")
        with open(script, "w") as fh:
            fh.write(f"from tl-x\non one when {self.AM}>=3 do save x\n"
                     f"on two when free:{self.AM}>=9 do save y\nend +1m\n")
        s = self.sim()
        pb = sim.Playback(s)
        pb.write({"status": "starting", "kind": "play", "script": script,
                  "log": script[:-4] + ".log", "jsonl": script[:-4] + ".jsonl", "log_start": 0,
                  "spawned": 1000.0, "pid": os.getpid(), "tick": None, "end": None})
        self.assertEqual(sim.run_detached(s, script, None), 0)
        info = pb.info()
        self.assertEqual(info["status"], "done")
        line = ("sim: on two never fired; at 8h43m it waited on: free:assembling-machine-1>=9 "
                "(3: stock 3, owed 0)")
        self.assertEqual(info["unfired"], [{"name": "two", "line": 3, "tick": self.BASE + 3600,
                                            "failed": ["free:assembling-machine-1>=9 "
                                                       "(3: stock 3, owed 0)"],
                                            "held": [], "text": line}])
        out = []
        pb.follow(out.append, wait=0)
        self.assertEqual(self.never(out), [line])        # from the log
        out = []
        pb.follow(out.append, wait=0)                    # the log read past: from play.json
        self.assertEqual(self.never(out), [line])
        self.assertTrue(out[-1].startswith("play: finished p.sim"), out)


class PlayAssertTest(unittest.TestCase):
    """5.0.21 (exp10): ``fired:X+10s`` (X fired at least 10 game seconds ago; plain ``fired:X``
    still holds in X's own look), and a trigger's ``stop "REASON"`` and ``warn "TEXT"``."""

    BASE = 1879200                                 # tl-x: 8h42m

    def setUp(self):
        import shutil
        self.run = tempfile.mkdtemp(prefix="fksim-assert-")
        self.addCleanup(shutil.rmtree, self.run, True)

    def fires(self, lines):
        """{trigger: the tick it fired at} from a play's lines."""
        import re
        got = {}
        for ln in lines:
            m = re.match(r"^\[\s*\d+\]\s+\S+ tick\s+(\d+)  sim: on (\S+) fires", ln)
            if m:
                got.setdefault(m.group(2), int(m.group(1)))
        return got

    def test_the_words(self):
        self.assertEqual(sim._test_word("fired:sw_req"), ("fired", "sw_req"))
        self.assertEqual(sim._test_word("fired:sw_req+10s"), ("fired", "sw_req", 600))
        self.assertEqual(sim._test_word("fired:a+1m"), ("fired", "a", 3600))
        self.assertEqual(sim._leaf_text(("fired", "a", 5400)), "fired:a+1m30s")
        self.assertEqual(sim._leaf_text(("fired", "a")), "fired:a")
        for w in ("fired:a+", "fired:+10s", "fired:a+ten"):
            with self.assertRaises(sim.SimError):
                sim._test_word(w)
        self.assertEqual(acts('on ab when time>=10m and not fired:boot do '
                              'stop "boot not built by 0:10"'),
                         [("stop", ["boot not built by 0:10"])])
        self.assertEqual(acts("on w when fired:x+10s do warn 'late'; save y"),
                         [("warn", ["late"]), ("save", ["y"])])
        with self.assertRaises(sim.SimError):
            sim.plan_parse("on w when time>=1m do warn")

    def test_plain_fired_holds_in_the_same_look(self):
        got = sim.play(FakeSim(self.run), "from tl-x\non a when time>=8h42m10s do save x\n"
                                          "on b when fired:a do save y\nend +1m\n", None, self.run)
        self.assertEqual(self.fires(got), {"a": self.BASE + 600, "b": self.BASE + 600})

    def test_fired_plus_waits_that_long(self):
        got = sim.play(FakeSim(self.run), "from tl-x\non a when time>=8h42m10s do save x\n"
                                          "on b when fired:a+10s do save y\n"
                                          "on c when fired:a+15s do save z\nend +1m\n",
                       None, self.run)
        # a fires at the 10 s look; b at the next look, 10 s on; c at the look after 15 s
        self.assertEqual(self.fires(got), {"a": self.BASE + 600, "b": self.BASE + 1200,
                                           "c": self.BASE + 1800})
        self.assertTrue(any("sim: on b fires: fired:a+10s; a fired 10s ago" in ln for ln in got),
                        got)
        # never fired: the report names how long ago
        got = sim.play(FakeSim(self.run), "from tl-x\non a when time>=8h42m50s do save x\n"
                                          "on b when fired:a+1m do save y\nend +1m\n",
                       None, self.run)
        self.assertIn("sim: on b never fired; at 8h43m it waited on: fired:a+1m (10s ago)", got)

    def script(self, text):
        plan = os.path.join(self.run, "plan")
        os.makedirs(plan, exist_ok=True)
        path = os.path.join(plan, "p.sim")
        with open(path, "w") as fh:
            fh.write(text)
        return path

    def runner(self, s, script):
        pb = sim.Playback(s)
        pb.write({"status": "starting", "kind": "play", "script": script,
                  "log": script[:-4] + ".log", "jsonl": script[:-4] + ".jsonl", "log_start": 0,
                  "spawned": 1000.0, "pid": os.getpid(), "tick": None, "end": None})
        self.assertEqual(sim.run_detached(s, script, None), 0)
        return pb

    def test_stop_ends_the_play_as_fk_sim_stop_does(self):
        script = self.script("from tl-x\non boot when time>=9h do save b\n"
                             'on assert_boot when time>=8h43m and not fired:boot do '
                             'stop "boot not built by 8:43"; save never\n'
                             "on late when time>=8h43m do save late\nend +5m\n")
        s = FakeSim(self.run)
        pb = self.runner(s, script)
        info = pb.info()
        at = self.BASE + 3600
        self.assertEqual(info["status"], "stopped")
        self.assertEqual(info["tick"], at)
        self.assertEqual(info["stop"], {"by": "trigger", "trigger": "assert_boot", "line": 3,
                                        "reason": "boot not built by 8:43", "tick": at})
        with open(script[:-4] + ".log") as fh:
            log = fh.read().splitlines()
        self.assertIn(f"[  3]     8h43m tick  {at}  sim: stopped by assert_boot: boot not built "
                      "by 8:43 (at 8h43m)", log)
        # the play ended in that look: no more time, no later action or trigger
        self.assertEqual([c for c in s.calls if c[0] == "save"], [])
        self.assertEqual(s.t, at)
        # the never-fired report still comes
        self.assertTrue(any(ln.startswith("sim: on boot never fired;") for ln in log), log)
        self.assertTrue(any(ln.startswith("sim: on late never fired;") for ln in log), log)
        self.assertEqual([r["name"] for r in info["unfired"]], ["boot", "late"])
        self.assertEqual(log[-1], f"play: stopped at tick {at} (8h43m) by trigger assert_boot: "
                                  "boot not built by 8:43")
        out = []
        pb.follow(out.append, wait=0, every=True)
        self.assertEqual(out[-1], f"play: stopped p.sim at tick {at} (8h43m) by trigger "
                                  "assert_boot (line 3): boot not built by 8:43; the planner "
                                  "stays up, paused there (fk sim stop again stops it)")

        # fk sim stop at the same tick leaves the game the same: up, at that tick, the same
        # calls made (no run past it, nothing unpaused)
        class Stopped(FakeSim):
            def run(self, ticks=None, until=None, wait_s=None):
                got = super().run(ticks, until, wait_s)
                if self.t >= at:
                    with open(os.path.join(self.root, "play.stop"), "w") as fh:
                        fh.write("now")
                return got
        script2 = self.script("from tl-x\non boot when time>=9h do save b\nend +5m\n")
        u = Stopped(self.run)
        pb2 = self.runner(u, script2)
        info2 = pb2.info()
        self.assertEqual(info2["status"], "stopped")
        self.assertEqual(info2["stop"], {"by": "fk sim stop", "tick": at})
        self.assertEqual((u.t, u.up, u.calls), (s.t, s.up, s.calls))
        out = []
        pb2.follow(out.append, wait=0)
        self.assertEqual(out[-1], f"play: stopped p.sim at tick {at} (8h43m) (fk sim stop); the "
                                  "planner stays up, paused there (fk sim stop again stops it)")

    def test_stop_from_play_raises_trigger_stop(self):
        with self.assertRaises(sim.TriggerStop) as cm:
            sim.play(FakeSim(self.run), "from tl-x\non s when time>=8h42m20s do stop\nend +1m\n",
                     None, self.run)
        self.assertIsInstance(cm.exception, sim.PlayStopped)
        self.assertEqual((cm.exception.tick, cm.exception.name, cm.exception.reason),
                         (self.BASE + 1200, "s", ""))

    def test_warn_says_and_plays_on(self):
        script = self.script("from tl-x\non w repeat 20s when time>=8h42m30s do "
                             'warn "boot is late"\nend +1m\n')
        s = FakeSim(self.run)
        pb = self.runner(s, script)
        self.assertEqual(pb.info()["status"], "done")
        self.assertEqual(s.t, self.BASE + 3600)
        with open(script[:-4] + ".log") as fh:
            warns = [ln for ln in fh.read().splitlines() if "WARNING" in ln]
        self.assertEqual(warns, [
            f"[  2]  8h42m30s tick  {self.BASE + 1800}  sim: WARNING from w: boot is late "
            "(at 8h42m30s)",
            f"[  2]  8h42m50s tick  {self.BASE + 3000}  sim: WARNING from w: boot is late "
            "(at 8h42m50s)"])


class StockForDesignTest(unittest.TestCase):
    """5.0.1 (exp10): fk sim start reads what the planner holds into the game folder's out/, for
    its builds' --hand any and --pole any, where no read is there; a read that is there stands."""

    def test_reads_what_is_missing_and_keeps_what_is_there(self):
        import shutil
        from unittest import mock
        d = tempfile.mkdtemp(prefix="fksimstock-")
        self.addCleanup(shutil.rmtree, d, True)
        game = os.path.join(d, "game")
        os.makedirs(os.path.join(game, "out"))
        with open(os.path.join(game, "out", "stock.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        s = sim.Sim(d)
        ran = []
        with mock.patch.object(sim, "game_command", lambda _s, args: ran.append(args) or "ok"):
            said = sim.stock_for_design(s)
        self.assertEqual(ran, [["avail", "--save"]])
        self.assertIn("out/avail.json read from the planner", said[0])
        self.assertIn("out/stock.json kept", said[1])
