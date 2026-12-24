"""What a play's checkpoints hold, how they are found again (K8) and how long they stay (K38)."""
import contextlib
import io
import json
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

from fk import cli
from fk.planner import checkpoints as CP, game as PG, record as R
from fk.planner.plan import parse
from fk.planner.play import play
from tests._fake_planner import FakePlanner, rising

M = 3600
HOUR = 3600.0
TEXT = "from start\nend 10m\n[at 2m, a: warn one, at 4m, read 0,0,4,4, at 6m, b: warn {b}]"


def rows_of(rec):
    return [r for r in R.to_rows(rec) if r["row"] != "end"]


class Planner(FakePlanner):
    def load(self, name):
        super().load(name)
        CP.used(self.folder, name)          # as PlannerGame.load does


class Case(unittest.TestCase):
    def setUp(self):
        self.g = Planner(made=rising("iron-plate", 30))
        self.addCleanup(self.g.cleanup)
        self.g.states["start"] = 0
        self.dir = os.path.join(self.g.folder, "checkpoints")
        self.saves = os.path.join(self.g.folder, "planner", "write", "saves")
        os.makedirs(self.saves)

    def play(self, b="two", **kw):
        self.g.loads.clear()
        return play(TEXT.format(b=b), self.g, folder=self.g.folder, **kw)

    def files(self, start):
        return sorted(f for f in os.listdir(self.dir) if f.startswith(start))

    def at(self, tick):
        """The path of the checkpoint saved at ``tick``."""
        return next(os.path.join(self.dir, n + ".json") for n, t in self.g.saved if t == tick)

    def data(self, path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def saved(self, name, hours, size=100):
        """A save state's files, last used so many hours ago."""
        for f in (name + ".zip", name + ".record.jsonl"):
            with open(os.path.join(self.saves, f), "wb") as fh:
                fh.write(b"x" * size)
        self.age(name, hours)

    def age(self, name, hours):
        t = 1_000_000_000 - hours * HOUR
        for p in (os.path.join(self.dir, name), os.path.join(self.dir, name + ".json"),
                  os.path.join(self.saves, name + ".zip"),
                  os.path.join(self.saves, name + ".record.jsonl")):
            if os.path.exists(p):
                os.utime(p, (t, t))

    now = 1_000_000_000


class RowsTest(Case):
    def test_K8_the_rows_are_written_once_for_all_the_checkpoints_of_a_play(self):
        rec = self.play()
        self.assertEqual(len(self.files("rows-")), 1)
        self.assertEqual(len(self.files("play-")), len({n for n, _t in self.g.saved}))
        for path in (self.at(2 * M), self.at(10 * M)):
            self.assertEqual([r["row"] for r in self.data(path)["record"]], ["kept"])
        with open(os.path.join(self.dir, self.files("rows-")[0]), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f]
        self.assertEqual(sum(r["row"] == "interval" for r in rows), len(rec.intervals))
        back = R.from_rows(self.data(self.at(10 * M))["record"])
        self.assertEqual(rows_of(back), json.loads(json.dumps(rows_of(rec))))

    def test_K8_a_checkpoint_gives_the_record_as_it_was_then(self):
        self.play()
        back = R.from_rows(self.data(self.at(2 * M))["record"])
        self.assertEqual([r.words for r in back.actions], ["warn one"])
        self.assertEqual([r.tick for r in back.intervals], [0, M, 2 * M])
        self.assertEqual(back.views, ())

    def test_K8_a_resumed_play_goes_on_from_the_rows_and_does_not_write_them_again(self):
        self.play()
        again = self.play(b="three")
        self.assertEqual(self.g.states[self.g.loads[0]], 4 * M)
        with open(self.rows_after_the_first()) as f:
            first, *rows = [json.loads(x) for x in f]
        self.assertEqual(first["row"], "kept")
        self.assertEqual([r["words"] for r in rows if r["row"] == "action"], ["warn three"])
        self.assertTrue(all(r["tick"] > 4 * M for r in rows if r["row"] == "interval"))
        third = self.play(b="three")                # from the end of the second: two files back
        self.assertEqual(self.g.states[self.g.loads[0]], 10 * M)
        fresh = self.play(b="three", resume=False)
        for rec in (again, third):
            self.assertEqual(json.loads(json.dumps(rows_of(rec))),
                             json.loads(json.dumps(rows_of(fresh))))

    def test_K8_plays_resumed_from_one_another_end_up_with_the_rows_whole_again(self):
        with mock.patch.object(CP, "_DEEP", 2):
            for end in (10, 11, 12, 13):                # each from the end of the one before
                rec = play(TEXT.format(b="two").replace("end 10m", f"end {end}m"), self.g,
                           folder=self.g.folder)
        began = []
        for f in self.files("rows-"):
            with open(os.path.join(self.dir, f)) as fh:
                began.append(json.loads(fh.readline())["row"])
        self.assertEqual(sorted(began), ["action", "action", "kept", "kept"])
        self.assertEqual([n.startswith(CP.PREFIX) for n in self.g.loads],
                         [False, True, True, True])
        self.assertEqual([r.words for r in rec.actions], ["warn one", "warn two"])
        self.assertEqual([r.tick for r in rec.intervals], [M * k for k in range(14)])

    def rows_after_the_first(self):
        paths = [os.path.join(self.dir, f) for f in self.files("rows-")]
        for p in paths:
            with open(p, "rb") as f:
                if f.readline().startswith(b'{"row": "kept"'):
                    return p
        self.fail("no rows file goes on from another")

    def test_K8_a_checkpoint_that_holds_its_rows_itself_is_still_resumed(self):
        self.play()
        for name in self.files("play-"):            # as they were written before
            path = os.path.join(self.dir, name)
            d = self.data(path)
            d["record"] = R.to_rows(R.from_rows(d["record"]))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(d, f)
        for name in self.files("rows-"):
            os.remove(os.path.join(self.dir, name))
        again = self.play(b="three")
        self.assertEqual(self.g.states[self.g.loads[0]], 4 * M)
        self.assertEqual([r.words for r in again.actions], ["warn one", "warn three"])
        self.assertEqual(len(again.views), 1)
        self.assertEqual(again.intervals[0].tick, 0)
        self.play(b="three")
        self.assertEqual(self.g.states[self.g.loads[0]], 10 * M)

    def test_K8_a_checkpoint_whose_rows_are_not_whole_is_not_resumed(self):
        self.play()
        with open(os.path.join(self.dir, self.files("rows-")[0]), "r+b") as f:
            f.truncate(self.data(self.at(4 * M))["record"][0]["bytes"])
        self.play()
        self.assertEqual(self.g.states[self.g.loads[0]], 4 * M)

    def test_K8_a_folder_that_was_moved_resumes_from_its_own_files(self):
        self.play()
        there = tempfile.mkdtemp(prefix="fk-moved-")
        self.addCleanup(shutil.rmtree, there, True)
        shutil.move(self.dir, os.path.join(there, "checkpoints"))
        self.g.loads.clear()
        rec = play(TEXT.format(b="two"), self.g, folder=there)
        self.assertEqual(self.g.states[self.g.loads[0]], 10 * M)
        self.assertEqual(rec.intervals[0].tick, 0)

    def test_K8_rows_cleared_under_a_play_are_written_whole_again(self):
        rows = CP.Rows(self.g.folder)
        rec = R.PlayRecord(intervals=(R.IntervalRow(0, {}, {}, {}, {}),))
        rows.add(rec)
        os.remove(os.path.join(self.dir, self.files("rows-")[0]))
        more = R.PlayRecord(intervals=rec.intervals + (R.IntervalRow(M, {}, {}, {}, {}),))
        self.assertEqual([r.tick for r in R.from_rows([rows.add(more)]).intervals], [0, M])


class LifetimeTest(Case):
    def names(self):
        return {c.name for c in CP.kept(self.g.folder)}

    def test_K38_an_old_checkpoint_goes_with_its_save_state_and_no_other_does(self):
        self.play()
        old, young = (os.path.basename(self.at(t))[:-5] for t in (2 * M, 10 * M))
        for name in self.names():
            self.saved(name, 2)
        self.saved(old, 30)
        self.saved("mine", 900)                     # a save under a name of the player's own
        self.saved("play-again", 900)
        n, size = CP.clear(self.g.folder, self.now, 24 * HOUR)
        self.assertEqual(n, 1)
        self.assertGreater(size, 200)
        self.assertNotIn(old, self.names())
        self.assertIn(young, self.names())
        left = os.listdir(self.saves)
        self.assertFalse([f for f in left if f.startswith(old)])
        self.assertTrue({"mine.zip", "mine.record.jsonl", "play-again.zip"} <= set(left))

    def test_K38_rows_stay_while_a_checkpoint_left_goes_on_from_them(self):
        self.play()
        first = self.files("rows-")
        for name in [*self.names(), *first]:
            self.age(name, 40)
        self.play(b="three")                        # resumed from one of them
        CP.clear(self.g.folder, self.now, 0)
        self.assertEqual(len(self.files("rows-")), 2)
        self.assertLess(len(self.files("play-")), len({n for n, _t in self.g.saved}))
        self.play(b="three")
        self.assertEqual(self.g.states[self.g.loads[0]], 10 * M)

    def test_K38_rows_no_checkpoint_left_names_go(self):
        self.play()
        for name in [*self.names(), *self.files("rows-")]:
            self.age(name, 40)
        CP.clear(self.g.folder, self.now, 24 * HOUR)
        self.assertEqual(os.listdir(self.dir), [])

    def test_K38_a_play_clears_what_is_an_hour_older_than_the_newest(self):
        self.play()
        for name in self.names():
            self.saved(name, 100)
        old = os.path.basename(self.at(2 * M))[:-5]
        for f in self.files("rows-"):
            self.age(f, 100)
        self.age(old, 100.9)
        lines = []
        self.play(echo=lines.append)                # days with no play cost none
        self.assertIn(old, self.names())
        self.assertFalse([x for x in lines if "cleared" in x])
        self.play(b="three", echo=lines.append)     # from the one at 4 minutes: that stays
        self.assertNotIn(old, self.names())
        self.assertTrue(os.path.exists(self.at(4 * M)))
        said = [x for x in lines if "cleared" in x]
        self.assertEqual(len(said), 1)
        self.assertIn("cleared 1 checkpoints not used for 1 hour (", said[0])
        self.assertIn("--keep TIME", said[0])

    def test_K38_a_play_clears_those_that_hold_their_rows_themselves_too(self):
        self.play()
        old = self.at(2 * M)
        d = self.data(old)
        d["record"] = R.to_rows(R.from_rows(d["record"]))
        with open(old, "w", encoding="utf-8") as f:
            json.dump(d, f)
        self.age(os.path.basename(old)[:-5], 900)
        self.play(b="three")
        self.assertFalse(os.path.exists(old))
        self.assertTrue(os.path.exists(self.at(10 * M)))

    def test_K38_the_lifetime_is_a_setting(self):
        for said, life in (("", HOUR), ("2", 2 * HOUR), ("0", 0), ("what", HOUR)):
            with mock.patch.dict(os.environ, FK_CHECKPOINT_HOURS=said):
                self.assertEqual(CP.lifetime(), life)
        self.play()
        for name in list(self.names())[1:]:
            self.age(name, 900)
        with mock.patch.dict(os.environ, FK_CHECKPOINT_HOURS="0"):
            self.assertEqual(CP.clear_old(self.g.folder, "start"), (0, 0))

    def test_K38_loading_a_checkpoint_makes_it_young_and_no_other_save(self):
        self.play()
        path = self.at(2 * M)
        name = os.path.basename(path)[:-5]
        self.saved(name, 900)
        self.saved("mine", 900)
        for f in self.files("rows-"):
            self.age(f, 900)
        g = PG.PlannerGame(None, self.g.folder, exe="none")
        with mock.patch.multiple(g, stop=mock.DEFAULT, _boot=mock.DEFAULT, _note_save=mock.DEFAULT):
            g.load(name)
            g.load("mine")
        CP.clear(self.g.folder, self.now, 0)
        self.assertTrue(os.path.exists(path))
        self.assertTrue(self.files("rows-"))
        self.assertLess(os.path.getmtime(g.save_path("mine")), self.now - 800 * HOUR)

    def test_K38_one_asked_for_stays_up_to_a_day_with_its_rows(self):
        self.play()
        first, = self.files("rows-")
        self.play(b="three")                        # resumed from the one at 4 minutes
        second, = set(self.files("rows-")) - {first}
        kept = self.g.saved[-1][0]
        CP.keep(self.g.folder, kept)
        for name in [*self.names(), first, second]:
            self.age(name, 23)
        CP.clear(self.g.folder, self.now, HOUR)
        self.assertEqual(self.names(), {kept})
        self.assertEqual(self.files("rows-"), sorted([first, second]))
        self.play(b="three")                        # it is whole: nothing is played again
        self.assertEqual(self.g.loads, [kept])
        for name in [*self.names(), *self.files("rows-")]:
            self.age(name, 25)
        CP.clear(self.g.folder, self.now, HOUR)
        self.assertEqual(os.listdir(self.dir), [])

    def test_K38_to_ask_for_one_is_no_use_of_it_nor_of_the_folder(self):
        self.play()
        for name in [*self.names(), *self.files("rows-")]:
            self.age(name, 100)                     # days away
        CP.keep(self.g.folder, os.path.basename(self.at(2 * M))[:-5], 5 * HOUR)
        self.assertEqual({c.used for c in CP.kept(self.g.folder)}, {self.now - 100 * HOUR})
        self.assertEqual(sorted({c.life for c in CP.kept(self.g.folder)}), [0, 5 * HOUR])
        n = len(self.names())
        self.assertEqual(CP.clear_old(self.g.folder, "start"), (0, 0))
        self.assertEqual(len(self.names()), n)

    def test_K38_one_is_kept_a_day_at_most_and_only_a_checkpoint_is(self):
        self.play()
        name = os.path.basename(self.at(2 * M))[:-5]
        for which, life in ((name, 25 * HOUR), (name, 0), ("start", HOUR),
                            ("play-" + "0" * 12, HOUR), ("play-../../x", HOUR)):
            with self.assertRaises(ValueError):
                CP.keep(self.g.folder, which, life)
        self.assertFalse([f for f in self.files("play-") if ".keep" in f])
        with open(os.path.join(self.dir, name + ".keep"), "w") as f:
            f.write("900")                          # by another hand
        self.assertEqual(max(c.life for c in CP.kept(self.g.folder)), 24 * HOUR)

    def test_K38_a_game_time_names_the_one_the_plan_resumes_from(self):
        self.play()
        left = os.path.basename(self.at(10 * M))[:-5]
        one = os.path.basename(self.at(4 * M))[:-5]
        self.play(b="three")                        # from the one at 4 minutes to its own at 10
        mine = self.g.saved[-1][0]
        self.assertNotEqual(mine, left)
        two, three = (parse(TEXT.format(b=b)) for b in ("two", "three"))
        self.assertEqual(CP.at(two, self.g.folder, 11 * M), left)
        self.assertEqual(CP.at(three, self.g.folder, 11 * M), mine)
        self.assertEqual({CP.at(p, self.g.folder, 5 * M) for p in (two, three)}, {one})
        os.remove(os.path.join(self.dir, one + ".json"))
        self.assertEqual(CP.tick_of(self.g.folder, CP.at(two, self.g.folder, 5 * M)), 2 * M)
        self.assertIsNone(CP.at(two, self.g.folder, 60))
        self.assertIsNone(CP.at(two, os.path.join(self.g.folder, "none"), 5 * M))

    def run_checkpoints(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(["sim", "checkpoints", "--folder", self.g.folder, *words])
        return code, out.getvalue()

    def test_K38_sim_checkpoints_keeps_the_ones_named(self):
        run = self.run_checkpoints
        self.play()
        plan = os.path.join(self.g.folder, "a.plan")
        with open(plan, "w", encoding="utf-8") as f:
            f.write(TEXT.format(b="two"))
        two, four = (os.path.basename(self.at(t))[:-5] for t in (2 * M, 4 * M))
        code, out = run(plan, "--keep", "3m", "--keep", four, "--for", "12h")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            f"{two}, at 0h02m00s: kept for 12 hours after its last use",
            f"{four}, at 0h04m00s: kept for 12 hours after its last use"])
        self.assertIn(f"asked to be kept for 12 hours: {two}, at 0h02m00s", run()[1])
        then = (self.now - time.time()) / HOUR + 5
        for name in [*self.names(), *self.files("rows-")]:
            self.age(name, then)
        self.assertIn(f"--clear removes {len(self.names()) - 2} not used for 1 hour:", run()[1])
        run("--clear")
        self.assertEqual(self.names(), {two, four})
        self.assertEqual(len(self.files("rows-")), 1)
        self.assertEqual(run(plan, "--keep", "4m")[0], 0)   # a day, as --for says nothing
        self.assertIn(f"asked to be kept for 24 hours: {four}", run()[1])
        for words in ((plan, "--keep", "1s"), (plan, "--keep", "soon"), ("--keep", "play-none"),
                      ("--keep", "4m"), (plan + "x", "--keep", "4m"), ("--for", "3h"), (plan,),
                      (plan, "--keep", "4m", "--for", "25h")):
            self.assertEqual(run(*words)[0], 2, words)

    def test_K38_sim_checkpoints_says_what_there_is_and_clears_when_told(self):
        run = self.run_checkpoints
        self.play()
        n = len(self.names())
        self.age(os.path.basename(self.at(2 * M))[:-5], 0)      # decades ago
        code, out = run()
        self.assertEqual(code, 0)
        self.assertIn(f"{n} checkpoints", out)
        self.assertIn(f"used 0 to 1 hours ago: {n - 1}", out)
        self.assertIn("--clear removes 1 not used for 1 hour:", out)
        self.assertEqual(len(self.names()), n)
        self.assertIn("removed 1 not used for 12 hours", run("--clear", "--older", "12h")[1])
        self.assertEqual(len(self.names()), n - 1)
        self.assertEqual(run("--older", "soon")[0], 2)


if __name__ == "__main__":
    unittest.main()
