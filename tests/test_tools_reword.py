"""tools/reword.py on a tiny tree: a word that becomes one thing in a design and another in the
game, a variable and a pinned line that keep it, a renamed function, a moved file, and ``--check``
before the rename, after it, and after the old word comes back."""
import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RULES = '''
title = "lay -> place in a design, paste in the game"

[[scope]]
name = "design"
files = ["design/**"]

[[scope]]
name = "game"
files = ["game/**"]

[[family]]
name = "lay"
stem = "^(lay|lays|laid)$"

[family.sense]
design = {lay = "place", lays = "places", laid = "placed"}
game = {lay = "paste", lays = "pastes", laid = "pasted"}
own = "keep"

[family.scope]
design = "design"
game = "game"

[rename]
lay_wires = "place_wires"

[[move]]
from = "design/lay.py"
to = "design/place.py"

[[rule]]
kind = ["code"]
token = ["lay"]
sense = "own"
why = "the variable"

[[rule]]
files = ["notes.md"]
line = "as he said"
sense = "own"
why = "a pin: his words"

[[ban]]
match = "placement"
why = "say place"
'''

#: decides the one word of notes.md that RULES leaves undecided
NOTES_RULE = '''
[[rule]]
files = ["notes.md"]
sense = "design"
'''

FILES = {
    "design/lay.py": ('"""Lay the belts of a design."""\n'
                      "def lay_belts(lay):              # the belts laid here\n"
                      "    return lay\n\n"
                      "def lay_wires(x):\n"
                      "    return x\n"),
    "game/play.py": "# the game lays a ghost\r\nLAID = 1\r\n",
    "notes.md": '"Lay it there", as he said.\nThen lay the layout.\n',
}


def _tool():
    spec = importlib.util.spec_from_file_location(
        "fk_tools_reword", os.path.join(ROOT, "tools", "reword.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RewordTest(unittest.TestCase):
    def setUp(self):
        self.tool = _tool()
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(tmp.name, "tree")
        for path, text in FILES.items():
            full = os.path.join(self.root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as f:
                f.write(text.encode("utf-8"))
        self.tool.git(self.root, "init", "-q")
        self.tool.git(self.root, "add", "-A")
        self.rules = os.path.join(tmp.name, "lay.toml")     # beside the tree, not in it
        self.write_rules(RULES + NOTES_RULE)

    def write_rules(self, text):
        with open(self.rules, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), "rb") as f:
            return f.read().decode("utf-8")

    def run_tool(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = self.tool.main([self.rules, "--root", self.root, *words])
        return code, out.getvalue()

    def test_a_dry_run_reports_and_writes_nothing(self):
        self.write_rules(RULES)
        code, text = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual({p: self.read(p) for p in FILES}, FILES)
        self.assertIn("design/lay.py -> design/place.py: 4 changed, 2 kept", text)
        self.assertIn("lay.design", text)
        self.assertIn("undecided: 1\n  notes.md:2: Then [lay] the layout.", text)

    def test_each_scope_gets_its_word_and_the_variable_and_the_pin_keep_theirs(self):
        code, _text = self.run_tool("--write")
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.root, "design", "lay.py")))
        self.assertEqual(self.read("design/place.py"),
                         '"""Place the belts of a design."""\n'
                         "def place_belts(lay):              # the belts placed here\n"
                         "    return lay\n\n"
                         "def place_wires(x):\n"
                         "    return x\n")
        self.assertEqual(self.read("game/play.py"), "# the game pastes a ghost\r\nPASTED = 1\r\n")
        self.assertEqual(self.read("notes.md"), '"Lay it there", as he said.\nThen place the layout.\n')
        tracked = self.tool.tracked(self.root)
        self.assertIn("design/place.py", tracked)             # moved through git
        self.assertNotIn("design/lay.py", tracked)

    def test_check_fails_until_the_rename_is_done_and_when_an_old_word_comes_back(self):
        self.assertEqual(self.run_tool("--check")[0], 1)
        self.run_tool("--write")
        code, text = self.run_tool("--check")
        self.assertEqual((code, text.splitlines()[-1]), (0, "check: nothing to change, nothing undecided"))
        with open(os.path.join(self.root, "game", "play.py"), "ab") as f:
            f.write(b"# it lays another, a placement\r\n")
        code, text = self.run_tool("--check")
        self.assertEqual(code, 1)
        self.assertIn("game/play.py: 1 changed", text)
        self.assertIn("game/play.py:3: placement (say place)", text)

    def test_an_undecided_word_stops_the_check_and_is_listed_with_its_line(self):
        self.write_rules(RULES)
        self.run_tool("--write")
        code, text = self.run_tool("--check")
        self.assertEqual(code, 1)
        self.assertIn("notes.md:2: Then [lay] the layout.", text)


if __name__ == "__main__":
    unittest.main()
