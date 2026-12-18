"""A short form for module lists (M38, M28, A2): ``set m: modules = [productivity-module-2 * 4]``
sets an entity's modules in slot order, written as the game's item requests; in any list
``NAME * N`` is N copies of NAME."""
import json
import os
import tempfile
import unittest

from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.lang import parse, syntax as S
from fk.lang.parser import FkSyntaxError
from fk.lang.unparse import text_of

_CAT = []


def cat():
    if not _CAT:
        _CAT.append(Catalog.load())
    return _CAT[0]


def compile(text, params=None):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "design.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return elaborate(p, params, catalog=cat())


def request(name, inv, n, quality=None):
    ident = {"name": name, **({"quality": quality} if quality else {})}
    return {"id": ident, "items": {"in_inventory": [{"inventory": inv, "stack": k}
                                                    for k in range(n)]}}


MACHINE = '''
module A<mods = [], entity = assembling-machine-3> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=$entity, recipe=iron-gear-wheel> @(0, 0)
  set m: modules = $mods
  port take: out @cells box (-1, -1) (1, 1)
}
module Long<mods = []> box (-1, -1) (1, 1) {
  m = Literal<file="ents/crafter.ent", entity=assembling-machine-3, recipe=iron-gear-wheel> @(0, 0)
  set m: items = $mods
  port take: out @cells box (-1, -1) (1, 1)
}
'''


def items_of(d, key):
    return json.loads(d.layout.entities[key].attr("items"))


class Parse(unittest.TestCase):
    """M38: a word times a whole number in a list."""

    def test_M38_a_repeat_parses_and_prints_back(self):
        """M38: `[speed-module-2 * 2, productivity-module-2 * $n]` holds two Repeats."""
        f = parse("x = A<mods=[speed-module-2 * 2, productivity-module-2 * $n, coal]> @(0, 0)\n")
        v = dict(f.top.body[0].args)["mods"].value
        self.assertEqual([type(x) for x in v], [S.Repeat, S.Repeat, S.Word])
        self.assertEqual((v[0].word.text, v[0].count.text), ("speed-module-2", "2"))
        self.assertEqual(v[1].count.text, "$n")
        self.assertEqual(text_of(f.top.body[0]),
                         "x = A<mods=[speed-module-2 * 2, productivity-module-2 * $n, coal]> @(0, 0)")

    def test_M38_M9_a_number_times_a_number_is_arithmetic(self):
        """M38, M9: `[$n * 2]` is a number, not a repeat."""
        v = dict(parse("x = A<v=[$n * 2]> @(0, 0)\n").top.body[0].args)["v"].value
        self.assertIsInstance(v[0], S.Expr)

    def test_M38_M4_only_a_name_repeats(self):
        """M38, M4: `[{a: 1} * 2]` and `["x" * 2]` are refused with the form to write."""
        for bad in ('[{a: 1} * 2]', '["x" * 2]'):
            with self.assertRaises(FkSyntaxError) as cm:
                parse(f"x = A<v={bad}> @(0, 0)\n")
            self.assertIn("* 2", cm.exception.advice)

    def test_M38_G23_a_fraction_count_is_refused_at_parse_time(self):
        """M38, G23: `[a * 1.5]` names ceil and floor."""
        with self.assertRaises(FkSyntaxError) as cm:
            parse("x = A<v=[a * 1.5]> @(0, 0)\n")
        self.assertIn("ceil", cm.exception.advice)


class Modules(unittest.TestCase):
    """M38, M28: modules are written as the game's item requests, slot by slot."""

    def test_M38_the_short_form_places_what_the_long_form_places(self):
        """M38: `[productivity-module-2 * 4]` gives the entity the same `items` as the request
        written out, and the same ask (A2)."""
        long = request("productivity-module-2", 4, 4)
        lt = json.dumps([long]).replace('"', "")
        d = compile(MACHINE + "s = A<mods=[productivity-module-2 * 4]> @(0, 0)\n"
                  f"l = Long<mods={lt}> @(10, 0)\n")
        self.assertEqual([f for f in d.findings if not f.warning], [])
        self.assertEqual(d.layout.entities["s/m/m"].attrs, d.layout.entities["l/m/m"].attrs)
        self.assertEqual(items_of(d, "s/m/m"), [long])
        self.assertEqual(d.ports["s.take"].rate, d.ports["l.take"].rate)
        self.assertEqual([(s.field, s.value) for s in d.settings if s.entity == "s/m/m"],
                         [("items", [long])])

    def test_M38_mixed_and_quality_modules_keep_slot_order(self):
        """M38, M35: each module by name and quality is one request; its stacks are its slots."""
        d = compile(MACHINE + "s = A<mods=[speed-module-2 * 2, productivity-module-2@rare, "
                  "speed-module-2]> @(0, 0)\n")
        got = items_of(d, "s/m/m")
        self.assertEqual(got[0]["id"], {"name": "speed-module-2"})
        self.assertEqual([a["stack"] for a in got[0]["items"]["in_inventory"]], [0, 1, 3])
        self.assertEqual(got[1], {"id": {"name": "productivity-module-2", "quality": "rare"},
                                  "items": {"in_inventory": [{"inventory": 4, "stack": 2}]}})

    def test_M38_a_beacon_holds_its_modules_in_its_own_inventory(self):
        """M38: a beacon's modules go to its module inventory, 1."""
        d = compile('module B box (-1, -1) (1, 1) {\n'
                  '  c = Literal<file="ents/single.ent", entity=beacon> @(0, 0)\n'
                  '  set m: modules = [speed-module-2 * 2]\n}\nb = B @(0, 0)\n')
        self.assertEqual(items_of(d, "b/c/m"), [request("speed-module-2", 1, 2)])

    def test_M38_none_is_an_empty_request(self):
        """M38: `modules = []` is the empty list, as `items = []` is."""
        d = compile(MACHINE + "s = A @(0, 0)\nl = Long @(10, 0)\n")
        self.assertEqual(d.layout.entities["s/m/m"].attr("items"), "[]")
        self.assertEqual(d.layout.entities["s/m/m"].attrs, d.layout.entities["l/m/m"].attrs)

    def test_M38_M12_the_count_may_be_a_parameter(self):
        """M38, M12: `* $n` takes the parameter's value and is reported with it."""
        d = compile("param n = 3\n" + MACHINE + "s = A<mods=[productivity-module-2 * $n]> @(0, 0)\n")
        self.assertEqual(items_of(d, "s/m/m"), [request("productivity-module-2", 4, 3)])

    def test_M38_refusals(self):
        """M38: too many modules, a name that is no module, a machine with no slots, and both
        items and modules on one entity are findings; the entity keeps no items."""
        cases = {
            "s = A<mods=[productivity-module-2 * 5]> @(0, 0)": "5 modules",
            "s = A<mods=[iron-plate * 2]> @(0, 0)": "no module",
            "s = A<mods=[speed-module * 1], entity=assembling-machine-1> @(0, 0)": "no module slots",
        }
        for line, want in cases.items():
            d = compile(MACHINE + line + "\n")
            f = [f for f in d.findings if f.code == "modules"]
            self.assertEqual(len(f), 1, line)
            self.assertIn(want, f[0].msg)
            self.assertIsNone(d.layout.entities["s/m/m"].attr("items"))
        d = compile(MACHINE.replace("set m: modules = $mods",
                                  "set m: items = [], modules = $mods") + "s = A @(0, 0)\n")
        self.assertEqual([f.code for f in d.findings if f.code == "modules"], ["modules"])

    def test_M38_M10_a_fraction_count_from_a_parameter_names_ceil_and_floor(self):
        """M38, M10: a count that comes to a fraction is a finding, never rounded."""
        d = compile("param n = 1.5\n" + MACHINE + "s = A<mods=[productivity-module-2 * $n]> @(0, 0)\n")
        f = [f for f in d.findings if f.code == "fraction"]
        self.assertEqual(len(f), 1)
        self.assertIn("ceil", f[0].msg)

    def test_M38_a_repeat_serves_any_list(self):
        """M38, M30: the repeat is a rule of lists, so a `data` list or a parameter takes it too."""
        d = compile("x = Literal<file=\"ents/single.ent\", entity=iron-chest> @(0, 0) "
                  "data { fuel = [coal * 2, wood] }\n")
        self.assertEqual(list(d.data["x"]["fuel"]), ["coal", "coal", "wood"])


if __name__ == "__main__":
    unittest.main()
