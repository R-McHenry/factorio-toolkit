"""B18: every function and data shape a script uses is in `fk.api.__all__`, listed in one file."""
import ast
import builtins
import glob
import os
import unittest

from fk import api
from fk.compile import context
from tests._marks import xfail

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = (
    [os.path.join(ROOT, "story", "make.py"), os.path.join(ROOT, "fk", "compile", "default_compile.py")]
    + sorted(glob.glob(os.path.join(ROOT, "fk", "library", "scripts", "*.py")))
    # pass 50: the make-script recipes beside the toolkit (scripts/, scripts/examples/)
    + sorted(glob.glob(os.path.join(ROOT, "scripts", "*.py")))
    + sorted(glob.glob(os.path.join(ROOT, "scripts", "examples", "*.py")))
)
SCRIPTS = [p for p in SCRIPTS if os.path.exists(p) and os.path.basename(p) != "__init__.py"]


def tree_of(path):
    with open(path, encoding="utf-8") as f:
        return ast.parse(f.read(), path)


def outside_names(path):
    """What a script takes from the toolkit that is not `fk.api`: (module, name) of every
    `from fk.X import Y` (X not api) and every `import fk.X`."""
    out = []
    for n in ast.walk(tree_of(path)):
        if isinstance(n, ast.ImportFrom) and n.module and (n.module == "fk" or n.module.startswith("fk.")):
            if n.module == "fk.api":
                continue
            out.extend((n.module, a.name) for a in n.names)
        elif isinstance(n, ast.Import):
            out.extend((a.name, "") for a in n.names if a.name.startswith("fk"))
    return out


def api_uses(path):
    """Names a script takes from `fk.api`: `from fk.api import X`, `api.X`, `fk.api.X`."""
    used = set()
    for n in ast.walk(tree_of(path)):
        if isinstance(n, ast.ImportFrom) and n.module == "fk.api":
            used.update(a.name for a in n.names if a.name != "*")
        elif isinstance(n, ast.Attribute):
            v = n.value
            if (isinstance(v, ast.Name) and v.id == "api") or (
                    isinstance(v, ast.Attribute) and v.attr == "api"
                    and isinstance(v.value, ast.Name) and v.value.id == "fk"):
                used.add(n.attr)
    return used


def unbound_names(path):
    """Names a `from fk.api import *` script reads that it defines nowhere and are not
    builtins: they must come from `fk.api.__all__`."""
    tree = tree_of(path)
    bound = set(dir(builtins)) | {"__file__", "__name__"}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            bound.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            bound.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            bound.update(n.names)
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
            and n.id not in bound}


class ApiList(unittest.TestCase):
    def test_B18_every_name_in_all_exists(self):
        for name in api.__all__:
            self.assertTrue(hasattr(api, name), name)

    def test_B18_all_has_no_duplicate_and_no_private_name(self):
        self.assertEqual(len(api.__all__), len(set(api.__all__)))
        self.assertFalse([n for n in api.__all__ if n.startswith("_")])

    def test_B18_the_list_is_the_one_a_star_import_gives(self):
        ns = {}
        exec("from fk.api import *", ns)
        self.assertEqual(sorted(k for k in ns if k != "__builtins__"), sorted(api.__all__))

    def test_B18_the_shipped_scripts_are_found(self):
        names = [os.path.basename(p) for p in SCRIPTS]
        self.assertIn("make.py", names)
        self.assertIn("default_compile.py", names)

    def test_B18_every_name_a_shipped_script_takes_from_the_api_is_listed(self):
        for p in SCRIPTS:
            for name in api_uses(p):
                self.assertIn(name, api.__all__, f"{os.path.basename(p)} uses api.{name}")

    def test_B18_every_name_a_star_import_script_reads_is_defined_or_listed(self):
        for p in SCRIPTS:
            with open(p, encoding="utf-8") as f:
                if "from fk.api import *" not in f.read():
                    continue
            missing = unbound_names(p) - set(api.__all__)
            self.assertEqual(missing, set(), os.path.basename(p))

    def test_B18_the_default_compile_uses_only_the_api(self):
        p = os.path.join(ROOT, "fk", "compile", "default_compile.py")
        self.assertEqual(outside_names(p), [])

    def test_B18_the_story_script_takes_nothing_from_outside_the_api(self):
        self.assertEqual(outside_names(os.path.join(ROOT, "story", "make.py")), [])

    def test_B18_the_recipes_in_scripts_take_nothing_from_outside_the_api(self):
        found = [p for p in SCRIPTS
                 if os.path.relpath(p, ROOT).split(os.sep)[0] == "scripts"]
        self.assertTrue(found)
        for p in found:
            self.assertEqual(outside_names(p), [], os.path.basename(p))

    def test_B18_what_a_script_may_stop_a_compile_with_is_listed(self):
        for name in ("Stopped", "stop_on", "finding", "say", "out_dir", "force", "force_stated",
                     "NoForce", "Finding", "Verdict", "Checked"):
            self.assertIn(name, api.__all__)

    def test_B6_B18_the_stop_request_a_script_hands_to_the_router_is_listed(self):
        self.assertIn("stop_requested", api.__all__)

    def test_B20_every_step_in_the_api_is_wrapped_by_the_run_context(self):
        steps = ("elaborate", "asks", "route", "route_unit", "route_net", "judge", "judge_unit",
                 "judge_net", "ends", "place_poles", "place_roboports", "place_beacons", "place_wires",
                 "checks", "patch", "write_layout", "picture", "ratio")
        for n in steps:
            fn = getattr(api, n)
            self.assertTrue(hasattr(fn, "step_name") or n == "elaborate", n)
        self.assertEqual(api.route.step_name, "route")
        self.assertEqual(api.judge.step_name, "judge")

    def test_B20_the_step_names_are_the_report_names(self):
        for n in ("asks", "route", "judge", "checks", "place_wires", "place_poles"):
            self.assertEqual(getattr(api, n).step_name, n)

    def test_B21_the_api_step_is_the_plain_function_run_bare(self):
        # the wrapper keeps the plain function: a script with no run calls just it
        self.assertTrue(callable(api.route.plain))
        self.assertIsNone(context.current())

    def test_B7_the_scripts_run_context_helpers_are_the_modules_own(self):
        self.assertIs(api.say, context.say)
        self.assertIs(api.finding, context.finding)
        self.assertIs(api.out_dir, context.out_dir)
        self.assertIs(api.Stopped, context.Stopped)


if __name__ == "__main__":
    unittest.main()
