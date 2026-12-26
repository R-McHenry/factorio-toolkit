"""``fk help``, the player's notes under it, and the commands an installation serves (B23, B24,
B25). The command line alone: no game.
"""
import contextlib
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fk import cli


class HelpCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-notes-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.notes = os.path.join(self.dir, "notes")
        env = {k: v for k, v in os.environ.items() if k not in ("FK_NOTES", "FK_SERVES")}
        env["FK_NOTES"] = self.notes
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def fk(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(list(args))
        return code, out.getvalue()


class HelpTest(HelpCase):
    def test_B23_help_prints_the_start_page_a_topic_or_the_commands(self):
        """B23: `fk help`, `fk help TOPIC`, `fk help commands`; a word that is no topic is
        answered with the topics there are."""
        code, text = self.fk("help")
        self.assertEqual(code, cli.OK)
        self.assertIn("fk help commands", text)
        self.assertNotIn("Your notes", text)
        self.assertTrue(self.fk("help", "plan")[1].startswith("fk help plan"))
        text = self.fk("help", "commands")[1]
        for w in cli.COMMANDS:
            self.assertIn(f"  fk {w} ", text + " ", w)
        code, text = self.fk("help", "nothing")
        self.assertEqual(code, cli.MISUSE)
        self.assertIn("topics: capital, compile, design, errors, hindsight, plan, start, tools, commands", text)


class NotesTest(HelpCase):
    def test_B24_fk_note_adds_a_line_to_the_topics_page_and_says_the_file(self):
        """B24: the page and the folder are made when there is none; a second note is a second
        line."""
        code, text = self.fk("note", "plan", "a", "wait", "holds", "what", "follows")
        self.assertEqual(code, cli.OK)
        path = os.path.join(self.notes, "plan.md")
        self.assertIn(path, text)
        self.fk("note", "plan", "save before a long wait")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "a wait holds what follows\nsave before a long wait\n")

    def test_B24_help_on_a_topic_ends_with_the_players_page_under_your_notes(self):
        """B24: the toolkit's page, then `Your notes`, then the player's page."""
        self.fk("note", "plan", "save before a long wait")
        text = self.fk("help", "plan")[1]
        self.assertTrue(text.startswith("fk help plan"))
        self.assertTrue(text.rstrip().endswith("Your notes\n\nsave before a long wait"), text[-80:])
        self.assertNotIn("Your notes", self.fk("help", "compile")[1])

    def test_B24_help_ends_with_the_note_pages_each_with_its_first_line(self):
        self.fk("note", "plan", "save before a long wait")
        self.fk("note", "plan", "a second line")
        self.fk("note", "power", "solar first")
        tail = self.fk("help")[1].split("Your notes")[1].splitlines()[1:]
        self.assertEqual([x.split(None, 1) for x in tail],
                         [["plan", "save before a long wait"], ["power", "solar first"]])

    def test_B24_a_topic_only_the_notes_have_is_a_page_of_its_own(self):
        self.fk("note", "power", "solar first")
        code, text = self.fk("help", "power")
        self.assertEqual((code, text), (cli.OK, "solar first\n"))
        self.assertIn("power", self.fk("help", "nothing")[1])

    def test_B24_a_commands_help_ends_with_the_players_page_on_it(self):
        """B24: `fk CMD --help` prints the command's words, then `Your notes` and the page."""
        self.fk("note", "inspect", "look at the whole base first")
        code, text = self.fk("inspect", "--help")
        self.assertEqual(code, cli.OK)
        self.assertIn("usage: fk inspect", text)
        self.assertTrue(text.rstrip().endswith("Your notes\n\nlook at the whole base first"))
        self.assertNotIn("Your notes", self.fk("census", "--help")[1])

    def test_B24_notes_in_the_current_folder_when_no_folder_is_named(self):
        """B24: `notes` here, unless FK_NOTES names another folder."""
        del os.environ["FK_NOTES"]
        here = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, here)
        self.fk("note", "plan", "from here")
        self.assertTrue(os.path.exists(os.path.join(self.dir, "notes", "plan.md")))
        self.assertIn("from here", self.fk("help", "plan")[1])

    def test_B24_a_topic_is_one_plain_word(self):
        """B24: a page is a file of the notes folder, never one outside it."""
        for bad in ("../x", "a/b", ".hidden", "a b"):
            self.assertEqual(self.fk("note", bad, "text")[0], cli.MISUSE, bad)
        self.assertEqual(self.fk("note", "plan")[0], cli.MISUSE)
        self.assertFalse(os.path.exists(self.notes))


class ServedTest(HelpCase):
    def test_B25_with_none_named_every_command_is_served(self):
        self.assertIsNone(cli.served())
        text = self.fk("help", "commands")[1]
        self.assertIn("fk paste ", text)
        self.assertIn("--folder", text)

    def test_B25_help_commands_lists_the_served_commands_only_each_with_its_line(self):
        """B25: FK_SERVES names the commands, separated by commas."""
        os.environ["FK_SERVES"] = "inspect, census,note"
        code, text = self.fk("help", "commands")
        self.assertEqual(code, cli.OK)
        lines = [x for x in text.splitlines() if x.startswith("  fk ")]
        self.assertEqual([x.split()[1] for x in lines], ["inspect", "census", "note"])
        self.assertIn("what stands, a line for each entity", lines[0])
        for word in ("--sim", "--folder", "exit code", "paste"):
            self.assertNotIn(word, text)

    def test_B25_another_command_is_answered_not_served_here(self):
        """B25: with a pointer to `fk help commands`; a served one runs."""
        os.environ["FK_SERVES"] = "inspect,note"
        code, text = self.fk("paste", "x.fkp", "@0,0")
        self.assertEqual(code, cli.MISUSE)
        self.assertEqual(text.strip(), "fk paste: not served here; `fk help commands` lists "
                                       "the commands there are")
        self.assertEqual(self.fk("note", "plan", "still served")[0], cli.OK)
        self.assertEqual(self.fk("help")[0], cli.OK)            # help is always there
        self.assertIn("the commands there are", self.fk("help")[1])

    def test_B25_a_name_of_two_words_serves_that_word_of_a_command_alone(self):
        """B25: `sim table` is served and listed with its own line; `sim play` is not."""
        os.environ["FK_SERVES"] = "inspect,sim table, sim  compare"
        text = self.fk("help", "commands")[1]
        lines = [x for x in text.splitlines() if x.startswith("  fk ")]
        self.assertEqual([" ".join(x.split()[1:3]) for x in lines[:2]],
                         ["sim table", "sim compare"])
        self.assertEqual(len(lines), 3)
        self.assertNotIn("sim play", text)
        code, text = self.fk("sim", "play", "x.plan")
        self.assertEqual(code, cli.MISUSE)
        self.assertTrue(text.startswith("fk sim play: not served here"), text)
        code, text = self.fk("sim", "table", "no-such-record.jsonl")
        self.assertIn("no play record", text)                   # served: it ran, and said so

    def test_B25_a_served_installation_says_nothing_of_folder_or_sim_in_a_commands_help(self):
        """B25: the installation gives the game; X2: `--from SAVE` is still said."""
        text = self.fk("inspect", "--help")[1]
        self.assertIn("--folder", text)
        self.assertIn("--sim", text)
        os.environ["FK_SERVES"] = "inspect"
        text = self.fk("inspect", "--help")[1]
        self.assertNotIn("--folder", text)
        self.assertNotIn("--sim", text)
        self.assertIn("--from SAVE", text)


if __name__ == "__main__":
    unittest.main()
