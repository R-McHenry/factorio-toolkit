"""5.0 step 2.3 (PLAN-ROUTER "inserter options, searched"): a machine end goes into the lane
search with its hand options (``fkcore.handopts``), and the search lays one of them: which
option, which tiles, the near or the far row, which side and which hand type.

The case is the 11-23 landfill assembler (a 3x3 machine asked for stone at 10/s and more), under
the hands a force has: Rory's two extremes are a ring of plain inserters on every near tile and
near hands with long-handed ones among them; with the fast inserter it is a handful of hands.
The flow is set by the box's ``rate=`` (a landfill assembler takes 50 stone/s at full speed)."""
import unittest
from collections import Counter
from unittest import mock

from fkcore import avail, connect, expand, handopts, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

#: written as an Assembler and its nets
ONE = """
q = Chest<requester, item=stone, rate=60> @(2, 11)
a = Assembler<recipe=landfill> @(14, 10)
b = Chest<provider, rate=RATE> @(27, 11)
net st: q -> a
net lf: a -> b
"""
#: the same assembler inside a module, its stone off a belt port
MOD = """
module Fill size 13x13 {
  port s_in : in stone @w6
  port l_out : out landfill @e6
  a = Assembler<recipe=landfill> @(5, 5)
  net st: s_in -> a
  net lf: a -> l_out
}
q = Chest<requester, item=stone, rate=60> @(2, 11)
f = Fill @(9, 5)
b = Chest<provider, rate=RATE> @(27, 11)
net feed: q -> f.s_in
net out: f.l_out -> b
"""


def routed(src, rate, settings=None, **kw):
    f = lang.parse(src.replace("RATE", str(rate)), "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    with mock.patch.object(route, "SETTINGS", settings or route.SETTINGS):
        return flat, route.route_layout(flat, lay, CAT, **kw)


def hands_on(r, machine, owner):
    """Counter of (hand name, "near" | "far") of ``owner``'s hands standing in the two rings of
    3x3 ``machine``."""
    m = next(e for e in r.layout.entities.values() if e.key == machine)
    out = Counter()
    for e in r.layout.entities.values():
        if e.owner == owner and "inserter" in e.name:
            d = max(abs(e.x - m.x), abs(e.y - m.y))
            if d in (2, 3):
                out[(e.name, "near" if d == 2 else "far")] += 1
    return out


def line(r, net):
    return next(l for l in r.lines if l.split(":")[0].split()[-1] == net)


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail.install(None)         # nothing read: the catalog's hands, at hand 1
        self.addCleanup(setattr, avail, "_snapshot", saved)


class ExtremesTest(_Fresh):
    def test_fast_hands_a_few(self):
        # 10/s in fast inserters (2.5/s): four, and the end is met
        flat, r = routed(ONE, 0.2)
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("fast-inserter", "near"): 4})
        self.assertNotIn("a/m0 gets", line(r, "st"))
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})

    def test_plain_inserters_a_ring_on_every_near_tile(self):
        # the same machine where the design pins the plain inserter (0.857/s): 9.4/s is eleven
        # of them, and with the landfill's own hand every one of its twelve near tiles holds one
        flat, r = routed(ONE, 0.188, hand="inserter")
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})
        self.assertEqual(sum(hands_on(r, "a/m0", "~lf").values()), 1)
        self.assertNotIn("a/m0 gets", line(r, "st"))
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})

    def test_past_the_ring_long_hands_join_the_near_ones(self):
        # 12/s is more than a ring of plain inserters carries (10.3/s): long-handed hands
        # (1.2/s) stand among the near ones and in the far row
        _flat, r = routed(ONE, 0.24, hand="inserter")
        got = hands_on(r, "a/m0", "~st")
        names = Counter()
        for (name, _ring), n in got.items():
            names[name] += n
        self.assertGreaterEqual(names["long-handed-inserter"], 2, got)
        self.assertGreaterEqual(names["inserter"], 9, got)
        self.assertGreaterEqual(got[("long-handed-inserter", "far")], 1, got)

    def test_the_far_row_off_lays_no_long_hand(self):
        off = handopts.Settings(far=handopts.Choice("off"))
        _flat, r = routed(ONE, 0.24, settings=off, hand="inserter")
        names = {e.name for e in r.layout.entities.values()
                 if e.owner == "~st" and "inserter" in e.name}
        self.assertEqual(names, {"inserter"})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})


class PartialTest(_Fresh):
    def test_what_fits_is_laid_and_the_line_says_what_would_have_met_it(self):
        # (d): 10/s in plain inserters asks twelve; the landfill's hand keeps one near tile, so
        # eleven are laid, and the line names what they carry, the cheapest set of the force's
        # hands that would have met the flow and what stands on the machine's rings
        _flat, r = routed(ONE, 0.2, hand="inserter")
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_on(r, "a/m0", "~st"), {("inserter", "near"): 11})
        text = line(r, "st")
        self.assertIn("short: a/m0 gets 9.43/s of 10.00/s by 11 inserter", text)
        self.assertIn("would meet it", text)
        self.assertIn("blocked: of its 12 near tiles 11 by this net's own belt and hands", text)

    def test_no_set_on_the_perimeter_says_so(self):
        # 30/s is past anything a 3x3 machine's rings hold in fast hands as the search lays them
        _flat, r = routed(ONE, 0.6)
        got = hands_on(r, "a/m0", "~st")
        self.assertEqual(got, {("fast-inserter", "near"): 11})
        self.assertIn("short: a/m0 gets 27.50/s of 30.00/s by 11 fast-inserter", line(r, "st"))


class PerimeterTest(_Fresh):
    def test_the_other_net_on_the_machine_keeps_a_tile(self):
        # (c): the stone net is laid first and would fill the ring; the landfill net's one hand
        # has its near tile left (by arithmetic, until the negotiation prices those tiles)
        flat, r = routed(ONE, 1)             # 50/s: every hand that fits
        self.assertEqual(r.failed, {})
        self.assertEqual(sum(hands_on(r, "a/m0", "~st").values()), 11)
        self.assertEqual(hands_on(r, "a/m0", "~lf"), {("fast-inserter", "near"): 1})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual(rep.nets["lf"].status, "connected")


class HoweverWrittenTest(_Fresh):
    """The 11-23 landfill case: the assembler got 6, 3 or 1 hands by how it was written. The
    end's options come from its flow, whatever feeds the net: a chest's hands or a belt port."""

    def test_the_same_hands_off_a_net_and_off_a_port(self):
        for rate, kw in ((0.2, {}), (0.2, {"hand": "inserter"}), (0.24, {"hand": "inserter"}),
                         (1, {})):
            _f1, one = routed(ONE, rate, **kw)
            _f2, mod = routed(MOD, rate, **kw)
            self.assertEqual(mod.failed, {})
            self.assertEqual(hands_on(one, "a/m0", "~st"), hands_on(mod, "f/a/m0", "~f/st"),
                             (rate, kw))


if __name__ == "__main__":
    unittest.main()
