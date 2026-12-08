"""exp10: a paired belt from port to port with makers of either net on either side.

A cell whose belt comes in paired (``port p_in : in A | B``, ``lanes a | b``) and goes out paired,
with machines that take from it and machines that put A or B onto it. An inserter fills the lane
across from it, so a maker on the other net's side cannot hand straight on. Before exp10 such a
pair took the stack cell's shortcut (2.0.48: one straight belt, every machine hands on or off it)
whatever its makers' sides: the exp10 bus cell's red and green makers stood in one row, the router
said "a straight belt of both lanes", and every pack landed on one lane (report_checks' LANE-MIX,
the labs stood starved). Now the straight belt is traced and laid only when its lanes hold; else
the lane search routes the pair from its paired port (the left net's tree starts there holding
both lanes, the right net's makers attach to it), and a straight line only other nets' carriers
stand on is left to the order (the group retry), as before.
"""
import unittest

from fkcore import connect, lanes as lanesmod
from tests.test_stacks import flat_of, routed, CAT

# makers of each item on each side, two rows of room each side: half of them on the wrong side
BOTH_SIDES = """
module Through size 24x13 {
  port p_in  : in  iron-gear-wheel | copper-cable @w6
  port p_out : out iron-gear-wheel | copper-cable @e6
  stack p_in -> p_out
  g_up = Chest<infinity, item=iron-gear-wheel, rate=1/s> @(4, 3)
  c_up = Chest<infinity, item=copper-cable, rate=1/s>    @(8, 3)
  t_g  = Chest<plain, hold> @(14, 3)
  g_dn = Chest<infinity, item=iron-gear-wheel, rate=1/s> @(4, 9)
  c_dn = Chest<infinity, item=copper-cable, rate=1/s>    @(8, 9)
  t_c  = Chest<plain, hold> @(14, 9)
  net g items iron-gear-wheel: p_in, g_up, g_dn -> t_g, p_out
  net c items copper-cable:    p_in, c_up, c_dn -> t_c, p_out
  lanes g | c
}
fg = Chest<infinity, item=iron-gear-wheel, rate=2/s> @(2, 10)
fc = Chest<infinity, item=copper-cable, rate=2/s>    @(2, 14)
th = Stack<cell=Through, n=1> @(10, 4, rot 0)
net bg: fg -> th.p_in
net bc: fc -> th.p_in
lanes bg | bc
"""

# the exp10 cell's shape: every maker of both packs in one row on one side of the pack belt
ONE_SIDE = """
module Packs size 30x12 {
  port pk_in  : in  automation-science-pack | logistic-science-pack @e0
  port pk_out : out automation-science-pack | logistic-science-pack @w0
  stack pk_out -> pk_in
  r1 = Chest<infinity, item=automation-science-pack, rate=0.5/s> @(16, 2)
  r2 = Chest<infinity, item=automation-science-pack, rate=0.5/s> @(20, 2)
  g1 = Chest<infinity, item=logistic-science-pack, rate=0.5/s>   @(4, 2)
  g2 = Chest<infinity, item=logistic-science-pack, rate=0.5/s>   @(8, 2)
  net red items automation-science-pack: pk_in, r1, r2 -> pk_out
  net grn items logistic-science-pack:   pk_in, g1, g2 -> pk_out
  lanes red | grn
}
lab1 = Chest<plain, hold> @(1, 8)
pk = Stack<cell=Packs, n=1> @(6, 6, rot 0)
net rl items automation-science-pack: pk.pk_out -> lab1
net gl items logistic-science-pack: pk.pk_out -> lab1
lanes rl | gl
"""


def lane_mix(flat, r):
    """[(belt key, lane, items it should not hold)]: report_checks' LANE-MIX trace over the
    layout (items from their makers and the in-ports nothing feeds, along the lane physics)."""
    from fkcore import fkp
    lay = r.layout
    lg = lanesmod.build(list(lay.entities.values()), CAT)
    g = lg.graph
    makes = {k: [i for i in m.makes if not CAT.is_fluid(i)] for k, m in flat.machines.items()
             if m.makes and not m.extra.get("port") and k in g.nodes}
    have = lanesmod.contents(lg, CAT, makes=makes, seeds=[],
                             filters=lanesmod.filters_of(lay.entities))
    items_of = {n: set(net.items) for n, net in flat.nets.items()}
    bad = []
    for nid, node in lg.nodes.items():
        if node.kind != "lane":
            continue
        e = lay.entities.get(nid[0])
        net = e.attrs.get("net") if e is not None else None
        lanes_ = fkp.net_lanes(net) if net else None
        if not lanes_:
            continue
        nets = lanes_[nid[1]]
        if not nets or any(n not in items_of for n in nets):
            continue
        extra = have.get(nid, frozenset()) - set().union(*(items_of[n] for n in nets))
        if extra:
            bad.append((nid[0], nid[1], sorted(extra)))
    return bad


class PairedDriversTest(unittest.TestCase):
    """SPEC J1 (every driver reaches every consumer, nothing leaks) and N4 (for a paired belt
    too): 5.0.1 searches a paired pair with makers as two ids, the left net's tree from the
    paired port holding both lanes, so each maker's drop lands on its own net's lane."""

    def check(self, src, net):
        flat = flat_of(src)
        r = routed(flat)
        self.assertEqual(r.failed, {})
        line = next(ln for ln in r.lines if ln.startswith(f"routed    {net}"))
        left, right = net.split("|")
        self.assertIn(f"each net's makers onto its own lane ({left} on the left lane, {right} "
                      "on the right)", line)
        self.assertNotIn("LANES MIXED", line)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat), flat._port_edges)
        self.assertTrue(all(n.connected for n in rep.nets.values()),
                        [k for k, n in rep.nets.items() if not n.connected])
        self.assertEqual(rep.leaks, [])
        self.assertEqual(lane_mix(flat, r), [])

    def test_makers_on_both_sides_each_onto_its_own_lane(self):
        self.check(BOTH_SIDES, "th/0/g|th/0/c")

    def test_makers_all_on_one_side_are_not_laid_onto_one_lane(self):
        # the exp10 bus cell's shape: a straight belt would mix them, so the belt turns
        self.check(ONE_SIDE, "pk/0/red|pk/0/grn")


class StandInTest(unittest.TestCase):
    """exp10: the lab's stand-in feeds no in-port its own module drives (a stacked cell's pk_in:
    an infinity chest there filled the pack belt and every pack maker stood full)."""

    def test_a_pass_through_the_cell_drives_gets_no_source(self):
        from fkcore import expand, standin
        flat = flat_of("""
module PCell size 12x8 {
  port b_in  : in  iron-plate @w6
  port b_out : out iron-plate @e6
  port pk_in : in  automation-science-pack @e1
  port pk_out: out automation-science-pack @w1
  stack b_in -> b_out, pk_out -> pk_in
  a = Assembler<recipe=iron-gear-wheel> @(4, 3)
  r = Chest<infinity, item=automation-science-pack, rate=1/s> @(8, 3)
  net fe: b_in -> a, b_out
  net red: pk_in, r -> pk_out
}
c = PCell @(10, 10)
""")
        lay, _ = expand.expand_factory(flat, CAT)
        ents, skipped = standin.feeds(flat, lay, CAT)
        self.assertEqual([k for k, _why in skipped], ["c/pk_in"])
        fed = {(e["port"], e["k"]) for e in ents}
        self.assertIn(("c/b_in", "chest"), fed)          # a pass-through with takers only: fed
        self.assertIn(("c/pk_out", "chest"), fed)        # the packs' way out: a sink
        self.assertNotIn(("c/pk_in", "chest"), fed)


if __name__ == "__main__":
    unittest.main()
