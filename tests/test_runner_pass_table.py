"""The time between looks (K7), the table of a record (K27) and ``fk sim table`` (K28).

The table is made from hand-written records and from plays on ``tests._fake_planner``: no game.
"""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

from fk import api, cli
from fk.game.write import Changed
from fk.planner import record as R
from fk.planner.play import Play, play
from fk.planner.record import ActionRow, IntervalRow, PlayRecord, ViewRow
from fk.report import Finding, Misuse
from tests._fake_planner import FakePlanner, rising

S, M = 60, 3600


def iv(tick, made=None, ghosts=None, robots=(0, 0), research=()):
    return IntervalRow(tick, made or {}, {}, {}, ghosts or {}, robots, research)


def seconds_record():
    """A play of 4 game seconds with a row each second."""
    refused = Changed(call="paste", findings=(
        Finding("paste-refused", "3,4", "stone-furnace of paste p: the game places no ghost for "
                "it there (a cliff is in the way); not placed", step="paste"),),
        lines=("paste p: 1 ghosts built over 2 entities",))
    return PlayRecord(
        actions=(ActionRow("p", 1, "p: paste plant.fkp @0,0", S, S, refused),),
        intervals=tuple(iv(k * S, {"iron-plate": 2 * k, "coal": k, "wood": 1},
                           {"inserter": 4 - k}, (k, 5 - k)) for k in range(5)),
        views=(ViewRow(2 * S, 3, "walk iron", None, ("walk iron: 2 carriers", "  0,0 belt")),),
        undone=("sim: line 9 never done: warn x; it never acted",), ended=4 * S)


class LookIntervalTest(unittest.TestCase):
    def test_K7_the_time_between_looks_is_a_parameter_of_the_play(self):
        """K7: 10 game seconds unless the play names another."""
        self.assertEqual(Play("[when ghosts <= 0, warn x]", 0).next_look(0), 600)
        self.assertEqual(Play("[when ghosts <= 0, warn x]", 0, look=60).next_look(0), 60)

    def test_K7_a_play_that_looks_every_second_acts_within_a_second_of_what_it_waits_for(self):
        """K7: a condition that comes true between two looks is acted on at the later one."""
        def game():
            g = FakePlanner(made=rising("iron-plate", 60, start=13 * S))    # one a game second
            self.addCleanup(g.cleanup)
            return g
        slow = play("[when made iron-plate >= 1, x: warn built]", game(), capital=0)
        fast = play("[when made iron-plate >= 1, x: warn built]", game(), capital=0, look=S)
        self.assertEqual(slow.actions[0].done, 20 * S)      # true at 14 s, seen at the 20 s look
        self.assertEqual(fast.actions[0].done, 14 * S)

    def test_K7_a_look_is_one_tick_apart_at_least(self):
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        with self.assertRaises(Misuse):
            api.play("warn x", g, look=0)


class TableTest(unittest.TestCase):
    def test_K27_a_row_shows_its_game_time_to_the_second(self):
        """K27: rows a second apart do not repeat a time."""
        times = [x.split()[0] for x in R.table(seconds_record()) if x[:1].isdigit()]
        self.assertEqual(times, ["0h00m00s", "0h00m01s", "0h00m02s", "0h00m03s", "0h00m04s"])

    def test_K27_the_chosen_items_are_the_ones_named_else_the_most_made(self):
        """K27: every item the play made unless items or a column count are named."""
        rec = seconds_record()
        made = dict(rec.intervals[-1].made)
        many = R.PlayRecord(**{**rec.__dict__, "intervals": rec.intervals[:-1] + (
            R.IntervalRow(**{**rec.intervals[-1].__dict__,
                             "made": {**made, **{f"item-{n:02d}": n + 1 for n in range(12)}}}),)})
        for n in range(12):                             # no item is left out by a count nobody named
            self.assertIn(f"item-{n:02d}", R.table(many)[0].split())
        self.assertEqual(R.table(rec)[0].split()[1:3], ["iron-plate", "coal"])
        self.assertEqual(R.table(rec, columns=1)[0].split()[:3], ["time", "iron-plate", "ghosts"])
        self.assertEqual(R.table(rec, ["coal"])[0].split()[:3], ["time", "coal", "ghosts"])
        self.assertNotIn("wood", R.table(rec)[0])       # made before the play, none in it

    def test_K27_a_row_for_every_nth_interval_where_a_step_is_named(self):
        """K27: with a step a row shows what was made since the row above; the last row stays."""
        rows = [x.split() for x in R.table(seconds_record(), ["iron-plate"], step=3)
                if x[:1].isdigit()]
        self.assertEqual([r[:2] for r in rows],
                         [["0h00m00s", "-"], ["0h00m03s", "6"], ["0h00m04s", "2"]])

    def test_K27_two_rows_in_one_game_second_show_as_one(self):
        """K27: a play's last row a few ticks after an interval row does not repeat its time."""
        rec = PlayRecord(intervals=(iv(3), iv(60, {"coal": 1}), iv(120, {"coal": 2}),
                                    iv(123, {"coal": 5})))
        rows = [x.split() for x in R.table(rec, ["coal"], extra=[("n", [0, 1, 2, 3])])
                if x[:1].isdigit()]
        self.assertEqual([(r[0], r[1], r[-1]) for r in rows],
                         [("0h00m00s", "-", "0"), ("0h00m01s", "1", "1"), ("0h00m02s", "4", "3")])

    def test_K27_what_an_action_found_is_under_its_line(self):
        """K27 X16: what a paste did not place and why, under the paste's line at its time."""
        lines = list(R.table(seconds_record()))
        k = lines.index("  0h00m01s p: paste plant.fkp @0,0")
        self.assertEqual(lines[k + 1], "      paste p: 1 ghosts built over 2 entities")
        self.assertIn("paste-refused 3,4: stone-furnace of paste p", lines[k + 2])
        self.assertIn("a cliff is in the way", lines[k + 2])

    def test_K27_a_views_result_is_under_its_line_in_full(self):
        """K27 K21: a view's line at its time, then every line of its result."""
        lines = list(R.table(seconds_record()))
        k = lines.index("  0h00m02s walk iron")
        self.assertEqual(lines[k + 1:k + 3], ["      walk iron: 2 carriers", "        0,0 belt"])

    def test_K27_K22_the_table_of_a_record_read_from_its_file_is_the_same(self):
        """K27 K22: findings and view results come back from the file as the same lines."""
        d = tempfile.mkdtemp(prefix="fk-table-")
        self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, "a.jsonl")
        R.save(seconds_record(), path)
        self.assertEqual(R.table(R.load(path)), R.table(seconds_record()))

    def test_K27_a_play_that_stopped_on_a_failure_says_so_with_the_reason(self):
        """K27: the record of a play an action stopped holds the reason, and its table a line."""
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        with open(os.path.join(g.folder, "bad.fkp"), "w", encoding="utf-8") as f:
            f.write("fkp bad\ne a/1 req 0,0\n")
        path = os.path.join(g.folder, "r.jsonl")
        said = []
        with self.assertRaises(Misuse):
            play("[at +10s, paste bad.fkp @0,0]", g, record=path, base_dir=g.folder,
                 echo=said.append, capital=0)
        rec = R.load(path)
        self.assertIn("line 1 `paste bad.fkp @0,0`", rec.stopped)
        self.assertIn("nothing in the game is named 'req'", rec.stopped)
        stop = [x for x in R.table(rec) if "the play stopped" in x]
        self.assertEqual(len(stop), 1)
        self.assertTrue(stop[0].startswith("  0h00m10s the play stopped: line 1"), stop)
        self.assertTrue(any("the play stopped at" in x for x in said), said)

    def test_K27_each_never_done_line_is_in_the_table(self):
        """K27 K9."""
        self.assertEqual(R.table(seconds_record())[-1],
                         "  never done: sim: line 9 never done: warn x; it never acted")

    def test_K27_a_script_adds_columns_a_heading_and_a_cell_for_each_row(self):
        """K27: a column is a heading and a cell for each interval row, or a function of it."""
        rec = seconds_record()
        lines = R.table(rec, ["coal"], extra=[("double", [2 * k for k in range(5)]),
                                              ("tick", lambda r: r.tick)])
        self.assertEqual(lines[0].split()[-2:], ["double", "tick"])
        rows = [x.split() for x in lines if x[:1].isdigit()]
        self.assertEqual([r[-2:] for r in rows],
                         [["0", "0"], ["2", "60"], ["4", "120"], ["6", "180"], ["8", "240"]])
        with self.assertRaises(Misuse):
            R.table(rec, extra=[("short", [1, 2])])

    def test_K27_K19_the_capital_script_gives_working_and_idle(self):
        """K27 K19: priced from the record's capital reads, the newest at or before each row."""
        from scripts import capital
        first = dict(capital.EXAMPLE_READ, tick=3600, since=None, seconds=None)
        rec = PlayRecord(intervals=(iv(0), iv(3600), iv(7200), iv(9000)),
                         capital=(first, capital.EXAMPLE_READ))
        cols = capital.columns(rec)
        self.assertEqual([h for h, _c in cols], ["working", "idle"])
        want = capital.score([first, capital.EXAMPLE_READ])
        self.assertEqual(cols[0][1], ["-", f"{want[0].working:,.0f}", f"{want[1].working:,.0f}",
                                      f"{want[1].working:,.0f}"])
        self.assertEqual(cols[1][1][2], f"{want[1].idle:,.0f}")
        head = api.record_table(rec, extra=cols)[0].split()
        self.assertEqual(head[-2:], ["working", "idle"])


class TableCommandTest(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(list(args))
        return code, out.getvalue().splitlines()

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-table-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "a.jsonl")
        R.save(seconds_record(), self.path)

    def test_K28_the_command_prints_a_records_table_with_no_game(self):
        """K28: `fk sim table RECORD` reads the record file alone."""
        code, lines = self.run_cli("sim", "table", self.path)
        self.assertEqual(code, cli.OK)
        self.assertEqual(tuple(lines), R.table(seconds_record()))

    def test_K28_items_columns_and_step_choose_what_it_shows(self):
        """K28: --items, --columns and --step."""
        _c, lines = self.run_cli("sim", "table", self.path, "--items", "coal,wood", "--step", "2")
        self.assertEqual(tuple(lines), R.table(seconds_record(), ["coal", "wood"], step=2))
        _c, lines = self.run_cli("sim", "table", self.path, "--columns", "1")
        self.assertEqual(lines[0].split()[:3], ["time", "iron-plate", "ghosts"])

    def test_K28_with_adds_the_columns_a_file_gives(self):
        """K28 K27: --with FILE.py adds what that file's columns(record) returns."""
        cols = os.path.join(self.dir, "cols.py")
        with open(cols, "w", encoding="utf-8") as f:
            # a file as scripts/capital.py is written: annotations kept as text, a dataclass
            f.write("from __future__ import annotations\n"
                    "import dataclasses\n"
                    "@dataclasses.dataclass(frozen=True)\n"
                    "class Cell:\n"
                    "    k: int\n"
                    "def columns(record):\n"
                    "    return [('rows', [str(Cell(k).k) for k, _r in "
                    "enumerate(record.intervals)])]\n")
        code, lines = self.run_cli("sim", "table", self.path, "--with", cols)
        self.assertEqual(code, cli.OK)
        self.assertEqual(lines[0].split()[-1], "rows")
        self.assertEqual([x.split()[-1] for x in lines if x[:1].isdigit()],
                         ["0", "1", "2", "3", "4"])

    def test_K28_a_record_by_its_name_in_the_folders_plays(self):
        """K28: RECORD is a path, or a NAME in FOLDER/plays as `fk sim play` wrote it."""
        os.makedirs(os.path.join(self.dir, "plays"))
        shutil.copy(self.path, os.path.join(self.dir, "plays", "go.jsonl"))
        code, lines = self.run_cli("sim", "table", "go", "--folder", self.dir)
        self.assertEqual((code, lines[0].split()[0]), (cli.OK, "time"))
        code, lines = self.run_cli("sim", "table", "none", "--folder", self.dir)
        self.assertEqual(code, cli.MISUSE)


if __name__ == "__main__":
    unittest.main()
