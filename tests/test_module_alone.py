"""92-sim-cli: `fk rates FILE.fk` and `fk check FILE.fk` on a file that only defines a sealed module
model that module alone, as `fk alone` builds it: each open in-port an unlimited supply, each open
out-port a sink. It printed an empty table, and `fk lab NAME --measure S` showed `model/min 0.00`
and no ratio for every machine behind a port. Also: no tool output names a person."""
import ast
import contextlib
import glob
import io
import os
import re
import shutil
import tempfile
import unittest

from fkcore import __main__ as cli
from fkcore import alone, rates
from fkcore.catalog import Catalog

CAT = Catalog.load()

GEARS = """module Gears box (0,0) (19,11) {
  port fe : in iron-plate @(0, 5, w)
  port out : out iron-gear-wheel @(19, 5, e)
  gear = Assembler<recipe=iron-gear-wheel> @(9, 5)
  net fe: fe -> gear
  net g: gear -> out
}
"""
PIPES = """module Pipes box (0,0) (19,11) {
  port fe : in iron-plate @(0, 5, w)
  pipe = Assembler<recipe=pipe> @(9, 5)
  box = Chest<provider> @(14, 4)
  net fe: fe -> pipe
  net o: pipe -> box
}
"""


class ModuleAloneTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fk-module-alone-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return path

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(list(argv))
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_the_wrapper_is_the_one_fk_alone_writes(self):
        text = alone.wrap_text("Gears", "gears.fk")
        self.assertIn('import Gears from "gears.fk"', text)
        self.assertIn(f"gears = Gears @({alone.PAD}, {alone.PAD})", text)

    def test_the_one_sealed_module_is_taken(self):
        path = self.write("gears.fk", GEARS)
        self.assertEqual(alone.module_alone(path), ("Gears", (0, 0, 19, 11)))
        flat, mod = alone.flat_alone(path, CAT)
        self.assertEqual(mod, "Gears")
        self.assertIn("gears/gear/m0", flat.machines)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "alone_wrap.fk")))   # not written

    def test_open_ports_are_a_supply_and_a_sink(self):
        flat, _mod = alone.flat_alone(self.write("gears.fk", GEARS), CAT)
        closed = rates.solve(flat)
        self.assertAlmostEqual(closed.util["gears/gear/m0"], 0.0, places=6)   # as it said before
        view, ins, outs = rates.open_ports(flat)
        self.assertEqual((ins, outs), (["gears/fe"], ["gears/out"]))
        self.assertEqual(flat.machines["gears/fe"].extra.get("port"), "in")   # flat not changed
        self.assertFalse(flat.machines["gears/fe"].source)
        model = rates.solve(view)
        self.assertAlmostEqual(model.util["gears/gear/m0"], 1.0)
        self.assertAlmostEqual(model.rate("gears/gear/m0", "iron-gear-wheel"), 1.0)
        self.assertTrue(model.nets[("gears/fe", "iron-plate")].unbounded)
        self.assertAlmostEqual(model.nets[("gears/g", "iron-gear-wheel")].to_sinks, 1.0)
        self.assertEqual(rates.open_ports_line(ins, outs),
                         "each open in-port an unlimited supply (gears/fe); each open out-port "
                         "a sink (gears/out)")

    def test_a_flat_with_no_open_port_is_itself(self):
        import fkcore.lang as lang
        from fkcore.elaborate import elaborate
        f = lang.parse(GEARS + """g = Gears @(0, 0)
src = Chest<infinity, item=iron-plate> @(30, 0)
box = Chest<provider> @(30, 8)
net a: src -> g.fe
net b: g.out -> box
""", os.path.join(self.dir, "wired.fk"))
        flat = elaborate(f, dict(f.modules), CAT, "wired")
        view, ins, outs = rates.open_ports(flat)
        self.assertIs(view, flat)
        self.assertEqual((ins, outs), ([], []))

    def test_rates_says_so_in_its_first_line(self):
        path = self.write("gears.fk", GEARS)
        code, out, err = self.cli("rates", path)
        self.assertEqual(code, 0, err)
        first = out.splitlines()[0]
        self.assertTrue(first.startswith("rates Gears alone (gears.fk places nothing: its sealed "
                                         "module as fk alone builds it, each open in-port an "
                                         "unlimited supply (gears/fe); each open out-port a sink "
                                         "(gears/out))"), first)
        row = next(line for line in out.splitlines() if line.startswith("  gears/gear "))
        self.assertIn("iron-gear-wheel 60.00", row)
        self.assertIn("full speed", row)
        self.assertIn("fk lab gears --measure 60", out)
        self.assertNotIn("not wired yet", out)

    def test_check_takes_the_module_too(self):
        code, out, _err = self.cli("check", self.write("pipes.fk", PIPES))
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("check Pipes alone (pipes.fk places nothing"), out)
        self.assertIn("3 machines, 2 nets", out.splitlines()[0])
        self.assertNotIn("not wired yet", out)
        self.assertIn("no-limit", out)

    def test_of_several_the_one_named_like_the_file_else_it_asks(self):
        both = self.write("gears.fk", GEARS + PIPES)
        self.assertEqual(alone.module_alone(both)[0], "Gears")       # as fk alone gears picks
        self.assertEqual(alone.module_alone(both, "pipes")[0], "Pipes")
        other = self.write("two.fk", GEARS + PIPES)
        with self.assertRaisesRegex(alone.AloneError, r"2 sealed modules \(Gears, Pipes\).*--module"):
            alone.module_alone(other)
        code, _out, err = self.cli("rates", other)
        self.assertEqual(code, 2)
        self.assertIn("--module NAME says which one to model alone", err)
        code, out, _err = self.cli("rates", other, "--module", "Pipes")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("rates Pipes alone"), out)
        code, _out, err = self.cli("rates", other, "--module", "Nope")
        self.assertEqual(code, 2)
        self.assertIn("--module Nope: two.fk defines the sealed modules Gears, Pipes", err)

    def test_a_file_that_places_things_is_modelled_as_written(self):
        path = self.write("line.fk", GEARS + "g = Gears @(0, 0)\n")
        self.assertIsNone(alone.module_alone(path))
        code, out, _err = self.cli("rates", path)
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("rates line (nominal"), out)

    def test_the_labs_measure_models_the_open_ports(self):
        """measure_alone's models: the wrapper's flat through open_ports (the lab feeds them)."""
        from unittest import mock
        flat, _mod = alone.flat_alone(self.write("gears.fk", GEARS), CAT)
        ctx = mock.Mock(flats={"gears": flat}, composed=None, cat=CAT)
        seen = {}

        def fake_measure(r, s, cat, area, flats, models, seconds):
            seen["models"] = models
            return mock.Mock(lines=lambda: ["measure area: 0 ticks", "  instance  item"])
        with mock.patch.object(alone, "layout", lambda *a, **k: ctx), \
                mock.patch.object(alone, "slots", lambda *a, **k: {"gears": [0, 0, 200, 200]}), \
                mock.patch.object(alone.measure, "measure", fake_measure):
            lines = alone.measure_alone(None, self.dir, "gears", 1)
        self.assertAlmostEqual(seen["models"]["gears"].rate("gears/gear/m0", "iron-gear-wheel"), 1.0)
        self.assertEqual(lines[2], "  model: each open in-port an unlimited supply (gears/fe); "
                                   "each open out-port a sink (gears/out)")


PEOPLE = re.compile(r"\b(Rory|McHenry)\b")


def printed_strings(path):
    """The string constants of a module that are not docstrings (or bare string statements)."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    docs = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
            and isinstance(n.value.value, str)}
    return [(n.lineno, n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


class NoPersonInOutputTest(unittest.TestCase):
    def test_no_string_fkcore_prints_names_a_person(self):
        """`fk lab` ended with "Rory sees it with /lab at X,Y". Comments and docstrings may say
        who decided what; a line a tool prints names no one."""
        root = os.path.dirname(os.path.abspath(alone.__file__))
        hits = [f"{os.path.basename(p)}:{line}: {text.strip()[:80]}"
                for p in sorted(glob.glob(os.path.join(root, "*.py")))
                for line, text in printed_strings(p) if PEOPLE.search(text)]
        self.assertEqual(hits, [])

    def test_the_labs_last_line(self):
        from unittest import mock
        from fkcore import lab, standin
        built = alone.Built(lines=["alone x on lab"], plot=(0, 0, 54, 38), slot=(0, 0, 200, 200))
        r = mock.Mock()
        r.lua.return_value = ""
        with mock.patch.object(alone, "build", lambda *a, **k: built), \
                mock.patch.object(standin, "feed", lambda *a, **k: []), \
                mock.patch.object(standin, "supply", lambda *a, **k: ("  stand-in supply", {})):
            lines = lab.build(r, ".", "x")
        self.assertEqual(lines[-1], "  next: let it run a minute or two, then `fk lab x --measure "
                                    "60`; in the game: /lab, at 27,19")


if __name__ == "__main__":
    unittest.main()
