"""K39: a player's own thoughts come back when their condition holds. No game."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fk import cli, hindsight as H

FILE = """plan: sketch.txt
blocks: blocks/*.fk

## again
when: resumes >= 3
> I've resumed {resumes} times.

## fix
when: fixes >= 2
> Mended {item} {fixes} times.

## makers
when: makers advanced-circuit >= 2
> {makers} blocks make {item}.

## ground
when: left copper-ore < 30
> {item} lasts {left} hours.

## ask
when: asked = 0
> What for?
"""


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="fk-hind-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        env = {k: v for k, v in os.environ.items() if k != "FK_HINDSIGHT"}
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)
        self.write("hindsight.md", FILE)
        self.write("sketch.txt", "one")
        self.plan = self.write("a.plan", "end +1h\n")
        self.game = os.path.join(self.dir, "game")

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def play(self, text="end +1h\n", resumed=True):
        w = H.Watch(self.game, self.plan, text)
        if resumed:
            w.heard("play: resumed from checkpoint play-1 at tick 5")
        w.ended()
        return w

    def said(self):
        return H.speak(self.game, out=io.StringIO())


class TestAccount(Case):
    def test_a_thought_comes_once_and_again_when_twice_as_bad(self):
        self.play(resumed=False)
        self.play(), self.play()
        self.assertEqual(self.said(), [])
        self.play()
        self.assertEqual(self.said(), ["I've resumed 3 times."])
        self.play(), self.play()
        self.assertEqual(self.said(), [])
        self.play()
        self.assertEqual(self.said(), ["I've resumed 6 times."])

    def test_work_on_the_hand_plan_begins_the_count_anew(self):
        self.play(resumed=False)
        for _ in range(3):
            self.play()
        self.assertEqual(len(self.said()), 1)
        self.write("sketch.txt", "two")
        self.assertEqual(self.said(), [])
        for _ in range(3):
            self.play()
        self.assertEqual(self.said(), ["I've resumed 3 times."])

    def test_a_fresh_play_is_another_tree(self):
        for _ in range(2):
            self.play(resumed=False)
            self.play(), self.play()
        self.assertEqual(self.said(), [])

    def test_items_the_changes_name(self):
        self.play("end +1h\n", resumed=False)
        self.play("carry steel-plate 5 in @1,1\nend +1h\n")
        self.assertEqual(self.said(), [])
        self.play("carry steel-plate 9 in @1,1  # not copper-plate\nend +1h\n")
        self.assertEqual(self.said(), ["Mended steel plate 2 times."])

    def test_a_play_whose_process_died_is_closed(self):
        H.Watch(self.game, self.plan, "end +1h\n")
        book = H.Book.open(os.path.join(self.dir, "hindsight.md"))
        book.state["plays"][0]["pid"] = 2 ** 22 + 12345
        book.look(book.state["plays"][0]["start"] + 9999)
        self.assertEqual(book.state["plays"][0]["end"], book.state["plays"][0]["start"])


class TestFacts(Case):
    def test_makers_counts_blocks_and_those_that_take_them(self):
        self.write("blocks/red.fk", "a = Assembler<recipe=advanced-circuit> @(0, 0)\n")
        self.play(resumed=False)
        self.assertEqual(self.said(), [])
        self.write("blocks/port.fk", 'import Red from "red.fk"\n# recipe=processing-unit\n')
        self.assertEqual(self.said(), ["2 blocks make advanced circuit."])

    def test_ground(self):
        self.play(resumed=False)
        with mock.patch.object(H, "read_ore", return_value=dict(
                at=1, left={"copper-ore nauvis": 12.0, "iron-ore nauvis": 3.0})):
            self.assertEqual(self.said(), ["copper ore lasts 12 hours."])

    def test_a_plan_with_no_question_is_asked_once(self):
        out = io.StringIO()
        self.assertEqual(H.starting(self.plan, "end +1h\n", out), ["What for?"])
        self.assertIn("(hindsight) What for?", out.getvalue())
        self.assertEqual(H.starting(self.plan, "end +1h\n", out), [])
        self.assertEqual(H.starting(self.plan + "2", "# question: how fast?\n", out), [])


class TestQuiet(Case):
    def test_off_keeps_the_account_and_the_player_hears_it_later(self):
        with mock.patch.dict(os.environ, {"FK_HINDSIGHT": "off"}):
            self.play(resumed=False)
            for _ in range(3):
                self.play()
            self.assertEqual(self.said(), [])
        self.assertEqual(self.said(), ["I've resumed 3 times."])

    def test_no_file_and_a_broken_account_say_nothing(self):
        self.play(resumed=False)
        self.write(".hindsight/state.json", '{"trees": 5}')
        self.assertEqual(self.said(), [])
        os.remove(os.path.join(self.dir, "hindsight.md"))
        self.assertEqual(self.said(), [])

    def test_what_does_not_read_is_named(self):
        book = H.parse("## a\nwhen: moods > 3\n> x\n\n## b\nwhen: resumes >= 1\n> y\n")
        self.assertEqual([t.name for t in book.thoughts], ["b"])
        self.assertIn("moods", book.problems[0])


class TestCommand(Case):
    def test_the_list(self):
        self.play(resumed=False)
        self.play()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["hindsight", "--folder", self.game]), 0)
        self.assertIn("when resumes >= 3: now 1", out.getvalue())

    def test_the_seeded_file_reads(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "hindsight.md"), encoding="utf-8") as f:
            book = H.parse(f.read())
        self.assertEqual(book.problems, ())
        self.assertEqual(len(book.thoughts), 6)


if __name__ == "__main__":
    unittest.main()
