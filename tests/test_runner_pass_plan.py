"""Plan lines that do not fit (K29, K30, K31), as a plan refuses them before anything runs and as
a command refuses them before a game is asked for (K17). No game: ``tests._fake_planner``.
"""
import contextlib
import io
import unittest

from fk import cli
from fk.planner import plan as P
from fk.planner.plan import Action
from fk.planner.play import perform, play
from fk.report import Misuse
from tests import _fake_link as F
from tests._fake_planner import FakePlanner


def refused(test, text):
    with test.assertRaises(P.PlanError) as cm:
        P.parse(text)
    return cm.exception


def do(game, words):
    w = words.split()
    return perform(game, Action(w[0], tuple(w[1:]), text=words))


class FewWordsTest(unittest.TestCase):
    def test_K29_a_line_short_of_its_words_is_refused_with_the_action_written_out(self):
        """K29: fewer words than the action takes: the line, and the action with its words."""
        e = refused(self, "save a\nrecipe @3,4 assembling-machine-1\n")
        self.assertEqual(e.line, 2)
        self.assertEqual(e.advice, "recipe @X,Y MACHINE RECIPE")
        self.assertIn("recipe takes 3 words at least, got 2", str(e))
        for line, usage in (("turn @0,0 inserter", "turn @X,Y NAME DIR"),
                            ("carry coal 5 in", "carry ITEM COUNT in|out @X,Y"),
                            ("upgrade @0,0 inserter", "upgrade @X,Y NAME TO"),
                            ("request @0,0", "request @X,Y NAME"),
                            ("paste iron-chest", "paste NAME @X,Y"),
                            ("wire @0,0 @1,0 red", "wire @X,Y NAME @X,Y NAME"),
                            ("remove --dropped", "remove --dropped FILE"),
                            ("research", "research TECH")):
            self.assertIn(usage, refused(self, line).advice, line)

    def test_K29_every_action_word_has_its_words(self):
        """K29: no action word is without the line that writes it."""
        for w in P.ACTION_WORDS + P.VIEW_WORDS:
            self.assertTrue(P.USAGE[w][1].startswith(w), w)

    def test_K29_a_word_that_is_no_cell_where_the_action_takes_one(self):
        """K29: `paste NAME 3,4` is not pasted at 0,0: the cell is written @X,Y."""
        e = refused(self, "paste iron-chest 3,4")
        self.assertIn("a cell is written @X,Y, got '3,4'", str(e))

    def test_K29_a_layout_goes_to_no_cell_the_line_did_not_say(self):
        """K29: `paste FILE 3,4` is not pasted at 0,0, nor is a cell written late or a word the
        paste does not know passed over; `--dropped FILE` reads its cell the same way."""
        e = refused(self, "save a\npaste a.fkp -40,60 ghosts")
        self.assertEqual(e.line, 2)
        self.assertIn("a cell is written @X,Y, got '-40,60'", str(e))
        self.assertIn("paste FILE [@X,Y]", e.advice)
        for line, why in (("paste a.fkp @3", "a cell is written @X,Y, got '@3'"),
                          ("paste a.fkp ghosts @3,4", "the cell comes right after the file"),
                          ("paste a.fkp @3,4 ghost", "'ghost' after the file has no meaning"),
                          ("remove --dropped a.fkp 3,4", "a cell is written @X,Y, got '3,4'"),
                          ("decon --dropped a.fkp --of b @3,4", "right after the file")):
            self.assertIn(why, str(refused(self, line)), line)
        for line in ("paste a.fkp", "paste a.fkp ghosts", "paste a.fkp @-3,4 ghosts force strict",
                     "paste a.fkp @3,4 --force on lab", "remove --dropped a.fkp",
                     "decon --dropped a.fkp @3,4 --of b on lab", "remove --dropped a.fkp --of b"):
            P.parse(line)

    def test_K29_a_word_that_is_no_area_where_the_action_takes_one(self):
        """K29: `decon @X,Y NAME` is refused when the plan is read, not when the play gets there."""
        e = refused(self, "save a\n[\nat 10s\ndecon @-2,34 fast-inserter\n]\n")
        self.assertEqual(e.line, 4)
        self.assertIn("the one cell is -2,34,-2,34", str(e))
        self.assertIn("decon X0,Y0,X1,Y1", e.advice)
        for line in ("decon -2,34", "remove 3,3,0,0", "read 0,0,3", "walk iron @0,0",
                     "compare a.fkp @1,1 0,0", "compare a.fkp @1 0,0,3,3"):
            refused(self, line)
        # a name after the area would be passed over and the whole area taken
        self.assertIn("'inserter' after it has no meaning",
                      str(refused(self, "remove 0,0,3,3 inserter")))
        for line in ("decon -2,34,-2,34", "remove 0,0,3,3 on lab", "read on lab",
                     "decon --dropped a.fkp @0,0 --of a", "walk iron 0,0,3,3",
                     "compare a.fkp @1,1 0,0,3,3"):
            P.parse(line)

    def test_K29_K17_a_command_short_of_its_words_is_refused_before_a_game_is_asked_for(self):
        """K29 K17: the command says the action with its words, and needs no game to say it."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["recipe", "@3,4", "assembling-machine-1", "--folder", "no-such"])
        self.assertEqual(code, cli.MISUSE)
        self.assertIn("fk recipe: recipe takes 3 words at least, got 2", out.getvalue())
        self.assertIn("write: fk recipe @X,Y MACHINE RECIPE", out.getvalue())

    def test_K29_a_view_without_its_area_fits(self):
        """K29 X2: a view's area is an optional word, so `read` alone is a whole line."""
        p = P.parse("read\nwalk iron\ncompare a.fkp\n")
        self.assertEqual([a.args for a in p.body.items], [(), ("iron",), ("a.fkp",)])


class DirectionTest(unittest.TestCase):
    def test_K30_a_direction_reads_as_a_layout_writes_it_or_as_the_game_numbers_it(self):
        """K30: N E S W are 0 4 8 12."""
        self.assertEqual([P.dir_of(w) for w in ("N", "E", "S", "W", "0", "4", "8", "12", "e")],
                         [0, 4, 8, 12, 0, 4, 8, 12, 4])
        with self.assertRaises(ValueError):
            P.dir_of("up")

    def test_K30_paste_of_an_entity_and_turn_take_a_letter(self):
        """K30: `paste NAME @X,Y E` and `turn @X,Y NAME S` reach the game as 4 and 8."""
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        do(g, "paste inserter @3,4 E")
        self.assertIn("direction = 4,", g.sent_of("paste_entity")[-1])
        do(g, "turn @3,4 inserter S")
        self.assertEqual(F.ops_in(g.sent_of("edit")[-1])[0]["d"], 8)

    def test_K30_a_word_that_is_no_direction_is_refused_before_anything_runs(self):
        """K30 K29: the refusal names the line and says what a direction is."""
        for line in ("turn @0,0 inserter left", "paste inserter @0,0 left"):
            e = refused(self, line)
            self.assertIn("a direction is N, E, S or W", str(e), line)


class UnknownNameTest(unittest.TestCase):
    def test_K31_an_action_naming_what_the_game_does_not_have_is_refused_with_the_name(self):
        """K31: entity, item, recipe and technology names are each looked up."""
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        for words, name in (("paste req @0,0", "req"),
                            ("recipe @0,0 assembling-machine-1 gears", "gears"),
                            ("request @0,0 requester-chest stone=80 stones=2", "stones"),
                            ("upgrade @0,0 inserter quick-inserter", "quick-inserter"),
                            ("research automaton", "automaton"),
                            ("carry cole 5 in @0,0", "cole"),
                            ("carry coal 5 in @0,0 --name furnace", "furnace")):
            with self.assertRaises(Misuse, msg=words) as cm:
                do(g, words)
            # a paste of what is no entity may be a layout file written without its extension
            hint = " (a layout file is written with its extension, as req.fkp)"
            self.assertEqual(str(cm.exception), f"nothing in the game is named {name!r}"
                             + (hint if words.startswith("paste") else ""), words)
        self.assertEqual(g.sent, [], "a refused action sent the game something")

    def test_K31_a_quality_is_not_part_of_a_name(self):
        """K31 M35: `iron-plate@rare` is the item iron-plate."""
        self.assertEqual(P.unknown_names("carry", ["iron-plate@rare", "5", "in", "@0,0"]), ())
        self.assertEqual(P.unknown_names("request", ["@0,0", "requester-chest", "stone@rare=4"]),
                         ())

    def test_K31_a_play_refuses_the_plan_before_anything_runs(self):
        """K31: the line and the name, and the game is not touched."""
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        with self.assertRaises(P.PlanError) as cm:
            play("warn hi\n[ at +1m, research automaton ]\n", g)
        self.assertEqual(cm.exception.line, 2)
        self.assertIn("nothing in the game is named 'automaton'", str(cm.exception))
        self.assertEqual(g.sent, [])

    def test_K31_K17_a_command_says_the_name(self):
        """K31 K17: `fk paste req 3,4` is answered with the name, with no game."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["paste", "req", "3,4", "--folder", "no-such"])
        self.assertEqual(code, cli.MISUSE)
        self.assertEqual(out.getvalue().strip(), "fk paste: nothing in the game is named 'req' "
                         "(a layout file is written with its extension, as req.fkp)")

    def test_X12_K17_fk_place_is_refused_with_the_paste_to_write(self):
        """X12 K17: `fk place` is no command; it is a misuse that says the paste, with no game."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["place", "iron-chest", "3,4", "--folder", "no-such"])
        self.assertEqual(code, cli.MISUSE)
        self.assertEqual(out.getvalue().strip(), "fk place: place is done in a design; in the game "
                         "an entity is pasted (write: fk paste NAME @X,Y [DIR])")

    def test_B6_fk_build_is_refused_with_the_compile_to_write(self):
        """B6: `fk build` is no command; it is a misuse that says the compile to write."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["build", "x.fk"])
        self.assertEqual(code, cli.MISUSE)
        self.assertEqual(out.getvalue().strip(), "fk build: build is done in the game; a design "
                         "is compiled (write: fk compile [SCRIPT | SOURCE.fk])")


class WireEndTest(unittest.TestCase):
    def test_K17_a_wire_names_the_entity_at_each_end(self):
        """K17 X13: `wire @X,Y NAME @X,Y NAME COLOUR`, a connector after a dot."""
        g = FakePlanner()
        self.addCleanup(g.cleanup)
        do(g, "wire @0,0 decider-combinator.out @3,0 small-lamp red")
        op = F.ops_in(g.sent_of("edit")[-1])[0]
        self.assertEqual((op["name"], op["conn"], op["name2"], op["conn2"]),
                         ("decider-combinator", "combinator_output_red", "small-lamp",
                          "circuit_red"))


if __name__ == "__main__":
    unittest.main()
