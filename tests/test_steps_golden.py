"""The build writes what it wrote before fkcore.steps (tools/steps_golden.py): for a sample of
the cases of tools/build_cases.py, each built three times (normal, normal on its history, fresh),
every ``.fkp`` byte for byte and every step report are the ones recorded in
``tests/golden/steps.json`` on main 971f768, before ``fkcore.flow``'s step wrappers became
printers of what the step functions return.

The whole set (54 cases, ~30 s on 6 processes) is ``python tools/steps_golden.py check``; here a
sample chosen to fit ~10 s: the smallest example, sealed modules with a compile store, a bus, a
fluid design, a terrain build, two bench jobs, and ``games/nauvis`` (three plots, committed
layouts, a pole bridge). ``FK_GOLDEN=all`` runs every case.

(One case was taken again since: example compact's second build, when the cover's lost pole
was mended, 12-07.) The golden file holds this tree's routes: a change that moves a belt on purpose takes it again
(``python tools/steps_golden.py snapshot tests/golden/steps.json``)."""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLS = os.path.join(ROOT, "tools")


def _tool(name):
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


build_cases = _tool("build_cases")
golden = _tool("steps_golden")

SAMPLE = ["example:gears", "example:compact", "example:bus4", "example:steam",
          "example:ore-patch", "example:shape", "example:belt-switch", "bench:sealed_module",
          "bench:crossing", "game:nauvis"]


class StepsGoldenTest(unittest.TestCase):
    def test_the_build_writes_what_it_wrote_before_the_steps(self):
        """SPEC B7: the command prints what the step functions return, and that is what the
        build printed and laid before they were functions."""
        want = golden._load(golden.GOLDEN)
        names = build_cases.cases() if os.environ.get("FK_GOLDEN") == "all" else SAMPLE
        self.assertTrue(set(names) <= set(want), sorted(set(names) - set(want)))
        got = golden.snapshot(names, jobs=4, quiet=True)
        self.assertEqual(golden.differences({c: want[c] for c in names}, got), [])

    def test_the_script_paths_write_what_fk_build_writes(self):
        """SPEC B5: the ``.fkb`` read into calls on a Build (``fkcore.script.run_fkb``) writes
        everything ``flow.run`` writes; the Python script written from it
        (``script.to_python``) the same layouts, and the same reports but for what names a
        step's place in its script."""
        names = ["example:gears", "example:compact", "example:ore-patch", "bench:sealed_module",
                 "game:nauvis"]
        one, two = golden.paths(names, jobs=4)
        self.assertEqual(one, [])
        self.assertEqual(two, [])

    def test_the_golden_file_has_every_case(self):
        want = golden._load(golden.GOLDEN)
        self.assertEqual(sorted(want), sorted(build_cases.cases()))
        self.assertFalse([c for c, r in want.items() if "error" in r])

    def test_the_examples_recipe_is_the_docs_test_s(self):
        from tests import test_examples_docs as docs
        for name in ("SCRIPT", "SIZES", "LAID_OUT", "STEPS", "TERRAIN"):
            self.assertEqual(getattr(build_cases, name), getattr(docs, name), name)


if __name__ == "__main__":
    unittest.main()
