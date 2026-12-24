"""B18 for the make-script recipes (pass 50): every module of ``scripts/`` imports only ``fk.api``,
the standard library and ``scripts`` itself."""
import ast
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "scripts", "*.py"))
               + glob.glob(os.path.join(ROOT, "scripts", "*", "*.py")))
#: a script that needs a solver says so; what imports it is loaded only when it plans
SOLVER = {"numpy", "scipy", "highspy"}
NEED_IT = {os.path.join(ROOT, "scripts", "timeplan", n) for n in ("program.py", "order.py", "find.py")}
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}


def imported(path, top=False):
    """What a file imports (``top``: at its top level alone, not inside a function)."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    for n in tree.body if top else ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.level == 0:
            yield n.module
        elif isinstance(n, ast.Import):
            for a in n.names:
                yield a.name


class ScriptImports(unittest.TestCase):
    def test_B18_the_recipes_import_only_the_api_stdlib_and_each_other(self):
        self.assertTrue(FILES)
        for p in FILES:
            for m in imported(p):
                top = m.split(".")[0]
                ok = m == "fk.api" or top == "scripts" or top in STDLIB or (
                    top in SOLVER and os.path.join("scripts", "timeplan") in p)
                self.assertTrue(ok, f"{os.path.basename(p)} imports {m}")

    def test_B18_a_solver_is_imported_only_where_it_is_used(self):
        for p in FILES:
            if p not in NEED_IT:
                got = {m.split(".")[0] for m in imported(p, top=True)} & SOLVER
                self.assertFalse(got, f"{os.path.basename(p)} needs {got} to be imported at all")

    def test_B18_every_recipe_imports_as_a_module(self):
        import importlib
        for p in FILES:
            if p in NEED_IT or p.endswith("__main__.py"):
                continue
            rel = os.path.relpath(p, ROOT)[:-3].replace(os.sep, ".")
            importlib.import_module(rel)


if __name__ == "__main__":
    unittest.main()
