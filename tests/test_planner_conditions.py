"""A plan's conditions (SPEC part 15: K3, K9, K16, K20), through ``fk.planner.conditions``.

Every reading is a fake ``Look`` built here: no game.
"""
import math
import unittest

from fk.planner import conditions as C
from tests._marks import xfail


def cond(text):
    """Condition text -> Cond, split into words as the plan's lexer does (a paren is a word)."""
    words = text.replace("(", " ( ").replace(")", " ) ").split()
    c, pos = C.parse_cond(words, 0)
    if pos != len(words):
        raise ValueError(f"the condition ends before {words[pos]!r}")
    return c


def holds(text, look):
    return C.holds(cond(text), look)[0]


def test_of(text):
    (t,) = C.tests_of(cond(text))
    return t


def made_every_10s(rate_of, until, item="iron-plate"):
    """A Look at tick ``until`` with earlier looks every 600 ticks from 0. ``rate_of(second)`` is
    items a second made in that game second; counts are what was made in all by each look."""
    counts, total = {}, 0.0
    for s in range(until // 60 + 1):
        if s * 60 % 600 == 0:
            counts[s * 60] = total
        total += rate_of(s)
    earlier = tuple((t, {item: n}) for t, n in sorted(counts.items()) if t < until)
    return C.Look(tick=until, made={item: counts[until]}, earlier=earlier)


class WordsTest(unittest.TestCase):
    def test_K3_a_count_test_defaults_to_at_least_one(self):
        """made, used, have and stands without a comparison mean >= 1."""
        for kind in ("made", "used", "have", "stands"):
            t = test_of(f"{kind} iron-plate")
            self.assertEqual((t.subject, t.op, t.value), (f"{kind} iron-plate", ">=", 1))

    def test_K3_every_comparison_and_the_compact_forms(self):
        """The six operators read with or without spaces, a colon after the first word, = as ==."""
        for op in (">=", "<=", ">", "<", "==", "!="):
            t = test_of(f"made iron-plate {op} 5")
            self.assertEqual((t.op, t.value), (op, 5.0))
        self.assertEqual(test_of("ghosts<=0"), C.Test("ghosts", "<=", 0.0))
        self.assertEqual(test_of("made:iron-plate>=100"), C.Test("made iron-plate", ">=", 100.0))
        self.assertEqual(test_of("stands:inserter=3"), C.Test("stands inserter", "==", 3.0))

    def test_K3_and_binds_tighter_than_or_and_parens_group(self):
        """`a or b and c` is a or (b and c); parentheses change it."""
        c = cond("ghosts<=0 or made coal and used coal")
        self.assertEqual(c.tree[0], "or")
        self.assertEqual(c.tree[2][0], "and")
        c = cond("(ghosts<=0 or made coal) and used coal")
        self.assertEqual(c.tree[0], "and")
        self.assertEqual(c.tree[1][0], "or")

    def test_K3_ghosts_of_a_name_or_all(self):
        """`ghosts OP N` counts every ghost; `ghosts NAME OP N` those of NAME."""
        look = C.Look(ghosts={"inserter": 3, "transport-belt": 4})
        self.assertTrue(holds("ghosts == 7", look))
        self.assertTrue(holds("ghosts inserter == 3", look))
        self.assertTrue(holds("ghosts pipe <= 0", look))

    def test_K3_time_takes_a_time_with_units(self):
        """`time OP TIME` compares the game's tick with a time like 2h or 90m."""
        self.assertEqual(test_of("time >= 2h").value, 432000)
        self.assertEqual(test_of("time>90m").value, 324000)
        self.assertTrue(holds("time >= 2h", C.Look(tick=432000)))
        self.assertFalse(holds("time >= 2h", C.Look(tick=431999)))

    def test_K3_a_malformed_condition_is_refused(self):
        """An unknown test, a missing name, number or comparison, or an open paren raises."""
        for text, why in (("frob 3", "a test is one of"), ("made", "takes an item"),
                          ("made >= 3", "takes an item"), ("ghosts", "ghosts takes a comparison"),
                          ("time", "time takes a time"), ("flow iron-plate", "flow takes a comparison"),
                          ("made coal >=", "takes a number"), ("(ghosts<=0", "never closed"),
                          ("research", "takes a name"), ("ghosts<=0 and", "missing a test"),
                          ("made coal >= lots", "a number")):
            with self.assertRaises(ValueError, msg=text) as cm:
                cond(text)
            self.assertIn(why, str(cm.exception), text)

    def test_K3_conditions_read_back_as_text(self):
        """A condition keeps its words; tests_of lists every test in order."""
        c = cond("made coal >= 3 and (ghosts<=0 or research automation)")
        self.assertEqual(C.cond_text(c), "made coal >= 3 and ( ghosts<=0 or research automation )")
        self.assertEqual([t.subject for t in C.tests_of(c)],
                         ["made coal", "ghosts", "research automation"])


class CountsTest(unittest.TestCase):
    def test_K3_made_used_have_and_stands_read_the_look(self):
        """made and used are the force's counts, have what the logistic networks hold now (not
        made less used), stands what stands."""
        look = C.Look(made={"iron-plate": 100}, used={"iron-plate": 30},
                      stands={"inserter": 4}, stock={"iron-plate": 12})
        self.assertTrue(holds("made iron-plate >= 100", look))
        self.assertTrue(holds("used iron-plate == 30", look))
        self.assertTrue(holds("have iron-plate == 12", look))
        self.assertFalse(holds("have iron-plate > 12", look))
        self.assertFalse(holds("have copper-plate", look))
        self.assertTrue(holds("stands inserter >= 4", look))
        self.assertTrue(holds("research automation", C.Look(researched=frozenset({"automation"}))))
        self.assertFalse(holds("research automation", C.Look()))

    def test_K34_a_test_reads_the_surface_it_names(self):
        """`on SURFACE` at a test's end; a surface not made yet has none of anything."""
        look = C.Look(made={"iron-plate": 5}, stands={"foundry": 0}, surfaces={
            "vulcanus": C.Look(made={"iron-plate": 100}, stands={"foundry": 9},
                               alerts={"lost": {"gun-turret": 2}})})
        self.assertTrue(holds("made iron-plate >= 100 on vulcanus", look))
        self.assertFalse(holds("made iron-plate >= 100", look))
        self.assertTrue(holds("stands foundry on vulcanus and made iron-plate <= 5", look))
        self.assertTrue(holds("alert lost on vulcanus", look))
        self.assertTrue(holds("ghosts <= 0 on fulgora", look))
        self.assertFalse(holds("made iron-plate on fulgora", look))
        c = cond("made iron-plate >= 1 on vulcanus or stands lab on fulgora")
        self.assertEqual(C.surfaces_of(c), ("vulcanus", "fulgora"))
        self.assertEqual(C.tests_of(c)[0].text(), "made iron-plate >= 1 on vulcanus")
        for bad in ("research automation on vulcanus", "time >= 1h on vulcanus", "made coal on"):
            with self.assertRaises(ValueError, msg=bad):
                C.parse_cond(bad.split())

    def test_K25_an_alert_reads_its_kind_whole_or_by_name(self):
        """alert KIND [NAME] [OP N] reads the look's alerts; with no comparison it is >= 1."""
        look = C.Look(alerts={"lost": {"gun-turret": 2, "land-mine": 5},
                              "no-material": {}, "no-ammo": {"gun-turret": 1}})
        self.assertTrue(holds("alert lost", look))
        self.assertTrue(holds("alert lost >= 7", look))
        self.assertTrue(holds("alert lost land-mine == 5", look))
        self.assertTrue(holds("alert:no-material<=0", look))
        self.assertFalse(holds("alert no-ammo gun-turret <= 0", look))
        self.assertFalse(holds("alert damaged", look))
        self.assertTrue(holds("alert kills <= 0 and alert lost land-mine >= 1", look))
        with self.assertRaises(ValueError):
            C.parse_cond("alert burning >= 1".split())

    def test_K20_a_test_on_an_item_no_list_names_counts_it(self):
        """Any item or entity the look carries is counted; no list of names is built in."""
        look = C.Look(made={"modded-widget-mk7": 12}, stands={"modded-furnace": 2},
                      ghosts={"modded-furnace": 1})
        self.assertTrue(holds("made modded-widget-mk7 >= 12", look))
        self.assertTrue(holds("stands modded-furnace == 2", look))
        self.assertTrue(holds("ghosts modded-furnace == 1", look))
        self.assertTrue(holds("made never-seen-item == 0", look))

    def test_K9_every_test_is_read_with_what_the_game_read(self):
        """holds reports each test's text, the value read and whether it held, even past a decided or."""
        look = C.Look(tick=600, made={"coal": 5}, ghosts={"pipe": 2})
        ok, seen = C.holds(cond("made coal >= 3 or ghosts <= 0"), look)
        self.assertTrue(ok)
        self.assertEqual(seen, (("made coal >= 3", 5.0, True), ("ghosts <= 0", 2.0, False)))


class NamedActionTest(unittest.TestCase):
    def test_K16_a_condition_waits_on_a_named_action_being_done_or_built(self):
        """`done NAME` holds once the action acted; `built NAME` once what it pasted is built."""
        pasted = C.Look(done=frozenset({"core"}))
        built = C.Look(done=frozenset({"core"}), built=frozenset({"core"}))
        self.assertTrue(holds("done core", pasted))
        self.assertFalse(holds("built core", pasted))
        self.assertTrue(holds("built core and done core", built))
        self.assertFalse(holds("done other", built))
        ok, seen = C.holds(cond("built core"), pasted)
        self.assertEqual(seen, (("built core", 0.0, False),))


class FlowTest(unittest.TestCase):
    def test_K16_a_rate_is_per_second_per_minute_or_per_hour(self):
        """45/s, 2700/min, 162000/h and a bare 45 are the same rate, in items per second."""
        for text in ("45/s", "2700/min", "162000/h", "45", "2700/m", "162000/hr"):
            self.assertAlmostEqual(test_of(f"flow iron-plate >= {text}").value, 45.0, msg=text)
        with self.assertRaises(ValueError):
            cond("flow iron-plate >= 45/day")

    def test_K16_flow_holds_when_a_full_minute_meets_the_rate(self):
        """Made at 45/s for the whole last minute: flow >= 45/s holds and >= 46/s does not."""
        look = made_every_10s(lambda s: 45, 3600)
        self.assertTrue(holds("flow iron-plate >= 45/s", look))
        self.assertFalse(holds("flow iron-plate >= 46/s", look))
        ok, seen = C.holds(cond("flow iron-plate >= 2700/min"), look)
        self.assertAlmostEqual(seen[0][1], 45.0)

    def test_K16_flow_reads_only_the_last_minute(self):
        """Earlier, faster production does not count: 100/s for two minutes, then 45/s for one."""
        look = made_every_10s(lambda s: 100 if s < 120 else 45, 3 * 3600)
        self.assertTrue(holds("flow iron-plate >= 45/s", look))
        self.assertFalse(holds("flow iron-plate > 46/s", look))
        self.assertTrue(holds("made iron-plate >= 14700", look))

    def test_K16_flow_with_under_a_minute_of_looks_is_unknown_and_does_not_hold(self):
        """Under 60 s of earlier looks the flow is nan and holds under no comparison."""
        look = made_every_10s(lambda s: 45, 3000)
        for op in (">=", "<", "!=", "<="):
            self.assertFalse(holds(f"flow iron-plate {op} 1/s", look), op)
        ok, seen = C.holds(cond("flow iron-plate >= 1/s"), look)
        self.assertTrue(math.isnan(seen[0][1]))
        self.assertFalse(holds("flow iron-plate >= 0", C.Look(tick=7200, made={"iron-plate": 9})))

    def test_K16_a_ten_second_burst_does_not_hold(self):
        """At 45/s for only the last 10 s, flow >= 45/s does not hold; a full minute at it does."""
        burst = made_every_10s(lambda s: 45 if s >= 110 else 0, 7200)
        self.assertFalse(holds("flow iron-plate >= 45/s", burst))
        self.assertAlmostEqual(C.holds(cond("flow iron-plate >= 45/s"), burst)[1][0][1], 7.5)
        steady = made_every_10s(lambda s: 45 if s >= 60 else 0, 7200)
        self.assertTrue(holds("flow iron-plate >= 45/s", steady))

    def test_K16_flow_never_counts_production_older_than_the_last_minute(self):
        """Made at 45/s for nine minutes and nothing in the last one: flow >= 40/s does not hold."""
        look = C.Look(tick=36000, made={"iron-plate": 45 * 540},
                      earlier=((0, {"iron-plate": 0}),))
        self.assertFalse(holds("flow iron-plate >= 40/s", look))


if __name__ == "__main__":
    unittest.main()
