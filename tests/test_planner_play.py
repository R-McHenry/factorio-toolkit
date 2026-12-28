"""A play of a plan (SPEC part 15: K1-K9, K11, K16, K18-K21) and ``perform`` for each action word
(K3, K17, X10-X18).

The scheduler (``fk.planner.play.Play``) is driven by hand with scripted looks; ``play()`` runs on
``tests._fake_planner.FakePlanner``, a game that is a function of its tick, so every test runs
offline in milliseconds.
"""
import dataclasses
import json
import os
import tempfile
import unittest

from fk.game import record as GREC
from fk.game.write import Changed
from fk.geom import Node
from fk.layout import InstRec, Layout, save as save_layout
from fk.planner import checkpoints as CP, conditions as C, record as R
from fk.planner.plan import Action, parse
from fk.planner.play import Play, lua_args, perform, play, unbuilt, undone_lines, LOOK_TICKS
from fk.report import Misuse
from tests import _fake_link as F
from tests._fake_planner import FakePlanner, rising
from tests._marks import xfail
from tests.test_game_read import CAT, at

M = 3600            # a game minute in ticks
INSTS = {k: InstRec(k, k.upper(), 0, 0) for k in ("s", "f")}


# -- driving the scheduler by hand --------------------------------------------------------------

class Driver:
    """A play driven look by look: ``look(t)`` gives the game at tick t as a ``conditions.Look``;
    ``act(a)`` says what an action changed. Keeps every action as (tick, text) and counts reads."""

    def __init__(self, text, look=None, act=None, start=0):
        self.p = Play(text, start)
        self.look_of = look or (lambda t: C.Look())
        self.act_of = act
        self.acted = []
        self.reads = []
        self.looks = []
        self.now = start

    def read(self):
        self.reads.append(self.now)
        return self.look_of(self.now)

    def act(self, a):
        self.acted.append((self.now, a.text))
        return self.act_of(a, self.now) if self.act_of else None

    def look(self, t):
        self.now = t
        self.looks.append(t)
        return self.p.look(t, self.read, self.act)

    def run(self, limit=10 * 216000):
        ended = self.look(self.now)
        while not ended:
            nxt = self.p.next_look(self.now)
            if nxt is None or nxt > limit:
                break
            ended = self.look(nxt)
        return self

    def tick_of(self, text):
        got = [t for t, x in self.acted if x == text]
        return got[0] if len(got) == 1 else got


def made_look(item, per_minute, start=0):
    f = rising(item, per_minute, start)
    return lambda t: C.Look(made=f(t))


def state(p, line):
    return [s for s in p.states() if s.kind not in ("seq", "par") and s.line == line][0]


# -- K1, K2, K14: when statements start ---------------------------------------------------------

class StartTest(unittest.TestCase):
    def test_K1_every_statement_starts_when_the_play_does(self):
        d = Driver("warn one\nwarn two\nwarn three").run()
        self.assertEqual(d.acted, [(0, "warn one"), (0, "warn two"), (0, "warn three")])

    def test_K1_a_statement_does_not_wait_on_the_line_above_it(self):
        d = Driver("[when made plate >= 5, warn after]\nwarn below",
                   look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn below"), 0)
        self.assertEqual(d.tick_of("warn after"), 5 * M)

    def test_K2_in_a_square_block_each_item_starts_once_the_one_before_is_done(self):
        d = Driver("[when made plate >= 2, warn a, when made plate >= 4, warn b]",
                   look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn a"), 2 * M)
        self.assertEqual(d.tick_of("warn b"), 4 * M)

    def test_K2_a_round_block_starts_its_items_together_and_is_done_once_all_are(self):
        text = "[( [when made plate >= 1, warn x], [when made plate >= 3, warn y] ), warn after]"
        d = Driver(text, look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn x"), M)
        self.assertEqual(d.tick_of("warn y"), 3 * M)
        self.assertEqual(d.tick_of("warn after"), 3 * M)

    def test_K2_an_empty_block_is_done_at_once(self):
        d = Driver("[(), [], warn after]").run()
        self.assertEqual(d.acted, [(0, "warn after")])
        self.assertTrue(d.p.ended(0))

    def test_K2_blocks_nest(self):
        text = "[warn a, ([warn b, when made plate >= 2, warn c], warn d), warn e]"
        d = Driver(text, look=made_look("plate", 1)).run()
        self.assertEqual([d.tick_of(w) for w in ("warn a", "warn b", "warn c", "warn d",
                                                 "warn e")], [0, 0, 2 * M, 0, 2 * M])

    def test_K2_a_comma_separates_statements_as_a_newline_does(self):
        a = Driver("warn one, warn two").run().acted
        b = Driver("warn one\nwarn two").run().acted
        self.assertEqual(a, b)

    def test_K14_a_sequence_is_one_action_among_the_others(self):
        d = Driver("[warn a, when made plate >= 1, warn b]\nwarn c",
                   look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn c"), 0)
        self.assertEqual(d.tick_of("warn b"), M)


# -- K3: what done means ------------------------------------------------------------------------

class DoneTest(unittest.TestCase):
    def test_K3_an_action_acts_as_soon_as_it_starts_and_is_then_done(self):
        d = Driver("[when made plate >= 1, a: warn x]", look=made_look("plate", 1)).run()
        s = d.p.names["a"]
        self.assertEqual((s.started, s.done), (M, M))

    def test_K3_a_paste_is_done_when_it_is_pasted_not_when_it_is_built(self):
        cells = frozenset({((0, 0), "wooden-chest")})

        def act(a, t):
            return Changed(call="paste", pasted=(((0, 0), "wooden-chest", "s/c"),))

        def look(t):        # a ghost until 2 minutes
            return C.Look(ghost_cells=cells if t < 2 * M else frozenset())
        d = Driver("p: paste base.fkp @0,0 ghosts\n[when built p, warn built]", look, act).run()
        p = d.p.names["p"]
        self.assertEqual(p.done, 0)
        self.assertEqual(p.built, 2 * M)
        self.assertEqual(d.tick_of("warn built"), 2 * M)

    def test_K3_when_is_done_once_its_condition_holds(self):
        d = Driver("[when made plate >= 3, warn x]", look=made_look("plate", 1)).run()
        self.assertEqual(state(d.p, 1).done, 3 * M)

    def test_K34_a_play_waits_on_what_another_surface_made(self):
        """`when ... on SURFACE` samples that surface, made or not yet; a flow keeps each
        surface's looks apart, and a play taken up again has them."""
        game = FakePlanner()
        game.made_on["vulcanus"] = lambda t: None if t < 2 * M else {"plate": (t - 2 * M) // 60}
        got = play(parse("[when made plate >= 60 on vulcanus, warn made\n"
                         "when flow plate >= 0.9/s on vulcanus, warn flows]\nend 10m"), game, folder=None)
        self.assertEqual(got.undone, ())
        self.assertEqual([a.done >= 3 * M for a in got.actions], [True, True])
        p = Play(parse("[when flow plate >= 1/s on vulcanus, warn x]\nend 10m"), 0)
        look = C.Look(surfaces={"vulcanus": C.Look(made={"plate": 7})})
        p.look(0, lambda: look, lambda a: None)
        q = Play(parse("[when flow plate >= 1/s on vulcanus, warn x]\nend 10m"), 0)
        q.restore(json.loads(json.dumps(p.snapshot())))
        self.assertEqual(q.snapshot(), p.snapshot())
        self.assertEqual(q._made["vulcanus"], [(0, {"plate": 7})])

    def test_K3_at_is_done_once_the_game_is_at_that_time(self):
        d = Driver("[at 5m, warn x]").run()
        self.assertEqual(d.tick_of("warn x"), 5 * M)

    def test_K3_at_a_time_already_past_is_done_at_once(self):
        d = Driver("[at 1m, warn x]", start=20 * M).run()
        self.assertEqual(d.tick_of("warn x"), 20 * M)

    def test_K3_at_plus_is_counted_from_when_it_starts(self):
        d = Driver("[when made plate >= 2, at +1m, warn x]", look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn x"), 3 * M)

    def test_K3_at_plus_at_the_head_of_a_play_counts_from_the_play_start(self):
        d = Driver("[at +2m, warn x]", start=10 * M).run()
        self.assertEqual(d.tick_of("warn x"), 12 * M)

    def test_K3_a_trigger_is_done_the_first_time_it_acts_and_acts_once(self):
        d = Driver("on t when made plate >= 1 do warn hi\nend 10m",
                   look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn hi"), M)
        s = d.p.names["t"]
        self.assertEqual((s.done, s.fired), (M, 1))

    def test_K3_a_trigger_with_repeat_goes_on_acting(self):
        d = Driver("on t repeat 2m when made plate >= 1 do warn hi\nend 10m",
                   look=made_look("plate", 1)).run()
        self.assertEqual(d.tick_of("warn hi"), [M, 3 * M, 5 * M, 7 * M, 9 * M])
        self.assertEqual(d.p.names["t"].done, M)        # done the first time it acted

    def test_K3_a_repeating_trigger_acts_only_while_its_condition_holds(self):
        def look(t):
            return C.Look(made={"plate": 1} if 2 * M <= t < 5 * M else {})
        d = Driver("on t repeat 1m when made plate >= 1 do warn hi\nend 8m", look).run()
        self.assertEqual(d.tick_of("warn hi"), [2 * M, 3 * M, 4 * M])

    def test_K3_every_action_word_is_done_the_look_it_starts(self):
        words = ["paste base.fkp @0,0", "paste iron-chest @1,1", "remove 0,0,1,1",
                 "decon 0,0,1,1", "game x=1", "save s1", "speed 8", "warn hi",
                 "stop"]
        for w in words:
            with self.subTest(w):
                d = Driver(f"[when made plate >= 1, {w}]", look=made_look("plate", 1)).run()
                self.assertEqual(d.acted, [(M, w)])


# -- K4 a trigger in a square block ----------------------------------------------------------------

class TriggerInBlockTest(unittest.TestCase):
    def test_K4_a_trigger_in_a_square_block_waits_for_the_item_before_it(self):
        def look(t):
            return C.Look(made={"plate": t // M, "gear": 1})
        d = Driver("[when made plate >= 3, on t when made gear >= 1 do warn go]", look).run()
        self.assertEqual(d.tick_of("warn go"), 3 * M)

    def test_K4_and_for_its_own_condition(self):
        def look(t):
            return C.Look(made={"plate": 5, "gear": t // M})
        d = Driver("[warn first, on t when made gear >= 4 do warn go]", look).run()
        self.assertEqual(d.tick_of("warn go"), 4 * M)

    def test_K4_what_follows_a_trigger_in_a_square_block_waits_until_it_acts(self):
        def look(t):
            return C.Look(made={"gear": t // M})
        d = Driver("[on t when made gear >= 2 do warn go, warn after]", look).run()
        self.assertEqual(d.tick_of("warn after"), 2 * M)


# -- K6: how a play ends ---------------------------------------------------------------------------

class EndTest(unittest.TestCase):
    def test_K6_the_play_ends_at_its_end_line_time(self):
        d = Driver("end 3m\n[when made plate >= 99, warn never]", look=made_look("plate", 1)).run()
        self.assertEqual(d.looks[-1], 3 * M)
        self.assertTrue(d.p.ended(3 * M))
        self.assertFalse(d.p.ended(3 * M - 1))

    def test_K6_end_plus_counts_from_the_play_start(self):
        p = Play("end +2h\nwarn x", 10 * M)
        self.assertEqual(p.end, 10 * M + 2 * 216000)

    def test_K6_with_no_end_line_it_ends_at_the_first_look_that_finds_everything_done(self):
        d = Driver("[when made plate >= 2, warn x]", look=made_look("plate", 1)).run()
        self.assertEqual(d.looks[-1], 2 * M)
        self.assertTrue(d.p.ended(2 * M))

    def test_K6_an_end_line_keeps_the_play_going_after_everything_is_done(self):
        d = Driver("end 5m\nwarn x").run()
        self.assertFalse(d.p.ended(0))
        self.assertEqual(d.looks, [0, 5 * M])

    def test_K6_a_stop_action_ends_the_play_at_once(self):
        d = Driver('end 1h\n[at 1m, stop "enough"]\n[at 2m, warn late]').run()
        self.assertEqual(d.looks[-1], M)
        self.assertTrue(d.p.ended(M))
        self.assertEqual(d.p.stop_reason, "enough")
        self.assertNotIn("warn late", [x for _t, x in d.acted])

    def test_K6_a_stop_ends_the_look_it_acts_in(self):
        d = Driver("[stop]\n[warn after]").run()
        self.assertEqual([x for _t, x in d.acted], ["stop"])

    def test_K6_fk_sim_stop_ends_it_at_once(self):
        d = Driver("end 1h\n[when made plate >= 99, warn never]", look=made_look("plate", 1))
        d.look(0)
        d.p.stop("fk sim stop")
        self.assertTrue(d.p.ended(600))
        self.assertIsNone(d.p.next_look(600))


# -- K7: when the game is looked at ------------------------------------------------------------------

class LookTest(unittest.TestCase):
    def test_K7_every_10_game_seconds_while_a_started_statement_waits_on_a_condition(self):
        self.assertEqual(LOOK_TICKS, 600)
        d = Driver("[when made plate >= 2, warn x]", look=made_look("plate", 1)).run()
        self.assertEqual(d.looks, list(range(0, 2 * M + 1, 600)))

    def test_K7_at_each_at_time_and_no_look_between(self):
        d = Driver("[at 3m, warn x]\n[at 7m, warn y]").run()
        self.assertEqual(d.looks, [0, 3 * M, 7 * M])

    def test_K7_when_nothing_waits_time_runs_on_without_a_look(self):
        p = Play("end 2h\nwarn x", 0)
        p.look(0, lambda: C.Look(), lambda a: None)
        self.assertEqual(p.next_look(0), 2 * 216000)

    def test_K7_a_condition_not_yet_started_is_not_looked_at(self):
        d = Driver("[at 5m, when made plate >= 1, warn x]", look=made_look("plate", 100)).run()
        self.assertEqual(d.looks[:2], [0, 5 * M])

    def test_K7_what_a_look_does_starts_what_waits_on_it_in_the_same_look(self):
        d = Driver("[when done b, warn after]\nb: warn first").run()
        self.assertEqual(d.acted, [(0, "warn first"), (0, "warn after")])

    def test_K7_the_started_statements_are_read_in_the_files_order(self):
        d = Driver("warn one\n[when made plate >= 1, warn two]\nwarn three",
                   look=made_look("plate", 60)).run()
        self.assertEqual([x for _t, x in d.acted], ["warn one", "warn three", "warn two"])

    def test_K7_after_an_action_the_game_is_read_again_for_what_is_read_after_it(self):
        world = {"plate": 0}

        def act(a, t):
            world["plate"] = 10             # the action makes what the next condition reads

        def look(t):
            return C.Look(made=dict(world))
        d = Driver("[game make-plates, when made plate >= 10, warn seen]", look, act).run()
        self.assertEqual(d.tick_of("warn seen"), 0)
        self.assertGreaterEqual(len([r for r in d.reads if r == 0]), 1)

    def test_K7_a_look_reads_the_game_once_when_nothing_acts(self):
        d = Driver("[when made plate >= 1, warn x]\n[when made gear >= 1, warn y]",
                   look=lambda t: C.Look())
        d.look(0)
        self.assertEqual(len(d.reads), 1)


# -- K9: each statement never done gets a line -----------------------------------------------------

class UndoneTest(unittest.TestCase):
    def test_K9_a_condition_never_held_says_its_last_look(self):
        d = Driver("end 2m\n[when made plate >= 99 and stands furnace >= 1, warn x]",
                   look=lambda t: C.Look(made={"plate": 4}, stands={"furnace": 2})).run()
        lines = undone_lines(d.p)
        when = [x for x in lines if "line 2 never done" in x and "when" in x][0]
        self.assertIn("at 0h02m", when)
        self.assertIn("made plate >= 99 (4)", when)
        self.assertIn("held: stands furnace >= 1 (2)", when)

    def test_K9_an_at_whose_time_did_not_come(self):
        d = Driver("end 2m\n[at 5m, warn x]").run()
        lines = undone_lines(d.p)
        self.assertTrue(any("at 5m" in x and "0h05m did not come" in x for x in lines), lines)

    def test_K9_a_statement_that_never_started_names_the_line_it_waits_on(self):
        d = Driver("end 2m\n[\nwhen made plate >= 99\nwarn x\n]").run()
        lines = undone_lines(d.p)
        self.assertTrue(any("line 4 never done: warn x" in x and "never started" in x
                            and "waits on line 3" in x for x in lines), lines)

    def test_K9_a_trigger_never_fired(self):
        d = Driver("end 2m\non t when made gear >= 1 do warn x").run()
        lines = undone_lines(d.p)
        self.assertTrue(any("on t never fired" in x and "made gear >= 1 (0)" in x
                            for x in lines), lines)

    def test_K9_a_flow_test_says_its_measured_rate(self):
        d = Driver("end 3m\n[when flow plate >= 10/s, warn x]",
                   look=made_look("plate", 60)).run()
        line = [x for x in undone_lines(d.p) if "line 2" in x][0]
        self.assertIn("flow plate >= 10/s: 1.0/s", line)

    def test_K9_every_statement_done_gives_no_line(self):
        d = Driver("[when made plate >= 1, warn x]", look=made_look("plate", 1)).run()
        self.assertEqual(undone_lines(d.p), ())

    def test_K9_a_stopped_play_still_gives_its_lines(self):
        d = Driver("[stop]\n[at 1m, warn late]").run()
        self.assertEqual(len(undone_lines(d.p)), 2)        # the at and what follows it


# -- K16 named actions and flow in a play ----------------------------------------------------------

class NamedTest(unittest.TestCase):
    def test_K16_a_condition_waits_on_a_named_action_being_done(self):
        d = Driver("[at 2m, a: warn one]\n[when done a, warn two]").run()
        self.assertEqual(d.tick_of("warn two"), 2 * M)

    def test_K16_built_waits_until_nothing_the_action_ordered_out_still_stands(self):
        def act(a, t):
            return Changed(call="decon", ordered=(((4, 4), "wooden-chest"),))

        def look(t):
            return C.Look(standing_cells=frozenset({((4, 4), "wooden-chest")}) if t < 3 * M
                          else frozenset())
        d = Driver("d: decon 4,4,4,4\n[when built d, warn gone]", look, act).run()
        self.assertEqual(d.tick_of("warn gone"), 3 * M)

    def test_K16_flow_holds_once_a_full_minute_at_the_rate_has_been_looked_at(self):
        d = Driver("[when flow plate >= 1/s, warn fast]", look=made_look("plate", 60)).run()
        self.assertEqual(d.tick_of("warn fast"), M)

    def test_K16_flow_does_not_hold_on_a_10_second_burst(self):
        def look(t):        # 10 plates made between 2m and 2m10s (1/s for 10 s), nothing else
            return C.Look(made={"plate": 0 if t <= 2 * M else 10})
        d = Driver("end 5m\n[when flow plate >= 1/s, warn fast]", look).run()
        self.assertNotIn("warn fast", [x for _t, x in d.acted])


# -- K8 checkpoints --------------------------------------------------------------------------------

class KeyTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-cp-")
        self.addCleanup(lambda: __import__("shutil").rmtree(self.dir, ignore_errors=True))

    def key(self, text, upto):
        p = Play(text, 0)
        for t in range(0, upto + 1, 600):
            p.look(t, lambda: C.Look(made={"plate": t // M}), lambda a: None)
        return CP.key_at(parse(text), p.states(), base_dir=self.dir)

    def test_K8_an_edit_to_what_had_not_started_keeps_the_key(self):
        a = self.key("from start\n[when made plate >= 3, warn one]", M)
        b = self.key("from start\n[when made plate >= 3, warn changed]", M)
        self.assertEqual(a, b)

    def test_K8_an_edit_to_a_started_statement_changes_the_key(self):
        a = self.key("from start\n[when made plate >= 3, warn one]", M)
        b = self.key("from start\n[when made plate >= 4, warn one]", M)
        self.assertNotEqual(a, b)

    def test_K8_the_from_line_is_in_the_key(self):
        a = self.key("from start\nwarn x", 0)
        b = self.key("from other\nwarn x", 0)
        self.assertNotEqual(a, b)

    def test_K8_a_statements_place_in_the_blocks_is_in_the_key(self):
        a = self.key("from start\n[warn x, warn y]", 0)
        b = self.key("from start\n(warn x, warn y)", 0)
        self.assertNotEqual(a, b)

    def test_K8_the_content_of_a_file_an_action_read_is_in_the_key(self):
        path = os.path.join(self.dir, "f.lua")
        with open(path, "w") as f:
            f.write("rcon.print(1)")
        a = self.key("from start\ngame --file f.lua", 0)
        with open(path, "w") as f:
            f.write("rcon.print(2)")
        b = self.key("from start\ngame --file f.lua", 0)
        self.assertNotEqual(a, b)

    def test_K8_a_file_of_an_action_not_yet_acted_is_not_in_the_key(self):
        path = os.path.join(self.dir, "f.lua")
        text = "from start\n[when made plate >= 9, game --file f.lua]"
        with open(path, "w") as f:
            f.write("rcon.print(1)")
        a = self.key(text, M)
        with open(path, "w") as f:
            f.write("rcon.print(2)")
        self.assertEqual(a, self.key(text, M))

    def test_K8_snapshot_and_restore_give_the_same_states(self):
        text = "from start\nend 20m\non t repeat 1m when made plate >= 1 do warn hi\n" \
               "[when made plate >= 3, a: warn x, at +2m, warn y]"
        p = Play(text, 0)
        for t in range(0, 4 * M + 1, 600):
            p.look(t, lambda: C.Look(made={"plate": t // M}), lambda a: None)
        q = Play(text, 0)
        q.restore(json.loads(json.dumps(p.snapshot())), p.actions, p.views)
        self.assertEqual(q.snapshot(), p.snapshot())
        self.assertEqual(q.names["a"].done, 3 * M)
        self.assertEqual(q.next_look(4 * M), p.next_look(4 * M))


# -- play() on the fake planner: K8, K11, K18-K22 -----------------------------------------------------

def planner(tmp=None, **kw):
    g = FakePlanner(tmp, **kw)
    g.states["start"] = 0
    return g


class PlayCase(unittest.TestCase):
    def game(self, **kw):
        g = planner(**kw)
        self.addCleanup(g.cleanup)
        return g


class PlayRunTest(PlayCase):
    def test_K19_one_row_each_game_minute_and_one_as_the_play_ends(self):
        g = self.game(made=rising("iron-plate", 30))
        rec = play("end 5m\nwarn hi", g)
        self.assertEqual([r.tick for r in rec.intervals], [0, M, 2 * M, 3 * M, 4 * M, 5 * M])
        self.assertEqual(rec.intervals[2].made, {"iron-plate": 60})
        self.assertEqual(rec.ended, 5 * M)

    def test_K19_a_play_that_ends_between_minutes_ends_with_a_row(self):
        g = self.game(made=rising("iron-plate", 60))
        rec = play("[when made iron-plate >= 70, warn x]", g)
        self.assertEqual(rec.intervals[-1].tick, rec.ended)
        self.assertEqual(rec.ended, 70 * 60)
        self.assertEqual([r.tick for r in rec.intervals], [0, M, 70 * 60])

    def test_K19_a_row_holds_made_used_stands_ghosts_robots_and_research(self):
        g = self.game(made=lambda t: {"iron-plate": 5}, used=lambda t: {"iron-ore": 5},
                      stands=lambda t: {"stone-furnace": 2}, ghosts=lambda t: {"inserter": 1},
                      robots=lambda t: (3, 7),
                      research=lambda t: ("automation", 0.5, ["logistics"]))
        row = play("end 1m\nwarn x", g).intervals[-1]
        self.assertEqual((row.made, row.used, row.stands, row.ghosts, row.robots),
                         ({"iron-plate": 5}, {"iron-ore": 5}, {"stone-furnace": 2},
                          {"inserter": 1}, (3, 7)))
        self.assertEqual(row.research, ("automation", 0.5, ("logistics",)))

    def test_K20_an_item_and_an_entity_no_one_named_are_in_the_record(self):
        g = self.game(made=lambda t: {"some-modded-thing": 3},
                      stands=lambda t: {"some-modded-entity": 1})
        row = play("end 1m\nwarn x", g).intervals[-1]
        self.assertEqual(row.made["some-modded-thing"], 3)
        self.assertEqual(row.stands["some-modded-entity"], 1)

    def test_K20_the_sample_lua_names_no_item_or_entity(self):
        self.assertNotIn("iron", R.SAMPLE_LUA)
        self.assertIn("find_entities_filtered{force = f}", R.SAMPLE_LUA)

    def test_K7_a_condition_is_met_at_a_look_on_the_10_second_grid(self):
        g = self.game(made=rising("iron-plate", 7))
        rec = play("[when made iron-plate >= 3, x: warn done]", g)
        self.assertEqual(rec.actions[0].done % 600, 0)
        self.assertTrue(all(t % 600 == 0 for t in g.runs))
        # the first look on the grid at which 3 had been made
        first = next(t for t in range(0, 10 * M, 600) if rising("iron-plate", 7)(t).get(
            "iron-plate", 0) >= 3)
        self.assertEqual(rec.actions[0].done, first)

    def test_K6_a_play_with_no_end_ends_at_the_first_look_that_finds_everything_done(self):
        g = self.game(made=rising("iron-plate", 10))
        rec = play("[when made iron-plate >= 30, warn ok]", g)
        self.assertEqual(rec.ended, 3 * M)
        self.assertEqual(g.now, 3 * M)

    def test_K6_stop_ends_the_play_and_the_rest_gets_its_lines(self):
        g = self.game()
        rec = play('end 1h\n[at 1m, stop "enough"]\n[at 2m, warn late]', g)
        self.assertEqual(rec.ended, M)
        self.assertEqual(g.now, M)
        self.assertTrue(any("warn late" in u for u in rec.undone), rec.undone)

    def test_K6_an_end_line_in_the_past_is_refused(self):
        g = self.game(tick=10 * M)
        with self.assertRaises(ValueError):
            play("end 5m\nwarn x", g)

    def test_K9_lines_go_to_the_record_and_to_echo(self):
        g = self.game()
        said = []
        rec = play("end 1m\n[when made iron-plate >= 1, warn x]", g, echo=said.append)
        self.assertEqual(len(rec.undone), 2)            # the when and the warn after it
        self.assertTrue(set(rec.undone) <= set(said))

    def test_K11_time_stands_still_except_while_the_play_moves_it(self):
        g = self.game()
        play("end 2m\nwarn x", g)
        self.assertEqual(g.runs, [M, 2 * M])
        self.assertEqual(g.now, 2 * M)


class PlayRecordTest(PlayCase):
    def layout_file(self, g, name="base.fkp", rows=(("s/c", "wooden-chest", 0, 0, None, ()),
                                                   ("s/b", "transport-belt", 1, 0, 4, ()))):
        lay = Layout(name=os.path.splitext(name)[0], node=Node("x"), insts=INSTS)
        lay = lay.with_entities(add=[lay.entity(*r) for r in rows])
        path = os.path.join(g.folder, name)
        save_layout(lay, path, CAT)
        return path

    def test_K18_an_action_row_says_when_it_started_and_was_done_and_what_it_changed(self):
        g = self.game(made=rising("iron-plate", 1))
        rec = play("[when made iron-plate >= 2, w: game x=1]", g)
        row = rec.actions[0]
        self.assertEqual((row.name, row.words, row.started, row.done), ("w", "game x=1",
                                                                         2 * M, 2 * M))
        self.assertIsInstance(row.changed, Changed)
        self.assertEqual(row.changed.call, "game")

    def test_K18_a_paste_row_also_says_when_the_last_of_it_was_built(self):
        g = self.game()
        self.layout_file(g)

        def dump(t):            # ghosts until 2 minutes, then standing
            ghost = t < 2 * M
            return F.dump(at("wooden-chest", (0, 0), g=ghost),
                          at("transport-belt", (1, 0), 4, g=ghost))
        g.dump = dump
        rec = play("p: paste base.fkp @0,0 ghosts\n[when built p, warn built]", g,
                   base_dir=g.folder)
        p = [r for r in rec.actions if r.name == "p"][0]
        self.assertEqual(p.done, 0)
        self.assertEqual(p.built, 2 * M)
        self.assertEqual([r.done for r in rec.actions if r.words == "warn built"], [2 * M])

    def test_K16_what_stands_is_read_again_only_after_an_action_that_can_change_it(self):
        g = self.game()
        self.layout_file(g)
        ticks = []

        def dump(t):
            ticks.append(t)
            return F.dump(at("wooden-chest", (0, 0), g=t < 2 * M),
                          at("transport-belt", (1, 0), 4, g=t < 2 * M))
        g.dump = dump
        rec = play("p: paste base.fkp @0,0 ghosts\n[when built p, warn built]\n"
                   "[at 1m, warn a, warn b, warn c]\n[at 1m10s, game x=1, game x=2, warn d]", g,
                   base_dir=g.folder)
        self.assertEqual([r.done for r in rec.actions if r.words == "warn built"], [2 * M])
        self.assertEqual(ticks.count(M), 1)             # a warning moves nothing
        self.assertEqual(ticks.count(M + 600), 2)       # a call may
        self.assertEqual(ticks.count(2 * M), 1)

    def test_K16_a_piece_that_faces_the_wrong_way_or_is_missing_is_named(self):
        s = Play("p: paste a.fkp @0,0 ghosts", 0).root.children[0]
        s.pasted, s.moved = frozenset(), ()
        s.intended = (((0, 0), "inserter", 4), ((1, 0), "inserter", 4), ((2, 0), "pipe", -1),
                      ((3, 0), "inserter", 0))
        look = C.Look(standing_facing=frozenset({((0, 0), "inserter", 4), ((1, 0), "inserter", 8),
                                                 ((2, 0), "pipe", 0)}))
        self.assertEqual(unbuilt(s, look), (("direction", (1, 0), "inserter"),
                                            ("refused", (3, 0), "inserter")))

    def test_K21_a_view_the_plan_asks_for_goes_into_the_record(self):
        g = self.game(dump=F.dump(at("wooden-chest", (1, 1))))
        rec = play("[at 1m, read 0,0,4,4]", g)
        self.assertEqual(len(rec.views), 1)
        v = rec.views[0]
        self.assertEqual((v.tick, v.words), (M, "read 0,0,4,4"))
        self.assertEqual([e.name for e in v.result.layout.entities.values()], ["wooden-chest"])
        self.assertEqual(rec.actions, ())

    def test_K22_the_record_is_rows_and_every_table_is_made_from_it_alone(self):
        g = self.game(made=rising("iron-plate", 30))
        path = os.path.join(g.folder, "play.jsonl")
        rec = play("end 3m\n[at 1m, a: game x=1]\n[at 9m, warn never]", g, record=path)
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(x) for x in f]
        kinds = [r["row"] for r in rows]
        self.assertEqual(kinds.count("action"), 1)
        self.assertEqual(kinds.count("interval"), 4)
        self.assertEqual(kinds.count("undone"), 2)        # the at and the warn after it
        self.assertEqual(kinds[-1], "end")
        back = R.load(path)
        self.assertEqual(R.table(back), R.table(rec))
        self.assertEqual(back.intervals, rec.intervals)
        self.assertEqual(back.ended, rec.ended)

    def test_K11_the_same_save_and_actions_give_the_same_record(self):
        text = "from start\nend 6m\n[when made iron-plate >= 40, a: game x=1]\n" \
               "on t repeat 2m when made iron-plate >= 1 do warn tick"
        recs = []
        for _ in range(2):
            g = self.game(made=rising("iron-plate", 25))
            recs.append(play(text, g, resume=False))
        self.assertEqual(R.to_rows(recs[0]), R.to_rows(recs[1]))
        c = R.compare(*recs)
        self.assertTrue(any("the same in both plays" in x for x in c.lines), c.lines)


class ResumeTest(PlayCase):
    TEXT = "from start\nend 10m\n[at 2m, a: warn one, at 6m, b: warn {b}]"

    def run_play(self, g, b="two", **kw):
        return play(self.TEXT.format(b=b), g, folder=g.folder, **kw)

    def test_K8_a_play_from_a_from_line_saves_checkpoints(self):
        g = self.game()
        self.run_play(g)
        self.assertEqual(g.loads, ["start"])
        names = [n for n, _t in g.saved]
        self.assertTrue(all(n.startswith(CP.PREFIX) for n in names))
        self.assertIn(10 * M, [t for _n, t in g.saved])
        self.assertTrue(os.listdir(os.path.join(g.folder, "checkpoints")))

    def test_K8_a_play_with_no_from_line_saves_none(self):
        g = self.game()
        play("end 3m\n[at 1m, warn x]", g)
        self.assertEqual(g.saved, [])

    def test_K8_a_rerun_resumes_from_the_newest_checkpoint_the_plan_still_gives(self):
        g = self.game()
        first = self.run_play(g)
        g.loads.clear()
        again = self.run_play(g)
        self.assertEqual(len(g.loads), 1)
        self.assertTrue(g.loads[0].startswith(CP.PREFIX))
        self.assertEqual(R.table(again), R.table(first))

    def test_K8_an_edit_to_what_had_not_started_keeps_an_earlier_checkpoint(self):
        g = self.game()
        self.run_play(g)
        cp = {n: t for n, t in g.saved}
        g.loads.clear()
        rec = self.run_play(g, b="three")
        self.assertEqual(len(g.loads), 1)
        self.assertEqual(cp[g.loads[0]], 2 * M)     # the last checkpoint before b started
        self.assertEqual([(r.words, r.done) for r in rec.actions],
                         [("warn one", 2 * M), ("warn three", 6 * M)])

    def test_K8_an_edit_to_a_started_statement_drops_every_checkpoint(self):
        g = self.game()
        self.run_play(g)
        g.loads.clear()
        play("from start\nend 10m\n[at 3m, a: warn one, at 6m, b: warn two]", g, folder=g.folder)
        self.assertEqual(g.loads, ["start"])

    def test_K8_fresh_does_not_resume(self):
        g = self.game()
        self.run_play(g)
        g.loads.clear()
        self.run_play(g, resume=False)
        self.assertEqual(g.loads, ["start"])

    def test_K8_a_checkpoint_past_the_end_is_not_resumed(self):
        g = self.game()
        self.run_play(g)
        g.loads.clear()
        rec = play("from start\nend 4m\n[at 2m, a: warn one, at 6m, b: warn two]", g,
                   folder=g.folder)
        self.assertEqual(rec.ended, 4 * M)
        self.assertNotEqual(g.loads, [])
        self.assertTrue(all(g.states[n] <= 4 * M for n in g.loads))


# -- perform: each action word on a game (K3, K17) -----------------------------------------------------

def act(words, name=None):
    return Action(words.split()[0], tuple(words.split()[1:]), name, 1, words)


class PerformCase(unittest.TestCase):
    def game(self, **kw):
        g = planner(**kw)
        self.addCleanup(g.cleanup)
        return g

    def layout(self, g, name, rows):
        lay = Layout(name=os.path.splitext(name)[0], node=Node("x"), insts=INSTS)
        lay = lay.with_entities(add=[lay.entity(*r) for r in rows])
        save_layout(lay, os.path.join(g.folder, name), CAT)

    def do(self, g, words, name=None, **kw):
        return perform(g, act(words, name), base_dir=g.folder, **kw)

    def lua_of(self, g, kind):
        got = g.sent_of(kind)
        self.assertTrue(got, f"no {kind} Lua sent")
        return got[-1]


BASE = (("s/c", "wooden-chest", 0, 0, None, ()), ("s/b", "transport-belt", 1, 0, 4, ()))


class PerformTest(PerformCase):
    def test_K17_paste_on_the_planner_builds_at_once(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        ch = self.do(g, "paste base.fkp @10,0", name="p1")
        self.assertIn("local FREE = true", self.lua_of(g, "paste"))
        self.assertEqual(set(ch.pasted), {((10, 0), "wooden-chest", "s/c"),
                                        ((11, 0), "transport-belt", "s/b")})
        self.assertEqual(ch.by, "p1")

    def test_X10_paste_ghosts_pastes_ghosts_for_the_robots(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.do(g, "paste base.fkp @0,0 ghosts")
        self.assertIn("local FREE = false", self.lua_of(g, "paste"))

    def test_X17_a_paste_by_a_named_action_is_in_the_record_by_that_name(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.do(g, "paste base.fkp @0,0", name="stage1")
        rows = GREC.load(g.folder).rows
        self.assertEqual({r.by for r in rows}, {"stage1"})
        self.assertEqual({(r.cell, r.name) for r in rows},
                         {((0, 0), "wooden-chest"), ((1, 0), "transport-belt")})

    def test_X11_remove_an_area_takes_the_pieces_away_at_once(self):
        g = self.game(replies={"remove": [{"n": "wooden-chest", "x": 0.5, "y": 0.5, "d": 0,
                                           "how": "destroyed"}]})
        ch = self.do(g, "remove 0,0,3,3")
        code = self.lua_of(g, "remove")
        self.assertEqual(F.ops_in(code), {"area": True})
        self.assertIn("local FREE, ORDER = true, false", code)
        self.assertEqual(ch.removed, (((0, 0), "wooden-chest"),))

    def test_X11_decon_an_area_orders_the_pieces_out(self):
        g = self.game(replies={"remove": [{"n": "wooden-chest", "x": 0.5, "y": 0.5, "d": 0,
                                           "how": "ordered"}]})
        ch = self.do(g, "decon 0,0,3,3")
        self.assertIn("local FREE, ORDER = true, true", self.lua_of(g, "remove"))
        self.assertEqual((ch.removed, ch.ordered), ((), (((0, 0), "wooden-chest"),)))

    def test_X11_remove_dropped_takes_what_the_record_has_that_the_layout_dropped(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.layout(g, "base2.fkp", BASE[:1])
        self.do(g, "paste base.fkp @0,0", name="s1")
        self.do(g, "remove --dropped base2.fkp @0,0")
        ops = F.ops_in(self.lua_of(g, "remove"))
        self.assertEqual(ops, {"entities": [{"name": "transport-belt", "x": 1, "y": 0}]})

    def test_X11_decon_dropped_orders_out_what_remove_dropped_would_remove(self):
        sent = []
        for word in ("remove", "decon"):
            g = self.game()
            self.layout(g, "base.fkp", BASE)
            self.layout(g, "base2.fkp", BASE[:1])
            self.do(g, "paste base.fkp @5,5", name="s1")
            self.do(g, f"{word} --dropped base2.fkp @5,5")
            code = self.lua_of(g, "remove")
            sent.append((F.ops_in(code), "ORDER = true, true" in code))
        self.assertEqual(sent[0][0], sent[1][0])
        self.assertEqual((sent[0][1], sent[1][1]), (False, True))

    def test_X11_dropped_with_of_takes_only_what_pastes_of_that_name_pasted(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.layout(g, "far.fkp", (("f/c", "iron-chest", 0, 0, None, ()),))
        self.layout(g, "empty.fkp", ())
        self.do(g, "paste base.fkp @0,0", name="a1")
        self.do(g, "paste far.fkp @20,20", name="b1")
        self.do(g, "decon --dropped empty.fkp @0,0 --of a")
        names = sorted(e["name"] for e in F.ops_in(self.lua_of(g, "remove"))["entities"])
        self.assertEqual(names, ["transport-belt", "wooden-chest"])

    def test_X11_remove_dropped_leaves_what_another_layout_pasted(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.layout(g, "base2.fkp", BASE[:1])
        self.layout(g, "far.fkp", (("f/c", "iron-chest", 0, 0, None, ()),))
        self.do(g, "paste base.fkp @0,0", name="s1")
        self.do(g, "paste far.fkp @20,20", name="other")
        self.do(g, "remove --dropped base2.fkp @0,0")
        names = sorted(e["name"] for e in F.ops_in(self.lua_of(g, "remove"))["entities"])
        self.assertEqual(names, ["transport-belt"])

    def test_X11_a_paste_removes_nothing_for_being_absent_from_the_layout(self):
        g = self.game()
        self.layout(g, "base.fkp", BASE)
        self.layout(g, "base2.fkp", BASE[:1])
        self.do(g, "paste base.fkp @0,0", name="s1")
        ch = self.do(g, "paste base2.fkp @0,0", name="s2")
        self.assertEqual(g.sent_of("remove"), [])
        self.assertEqual(ch.removed, ())
        self.assertIsNotNone(GREC.load(g.folder).at((1, 0), "transport-belt"))

    def test_X12_paste_an_entity_by_name_at_a_cell(self):
        g = self.game(replies={"paste_entity": {"ok": True}})
        ch = self.do(g, "paste iron-chest @3,4")
        code = self.lua_of(g, "paste_entity")
        self.assertIn("'iron-chest'", code)
        self.assertEqual([(c, n) for c, n, _k in ch.pasted], [((3, 4), "iron-chest")])

    def test_X18_carry_in_asks_the_game_for_the_items(self):
        g = self.game(replies={"carry": {"ok": True, "asked": 5, "stock": 10, "reach": True,
                                         "name": "stone-furnace", "inventory": "fuel"}})
        ch = self.do(g, "carry coal 5 in @3,4")
        code = self.lua_of(g, "carry")
        self.assertIn("local item, n, want, invname, way, slot = 'coal', 5, nil, nil, 'in', nil",
                      code)
        self.assertEqual(ch.changed, (((3, 4), "stone-furnace", "carry in", (5, 10),
                                       ("coal", 5)),))
        self.assertEqual(ch.findings, ())

    def test_X18_carry_out_with_name_inventory_and_slot(self):
        g = self.game(replies={"carry": {"ok": True, "asked": 7, "stock": 0, "reach": True,
                                         "name": "wooden-chest", "inventory": "chest"}})
        self.do(g, "carry iron-plate 7 out @1,2 --name wooden-chest --inventory chest --slot 3")
        code = self.lua_of(g, "carry")
        self.assertIn("'iron-plate', 7, 'wooden-chest', 'chest', 'out', 3", code)

    def test_X18_carry_is_a_plan_action(self):
        d = Driver("[at 1m, carry coal 5 in @0,0]").run()
        self.assertEqual(d.acted, [(M, "carry coal 5 in @0,0")])

    def test_X14_game_sends_its_lua(self):
        g = self.game(replies={"other": "7"})
        ch = self.do(g, "game rcon.print(7)")
        self.assertIn("rcon.print(7)", g.sent)
        self.assertEqual(ch.lines, ("7",))

    def test_X14_inline_lua_goes_as_written(self):
        for lua in ("rcon.print(math.max(f(-8),f(2)))", "local t={1, 2} rcon.print(t[1], #t)",
                    'rcon.print("a  b (",f(1),2)'):
            plan = parse("[ game " + lua + " # a note\n save s1 ]\nend +1m\n")
            first, second = plan.body.items[0].items
            self.assertEqual((first.args, second.word), ((lua,), "save"))

    def test_X14_game_file_sends_the_files_lua(self):
        g = self.game()
        with open(os.path.join(g.folder, "x.lua"), "w") as f:
            f.write("rcon.print('from a file')")
        self.do(g, "game --file x.lua")
        self.assertIn(lua_args([]) + "\nrcon.print('from a file')", g.sent)

    def test_X15_game_lua_that_registers_a_handler_is_refused(self):
        g = self.game()
        with self.assertRaises(Misuse):
            self.do(g, "game script.on_event(1,print)")
        self.assertNotIn("script.on_event(1,print)", g.sent)

    def test_K12_save_is_a_named_save_state(self):
        g = self.game()
        self.assertIsNone(self.do(g, "save before-smelting"))
        self.assertIn("before-smelting", g.saves())

    def test_K3_speed_sets_the_games_speed(self):
        g = self.game()
        self.do(g, "speed 8")
        self.assertEqual(g.speeds, [8.0])

    def test_K3_warn_says_its_text(self):
        g = self.game()
        said = []
        got = perform(g, Action("warn", ('"low', 'iron"'), None, 1, 'warn "low iron"'),
                      echo=said.append)
        self.assertEqual(got, "low iron")
        self.assertEqual(said, ["warning: low iron"])

    def test_K3_stop_returns_its_reason(self):
        g = self.game()
        self.assertEqual(perform(g, Action("stop", ('"done"',), None, 1, 'stop "done"')), "done")

    def test_K21_read_walk_and_compare_are_views(self):
        g = self.game(dump=F.dump(at("wooden-chest", (0, 0)), at("transport-belt", (1, 0), 4)))
        self.layout(g, "base.fkp", BASE)
        r = self.do(g, "read 0,0,3,3")
        self.assertEqual(len(r.layout.entities), 2)
        c = self.do(g, "compare base.fkp @0,0 0,0,3,3")
        self.assertEqual((c.game_only, c.layout_only, c.differs), ((), (), ()))
        w = self.do(g, "walk nonet 0,0,3,3")
        self.assertTrue(hasattr(w, "lines"))
        self.assertEqual(g.sent_of("paste") + g.sent_of("remove") + g.sent_of("edit"), [])

    def test_K17_a_word_that_is_no_action_is_refused(self):
        g = self.game()
        with self.assertRaises(ValueError):
            self.do(g, "explode 0,0")

    def test_K3_an_area_must_have_four_numbers(self):
        g = self.game()
        with self.assertRaises(ValueError):
            self.do(g, "remove 0,0,3")


if __name__ == "__main__":
    unittest.main()
