"""What a play records (K18-K23), the planner game's parts that need no server (K10-K12), and
``fk sim`` as far as it runs offline (K6, K17, K23).
"""
import contextlib
import io
import json
import os
import sys
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

from fk import cli
from fk.planner import game as PG, record as R
from fk.planner.record import ActionRow, IntervalRow, PlayRecord, ViewRow
from fk.report import Misuse
from tests._marks import xfail

M = 3600


def iv(tick, made=None, used=None, stands=None, ghosts=None, robots=(0, 0), research=()):
    return IntervalRow(tick, made or {}, used or {}, stands or {}, ghosts or {}, robots, research)


def rec_a():
    return PlayRecord(
        actions=(ActionRow("mine", 2, "mine: paste drill.fkp @0,0", 0, 0, None, 1200),
                 ActionRow(None, 3, "warn hi", 600, 600),
                 ActionRow("smelt", 4, "smelt: paste smelt.fkp @9,0", 2 * M, 2 * M)),
        intervals=(iv(0), iv(M, {"iron-ore": 10}, {"coal": 1}),
                   iv(2 * M, {"iron-ore": 25, "iron-plate": 3}, {"coal": 2}),
                   iv(3 * M, {"iron-ore": 40, "iron-plate": 9}, {"coal": 3})),
        undone=("sim: line 9 never done: warn x; it never acted",), ended=3 * M)


def rec_b():
    return PlayRecord(
        actions=(ActionRow("mine", 2, "mine: paste drill.fkp @0,0", 0, 0),
                 ActionRow("extra", 5, "extra: warn z", 60, 60)),
        intervals=(iv(0), iv(M, {"iron-ore": 10}, {"coal": 1}),
                   iv(2 * M, {"iron-ore": 20}, {"coal": 2})),
        ended=2 * M)


# -- K23 comparing two plays ----------------------------------------------------------------------

class CompareTest(unittest.TestCase):
    def test_K23_each_named_action_with_when_it_was_done_in_each(self):
        c = R.compare(rec_a(), rec_b())
        self.assertEqual(c.actions, (("mine", 0, 0), ("smelt", 2 * M, None),
                                     ("extra", None, 60)))

    def test_K23_each_items_totals_at_the_same_game_times(self):
        c = R.compare(rec_a(), rec_b())
        self.assertEqual({t for t, *_ in c.totals}, {M, 2 * M})     # only times both reached
        row = [r for r in c.totals if r[0] == 2 * M and r[1] == "iron-ore"][0]
        self.assertEqual(row, (2 * M, "iron-ore", 25, 20, 0, 0))
        plate = [r for r in c.totals if r[0] == 2 * M and r[1] == "iron-plate"][0]
        self.assertEqual(plate[2:4], (3, 0))
        coal = [r for r in c.totals if r[0] == M and r[1] == "coal"][0]
        self.assertEqual(coal[4:], (1, 1))

    def test_K23_the_lines_say_where_totals_differ(self):
        c = R.compare(rec_a(), rec_b())
        self.assertIn("mine: done at 0h00m in a, 0h00m in b", c.lines)
        self.assertIn("smelt: done at 0h02m in a, - in b", c.lines)
        self.assertTrue(any("differ, first at 0h02m" in x for x in c.lines), c.lines)
        self.assertIn("0h02m iron-ore: made 25 / 20", c.lines)

    def test_K23_a_play_compared_with_itself_is_the_same(self):
        c = R.compare(rec_a(), rec_a())
        self.assertTrue(any("the same in both plays" in x for x in c.lines))
        self.assertTrue(all(r[2] == r[3] and r[4] == r[5] for r in c.totals))

    def test_K23_no_common_time_no_totals(self):
        c = R.compare(PlayRecord(), rec_a())
        self.assertEqual(c.totals, ())
        self.assertTrue(any("no game time both plays reached" in x for x in c.lines))

    def test_K23_totals_at_a_time_one_play_did_not_sample_use_its_row_before(self):
        a = PlayRecord(intervals=(iv(0), iv(M, {"x": 5}), iv(2 * M, {"x": 9})))
        b = PlayRecord(intervals=(iv(0), iv(M + 600, {"x": 6}), iv(2 * M, {"x": 9})))
        c = R.compare(a, b)
        at = {(t, i): (ma, mb) for t, i, ma, mb, _u, _v in c.totals}
        self.assertEqual(at[(M, "x")], (5, 0))
        self.assertEqual(at[(M + 600, "x")], (5, 6))


# -- K22 the record is data; tables are made from it -------------------------------------------------

class RowsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-rec-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_K22_one_row_for_each_interval_and_each_action(self):
        rows = R.to_rows(rec_a())
        kinds = [r["row"] for r in rows]
        self.assertEqual(kinds.count("action"), 3)
        self.assertEqual(kinds.count("interval"), 4)
        self.assertEqual(kinds.count("undone"), 1)
        self.assertEqual(rows[-1], {"row": "end", "tick": 3 * M})

    def test_K22_rows_are_plain_json(self):
        r = PlayRecord(views=(ViewRow(60, 3, "read 0,0,1,1", {"n": 1}),))
        json.dumps(R.to_rows(rec_a()) + R.to_rows(r))

    def test_K22_saved_and_loaded_the_record_is_the_same(self):
        path = os.path.join(self.dir, "a.jsonl")
        R.save(rec_a(), path)
        self.assertEqual(R.load(path), rec_a())

    def test_K22_saved_as_one_json_row_a_line(self):
        path = os.path.join(self.dir, "a.jsonl")
        R.save(rec_a(), path)
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), len(R.to_rows(rec_a())))
        for line in lines:
            self.assertIsInstance(json.loads(line), dict)

    def test_K22_the_table_is_made_from_the_record_alone(self):
        path = os.path.join(self.dir, "a.jsonl")
        R.save(rec_a(), path)
        self.assertEqual(R.table(R.load(path)), R.table(rec_a()))

    def test_K22_the_table_has_a_row_a_minute_with_what_the_minute_made(self):
        lines = R.table(rec_a(), items=["iron-ore"])
        self.assertEqual(lines[0].split(), ["time", "iron-ore", "ghosts", "robots", "research"])
        rows = [x.split() for x in lines if x[:1].isdigit()]
        # K27: the time to the second; the first row has no row above it to count from
        self.assertEqual([r[:2] for r in rows], [["0h00m00s", "-"], ["0h01m00s", "10"],
                                                 ["0h02m00s", "15"], ["0h03m00s", "15"]])

    def test_K22_the_table_has_a_line_at_each_action_and_each_statement_never_done(self):
        lines = R.table(rec_a())
        self.assertTrue(any("0h02m00s smelt: paste smelt.fkp" in x for x in lines), lines)
        self.assertTrue(any("never done: sim: line 9" in x for x in lines))

    def test_K22_unasked_the_table_shows_the_items_made_most(self):
        head = R.table(rec_a())[0].split()
        self.assertEqual(head[1:3], ["iron-ore", "iron-plate"])


# -- K19 K20 the sample ---------------------------------------------------------------------------------

class SampleGame:
    """The calls ``record.sample`` makes on a game."""
    force, surface = "lab", "lab"

    def __init__(self, reply, file=None):
        self.reply, self.file, self.sent = reply, file, []
        if file is not None:
            self.read_script_output = lambda tag: self.file

    def lua(self, code):
        self.sent.append(code)
        return self.reply


class SampleTest(unittest.TestCase):
    def test_K19_a_sample_reads_made_used_stands_ghosts_robots_research(self):
        g = SampleGame(json.dumps({"tick": 7200, "made": {"iron-plate": 4}, "used": {"coal": 2},
                                   "stands": {"stone-furnace": 1}, "ghosts": {"inserter": 3},
                                   "robots": [2, 8], "research": ["automation", 0.25,
                                                                  ["logistics"]]}))
        row = R.sample(g)
        self.assertEqual(row, IntervalRow(7200, {"iron-plate": 4}, {"coal": 2},
                                          {"stone-furnace": 1}, {"inserter": 3}, (2, 8),
                                          ("automation", 0.25, ("logistics",)),
                                          {}, {k: {} for k in R.ALERTS}, owed={}, power={}))

    def test_K19_K25_a_sample_reads_the_networks_stock_and_the_alerts(self):
        g = SampleGame(json.dumps({"tick": 60, "made": [], "used": [], "stands": [], "ghosts": [],
                                   "robots": [0, 0], "research": ["", 0, {}],
                                   "stock": {"iron-plate": 50, "inserter:rare": 2},
                                   "alerts": {"lost": {"land-mine": 3}, "kills": [],
                                              "no-material": {"gun-turret": 1}}}))
        row = R.sample(g)
        self.assertEqual(row.stock, {"iron-plate": 50, "inserter:rare": 2})
        self.assertEqual(row.alerts, {**{k: {} for k in R.ALERTS}, "lost": {"land-mine": 3},
                                      "no-material": {"gun-turret": 1}})
        back = R.from_rows(R.to_rows(R.PlayRecord(intervals=(row,))))
        self.assertEqual(back.intervals[0].stock, row.stock)
        self.assertEqual(back.intervals[0].alerts, row.alerts)
        self.assertIn("get_kill_count_statistics", g.sent[0])
        self.assertIn("get_contents", g.sent[0])

    def test_K19_lua_empty_tables_are_empty(self):
        g = SampleGame(json.dumps({"tick": 1, "made": [], "used": [], "stands": [],
                                   "ghosts": [], "robots": [0, 0], "research": ["", 0, {}]}))
        row = R.sample(g)
        self.assertEqual((row.made, row.used, row.stands, row.ghosts, row.research),
                         ({}, {}, {}, {}, ("", 0.0, ())))

    def test_K19_a_long_answer_comes_back_by_the_script_output_file(self):
        g = SampleGame("file", file=json.dumps({"tick": 5, "made": {"x": 1}}))
        self.assertEqual(R.sample(g).made, {"x": 1})
        self.assertIn("helpers.write_file", g.sent[0])

    def test_K19_an_answer_that_is_not_json_is_an_error_saying_what_came(self):
        with self.assertRaises(RuntimeError) as cm:
            R.sample(SampleGame("no force or surface"))
        self.assertIn("no force or surface", str(cm.exception))

    def test_K19_the_sample_is_of_the_games_force_and_surface(self):
        g = SampleGame(json.dumps({"tick": 1}))
        g.force, g.surface = "my-force", "my-surface"
        R.sample(g)
        self.assertIn('game.forces["my-force"]', g.sent[0])
        self.assertIn('game.get_surface("my-surface")', g.sent[0])

    def test_K20_no_list_of_watched_names_is_built_in(self):
        g = SampleGame(json.dumps({"tick": 1, "made": {"never-heard-of-it": 1}}))
        self.assertEqual(R.sample(g).made, {"never-heard-of-it": 1})
        for name in ("iron", "copper", "plate", "furnace", "belt"):
            self.assertNotIn(name, R.SAMPLE_LUA)

    def test_K19_one_row_a_game_minute(self):
        self.assertEqual(R.INTERVAL_TICKS, 3600)


# -- K10-K12 the planner game, as far as it goes without a server ------------------------------------

class FakeRcon:
    def __init__(self, tick=0):
        self.tick, self.sent, self.closed = tick, [], False

    def lua(self, code):
        self.sent.append(code)
        if code.strip() == "rcon.print(game.tick)":
            return str(self.tick)
        if "ticks_to_run = " in code:
            self.tick += int(code.split("ticks_to_run = ")[1].split()[0])
            return "ok"
        if "rcon.print(game.ticks_to_run)" in code:
            return "0"
        if "rcon.print(game.speed)" in code:
            return "1"
        return ""

    def close(self):
        self.closed = True


NO_EXE = os.path.join(tempfile.gettempdir(), "no-such-dir", "factorio.exe")


class PlannerGameTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-planner-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def planner(self, rcon=None):
        return PG.PlannerGame(rcon, self.dir, exe=NO_EXE)

    def state(self, pid, **more):
        root = os.path.join(self.dir, "planner")
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, "state.json"), "w") as f:
            json.dump(dict(pid=pid, port=1, rcon_port=2, **more), f)

    def test_K13_the_planner_is_a_free_game_of_its_own_kind(self):
        g = self.planner()
        self.assertEqual((g.kind, g.free), ("planner", True))
        self.assertEqual((g.surface, g.force), ("lab", "lab"))

    def test_K10_its_files_are_in_the_folders_planner_folder(self):
        g = self.planner()
        root = os.path.join(self.dir, "planner")
        self.assertEqual(g.root, root)
        self.assertEqual(g.saves_dir, os.path.join(root, "write", "saves"))
        self.assertEqual(g.save_path("s1"), os.path.join(root, "write", "saves", "s1.zip"))

    def test_K10_running_is_none_with_no_state_or_a_dead_process(self):
        self.assertIsNone(PG.running(self.dir))
        self.state(pid=0)
        self.assertIsNone(PG.running(self.dir))

    def test_K10_running_reads_state_json_while_its_process_lives(self):
        # the state names the executable its pid runs: this process stands in for the game
        self.state(pid=os.getpid(), exe=sys.executable, save="start")
        self.assertEqual(PG.running(self.dir)["save"], "start")

    def test_K10_start_refuses_when_the_planner_already_runs(self):
        self.state(pid=os.getpid(), exe=sys.executable)
        with self.assertRaises(Misuse) as cm:
            PG.start(self.dir, factorio=NO_EXE)
        self.assertIn("already running", str(cm.exception))

    def test_K10_start_with_a_map_that_is_not_there_is_refused(self):
        with self.assertRaises(Misuse):
            PG.start(self.dir, map_file=os.path.join(self.dir, "nope.zip"), factorio=NO_EXE)

    def test_K10_start_with_no_game_executable_is_refused_and_starts_nothing(self):
        with self.assertRaises(Misuse) as cm:
            PG.start(self.dir, factorio=NO_EXE)
        self.assertIn("no Factorio", str(cm.exception))
        self.assertIsNone(PG.running(self.dir))

    def test_K10_attach_refuses_when_nothing_runs(self):
        with self.assertRaises(Misuse) as cm:
            PG.attach(self.dir, factorio=NO_EXE)
        self.assertIn("not running", str(cm.exception))

    def test_K10_the_planners_own_scenario_is_a_lab_force_with_everything_researched(self):
        path = os.path.join(os.path.dirname(PG.__file__), "scenario", PG.SCENARIO,
                            "control.lua")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn('LAB = "lab"', text)
        self.assertIn("game.create_force(LAB)", text)
        self.assertIn("research_all_technologies()", text)
        self.assertIn("generate_with_lab_tiles = true", text)

    def test_K12_saves_lists_the_save_states_by_name(self):
        g = self.planner()
        os.makedirs(g.saves_dir)
        for n in ("start", "b", "a"):
            open(g.save_path(n), "w").close()
        open(os.path.join(g.saves_dir, "start.record.jsonl"), "w").close()
        self.assertEqual(g.saves(), ("a", "b", "start"))

    def test_K12_no_saves_folder_no_saves(self):
        self.assertEqual(self.planner().saves(), ())

    def test_K12_a_save_states_name_is_one_word(self):
        g = self.planner(FakeRcon())
        for bad in ("two words", "a/b", "", "c:d"):
            with self.assertRaises(Misuse):
                g.save(bad)
        self.assertEqual(g.rcon.sent, [])

    def test_K12_loading_a_save_state_that_is_not_there_is_refused_naming_the_saves(self):
        g = self.planner(FakeRcon())
        os.makedirs(g.saves_dir)
        open(g.save_path("start"), "w").close()
        with self.assertRaises(Misuse) as cm:
            g.load("nope")
        self.assertIn("start", str(cm.exception))

    def test_X17_a_save_states_record_is_put_back_when_it_loads(self):
        g = self.planner()
        os.makedirs(g.saves_dir)
        with open(g.record_path("s1"), "w") as f:
            f.write('{"cell": [0, 0]}\n')
        with open(os.path.join(self.dir, "record.jsonl"), "w") as f:
            f.write("later\n")
        g._restore_record("s1")
        with open(os.path.join(self.dir, "record.jsonl")) as f:
            self.assertEqual(f.read(), '{"cell": [0, 0]}\n')
        g._restore_record("s2")                 # saved with no record: none now
        self.assertFalse(os.path.exists(os.path.join(self.dir, "record.jsonl")))

    def test_K11_run_to_moves_time_on_by_ticks_to_run_with_the_game_paused(self):
        g = self.planner(FakeRcon(tick=100))
        self.assertEqual(g.run_to(700), 700)
        move = [c for c in g.rcon.sent if "ticks_to_run = " in c]
        self.assertEqual(len(move), 1)
        self.assertIn("game.tick_paused = true", move[0])
        self.assertIn("ticks_to_run = 600", move[0])

    def test_K11_run_to_asks_until_no_tick_is_left_and_soon_after(self):
        class Slow(FakeRcon):
            """A game that takes a moment for its ticks."""
            def lua(self, code):
                if "ticks_to_run = " in code:
                    self.end = time.monotonic() + 0.2
                if "rcon.print(game.ticks_to_run)" in code:
                    self.sent.append(code)
                    return str(max(0, round((self.end - time.monotonic()) * 3000)))
                if "rcon.print(game.speed)" in code:
                    return "1000"
                return super().lua(code)
        g = self.planner(Slow(tick=0))
        t = time.monotonic()
        self.assertEqual(g.run_to(600), 600)
        self.assertLess(time.monotonic() - t, 0.2 + 0.1)
        self.assertLess(len(g.rcon.sent), 100)

    def test_K12_a_save_is_waited_for_until_the_game_has_put_it_in_place(self):
        g = self.planner()
        os.makedirs(g.saves_dir)
        with open(os.path.join(self.dir, "record.jsonl"), "w") as f:
            f.write("a row\n")

        class Writes(FakeRcon):
            """Writes a save as the game does: beside its place, then moved there."""
            def lua(self, code):
                if "game.server_save" not in code:
                    return super().lua(code)
                self.n = getattr(self, "n", 0) + 1

                def write():
                    time.sleep(0.05)
                    with open(g.save_path("s1.tmp"), "w") as f:
                        f.write(f"save {self.n}")
                        time.sleep(0.05)
                    os.replace(g.save_path("s1.tmp"), g.save_path("s1"))
                threading.Thread(target=write).start()
                return str(self.tick)
        g.rcon = Writes(tick=77)
        for n in (1, 2):
            t = time.monotonic()
            self.assertEqual(g.save("s1"), 77)
            self.assertLess(time.monotonic() - t, 0.4)
            with open(g.save_path("s1")) as f:
                self.assertEqual(f.read(), f"save {n}")
        self.assertTrue(os.path.exists(g.record_path("s1")))
        with mock.patch.object(PG, "SAVE_S", 0.05), self.assertRaises(PG.link.LinkError):
            g.rcon = FakeRcon()
            g.save("s2")

    def test_X17_a_file_the_game_writes_is_read_once_it_is_whole(self):
        g = self.planner()
        path = os.path.join(g.script_output, "fk", "a.json")
        os.makedirs(os.path.dirname(path))

        def write():
            with open(path, "w") as f:
                f.write('{"a": [1, ')
                f.flush()
                time.sleep(0.1)
                f.write("2.5]}")
        threading.Thread(target=write).start()
        self.assertEqual(json.loads(g.read_script_output("fk/a.json")), {"a": [1, 2.5]})
        self.assertFalse(os.path.exists(path))
        with self.assertRaises(PG.link.LinkError):
            g.read_script_output("fk/a.json", 0.02)

    def test_K11_run_to_now_moves_nothing(self):
        g = self.planner(FakeRcon(tick=100))
        g.run_to(100)
        self.assertFalse(any("ticks_to_run =" in c for c in g.rcon.sent))

    def test_K11_run_to_a_past_tick_is_refused(self):
        g = self.planner(FakeRcon(tick=100))
        with self.assertRaises(Misuse):
            g.run_to(50)

    def test_K11_speed_is_from_a_hundredth_to_the_most(self):
        g = self.planner(FakeRcon())
        for bad in (0, 0.001, PG.MAX_SPEED + 1):
            with self.assertRaises(Misuse):
                g.speed(bad)
        g.speed(8)
        self.assertIn("game.speed = 8.0", g.rcon.sent[-1])


# -- fk sim, offline ------------------------------------------------------------------------------

def run_cli(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = cli.main(list(argv))
    return code, out.getvalue()


class SimCliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-sim-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_K23_sim_compare_two_written_records_by_path(self):
        a, b = os.path.join(self.dir, "a.jsonl"), os.path.join(self.dir, "b.jsonl")
        R.save(rec_a(), a)
        R.save(rec_b(), b)
        code, out = run_cli("sim", "compare", a, b, "--folder", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("smelt: done at 0h02m in a, - in b", out)

    def test_K23_sim_compare_takes_names_in_the_folders_plays(self):
        os.makedirs(os.path.join(self.dir, "plays"))
        R.save(rec_a(), os.path.join(self.dir, "plays", "one.jsonl"))
        R.save(rec_a(), os.path.join(self.dir, "plays", "two.jsonl"))
        code, out = run_cli("sim", "compare", "one", "two.jsonl", "--folder", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("the same in both plays", out)

    def test_K23_sim_compare_of_a_record_that_is_not_there_is_a_misuse(self):
        code, out = run_cli("sim", "compare", "one", "two", "--folder", self.dir)
        self.assertEqual(code, 2)
        self.assertIn("no play record", out)

    def test_K23_sim_compare_takes_two_records(self):
        code, _out = run_cli("sim", "compare", "one", "--folder", self.dir)
        self.assertEqual(code, 2)

    def test_K5_sim_play_check_reads_the_plan_and_starts_no_game(self):
        path = os.path.join(self.dir, "p.plan")
        with open(path, "w") as f:
            f.write("end 1h\n[at 1m, warn hi]\n")
        code, out = run_cli("sim", "play", path, "--check", "--folder", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("the plan reads", out)
        self.assertIsNone(PG.running(self.dir))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "planner")))

    def test_K5_sim_play_of_a_plan_refused_names_the_file_and_line(self):
        path = os.path.join(self.dir, "p.plan")
        with open(path, "w") as f:
            f.write("warn hi\nwhen made iron-plate >= 1\n")
        code, out = run_cli("sim", "play", path, "--folder", self.dir)
        self.assertEqual(code, 2)
        self.assertIn(f"{path}:2:", out)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "planner")))

    def test_K6_sim_stop_with_none_running_says_so(self):
        code, out = run_cli("sim", "stop", "--folder", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("the planner is not running", out)

    def test_K12_sim_save_load_saves_need_a_running_planner(self):
        for argv in (("save", "x"), ("load", "x"), ("saves",)):
            code, out = run_cli("sim", *argv, "--folder", self.dir)
            self.assertEqual(code, 2, argv)
            self.assertIn("not running", out)

    def test_K17_sim_takes_only_its_words(self):
        code, _out = run_cli("sim", "explode", "--folder", self.dir)
        self.assertEqual(code, 2)

    def test_K17_every_plan_action_word_is_a_command_with_the_same_word(self):
        from fk.game.write import ACTIONS
        for w in ACTIONS:
            self.assertIn(w, cli.COMMANDS, w)

    def test_K17_every_plan_action_is_also_a_command(self):
        from fk.planner.plan import ACTION_WORDS
        sim = ("start", "stop", "play", "save", "load", "saves", "compare")
        missing = [w for w in ACTION_WORDS if w not in cli.COMMANDS and w not in sim]
        self.assertEqual(missing, [])

    def test_K17_a_write_command_with_sim_and_no_planner_is_a_misuse(self):
        code, out = run_cli("remove", "0,0,1,1", "--sim", "--folder", self.dir)
        self.assertEqual(code, 2)
        self.assertIn("not running", out)


if __name__ == "__main__":
    unittest.main()
