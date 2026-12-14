"""B18 for the build-script recipes (pass 50): every module of ``scripts/`` imports only ``fk.api``,
the standard library and ``scripts`` itself."""
import ast
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(os.path.join(ROOT, "scripts", "*.py"))
               + glob.glob(os.path.join(ROOT, "scripts", "examples", "*.py")))
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}


def imported(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    for n in ast.walk(tree):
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
                ok = m == "fk.api" or top == "scripts" or top in STDLIB
                self.assertTrue(ok, f"{os.path.basename(p)} imports {m}")

    def test_B18_every_recipe_imports_as_a_module(self):
        import importlib
        for p in FILES:
            rel = os.path.relpath(p, ROOT)[:-3].replace(os.sep, ".")
            importlib.import_module(rel)


if __name__ == "__main__":
    unittest.main()
