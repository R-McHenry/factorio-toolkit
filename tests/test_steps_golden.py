"""A build writes what the golden file holds (tools/steps_golden.py): for a sample of the
cases of tools/build_cases.py, each built three times (normal, normal on its history, fresh),
every ``.fkp`` byte for byte and the verdict line are the ones in ``tests/golden/steps.json``.

The whole set is ``python tools/steps_golden.py check``; here a sample chosen to fit ~10 s: the
smallest example, sealed modules with a compile store, a bus, a fluid design, a terrain build,
two bench jobs, and ``games/nauvis`` (three plots, committed layouts, a pole bridge).
``FK_GOLDEN=all`` runs every case. Each build is the case's Python build script
(``fkcore.buildrun.run``).

The golden file holds this tree's routes: a change that moves a belt on purpose takes it again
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

    def test_the_golden_file_has_every_case(self):
        want = golden._load(golden.GOLDEN)
        self.assertEqual(sorted(want), sorted(build_cases.cases()))
        self.assertFalse([c for c, r in want.items() if "error" in r])

    def test_the_examples_recipe_is_the_docs_test_s(self):
        """The cases' build script calls the steps tests/test_examples_docs.template_build calls,
        with the same options (the game folder, ``cat`` and ``fresh`` aside)."""
        import inspect
        from tests import test_examples_docs as docs
        self.assertEqual(_recipe(build_cases.SCRIPT, "build"),
                         _recipe(inspect.getsource(docs.template_build), "template_build"))
        for name in ("SIZES", "LAID_OUT", "STEPS", "TERRAIN"):
            self.assertEqual(getattr(build_cases, name), getattr(docs, name), name)


def _recipe(source, fname):
    """[(step, positional options, keyword options)] of the step calls in function ``fname``
    of ``source``, in order: the first positional (the game folder or the draft), ``cat`` and
    ``fresh`` left out."""
    import ast
    import textwrap
    tree = ast.parse(textwrap.dedent(source))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fname)
    out = []
    for stmt in fn.body:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                out.append((name, [ast.literal_eval(a) for a in node.args[1:]],
                            {k.arg: ast.literal_eval(k.value) for k in node.keywords
                             if k.arg not in ("cat", "fresh")}))
    return out


if __name__ == "__main__":
    unittest.main()
