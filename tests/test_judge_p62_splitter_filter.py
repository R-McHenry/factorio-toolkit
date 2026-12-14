"""A splitter's ``filter`` sorts by item (F1, L1; measured in a private game, pass 62).

The game's rule, measured on 2.1.27 (five splitters fed iron and copper plates by fast
inserters, 10800 ticks): the filter's item goes out only on the ``output_priority`` side (the
left where none is set), every other item only on the other side, each keeping its lane. Where
the filter's side backs up, its item waits at the splitter and stops its lane behind it: copper
riding the same lane as the iron stopped (57 plates, then none), copper on the other lane ran on
at the inserter's full rate.

The layouts here: a belt running east along y=0 into a splitter whose left half is (5,0) and right
half (5,1); its two outputs run east to an inserter and a chest each, the left side's at (10,0),
the right side's at (10,1).
"""
import json
import unittest

from tests._judgekit import codes, design, judge, lay, rows_of, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


def flt(item):
    return json.dumps({"name": item}, sort_keys=True, separators=(",", ":"))


SUSHI = '''
g = Src<item=iron-gear-wheel> @(1, -2)
p = Src<item=iron-plate> @(2, -2)
dg = Dst<item=iron-gear-wheel> @(10, 0)
dp = Dst<item=iron-plate> @(10, 1)
net mix limited "two requester chests": g.take, p.take -> dg.fill, dp.fill
'''

LANES = '''
f = Src<item=iron-plate> @(1, -2)
c = Src<item=copper-plate> @(2, 2)
df = Dst<item=iron-plate> @(10, 0)
dc = Dst<item=copper-plate> @(10, 1)
net fe: f.take -> df.fill rate=1/s
net cu: c.take -> dc.fill rate=1/s
'''


def pieces(net, splitter, take_left=True, feed="sushi"):
    """The belt, the splitter (its attributes ``splitter``) and the outputs, all of ``net``."""
    rows = [f"~b/b{x} transport-belt {x},0 E net={net}" for x in range(1, 5)]
    rows.append(f"~b/s splitter 5,1 E net={net} " + " ".join(f"{k}={v}" for k, v in
                                                              splitter.items()))
    for y in (0, 1):
        rows += [f"~b/o{y}{x} transport-belt {x},{y} E net={net}" for x in range(6, 9)]
    if take_left:
        rows.append(f"~b/t0 fast-inserter 9,0 W net={net}")
    rows.append(f"~b/t1 fast-inserter 9,1 W net={net}")
    if feed == "sushi":       # both from the north: both onto the belt's right lane
        rows += [f"~b/i1 fast-inserter 1,-1 N net={net}", f"~b/i2 fast-inserter 2,-1 N net={net}"]
    else:                     # iron from the north (right lane), copper from the south (left)
        rows += ["~b/i1 fast-inserter 1,-1 N net=fe", "~b/i2 fast-inserter 2,1 S net=cu"]
    # each piece owned by the first net it names (L2)
    return [f"~{r.split('net=')[1].split()[0].split('|')[0]}/{r.split()[0].split('/', 1)[1]}"
            + r[len(r.split()[0]):] for r in rows]


def judged(src, net, splitter, **kw):
    d = design(src)
    return judge(d, lay(standing(d), pieces(net, splitter, **kw)))


def missing(j, net):
    return [n for n in j.nets if n.net == net][0]


class SushiSplitByFilter(unittest.TestCase):
    """N10, F1: a sushi belt sorted by a filtered splitter: each item reaches the consumer of it
    on its own side, and only there."""

    def test_F1_the_filter_sends_gears_left_and_plates_right(self):
        j = judged(SUSHI, "mix", {"filter": flt("iron-gear-wheel"), "output_priority": "left"})
        self.assertTrue(missing(j, "mix").connected, j.lines)
        self.assertFalse(codes(j, "filter-stops"))

    def test_F1_sorted_the_wrong_way_round_no_item_reaches_its_consumer(self):
        j = judged(SUSHI, "mix", {"filter": flt("iron-gear-wheel"), "output_priority": "right"})
        jn = missing(j, "mix")
        self.assertFalse(jn.connected, j.lines)
        self.assertIn("g.take->dg.fill", " ".join(j.lines))
        self.assertIn("p.take->dp.fill", " ".join(j.lines))
        # the gears go right into the plate chest, which takes any item: no stop, but neither
        # chest gets its own item
        self.assertFalse(codes(j, "filter-stops"), j.findings)

    def test_F1_no_output_priority_sends_the_filter_left(self):
        """Measured: with a filter and no output priority the game sends the item left."""
        j = judged(SUSHI, "mix", {"filter": flt("iron-gear-wheel")})
        self.assertTrue(missing(j, "mix").connected, j.lines)

    def test_F1_the_filter_as_plain_text_reads_the_same(self):
        j = judged(SUSHI, "mix", {"filter": "iron-gear-wheel", "output_priority": "left"})
        self.assertTrue(missing(j, "mix").connected, j.lines)

    def test_F1_without_a_filter_the_splitter_sorts_nothing(self):
        """No filter: both items reach both sides, so both chests are reached by both drivers."""
        j = judged(SUSHI, "mix", {})
        self.assertTrue(missing(j, "mix").connected, j.lines)
        self.assertFalse(codes(j, "filter-stops"))


class FilterSideBlocked(unittest.TestCase):
    """F1, measured: the filter's side with no taker of its item stops that item's lane, every
    item on it with it; the other lane runs on."""

    def test_F1_two_lanes_the_other_lane_runs_on(self):
        sp = {"filter": flt("iron-plate"), "output_priority": "left"}
        both = judged(LANES, "cu|fe", sp, feed="lanes")
        self.assertTrue(both.verdict.complete, both.lines)
        blocked = judged(LANES, "cu|fe", sp, feed="lanes", take_left=False)
        self.assertFalse(missing(blocked, "fe").connected, blocked.lines)
        rows = rows_of(blocked, "cu")
        self.assertTrue(rows["dc.fill"].met, blocked.lines)
        self.assertTrue(missing(blocked, "cu").connected, blocked.lines)
        stops = codes(blocked, "filter-stops")
        self.assertEqual(len(stops), 1)
        self.assertIn("right lane", stops[0].text())
        self.assertIn("iron-plate", stops[0].text())

    def test_F1_two_lanes_the_copper_goes_right_only(self):
        """Without the filter iron reaches the copper chest's hand (a leak); with it, none."""
        plain = judged(LANES, "cu|fe", {}, feed="lanes")
        self.assertTrue(any("dropped into" in t for t in missing(plain, "fe").leaks),
                        plain.lines)
        sp = {"filter": flt("iron-plate"), "output_priority": "left"}
        sorted_ = judged(LANES, "cu|fe", sp, feed="lanes")
        self.assertFalse(missing(sorted_, "fe").leaks, sorted_.lines)
        self.assertFalse(missing(sorted_, "cu").leaks, sorted_.lines)

    def test_F1_one_lane_the_filter_stops_every_item_on_it(self):
        sp = {"filter": flt("iron-gear-wheel"), "output_priority": "left"}
        j = judged(SUSHI, "mix", sp, take_left=False)
        jn = missing(j, "mix")
        self.assertFalse(jn.connected, j.lines)
        # the plates ride the gears' lane, so they stop with them
        self.assertIn("p.take", jn.reason + " ".join(j.lines))
        self.assertEqual(len(codes(j, "filter-stops")), 1)


if __name__ == "__main__":
    unittest.main()
