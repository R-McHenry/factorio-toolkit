"""The design's own belts that no net reaches (J9, J5).

``FEED`` is a Literal of belts: ore comes down x=5 to a splitter at (5,2), whose halves run west
to (2,3) and east to (9,3) and down.
"""
import unittest

from tests._judgekit import design, judge, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


FEED = ["transport-belt 5,0 S", "transport-belt 5,1 S", "splitter 5,2 S",
        "transport-belt 5,3 W", "transport-belt 4,3 W", "transport-belt 3,3 W",
        "transport-belt 2,3 S", "transport-belt 2,4 S",
        "transport-belt 6,3 E", "transport-belt 7,3 E", "transport-belt 8,3 E",
        "transport-belt 9,3 S", "transport-belt 9,4 S"]
BARE = 'feed = Literal<file="feed.ent"> @(0, 0)\n'
NETS = BARE + '''
port ore: in iron-ore @(5, 0, n) rate=4/s
port a: out iron-ore @(2, 4, s) rate=2/s
port b: out iron-ore @(9, 4, s) rate=2/s
net ore: ore -> a, b
'''


def judged(src, rows=FEED, **kw):
    d = design(src, {"feed.ent": "\n".join(rows) + "\n"}, head=False)
    return judge(d, standing(d), **kw)


def off(j):
    return [f for f in j.findings if f.code == "unchecked"]


def but(change):
    return [change.get(r, r) for r in FEED if change.get(r, r)]


class Bare(unittest.TestCase):
    def test_J5_J9_belts_with_no_net_are_not_complete(self):
        j = judged(BARE)
        self.assertFalse(j.verdict.complete)
        self.assertEqual(j.verdict.line(), "verdict: unchecked (13 belts on no net)")
        f, = off(j)
        self.assertEqual((f.where, f.warning), ("feed", False))
        self.assertIn("Starts: 5,0 n.", f.msg)
        self.assertIn("Ends: 2,4 s; 9,4 s.", f.msg)
        self.assertIn("port NAME: in ITEM @(5, 0, n)", f.advice)

    def test_J9_a_belt_turned_round_is_named(self):
        f = off(judged(BARE, but({"transport-belt 3,3 W": "transport-belt 3,3 E"})))
        self.assertIn("4,3 runs into the transport-belt at 3,3, which takes nothing from it",
                      f[0].msg)

    def test_J9_an_underground_end_with_no_partner_is_named(self):
        f, = off(judged(BARE, but({"transport-belt 9,4 S": "underground-belt 9,4 S ug=in"})))
        self.assertIn("the underground entrance at 9,4 has no exit", f.msg)

    def test_J9_an_underground_that_does_not_say_its_end_is_named(self):
        f, = off(judged(BARE, but({"transport-belt 9,4 S": "underground-belt 9,4 S type=input"})))
        self.assertIn("the underground at 9,4 does not say which end it is", f.msg)

    def test_J9_a_belt_that_stops_at_a_pole_ends_there(self):
        f, = off(judged(BARE, FEED + ["small-electric-pole 9,5"]))
        self.assertIn("Ends: 2,4 s; 9,4 s.", f.msg)
        self.assertNotIn("Broken", f.msg)

    def test_J5_a_design_with_no_belts_is_complete(self):
        self.assertTrue(judged(BARE, ["iron-chest 0,0"]).verdict.complete)


class Netted(unittest.TestCase):
    def test_J9_a_net_over_the_belts_checks_them_and_places_nothing(self):
        j = judged(NETS)
        self.assertEqual((j.verdict.line(), off(j)), ("verdict: complete", []))
        from fk.router import route
        from tests._judgekit import asks
        d = design(NETS, {"feed.ent": "\n".join(FEED) + "\n"}, head=False)
        lay = standing(d)
        self.assertEqual(set(route(d, lay, asks(d)).layout.entities), set(lay.entities))

    def test_J9_a_missing_belt_leaves_the_net_short_and_the_stranded_belts_named(self):
        j = judged(NETS, but({"transport-belt 7,3 E": None}))
        self.assertTrue(j.verdict.line().startswith("verdict: short"), j.verdict.line())
        self.assertTrue(j.verdict.line().endswith("; 3 belts on no net)"), j.verdict.line())
        self.assertIn("Starts: 8,3 w.", off(j)[0].msg)

    def test_J9_a_belt_beside_the_net_is_counted(self):
        j = judged(NETS, FEED + ["transport-belt 0,0 N", "transport-belt 12,0 N"])
        self.assertEqual(j.verdict.line(), "verdict: unchecked (2 belts on no net)")

    def test_J9_a_lead_in_is_a_warning_and_is_not_counted(self):
        j = judged(NETS, FEED + ["transport-belt 3,1 E", "transport-belt 4,1 E"])
        self.assertEqual((j.verdict.line(), off(j)), ("verdict: complete", []))
        f, = [f for f in j.findings if f.code == "lead-in"]
        self.assertTrue(f.warning)
        self.assertIn("2 belts from 3,1 w onto a net's belt at 5,1", f.msg)

    def test_J9_a_broken_lead_in_is_counted(self):
        for rows in (["transport-belt 3,1 W", "transport-belt 4,1 E"],
                     ["transport-belt 2,1 E", "transport-belt 4,1 E"]):
            self.assertEqual(judged(NETS, FEED + rows).verdict.line(),
                             "verdict: unchecked (1 belt on no net)")

    def test_J9_a_line_a_hand_feeds_or_takes_from_is_no_lead_in(self):
        for way in ("W", "E"):
            rows = ["transport-belt 3,1 E", "transport-belt 4,1 E", f"burner-inserter 3,0 {way}",
                    "iron-chest 2,0"]
            rows = [r.replace("3,0 W", "3,0 N").replace("3,0 E", "3,0 S").replace("2,0", "3,-1")
                    for r in rows]
            self.assertEqual(judged(NETS, FEED + rows).verdict.unchecked, 2, way)


CELLS = '''
module Cell box (0, 0) (1, 0) {
  k = Literal<file="feed.ent"> @(0, 0)
  port i: in iron-ore @(0, 0, w)
  port o: out iron-ore @(1, 0, e)
  net n: i -> o
}
row = Stack<cell=Cell, n=3, along=o> @(0, 0)
'''
ROW = ["transport-belt 0,0 E", "transport-belt 1,0 E"]


class Modules(unittest.TestCase):
    def test_J9_a_modules_own_net_takes_its_belts_in_before_it_is_fed(self):
        far = CELLS + "port ore: in iron-ore @(-9, 0, w) rate=1/s\nnet ore: ore -> row[0].i\n"
        j = judged(far, ROW)
        self.assertFalse(j.verdict.complete)
        self.assertEqual((j.verdict.unchecked, off(j)), (0, []))

    def test_J9_A8_a_unit_alone_reads_as_in_place(self):
        d = design(CELLS, {"feed.ent": "\n".join(ROW) + "\n"}, head=False)
        self.assertEqual(judge(d, standing(d), unit="row/1").verdict.unchecked, 0)
        bare = CELLS.replace("  net n: i -> o\n", "")
        d = design(bare, {"feed.ent": "\n".join(ROW) + "\n"}, head=False)
        self.assertEqual(judge(d, standing(d), unit="row/1").verdict.unchecked, 0)

    def test_J9_the_belt_under_an_out_port_is_on_the_ports_net(self):
        src = """
module Tap box (0, 0) (0, 0) {
  k = Literal<file="feed.ent"> @(0, 0)
  port o: out iron-ore @(0, 0, e)
}
t = Tap @(0, 0)
port end: out iron-ore @(0, 0, e)
net n: t.o -> end
"""
        self.assertEqual(judged(src, ROW[:1]).verdict.unchecked, 0)

    def test_J9_belts_that_are_not_the_designs_are_not_counted(self):
        from tests._judgekit import asks, piece
        d = design(NETS, {"feed.ent": "\n".join(FEED) + "\n"}, head=False)
        near = standing(d).with_entities(add=[piece(standing(d), "s/1 transport-belt 20,0 N")])
        self.assertTrue(judge(d, near).verdict.complete)

    def test_J9_the_whole_reading_and_the_scoped_one_agree(self):
        import os
        os.environ["FK_JUDGE_SCOPE_CHECK"] = "1"
        try:
            self.assertEqual(judged(NETS, FEED + ["transport-belt 0,0 N"]).verdict.unchecked, 1)
        finally:
            del os.environ["FK_JUDGE_SCOPE_CHECK"]


if __name__ == "__main__":
    unittest.main()
