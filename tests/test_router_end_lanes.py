"""Two nets split across two belts that each carry both, a lane each (F1, H1, N2).

The head of two furnace columns: one ore net and one coal net, and two belts that each want ore on
one lane and coal on the other. The two belts may want them on opposite lanes (a column and its
mirror image) or on the same ones. Each net is written once, from its port to both belts.
"""
import os
import tempfile
import unittest

from fk.asks import step as asks_step
from fk.design import elaborate
from fk.judge import calls as judgecalls
from fk.router import calls as routercalls
from fk.router.options import Effort, Options, Scoped
from fk.router.standing import standing_layout

from tests import _pass18kit as K
from tests._judgekit import cat

LINE = '''
module Line<x, y> box (0, 0) (1, 2) {
  belts = Literal<file="line.ent"> @(0, 0)
  port p, q: in $x | $y @(0, 0, n)
  port po, qo: out $x | $y @(0, 1, s)
  net np: p -> po
  net nq: q -> qo
}
'''
SOLO = '''
module Solo box (0, 0) (1, 2) {
  belts = Literal<file="line.ent"> @(0, 0)
  port p: in iron-ore @(0, 0, n)
  port po: out iron-ore @(0, 1, s)
  net np: p -> po
}
'''


def head(orders, gap, ore, coal, ore_at, coal_at, box):
    """A head over one belt per letter of ``orders``: ``o`` has ore on its left lane, ``c`` coal.
    ``ore`` and ``coal`` are items/s for each belt; coal 0 leaves the coal net out."""
    src = [LINE, box, f"port ore: in iron-ore @{ore_at}", f"port coal: in coal @{coal_at}"]
    to = {"iron-ore": [], "coal": []}
    for i, o in enumerate(orders):
        x, y = ("iron-ore", "coal") if o == "o" else ("coal", "iron-ore")
        rate = {"iron-ore": ore, "coal": coal}
        src.append(f"l{i} = Line<x={x}, y={y}> @({i * gap}, 0)")
        for item, inn, out, side in ((x, "p", "po", "L"), (y, "q", "qo", "R")):
            to[item].append(f"l{i}.{inn}")
            if rate[item]:
                src += [f"port {out}{i}: out {item} @({i * gap}, 1, s{side}) rate={rate[item]}/s",
                        f"net n{out}{i}: l{i}.{out} -> {out}{i}"]
    src.append("net ore: ore -> " + ", ".join(to["iron-ore"]))
    if coal:
        src.append("net coal: coal -> " + ", ".join(to["coal"]))
    return "\n".join(src) + "\n"


def routed(src, layout=False):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "line.ent"), "w", encoding="utf-8") as f:
            f.write("transport-belt 0,0 S\ntransport-belt 0,1 S\n")
        p = os.path.join(d, "t.fk")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        dsn = elaborate(p, catalog=cat())
    table = asks_step.asks(dsn, catalog=cat())
    options = Options(effort=Scoped(Effort(inserters=("inserter", "long-handed-inserter"),
                                           lanes=True, ground=True, width=True,
                                           tier="transport-belt")))
    r = routercalls.route(dsn, standing_layout(dsn), table, options=options, catalog=cat())
    j = judgecalls.judge(dsn, r.layout, table, routed=r, options=options, catalog=cat())
    return (j, r.layout) if layout else j


class EndLanes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        K.force_all()

    @classmethod
    def tearDownClass(cls):
        K.force_clear()

    def complete(self, *a):
        j = routed(head(*a))
        self.assertTrue(j.verdict.complete, j.lines)

    def test_F1_H1_ore_and_coal_across_two_belts_whose_lanes_are_mirrored(self):
        self.complete("oc", 6, 7.5, 0.3, "(3, -9, n)", "(-6, -6, w)", "box (-6, -9) (13, 2)")

    def test_F1_the_ore_alone_across_the_same_two_belts(self):
        self.complete("oc", 6, 7.5, 0, "(3, -9, n)", "(-6, -6, w)", "box (-6, -9) (13, 2)")

    def test_N2_H1_a_full_belt_of_ore_onto_the_same_lane_of_both_belts(self):
        """The ore is two lanes' worth, so it neither shares the coal's belt before the coal has
        split nor goes onto one lane before it has split itself."""
        self.complete("oo", 6, 7.5, 0.3, "(3, -9, n)", "(-6, -6, w)", "box (-6, -9) (13, 2)")

    def test_F1_H1_a_belt_end_met_from_its_two_sides(self):
        """Four tiles apart in a low box there is room for the second net only from the far side
        of the first one's belt end."""
        self.complete("oc", 4, 1.5, 3.375, "(-1, -6, n)", "(-6, -4, w)", "box (-6, -6) (11, 2)")

    def test_F1_H1_a_pair_with_an_end_of_one_net_alone(self):
        """Two belts, the first with ore and coal on it, the second with ore only: the two nets
        are placed as a pair, and the coal goes to the first belt alone: no belt or splitter
        that takes it anywhere else is placed."""
        src = LINE + SOLO + "\n".join([
            "box (-6, -9) (13, 2)", "port ore: in iron-ore @(3, -9, n)",
            "port coal: in coal @(-6, -6, w)",
            "l0 = Line<x=iron-ore, y=coal> @(0, 0)", "l1 = Solo @(6, 0)",
            "port o0: out iron-ore @(0, 1, sL) rate=1/s", "port c0: out coal @(0, 1, sR) rate=1/s",
            "port o1: out iron-ore @(6, 1, s) rate=1/s",
            "net no0: l0.po -> o0", "net nc0: l0.qo -> c0", "net no1: l1.po -> o1",
            "net ore: ore -> l0.p, l1.p", "net coal: coal -> l0.q"]) + "\n"
        j, lay = routed(src, layout=True)
        self.assertTrue(j.verdict.complete, j.lines)
        coal = [e for k, e in lay.entities.items()
                if k.startswith("~") and "coal" in (e.attr("net") or "")]
        self.assertTrue(coal)
        self.assertEqual([e.key for e in coal if e.name == "splitter"], [])
        self.assertLess(max(lay.xy(e)[0] for e in coal), 3)


if __name__ == "__main__":
    unittest.main()
