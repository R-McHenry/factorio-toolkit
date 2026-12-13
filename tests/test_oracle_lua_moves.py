"""Lua mode's choices made without a game (SPEC O2, O5, O6, O7): which destinations and sinks a
group's items go to and how the move's arrays index them (``plan``), what a sink takes and a
supply gives a second (``sink_cap``, ``supply_rate``), the metering bank between moves
(``Bank``), and the rows a measurement reads from the counted means (``result_rows``). The data
is scripted; no game runs."""
import importlib
import unittest
from types import SimpleNamespace

from fk import config
from fk.asks.table import AskRow, PORT, POLICY, WRITTEN
from fk.design.model import CONSUMER, DRIVER

LM = importlib.import_module("fk.oracle.lua_mode")


def grp(item, src=(), dst=(), supply=(), sink=(), fluid=False):
    return LM.Group(item, fluid, ["n"], list(src), list(dst), list(supply), list(sink))


def row(port, role=CONSUMER, figure=1.0, *, source=WRITTEN, items=(), intermittent=False,
        net="n"):
    return AskRow(net, port, role, tuple(items), float(figure), source, intermittent)


KINDS = {"asm": "assembling-machine", "furn": "furnace", "lab": "lab", "drill": "mining-drill",
         "box": "container", "belt": "transport-belt"}


class PlanTest(unittest.TestCase):
    def test_O6_indexes_count_sinks_and_supplies_in_group_order(self):
        g1 = grp("iron-plate", src=["furn"], dst=["asm"], supply=[".a"], sink=[".x", ".y"])
        g2 = grp("copper-plate", dst=["asm"], supply=[".b"], sink=[".x"])
        pl = LM.plan([g1, g2], KINDS)
        self.assertEqual(pl.sinks, [(".x", "iron-plate"), (".y", "iron-plate"),
                                    (".x", "copper-plate")])
        self.assertEqual(pl.supplies, [(".a", "iron-plate"), (".b", "copper-plate")])
        self.assertEqual(pl.rows[0], ("iron-plate", False, ["furn"], ["asm"], [1], [1, 2]))
        self.assertEqual(pl.rows[1], ("copper-plate", False, [], ["asm"], [2], [3]))

    def test_O6_entities_that_do_not_stand_are_left_out_of_the_moves(self):
        pl = LM.plan([grp("iron-plate", src=["gone", "furn"], dst=["asm", "lost"])], KINDS)
        self.assertEqual(pl.rows[0][2:4], (["furn"], ["asm"]))

    def test_O6_machines_drills_and_what_comes_free(self):
        g1 = grp("iron-ore", src=["drill"], dst=["furn"])
        g2 = grp("iron-plate", src=["furn"], dst=["asm"])
        g3 = grp("automation-science-pack", src=["asm"], dst=["lab"])
        pl = LM.plan([g1, g2, g3], KINDS)
        self.assertEqual(pl.machines, ["asm", "furn", "lab"])       # the placement's order
        self.assertEqual(pl.drills, ["drill"])
        self.assertEqual(pl.free, ["asm", "furn"])                  # crafters a net feeds
        self.assertEqual(pl.labs, {"lab": {"automation-science-pack"}})
        self.assertEqual(pl.packs, ["automation-science-pack"])
        self.assertEqual(pl.routed["asm"], {"iron-plate"})
        self.assertEqual(pl.taken["furn"], {"iron-plate"})

    def test_O6_a_fluid_group_says_so(self):
        pl = LM.plan([grp("water", dst=["asm"], supply=[".w"], fluid=True)], KINDS)
        self.assertTrue(pl.rows[0][1])


class FiguresTest(unittest.TestCase):
    def test_O2_a_sink_takes_its_figure_an_intermittent_or_zero_one_nothing(self):
        self.assertEqual(LM.sink_cap(row(".x", figure=2.5)), 2.5)
        self.assertEqual(LM.sink_cap(row(".x", figure=2.5, intermittent=True)), 0.0)
        self.assertEqual(LM.sink_cap(row(".x", figure=0)), 0.0)
        self.assertEqual(LM.sink_cap(None), 0.0)

    def test_O2_a_supply_is_metered_only_at_a_written_rate(self):
        self.assertEqual(LM.supply_rate(row(".a", DRIVER, 3.0), None), 3.0)
        self.assertEqual(LM.supply_rate(row(".a", DRIVER, 3.0, source=POLICY), None), -1.0)
        written = SimpleNamespace(rate_written=True)
        unwritten = SimpleNamespace(rate_written=False)
        self.assertEqual(LM.supply_rate(row(".a", DRIVER, 3.0, source=PORT), written), 3.0)
        self.assertEqual(LM.supply_rate(row(".a", DRIVER, 3.0, source=PORT), unwritten), -1.0)
        self.assertEqual(LM.supply_rate(row(".a", DRIVER, 0), None), -1.0)
        self.assertEqual(LM.supply_rate(None, None), -1.0)


class BankTest(unittest.TestCase):
    def test_O6_a_move_may_spend_what_its_ticks_earned(self):
        b = LM.Bank([6.0], [3.0, -1.0])
        allow, sallow = b.accrue(10)
        self.assertAlmostEqual(allow[0], 1.0)
        self.assertAlmostEqual(sallow[0], 0.5)
        self.assertEqual(sallow[1], -1.0)                         # free: never metered
        b.spend([1.0], [0.0, 999.0])
        self.assertAlmostEqual(b.allow[0], 0.0)
        self.assertEqual(b.sallow[1], -1.0)

    def test_O6_unused_rate_is_kept_for_BANK_S_seconds_at_most(self):
        b = LM.Bank([6.0], [])
        for _ in range(100):                                      # 1000 ticks, nothing taken
            b.accrue(10)
        # the bank holds BANK_S seconds of the rate, plus the last move's ticks
        self.assertAlmostEqual(b.allow[0], 6.0 * LM.BANK_S + 1.0)

    def test_O6_a_slow_rate_keeps_at_least_two_items(self):
        b = LM.Bank([0.1], [])
        for _ in range(10000):
            b.accrue(10)
        self.assertAlmostEqual(b.allow[0], 2.0 + 0.1 * 10 / 60.0)

    def test_O6_spending_more_than_earned_leaves_a_debt(self):
        b = LM.Bank([6.0], [])
        b.accrue(10)
        b.spend([3.0], [])
        self.assertAlmostEqual(b.allow[0], -2.0)
        allow, _ = b.accrue(10)
        self.assertAlmostEqual(allow[0], -1.0)


class ResultRowsTest(unittest.TestCase):
    RECIPES = {"gear": {"ingredients": [["iron-plate", 2]], "products": [["iron-gear-wheel", 1]]}}

    def setUp(self):
        self.pl = LM.plan([grp("iron-plate", dst=["asm"], supply=[".a"], sink=[".x"]),
                           grp("iron-gear-wheel", src=["asm"], sink=[".x"]),
                           grp("iron-ore", src=["drill"], sink=[".o"]),
                           grp("automation-science-pack", dst=["lab"], supply=[".p"])],
                          {"asm": "assembling-machine", "drill": "mining-drill", "lab": "lab"})
        self.kinds = {".a": ("end", None, ""), ".x": ("end", None, ""), ".o": ("end", None, ""),
                      ".p": ("end", None, ""), "asm.feed": ("machine", "asm", ""),
                      "asm.take": ("machine", "asm", ""), "drill.out": ("machine", "drill", ""),
                      "lab.in": ("machine", "lab", ""), "pump.out": ("left", "pump", "a pump"),
                      "m.edge": ("internal", None, "not named"), ".q": ("end", None, "")}

    def rows(self, table_rows, per=None, left=()):
        # sinks: .x iron, .x gear, .o ore; gave: supplies .a .p, then the drill, then the lab
        took = [1.0, 0.5, 0.25]
        gave = [2.0, 0.1, 0.75, 0.05]
        per = per if per is not None else [(3.0, 3.6, "gear"), None]
        return LM.result_rows(SimpleNamespace(rows=tuple(table_rows)), self.kinds.__getitem__,
                              self.pl, took, gave, per, self.RECIPES, 60.0, left)

    def test_O5_a_sink_reads_every_item_it_took(self):
        jr, _ = self.rows([row(".x", figure=1.5)])
        self.assertAlmostEqual(jr[0].together, 1.5)
        self.assertTrue(jr[0].met)

    def test_O5_supplies_drills_and_labs(self):
        jr, _ = self.rows([row(".a", DRIVER, 2.0), row("drill.out", DRIVER, 0.75),
                           row("lab.in", CONSUMER, 0.05)])
        self.assertEqual([r.together for r in jr], [2.0, 0.75, 0.05])

    def test_O5_a_machine_reads_its_cycles_in_and_its_sets_out(self):
        self.assertEqual(self.pl.machines, ["asm", "lab"])
        jr, _ = self.rows([row("asm.feed", CONSUMER, 0.1, items=("iron-plate",)),
                           row("asm.take", DRIVER, 0.06, items=("iron-gear-wheel",))],
                          per=[(3.0, 3.6, "gear"), None])
        self.assertAlmostEqual(jr[0].together, 3.0 * 2 / 60.0)      # cycles took the ingredients
        self.assertAlmostEqual(jr[1].together, 3.6 / 60.0)          # sets, productivity's too
        self.assertTrue(config.met(0.06, jr[1].together))

    def test_O7_an_intermittent_row_is_owed_alone(self):
        jr, unmoved = self.rows([row(".x", figure=1.0, intermittent=True)])
        self.assertTrue(jr[0].intermittent)
        self.assertIsNone(jr[0].together)
        self.assertEqual(unmoved, [])

    def test_O7_a_row_the_script_moved_nothing_for_is_listed_once(self):
        jr, unmoved = self.rows([row("pump.out", DRIVER, 1.0), row("pump.out", CONSUMER, 1.0),
                                 row("m.edge", CONSUMER, 1.0), row(".q", CONSUMER, 1.0)],
                                left=[("pump.out", "a pump")])
        self.assertEqual([u[0] for u in unmoved], ["pump.out", ".q"])
        self.assertEqual(unmoved[1][1], "no figure: nothing the script moves ends here")
        self.assertTrue(all(r.together is None and not r.met for r in jr))

    def test_O5_a_row_with_no_figure_is_met_by_any_item(self):
        jr, _ = self.rows([row(".x", figure=0)])
        self.assertTrue(jr[0].met)


if __name__ == "__main__":
    unittest.main()
