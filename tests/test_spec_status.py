"""tools/spec_status.py: the promises it reads from a SPEC, the tests that name one (the word SPEC
and the ids, in a docstring or a comment) and the state a results file gives them. SPEC D2."""
import importlib.util
import json
import os
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_SPEC = importlib.util.spec_from_file_location("spec_status",
                                               os.path.join(ROOT, "tools", "spec_status.py"))
ss = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ss)

TEXT = """# contract
## 9. Reuse
- **U1.** Reuse is invisible.
  more of it
- **U2.** A step's result depends only on its data.
## 10. The build script
- **B1.** A build script is Python.
- **B2.** It reads source only.
- **B3.** It produces layouts.
## 11. Default policies
- **P1. The automatic ask.** An end with no stated rate.
## 13. Status (not normative)
- **Z9.** not a promise
"""
TESTS = '''"""A module about reuse."""
import unittest


class Reuse(unittest.TestCase):
    """SPEC U1: every test here."""

    def test_one(self):
        pass

    def test_two(self):
        # SPEC B1 to B3
        pass

    def helper(self):
        """SPEC P1 (not a test)."""


class Other(unittest.TestCase):
    def test_three(self):
        """R1 of an older plan, and SPEC U2, X7."""
'''


class SpecStatusTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkspec-")
        with open(os.path.join(self.dir, "test_reuse.py"), "w", encoding="utf-8") as fh:
            fh.write(TESTS)

    def test_the_promises_stop_at_the_status_part(self):
        """SPEC D2: every promise has an id, and the tool reads each once."""
        got = ss.promises(TEXT)
        self.assertEqual([p[0] for p in got], ["U1", "U2", "B1", "B2", "B3", "P1"])
        self.assertEqual(got[0][1], "9. Reuse")
        self.assertTrue(got[-1][2].startswith("The automatic ask. An end"))

    def test_ids_after_the_word_spec(self):
        self.assertEqual(ss.ids_in("SPEC B7, B8 and B16: steps"), ["B7", "B8", "B16"])
        self.assertEqual(ss.ids_in("SPEC B1 to B4"), ["B1", "B2", "B3", "B4"])
        self.assertEqual(ss.ids_in("R1 of PLAN-ORGANIC; B8"), [])
        self.assertEqual(ss.ids_in("SPEC.md says; SPEC U1/U4"), ["U1", "U4"])

    def test_a_test_names_a_promise_and_a_promise_without_one_is_untested(self):
        """SPEC D2: a test that checks a promise names its id; one with no test is untested."""
        rows, unknown = ss.status(TEXT, self.dir)
        by = {r[0]: r for r in rows}
        self.assertEqual([t for t, _s in by["U1"][3]],
                         ["test_reuse.Reuse.test_one", "test_reuse.Reuse.test_two"])
        self.assertEqual([t for t, _s in by["B2"][3]], ["test_reuse.Reuse.test_two"])
        self.assertEqual([t for t, _s in by["U2"][3]], ["test_reuse.Other.test_three"])
        self.assertEqual(by["P1"][4], "untested")           # the helper is not a test
        self.assertEqual(by["U1"][4], "tested")
        self.assertEqual(unknown, {"X7": ["test_reuse.Other.test_three"]})

    def test_a_results_file_gives_the_state(self):
        res = os.path.join(self.dir, "r.jsonl")
        with open(res, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"module": "test_reuse", "code": 1, "ran": 3, "bad": [
                "test_two (tests.test_reuse.Reuse.test_two)"]}) + "\n")
        rows, _ = ss.status(TEXT, self.dir, ss.load_results(res))
        by = {r[0]: r for r in rows}
        self.assertEqual(by["U1"][3], [("test_reuse.Reuse.test_one", "green"),
                                       ("test_reuse.Reuse.test_two", "red")])
        self.assertEqual(by["U1"][4], "red")
        self.assertEqual(by["U2"][4], "tested")
        rows, _ = ss.status(TEXT, self.dir, {})
        self.assertEqual({r[0]: r[4] for r in rows}["U1"], "not run")


if __name__ == "__main__":
    unittest.main()
