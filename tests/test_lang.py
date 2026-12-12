import unittest

from fkcore import lang


class ParseTest(unittest.TestCase):
    def test_statements(self):
        f = lang.parse("""
            import Mall from "mall.fk"
            module Row { a = AsmRow<n=2, recipe=pipe> }
            gears = AsmRow<n=3, recipe=iron-gear-wheel> @(9, -4, rot 1)
            chest = Chest<provider, rate=12/min>
            wells = Pumpjack<rate=30/s> @patch(crude-oil)
            net gear: gears -> red, mall.belts
            net mall_in items iron-plate, iron-gear-wheel: smelt, gears -> mall.*
            power self: cover all, pole=medium-electric-pole
            robots main: cover main, boot
            assert red.rate >= 10/min
        """, "t.fk")
        self.assertEqual(f.imports, [(["Mall"], "mall.fk", 2)])
        self.assertEqual(list(f.modules), ["Row"])
        insts = {i.name: i for i in f.body.insts}
        self.assertEqual(insts["gears"].params, {"n": 3, "recipe": "iron-gear-wheel"})
        self.assertEqual(insts["gears"].hints, {"at": (9, -4, 1)})     # the origin, as written
        self.assertEqual(insts["chest"].params, {"provider": True, "rate": 0.2})
        self.assertEqual(insts["wells"].hints, {"patch": "crude-oil"})
        gear, mall_in = f.body.nets
        self.assertIsNone(gear.items)
        self.assertEqual([str(r) for r in gear.consumers], ["red", "mall.belts"])
        self.assertEqual(mall_in.items, ["iron-plate", "iron-gear-wheel"])
        self.assertTrue(mall_in.consumers[0].star)
        power, robots = f.body.covers
        self.assertIsNone(power.targets)
        self.assertEqual(power.params, {"pole": "medium-electric-pole"})
        self.assertEqual([str(r) for r in robots.targets], ["main", "boot"])
        (a,) = f.body.asserts
        self.assertEqual((str(a.ref), a.op), ("red", ">="))
        self.assertAlmostEqual(a.rate, 10 / 60)

    def test_a_net_written_limited(self):
        # 1.7 (Rory, 2026-10-21): the source says each maker on a mixed net is limited
        f = lang.parse("net out limited: a, b -> box\n"
                       "net mix items iron-plate, pipe limited: a, b -> box\n"
                       "net plain: a -> box\n", "t.fk")
        self.assertEqual([(n.name, n.limited) for n in f.body.nets],
                         [("out", True), ("mix", True), ("plain", False)])
        self.assertEqual(f.body.nets[1].items, ["iron-plate", "pipe"])

    def test_errors_carry_the_line(self):
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("gears = AsmRow<n=3>\nnet gear: gears ->\n", "t.fk")
        self.assertEqual(cm.exception.line, 3)
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("iron-row = AsmRow<n=3>\n", "t.fk")
        self.assertIn("may not contain dashes", str(cm.exception))
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse("assert red >= 10/min\n", "t.fk")
        with self.assertRaises(lang.FkSyntaxError):
            lang.parse("c = Chest<rate=3/day>\n", "t.fk")

    def test_a_rate_on_the_net_says_where_rate_goes(self):
        # 5.0.26 (exp10): "expected ':', got 'rate'" said nothing of where it goes
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse("net fe rate=2/s: a -> b\n", "t.fk")
        self.assertIn("write rate= on a connection", str(cm.exception))
        self.assertIn("on a port, or as an assert", str(cm.exception))

    def test_seed_names_an_unquoted_net_path(self):
        # P5-NOTES 12: the error says the path needs quotes and shows the quoted form
        with self.assertRaises(lang.FkSyntaxError) as cm:
            lang.parse('seed fe_line/plates "splitter 11,30 S"\n', "t.fk")
        self.assertIn('needs quotes', str(cm.exception))
        self.assertIn('seed "fe_line/plates" "splitter 11,30 S"', str(cm.exception))
        lang.parse('seed "fe_line/plates" "splitter 11,30 S"\n', "t.fk")       # quoted: parses


if __name__ == "__main__":
    unittest.main()
