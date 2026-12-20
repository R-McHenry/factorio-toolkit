"""The plan file's grammar (SPEC part 15: K1-K6, K8, K14-K16, K21), through ``fk.planner.plan``.

Only parsing and the refusals made before anything runs: no game, no play.
"""
import unittest

from fk.planner import plan as P
from fk.planner.conditions import Cond


def parse(text):
    return P.parse(text)


def refused(test, text):
    with test.assertRaises(P.PlanError) as cm:
        P.parse(text)
    return cm.exception


class StartTogetherTest(unittest.TestCase):
    def test_K1_statements_on_following_lines_start_together(self):
        """Two statements on following lines are both items of the file's ( ) block: neither waits on the other."""
        p = parse("paste a.fkp @0,0\npaste b.fkp @4,0\n")
        self.assertEqual(p.body.kind, "par")
        self.assertEqual([(a.word, a.args, a.line) for a in p.body.items],
                         [("paste", ("a.fkp", "@0,0"), 1), ("paste", ("b.fkp", "@4,0"), 2)])

    def test_K14_a_plan_with_no_blocks_is_every_action_at_once(self):
        """A plan without blocks has no stages: every action is a direct item of the one ( ) block."""
        p = parse("save a\nspeed 10\nwarn \"hi\"\non t when ghosts<=0 do save b\n")
        self.assertEqual(p.body.kind, "par")
        self.assertEqual(len(p.body.items), 4)
        self.assertFalse(any(isinstance(x, P.Block) for x in p.body.items))
        self.assertIsInstance(p.body.items[3], P.Trigger)

    def test_K14_a_sequence_is_one_item_among_the_others(self):
        """A [ ] block is one item of the file's ( ) block, beside the other actions."""
        p = parse("[ at +1m, save a ]\nsave b\n")
        seq, other = p.body.items
        self.assertEqual((seq.kind, len(seq.items)), ("seq", 2))
        self.assertEqual(other.word, "save")


class BlockTest(unittest.TestCase):
    def test_K2_the_file_is_one_round_block(self):
        """The file is one ( ) block, whatever it holds."""
        self.assertEqual(parse("save x").body.kind, "par")
        self.assertEqual(parse("[ save x ]").body.kind, "par")

    def test_K2_square_and_round_blocks_nest(self):
        """[ ] and ( ) nest to any depth, each keeping its kind and its items in order."""
        p = parse("( [ at +1m, save a ], ( save b, [ save c, save d ] ) )")
        (outer,) = p.body.items
        self.assertEqual(outer.kind, "par")
        seq, inner = outer.items
        self.assertEqual(seq.kind, "seq")
        self.assertIsInstance(seq.items[0], P.Wait)
        self.assertEqual(inner.kind, "par")
        self.assertEqual(inner.items[1].kind, "seq")
        self.assertEqual([a.args for a in inner.items[1].items], [("c",), ("d",)])

    def test_K2_an_empty_block_is_a_block_with_no_items(self):
        """An empty [ ] or ( ) is accepted, a block with nothing in it (done at once)."""
        for text, kind in (("[ ]", "seq"), ("()", "par"), ("[ ( ) ]", "seq")):
            (b,) = parse(text).body.items
            self.assertEqual(b.kind, kind, text)
        (b,) = parse("[ ]").body.items
        self.assertEqual(b.items, ())

    def test_K2_a_comma_that_ends_a_word_separates_statements(self):
        """A comma ending a word separates statements as a newline does; @X,Y and quoted text keep theirs."""
        p = parse("[ paste a.fkp @0,0, save x ], save y")
        seq, last = p.body.items
        self.assertEqual([s.text for s in seq.items], ["paste a.fkp @0,0", "save x"])
        self.assertEqual(seq.items[0].args, ("a.fkp", "@0,0"))
        self.assertEqual(last.text, "save y")
        same = parse("[ paste a.fkp @0,0\nsave x ]\nsave y")
        self.assertEqual([s.text for s in same.body.items[0].items], ["paste a.fkp @0,0", "save x"])
        save, warn = parse('save x, warn "a, b"').body.items
        self.assertEqual((save.text, warn.word, len(warn.args)), ("save x", "warn", 1))
        self.assertIn("a, b", warn.args[0])

    def test_K2_a_paren_inside_a_condition_belongs_to_the_condition(self):
        """A ( inside a condition groups tests; it opens no block."""
        p = parse("[ paste a.fkp @0,0, on t when (ghosts<=1 or ghosts>=9) do save x ], save y")
        seq, _last = p.body.items
        trig = seq.items[1]
        self.assertIsInstance(trig, P.Trigger)
        self.assertIsInstance(trig.cond, Cond)
        self.assertEqual(trig.cond.tree[0], "or")
        self.assertEqual(trig.do.text, "save x")

    def test_K2_a_block_never_closed_or_closed_wrongly_is_refused(self):
        """A bracket left open, closed by the other kind, or closing nothing is refused with its line."""
        for text, why in (("[ save x", "never closed"), ("[ save x )", "closes the `[`"),
                          ("save x ]", "closes no block"), ("save a\n( save x", "never closed")):
            e = refused(self, text)
            self.assertIn(why, str(e), text)
        self.assertEqual(refused(self, "save a\n( save x").line, 2)


class ActionTest(unittest.TestCase):
    def test_K3_every_action_word_is_an_action(self):
        """paste, remove, decon, game, save, speed, stop and warn each parse as an action."""
        lines = {"paste": "paste a.fkp @0,0", "remove": "remove 0,0,3,3",
                 "decon": "decon 0,0,3,3", "game": "game research automation", "save": "save s1",
                 "speed": "speed 10", "stop": 'stop "done"', "warn": 'warn "look"'}
        for word, line in lines.items():
            self.assertIn(word, P.ACTION_WORDS)
            (a,) = parse(line).body.items
            self.assertIsInstance(a, P.Action, line)
            self.assertEqual(a.word, word)
        (a,) = parse("stop").body.items
        self.assertEqual((a.word, a.args), ("stop", ()))

    def test_K3_an_action_with_the_wrong_arguments_is_refused(self):
        """An action missing what it takes, or given too much, is refused before anything runs."""
        for text, why in (("save", "save takes 1 argument"), ("save a b", "save takes 1 argument"),
                          ("speed", "speed takes 1"), ("warn", "warn takes its text"),
                          ("remove", "remove takes arguments"), ("game", "game takes arguments"),
                          ('stop "a" "b"', "stop takes at most")):
            self.assertIn(why, str(refused(self, text)), text)

    def test_K3_a_word_no_line_starts_with_is_refused_with_the_list(self):
        """A line starting with no action, view or plan word is refused, naming what a line may be."""
        e = refused(self, "save a\nfrobnicate x")
        self.assertEqual(e.line, 2)
        for w in ("paste", "warn", "read", "`on`", "`when`", "`at`", "`end`", "`from`"):
            self.assertIn(w, str(e))

    def test_K3_the_trigger_form(self):
        """`on NAME [repeat TIME] when COND do ITEM`: its name, repeat in ticks, condition and item."""
        (t,) = parse("on t1 repeat 5m when made:iron-plate>=100 do save x").body.items
        self.assertEqual((t.name, t.repeat), ("t1", 18000))
        self.assertEqual(t.cond.tree[1].subject, "made iron-plate")
        self.assertEqual((t.do.word, t.do.args), ("save", ("x",)))
        (t,) = parse("on u when ghosts<=0 do [ save a, save b ]").body.items
        self.assertIsNone(t.repeat)
        self.assertEqual((t.do.kind, len(t.do.items)), ("seq", 2))

    def test_K3_a_malformed_trigger_is_refused_with_its_form(self):
        """An `on` line without do, a name, a condition, or with repeat 0 is refused, giving the form."""
        for text, why in (("on t when ghosts<=3", "ends in `do`"),
                          ("on when ghosts<=3 do save x", "starts with the trigger's name"),
                          ("on t do save x", "waits on a condition"),
                          ("on t repeat when ghosts<=1 do save x", None),
                          ("on t repeat 0s when ghosts<=1 do save x", "above 0")):
            e = refused(self, text)
            if why:
                self.assertIn(why, str(e), text)
        self.assertIn("on NAME [repeat TIME] when CONDITION do ACTION",
                      str(refused(self, "on t when ghosts<=3")))

    def test_K3_waits_at_a_time_after_a_start_and_on_a_condition(self):
        """`at TIME`, `at +TIME` and `when COND` parse as waits with their ticks or condition."""
        seq = parse("[ at 10m, at +90s, when ghosts<=0, save x ]").body.items[0]
        at, plus, when, _ = seq.items
        self.assertEqual((at.kind, at.ticks), ("at", 36000))
        self.assertEqual((plus.kind, plus.ticks), ("at+", 5400))
        self.assertEqual(when.kind, "when")
        self.assertEqual(when.cond.tree[1].subject, "ghosts")

    def test_K3_a_when_without_a_condition_or_with_words_after_it_is_refused(self):
        """`when` alone, or a condition followed by stray words, is refused with its line."""
        self.assertIn("when takes a condition", str(refused(self, "[ when\n save x ]")))
        e = refused(self, "[ when ghosts<=0 junk, save x ]")
        self.assertIn("ends before `junk`", str(e))
        self.assertIn("at takes 1 argument", str(refused(self, "[ at 1m 2m, save x ]")))

    def test_K3_ticks_of_reads_times_with_units(self):
        """A time carries its units: 8h, 90m, 10s, 1h30m, 1.5m in game ticks; other forms are refused."""
        for text, ticks in (("8h", 1728000), ("90m", 324000), ("10s", 600), ("1h30m", 324000),
                            ("1.5m", 5400), ("0s", 0)):
            self.assertEqual(P.ticks_of(text), ticks, text)
        for bad in ("", "3:20", "x", "3d", "m", "10s5", "-5m"):
            with self.assertRaises(ValueError, msg=bad):
                P.ticks_of(bad)
        self.assertIn("a time is like", str(refused(self, "[ at 3:20, save x ]")))


class TriggerInBlockTest(unittest.TestCase):
    def test_K4_a_trigger_in_a_square_block_follows_the_item_before_it(self):
        """A trigger in a [ ] block is the item after the one before it, kept with its own condition."""
        seq = parse("[ at +1m, on t when time >= 2h do save x ]").body.items[0]
        wait, trig = seq.items
        self.assertEqual((wait.kind, wait.ticks), ("at+", 3600))
        self.assertIsInstance(trig, P.Trigger)
        self.assertEqual(trig.cond.tree[1].value, 432000)


class WaitRefusedTest(unittest.TestCase):
    def test_K5_a_bare_wait_at_the_top_level_is_refused_with_the_square_form(self):
        """A top-level `when` or `at` holds nothing: refused, naming the line and the [ ] form to write."""
        e = refused(self, "save a\n\nwhen ghosts<=0\n")
        self.assertEqual(e.line, 3)
        self.assertIn("nothing waits on it", str(e))
        self.assertIn("[ when ghosts<=0, ACTION ]", e.advice)
        e = refused(self, "at 3m")
        self.assertIn("[ at 3m, ACTION ]", e.advice)

    def test_K5_a_wait_nothing_follows_in_a_square_block_is_refused(self):
        """A wait last in its [ ] block, or in a ( ) block nothing in a [ ] block follows, is refused."""
        for text in ("[ save x, at +1m ]", "( at +1m, save x )", "[ save x, ( at +1m ) ]",
                     "on t when ghosts<=1 do at 1m", "( [ save x, when ghosts<=0 ] )"):
            self.assertIn("nothing waits on it", str(refused(self, text)), text)

    def test_K5_a_wait_held_directly_or_through_blocks_is_accepted(self):
        """A wait followed by an item in a [ ] block, directly or through the blocks between, parses."""
        for text in ("[ at +1m, save x ]", "[ (at +1m, save x), save y ]",
                     "[ ( [ when ghosts<=0 ] ), save y ]", "on t when ghosts<=1 do [ at +1m, save x ]"):
            parse(text)

    def test_K5_old_forms_are_refused_with_what_to_write(self):
        """`run N` and `when ... by T` are refused, each saying what to write instead."""
        e = refused(self, "[ run 600, save x ]")
        self.assertIn("at +600", e.advice)
        e = refused(self, "[ when ghosts<=0 by 46m, save x ]")
        self.assertIn("time >= 46m", e.advice)


class EndAndFromTest(unittest.TestCase):
    def test_K6_the_end_line(self):
        """`end 8h` is a game time, `end +2h` a time after the start; one end line, at the top."""
        self.assertEqual(parse("end 8h\nsave x").end, ("at", 1728000))
        self.assertEqual(parse("end +2h\nsave x").end, ("at+", 432000))
        self.assertIsNone(parse("save x").end)
        self.assertIn("one end line", str(refused(self, "end 1h\nend 2h")))
        self.assertIn("not in a block", str(refused(self, "[ save x, end 1h ]")))

    def test_K8_the_from_line(self):
        """`from SAVE` names the start; it goes first and only once."""
        p = parse("from start-1\nend +2h\nsave x")
        self.assertEqual((p.start, p.end), ("start-1", ("at+", 432000)))
        self.assertEqual(len(p.body.items), 1)
        self.assertIn("from goes first", str(refused(self, "save x\nfrom s")))
        self.assertIn("one from line", str(refused(self, "from a\nfrom b")))


class LayoutAndNamesTest(unittest.TestCase):
    def test_K15_paste_takes_a_layout_file_or_an_entity(self):
        """paste takes a layout file, or one entity's name and a cell (X12); without either it
        is refused with both forms."""
        (a, b) = parse("paste out/m3.fkp @10,-4\npaste iron-chest @0,0").body.items
        self.assertEqual((a.word, a.args), ("paste", ("out/m3.fkp", "@10,-4")))
        self.assertEqual((b.word, b.args), ("paste", ("iron-chest", "@0,0")))
        self.assertEqual((P.pastes_entity(a.args), P.pastes_entity(b.args)), (False, True))
        e = refused(self, "paste")
        self.assertIn("takes a layout file, or an entity's name and a cell", str(e))
        self.assertEqual(e.advice, "paste FILE [@X,Y] [ghosts] [force] [strict]  or  "
                                   "paste NAME @X,Y [DIR] [force]")

    def test_X12_a_line_that_starts_with_place_is_refused_with_the_paste_to_write(self):
        """place is no action word: placing is done in a design, and the line says the paste."""
        self.assertNotIn("place", P.ACTION_WORDS)
        for text in ("place iron-chest @1,1", "a: place iron-chest @1,1",
                     "on t when time >= 1m do place iron-chest @1,1"):
            e = refused(self, text)
            self.assertEqual(e.msg, "place is done in a design; in the game an entity is pasted")
            self.assertEqual(e.advice, "paste NAME @X,Y [DIR]")

    def test_K16_an_action_may_be_given_a_name(self):
        """`NAME: ACTION` names the action; a name is used once, triggers included."""
        (a,) = parse("core: paste m3.fkp @0,0").body.items
        self.assertEqual((a.name, a.word, a.text), ("core", "paste", "paste m3.fkp @0,0"))
        e = refused(self, "a: save x\na: save y")
        self.assertEqual(e.line, 2)
        self.assertIn("already used on line 1", str(e))
        self.assertIn("already used", str(refused(self, "t: save x\non t when ghosts<=0 do save y")))
        self.assertIn("names an action", str(refused(self, "core:")))

    def test_K16_a_condition_waits_on_a_named_action(self):
        """A when may wait on a named action being done, or on its paste being built."""
        p = parse("a: paste a.fkp @0,0\n[ when done a, save x ]\n[ when built a, save y ]")
        done = p.body.items[1].items[0].cond.tree[1]
        built = p.body.items[2].items[0].cond.tree[1]
        self.assertEqual((done.subject, built.subject), ("done a", "built a"))

    def test_K16_flow_is_a_plan_condition(self):
        """`flow ITEM >= RATE` parses in a plan's condition, the rate per second."""
        seq = parse("[ when flow iron-plate >= 2700/min, save x ]").body.items[0]
        t = seq.items[0].cond.tree[1]
        self.assertEqual((t.subject, t.op, t.value), ("flow iron-plate", ">=", 45.0))


class ViewTest(unittest.TestCase):
    def test_K21_a_plan_may_ask_for_a_view(self):
        """read, walk and compare are plan lines, at a time or on a condition in a [ ] block."""
        p = parse("[ at +5m, read 0,0,10,10 ]\n[ when ghosts<=0, walk iron ]\n"
                  "[ at 1h, compare out/m3.fkp ]")
        words = [b.items[1].word for b in p.body.items]
        self.assertEqual(words, ["read", "walk", "compare"])
        for w in ("read", "walk", "compare"):
            self.assertIn(w, P.VIEW_WORDS)
        self.assertIn("walk takes arguments", str(refused(self, "walk")))


if __name__ == "__main__":
    unittest.main()
