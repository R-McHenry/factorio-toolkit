"""The power cover with several pole kinds (Q13) and the power budget check (Q14), on small
layouts built directly: no compile, no game. A reading comes from ``tests._fake_link``.

A small pole reaches 7.5 and a medium one 9. An assembling-machine-2 draws 150 kW and 5 kW of
drain, a steam engine makes 900 kW, a solar panel 42 kW over a day.
"""
import unittest

from fk import api
from fk.compile.checks import CHECKS, checks
from fk.covers import areas as A
from fk.covers import check_power, check_power_budget, place_poles, power_budget
from fk.covers.budget import NO_SOURCE, SHORT
from fk.covers.result import SPLIT
from fk.facts.catalog import Catalog
from fk.game import read as R
from fk.layout.record import WireRec
from fk.report import Misuse
from tests import _fake_link as F
from tests.test_covers_power import codes, layout, merged, supplies
from tests.test_game_read import at

CAT = Catalog.load()
ASM1 = "assembling-machine-1"
ASM2 = "assembling-machine-2"
SMALL = "small-electric-pole"
MEDIUM = "medium-electric-pole"


def plain(cover):
    return ({k: (e.name, cover.layout.xy(e)) for k, e in cover.layout.entities.items()},
            cover.layout.wires, cover.findings)


class SeveralPoleKinds(unittest.TestCase):

    def setUp(self):
        # two machines and a band of cells to stay off between them, 8 cells wide: poles on
        # either side of it stand 9 apart at the least, which a medium pole joins and a small
        # one does not
        self.lay = layout(("m/a", ASM1, 0, 0), ("m/b", ASM1, 24, 0))
        self.off = frozenset((x, y) for x in range(8, 16) for y in range(-40, 41))

    def test_Q13_a_gap_the_first_kind_cannot_bridge_is_joined_by_the_second(self):
        """Q13 Q6: small poles alone leave two networks; small then medium is one network, the
        small poles supplying both machines and the medium ones only bridging the gap."""
        one = place_poles(self.lay, pole=SMALL, keep_off=self.off, catalog=CAT)
        self.assertIn(SPLIT, [f.code for f in one.findings])
        self.assertEqual(len(one.networks), 2)

        two = place_poles(self.lay, pole=[SMALL, MEDIUM], keep_off=self.off, catalog=CAT)
        self.assertEqual(two.findings, ())
        self.assertEqual(len(two.networks), 1)
        m = merged(self.lay, two)
        kind = {k: e.name for k, e in two.layout.entities.items()}
        self.assertEqual(set(kind.values()), {SMALL, MEDIUM})
        for t in ("m/a", "m/b"):                 # the preferred kind wherever it serves
            self.assertTrue(any(supplies(m, k, t) for k in kind if kind[k] == SMALL), t)
            self.assertFalse(any(supplies(m, k, t) for k in kind if kind[k] == MEDIUM), t)
        for e in two.layout.entities.values():
            self.assertFalse(two.layout.cells(CAT, e) & self.off)
        # each copper wire joins two poles within the lesser of their two reaches (Q6)
        self.assertEqual(len(two.layout.wires), len(kind) - 1)
        for w in two.layout.wires:
            self.assertTrue(A.poles_join(m, m.entities[w.a], m.entities[w.b], CAT), w)
        self.assertEqual(check_power(m, catalog=CAT), ())
        self.assertIn(f"{SMALL}, ", two.lines[0])
        self.assertIn(MEDIUM, two.lines[0])

    def test_Q13_one_kind_named_places_only_that_kind(self):
        """Q13: one name, a list of that one name, and a list whose later kind is never needed
        all give the same cover, every pole of the first kind."""
        rows = [(f"m/a{i}", ASM1, 5 * i, (i % 2) * 7) for i in range(6)]
        lay = layout(*rows, ("m/far", ASM1, 48, 3), ("m/i", "inserter", 12, 12))
        alone = place_poles(lay, pole=SMALL, catalog=CAT)
        self.assertEqual(alone.findings, ())
        self.assertEqual({e.name for e in alone.layout.entities.values()}, {SMALL})
        self.assertEqual(plain(place_poles(lay, catalog=CAT)), plain(alone))
        self.assertEqual(plain(place_poles(lay, pole=[SMALL], catalog=CAT)), plain(alone))
        self.assertEqual(plain(place_poles(lay, pole=(SMALL, MEDIUM), catalog=CAT)), plain(alone))
        self.assertEqual(alone.lines, place_poles(lay, pole=[SMALL], catalog=CAT).lines)

    def test_Q13_a_call_that_names_no_kind_lists_them(self):
        """Q13: no kind named is a misuse that lists the pole kinds; a name that is no pole is one."""
        with self.assertRaises(Misuse) as e:
            place_poles(self.lay, pole=[], catalog=CAT)
        for name in (SMALL, MEDIUM, "big-electric-pole", "substation"):
            self.assertIn(name, str(e.exception))
        with self.assertRaises(Misuse):
            place_poles(self.lay, pole=[SMALL, "wooden-chest"], catalog=CAT)


def machines(n, *more):
    """``n`` assembling-machine-2 in a row (155 kW each at full work), and ``more`` rows."""
    return layout(*[(f"m/a{i}", ASM2, 4 * i, 0) for i in range(n)], *more)


def stands(*engines):
    """A reading with a steam engine on each (cell, direction)."""
    rows = [at("steam-engine", cell, d) for cell, d in engines]
    return R.from_rows(F.dump(*rows, tick=600), (-10, 10, 60, 40), catalog=CAT)


class PowerBudget(unittest.TestCase):

    def test_Q14_one_steam_engine_too_few_is_power_short_with_both_figures(self):
        """Q14: 12 machines draw 1.86 MW; two steam engines make 1.8 MW, three 2.7 MW."""
        short = machines(12, ("e/0", "steam-engine", 0, 10), ("e/1", "steam-engine", 6, 10))
        found = check_power_budget(short, catalog=CAT)
        self.assertEqual(codes(found), [(SHORT, "power 0")])
        for part in ("1.86 MW", "1.8 MW", "2 steam-engine", f"12 {ASM2}"):
            self.assertIn(part, found[0].msg)
        b, = power_budget(short, catalog=CAT)
        self.assertEqual((b.nets, b.draw_w, b.make_w), (("0",), 12 * 155000.0, 2 * 900000.0))
        enough = short.with_entities(add=[short.entity("e/2", "steam-engine", 12, 10)])
        self.assertEqual(check_power_budget(enough, catalog=CAT), ())

    def test_Q14_no_source_and_a_standing_source_passed_in(self):
        """Q14 Q3: machines with nothing that makes power are no-source; with the steam engines
        a reading shows passed in as standing, neither finding; with too few of them, short."""
        lay = machines(4)                                           # 620 kW
        found = check_power_budget(lay, catalog=CAT)
        self.assertEqual(codes(found), [(NO_SOURCE, "power 0")])
        self.assertIn("620 kW", found[0].msg)
        self.assertIn("join_standing", found[0].msg)

        reading = stands(((0, 20), 0), ((10, 20), 4))
        joined, poles, ports = api.join_standing(lay, reading, catalog=CAT)
        self.assertEqual((poles, ports), ((), ()))
        got = {k: (e.name, joined.xy(e), joined.dir(e)) for k, e in joined.entities.items()
               if k.startswith("+stands/")}
        want = {(e.name, reading.layout.xy(e), reading.layout.dir(e))
                for e in reading.layout.entities.values()}
        self.assertEqual(sorted(got), ["+stands/s0", "+stands/s1"])
        self.assertEqual(set(got.values()), want)                   # turned as they stand
        self.assertEqual(check_power_budget(joined, catalog=CAT), ())

        big, _p, _r = api.join_standing(machines(8), stands(((0, 20), 0)), catalog=CAT)
        self.assertEqual(codes(check_power_budget(big, catalog=CAT)), [(SHORT, "power 0")])

    def test_Q14_what_draws_and_what_makes(self):
        """Q14 F2: modules and a beacon raise a machine's draw; a burner draws nothing; an
        accumulator is no source and no consumer; a solar panel counts at its day's average."""
        def draw(*rows):
            return {k: w for b in power_budget(layout(*rows), catalog=CAT)
                    for k, _n, w in b.consumers}
        self.assertEqual(draw(("m", ASM2, 0, 0)), {ASM2: 155000.0})
        speed = {"modules": "speed-module|speed-module"}            # +50% consumption each
        self.assertEqual(draw(("m", ASM2, 0, 0, speed)), {ASM2: 305000.0})
        got = draw(("m", ASM2, 0, 0, speed), ("b", "beacon", 4, 0, speed))
        self.assertEqual(got, {ASM2: 150000.0 * (1 + 1.0 + 1.5) + 5000.0, "beacon": 480000.0})
        self.assertEqual(draw(("f", "stone-furnace", 0, 0), ("a", "accumulator", 5, 0)), {})

        lay = layout(("m", ASM2, 0, 0), ("f", "stone-furnace", 5, 0), ("a", "accumulator", 9, 0))
        self.assertEqual(codes(check_power_budget(lay, catalog=CAT)), [(NO_SOURCE, "power 0")])
        solar = lay.with_entities(add=[lay.entity(f"s/{i}", "solar-panel", 4 * i, 8)
                                       for i in range(3)])            # 126 kW over a day
        b, = power_budget(solar, catalog=CAT)
        self.assertEqual((b.make_w, b.solar), (3 * 42000.0, True))
        found = check_power_budget(solar, catalog=CAT)
        self.assertEqual(codes(found), [(SHORT, "power 0")])
        self.assertIn("average over a day", found[0].msg)
        more = solar.with_entities(add=[solar.entity("s/3", "solar-panel", 12, 8)])
        self.assertEqual(check_power_budget(more, catalog=CAT), ())

    def test_Q14_nets_a_switch_joins_are_weighed_as_one(self):
        """Q14 M26: a net with no source of its own is no-source; joined by a power switch to
        the net that has the engine, the two are weighed as one."""
        lay = layout(("a/m", ASM2, 0, 0), ("b/m", ASM2, 20, 0), ("a/e", "steam-engine", 0, 10),
                     ("sw/sw", "power-switch", 10, 0))
        ids = {"a/m": 0, "a/e": 0, "b/m": 1}
        apart = check_power_budget(lay, ids=ids, catalog=CAT)
        self.assertEqual(codes(apart), [(NO_SOURCE, "power 1")])
        sw = (("sw/sw", "left", 0), ("sw/sw", "right", 1))
        self.assertEqual(check_power_budget(lay, ids=ids, switches=sw, catalog=CAT), ())
        b, = power_budget(lay, ids=ids, switches=sw, catalog=CAT)
        self.assertEqual((b.nets, b.draw_w, b.make_w), (("0", "1"), 310000.0, 900000.0))

    def test_Q14_two_grids_with_no_wire_between_them_are_weighed_apart(self):
        """Q14: one net id, two grids out of reach: the one with no engine is no-source though
        the other has power to spare; a wire between them weighs them as one."""
        lay = layout(("a/m", ASM2, 0, 0), ("a/p", MEDIUM, 3, 0),
                     ("b/m", ASM2, 30, 0), ("b/p", MEDIUM, 33, 0), ("b/e", "steam-engine", 34, 0))
        found = check_power_budget(lay, catalog=CAT)
        self.assertEqual(codes(found), [(NO_SOURCE, "power 0 at a/p")])
        self.assertEqual([(b.grid, b.make_w) for b in power_budget(lay, catalog=CAT)],
                         [("a/p", 0), ("b/p", 900000.0)])
        wired = lay._replace(wires=(WireRec("0", "copper", "a/p", "b/p"),))
        self.assertEqual(check_power_budget(wired, catalog=CAT), ())

    def test_Q14_a_consumer_of_two_grids_counts_on_each_and_a_source_on_neither(self):
        """Q14: poles of two ids both supply the middle entity."""
        poles = (("a/p", MEDIUM, 0, 0, {"power": "0"}), ("b/p", MEDIUM, 6, 0, {"power": "1"}))
        lay = layout(*poles, ("m", ASM2, 2, 1), ("a/e", "steam-engine", -3, 0),
                     ("b/e", "steam-engine", 7, 0))
        got = power_budget(lay, catalog=CAT)
        self.assertEqual([(b.draw_w, b.make_w) for b in got],
                         [(155000.0, 900000.0), (155000.0, 900000.0)])
        lay = layout(*poles, ("e", "steam-engine", 2, 1), ("a/m", ASM2, -3, 0))
        found = check_power_budget(lay, catalog=CAT)
        self.assertEqual(codes(found), [(NO_SOURCE, "power 0")])
        self.assertIn("counted on neither", found[0].msg)

    def test_Q14_an_unsupplied_consumer_of_an_id_with_two_grids_is_not_dropped(self):
        """Q14"""
        lay = layout(("a/p", MEDIUM, 0, 0), ("b/p", MEDIUM, 30, 0),
                     ("a/e", "steam-engine", 1, 0), ("b/e", "steam-engine", 31, 0),
                     ("m", ASM2, 60, 0))
        found = check_power_budget(lay, catalog=CAT)
        self.assertEqual(codes(found), [(NO_SOURCE, "power 0 (no pole)")])

    def test_Q14_two_grids_wired_to_a_switch_are_weighed_as_one(self):
        """Q14 M26: copper to both sides of a switch joins the grids, no ids given."""
        lay = layout(("a/p", MEDIUM, 0, 0), ("b/p", MEDIUM, 30, 0), ("a/m", ASM2, 1, 0),
                     ("b/e", "steam-engine", 31, 0), ("s/sw", "power-switch", 15, 0),
                     wires=(WireRec("0", "copper", "a/p", "s/sw.left"),
                            WireRec("0", "copper", "b/p", "s/sw.right")))
        b, = power_budget(lay, catalog=CAT)
        self.assertEqual((b.draw_w, b.make_w, b.switched), (155000.0, 900000.0, True))

    def test_Q14_the_budget_is_a_check_of_its_own_among_the_checks(self):
        """Q14 B10 Q11: `power-budget` is one of CHECKS and gives what the call gives; the power
        check still reports reach and one network only."""
        lay = machines(2, ("p", MEDIUM, 2, 2))
        design = type("D", (), {"power": {}, "ports": {}})()
        self.assertIn("power-budget", CHECKS)
        ran = checks(design, lay, run=("power-budget",), catalog=CAT)
        self.assertEqual(ran.findings, check_power_budget(lay, catalog=CAT))
        self.assertEqual(codes(ran.findings), [(NO_SOURCE, "power 0")])
        self.assertEqual(check_power(lay, catalog=CAT), ())
        self.assertIs(api.check_power_budget, check_power_budget)


if __name__ == "__main__":
    unittest.main()
