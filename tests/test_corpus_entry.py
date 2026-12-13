"""The corpus entry (SPEC part 12: C2, C3, C4, C6, O7): reading and writing ``entry.txt``, the
reason a change needs, and the shipped entries' form. No game."""
import os
import shutil
import tempfile
import unittest
from dataclasses import replace

from fk.corpus import entry as E
from fk.report import Misuse
from tests._marks import xfail

SOURCE = "module Top {}\n"


class _Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-corpus-")
        self.folder = os.path.join(self.dir, "demo")
        os.makedirs(self.folder)
        self.src = os.path.join(self.folder, "design.fk")
        with open(self.src, "w", encoding="utf-8") as f:
            f.write(SOURCE)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def entry(self, **kw):
        base = dict(name="demo", source=self.src, layout=None, research="none")
        base.update(kw)
        return E.Entry(**base)

    def write(self, text):
        with open(os.path.join(self.folder, E.ENTRY_FILE), "w", encoding="utf-8") as f:
            f.write(text)


class ReadWriteTest(_Folder):
    def test_C2_an_entry_is_the_design_and_its_layout(self):
        self.write("# a comment\n\nsource design.fk\nresearch none\nlayout layout.fkp\nround 2\n"
                   "game 2.1.27\n"
                   "own c0.fill 0.8\nown c1.fill 1.5\n"
                   "reason 2026-12-01 | ask 1/s to 0.8/s | Lua mode makes 0.8/s\n")
        e = E.load(self.folder)
        self.assertEqual(e.name, "demo")
        self.assertEqual(e.source, os.path.join(os.path.abspath(self.folder), "design.fk"))
        self.assertEqual(e.layout, os.path.join(os.path.abspath(self.folder), "layout.fkp"))
        self.assertEqual(e.round, 2)
        self.assertEqual(e.game_version, "2.1.27")
        self.assertEqual(e.own, (("c0.fill", 0.8), ("c1.fill", 1.5)))
        self.assertEqual(e.reasons, (("2026-12-01", "ask 1/s to 0.8/s", "Lua mode makes 0.8/s"),))

    def test_C1_an_entry_carries_its_score_one_line_for_each_end(self):
        self.write("source design.fk\nresearch none\nown c0.fill 0.8\nown c1.fill 1.5\n"
                   "score c0.fill 1\nscore c1.fill 0.87\n")
        e = E.load(self.folder)
        self.assertEqual(e.scores, (("c0.fill", 1.0), ("c1.fill", 0.87)))
        self.assertAlmostEqual(e.least, 0.87)
        self.write("source design.fk\nresearch none\nscore c0.fill\n")
        with self.assertRaises(Misuse):
            E.load(self.folder)

    def test_C1_C4_a_changed_score_needs_no_reason(self):
        first = E.save(self.entry(own=(("c0.fill", 0.8),), scores=(("c0.fill", 1.0),)),
                       self.folder)
        import dataclasses
        again = E.save(dataclasses.replace(first, scores=(("c0.fill", 0.8765432),)),
                       self.folder)
        self.assertEqual(E.load(self.folder).scores, (("c0.fill", 0.8765),))
        self.assertEqual(again.reasons, ())

    def test_C2_an_entry_not_yet_scored_has_no_layout(self):
        self.write("source design.fk\nresearch none\n")
        e = E.load(self.folder)
        self.assertIsNone(e.layout)
        self.assertIsNone(e.round)

    def test_C4_save_and_load_give_the_same_entry(self):
        e = self.entry(layout=os.path.join(self.folder, "layout.fkp"), round=1,
                       own=(("c0.fill", 0.8),), game_version="2.1.27",
                       reasons=(("2026-12-01", "what", "why"),))
        saved = E.save(e, self.folder)
        self.assertEqual(saved.digest, E.digest_of(self.src))
        back = E.load(self.folder)
        self.assertEqual(back, saved)

    def test_C4_save_keeps_the_comment_lines_in_place(self):
        first = E.save(self.entry(own=(("c0.fill", 0.8),)), self.folder)
        with open(os.path.join(self.folder, E.ENTRY_FILE), encoding="utf-8") as f:
            lines = f.read().splitlines()
        i = lines.index("own c0.fill 0.8")
        lines = ["# status: waiting on a round", *lines[:i], "# the figure, by hand", *lines[i:],
                 "# end note"]
        self.write("\n".join(lines) + "\n")
        E.save(replace(first, own=(("c0.fill", 0.8),)), self.folder)
        with open(os.path.join(self.folder, E.ENTRY_FILE), encoding="utf-8") as f:
            back = f.read().splitlines()
        self.assertEqual(back, lines)
        self.assertEqual(E.load(self.folder), first)

    def test_C4_the_digest_is_of_the_source_text_line_ends_aside(self):
        other = os.path.join(self.dir, "crlf.fk")
        with open(other, "wb") as f:
            f.write(SOURCE.replace("\n", "\r\n").encode())
        self.assertEqual(E.digest_of(other), E.digest_of(self.src))
        self.assertEqual(E.digest_of(os.path.join(self.dir, "none.fk")), "")

    def test_C4_a_malformed_line_is_refused_with_its_line(self):
        for bad, word in (("round two", "round"), ("own c0.fill", "own"),
                          ("reason 2026 | only two", "reason"), ("colour red", "colour")):
            with self.subTest(bad=bad):
                self.write(f"source design.fk\n{bad}\nresearch none\n")
                with self.assertRaises(Misuse) as cm:
                    E.load(self.folder)
                self.assertIn(":2:", str(cm.exception))

    def test_C2_an_entry_names_its_source(self):
        self.write("game 2.1.27\n")
        with self.assertRaises(Misuse):
            E.load(self.folder)
        shutil.rmtree(self.folder)
        os.makedirs(self.folder)
        with self.assertRaises(Misuse):
            E.load(self.folder)

    def test_F2_an_entry_states_its_force(self):
        """F2: an entry names the force it is built and measured for; one without the line is
        refused, naming the options; a name that is no technology is refused."""
        self.write("source design.fk\n")
        with self.assertRaises(Misuse) as cm:
            E.load(self.folder)
        self.assertIn("research none", str(cm.exception))
        self.assertIn("research all", str(cm.exception))
        self.write("source design.fk\nresearch inserter-capacity-bonus-2 logistics\n")
        self.assertEqual(E.load(self.folder).research, "inserter-capacity-bonus-2,logistics")
        self.write("source design.fk\nresearch no-such-tech\n")
        with self.assertRaises(Misuse):
            E.load(self.folder)

    def test_C2_entries_lists_every_folder_with_an_entry_file(self):
        E.save(self.entry(), self.folder)
        os.makedirs(os.path.join(self.dir, "not-an-entry"))
        self.assertEqual([e.name for e in E.entries(self.dir)], ["demo"])
        self.assertEqual(E.entries(os.path.join(self.dir, "missing")), ())


class ReasonTest(_Folder):
    def setUp(self):
        super().setUp()
        self.first = E.save(self.entry(round=1, own=(("c0.fill", 1.0),)), self.folder)

    def test_C4_a_changed_design_with_no_new_reason_is_refused(self):
        with open(self.src, "a", encoding="utf-8") as f:
            f.write("# changed\n")
        with self.assertRaises(Misuse) as cm:
            E.save(self.first, self.folder)
        self.assertIn("design", str(cm.exception))

    def test_C4_a_changed_ask_with_no_new_reason_is_refused(self):
        import dataclasses
        with self.assertRaises(Misuse) as cm:
            E.save(dataclasses.replace(self.first, own=(("c0.fill", 0.9),)), self.folder)
        self.assertIn("asks", str(cm.exception))

    def test_C4_a_changed_round_with_no_new_reason_is_refused(self):
        import dataclasses
        with self.assertRaises(Misuse) as cm:
            E.save(dataclasses.replace(self.first, round=2), self.folder)
        self.assertIn("round", str(cm.exception))

    def test_C4_a_change_with_its_reason_is_written_in_the_entry(self):
        import dataclasses
        why = ("2026-12-02", "c0 ask 1/s to 0.9/s", "Lua mode makes 0.9/s (short by design)")
        E.save(dataclasses.replace(self.first, own=(("c0.fill", 0.9),), reasons=(why,)),
               self.folder)
        back = E.load(self.folder)
        self.assertEqual(back.own, (("c0.fill", 0.9),))
        self.assertEqual(back.reasons, (why,))
        with open(os.path.join(self.folder, E.ENTRY_FILE), encoding="utf-8") as f:
            self.assertIn("reason 2026-12-02 | c0 ask 1/s to 0.9/s | Lua mode makes 0.9/s",
                          f.read())

    def test_C4_saving_unchanged_needs_no_reason(self):
        self.assertEqual(E.save(self.first, self.folder), self.first)


class ShippedTest(unittest.TestCase):
    """The entries shipped in ``corpus\\`` beside the package."""

    def setUp(self):
        self.entries = E.entries()
        if not self.entries:
            self.skipTest("no shipped corpus")

    def test_C2_every_shipped_entry_loads_and_its_source_exists(self):
        for e in self.entries:
            with self.subTest(entry=e.name):
                self.assertTrue(os.path.isfile(e.source), e.source)
                if e.layout:
                    self.assertTrue(os.path.isfile(e.layout), e.layout)

    def test_C3_every_shipped_entry_names_the_game_it_was_measured_on(self):
        from fk import GAME_VERSION
        for e in self.entries:
            with self.subTest(entry=e.name):
                self.assertTrue(e.game_version.startswith(GAME_VERSION + "."), e.game_version)

    def test_C1_every_shipped_entry_with_a_layout_carries_a_score_for_each_own_figure(self):
        for e in self.entries:
            if not e.layout:
                continue
            with self.subTest(entry=e.name):
                self.assertEqual({p for p, _s in e.scores}, {p for p, _r in e.own})

    def test_C6_a_scored_entry_records_its_round_and_own_figures(self):
        # a score needs no complete round (the owner, 2026-12-13): an entry scored
        # on the last round's layout records no round, and its reasons say so
        for e in self.entries:
            if not e.layout:
                continue
            with self.subTest(entry=e.name):
                if e.round is not None:
                    self.assertGreaterEqual(e.round, 1)
                else:
                    self.assertTrue(any("round 4's layout" in w + y for _d, w, y in e.reasons),
                                    e.reasons)
                self.assertTrue(e.own)

    def test_C4_an_entry_with_a_digest_has_its_source_unchanged_since(self):
        for e in self.entries:
            if not e.digest:
                continue
            with self.subTest(entry=e.name):
                self.assertEqual(E.digest_of(e.source), e.digest)

    def test_C4_every_own_figure_is_a_rate_of_zero_or_more(self):
        for e in self.entries:
            for port, rate in e.own:
                self.assertGreaterEqual(rate, 0, (e.name, port))


if __name__ == "__main__":
    unittest.main()
