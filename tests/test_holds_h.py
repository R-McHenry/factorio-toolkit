"""Sharing a belt (SPEC part 8: H1, H2, H3, H4).

The router of this project may lay a net on the free lane of another net's belt (a rider on its
host). These tests hold what the sharing promises, on a belt laid by hand so that the ride is
exact: an iron belt along y 5 from a chest to a gear maker, a copper chest below its start and a
cable maker above it picking copper off the belt's other lane (the lane a ride takes). The belt's
``net`` reads ``rider|host`` (left lane|right lane), and the rider's pieces carry ``host=`` (H2).
"""
import unittest

from fk.layout import text as fkp_text
from fk.router import Options
from fk.router import standing as st
from fk.router.options import Scoped
from fk.router.calls import _judge_for
from tests._judgekit import asks, cat, design, judge, piece, route
from tests._marks import xfail

SRC = '''
import Assembler from "machines.fk"
fe = Src<item=iron-plate> @(0, 5)
g = Assembler<recipe=iron-gear-wheel> @(27, 5)
cu = Src<item=copper-plate> @(4, 7)
k = Assembler<recipe=copper-cable> @(18, 1)
net a_fe: fe.take rate=2/s -> g.feed rate=2/s
net b_cu: cu.take rate=RATE -> k.feed rate=RATE
'''

#: the rider's own pieces: a hand from its chest onto the belt's north lane, a long hand picking
#: it off for the cable maker
RIDER = ("~b_cu/i0 inserter 4,6 S net=b_cu host=a_fe",
         "~b_cu/i1 long-handed-inserter 18,3 S net=b_cu host=a_fe")


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


class Shared:
    """A host belt alone and the same belt with a rider on its free lane."""

    def __init__(self, rate="0.5/s"):
        self.d = design(SRC.replace("RATE", rate))
        self.t = asks(self.d)
        alone = route(self.d, table=self.t).layout          # a_fe's belt (b_cu laid its own)
        gone = [e.key for e in alone.entities.values() if e.owner == "~b_cu"]
        self.host = alone.with_entities(remove=gone)
        self.shared = self.ride(self.host)

    def ride(self, lay, host_net="a_fe", rider_net="b_cu"):
        """``lay`` with the rider's hands added and the host's belts from x 4 on naming both."""
        add = [piece(lay, r) for r in RIDER]
        both = [e.with_attrs(net=f"{rider_net}|{host_net}") for e in lay.entities.values()
                if e.owner == f"~{host_net}" and e.name == "transport-belt"
                and lay.xy(e)[0] >= 4]
        return lay.with_entities(add=add + both)

    def rows(self, lay, net):
        return {r.port: r for r in judge(self.d, lay, self.t).rows if r.net == net}


_S = []


def shared():
    if not _S:
        _S.append(Shared())
    return _S[0]


class Rides(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.s = shared()

    def test_H1_a_rider_on_the_free_lane_is_complete_and_leaks_nothing(self):
        j = judge(self.s.d, self.s.shared, self.s.t)
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])
        self.assertEqual(j.verdict.leaking, 0)

    def test_H1_the_host_is_owed_and_gets_what_it_did_alone(self):
        alone = self.s.rows(self.s.host, "a_fe")
        with_rider = self.s.rows(self.s.shared, "a_fe")
        self.assertEqual(set(alone), {"fe.take", "g.feed"})
        for port, row in alone.items():
            w = with_rider[port]
            self.assertEqual((w.asked, w.alone, w.together, w.met),
                             (row.asked, row.alone, row.together, row.met))
        self.assertTrue(all(r.met for r in with_rider.values()))

    def test_H1_the_rider_meets_its_own_ask_on_the_hosts_belt(self):
        rows = self.s.rows(self.s.shared, "b_cu")
        self.assertEqual(set(rows), {"cu.take", "k.feed"})
        for r in rows.values():
            self.assertEqual(r.asked, 0.5)
            self.assertTrue(r.met, r)
            self.assertAlmostEqual(r.together, 0.5)

    def test_H1_the_asks_table_does_not_depend_on_the_layout(self):
        before = {(r.net, r.port): r.asked for r in judge(self.s.d, self.s.host, self.s.t).rows
                  if r.net == "a_fe"}
        after = {(r.net, r.port): r.asked for r in judge(self.s.d, self.s.shared, self.s.t).rows
                 if r.net == "a_fe"}
        self.assertEqual(before, after)
        self.assertEqual(set(after.values()), {2.0})

    def test_H1_a_rider_short_of_its_ask_leaves_the_host_met(self):
        s = Shared(rate="1/s")          # the one hand carries 0.857/s: the rider is short
        host = s.rows(s.shared, "a_fe")
        rider = s.rows(s.shared, "b_cu")
        self.assertTrue(all(r.met for r in host.values()), host)
        self.assertFalse(any(r.met for r in rider.values()), rider)
        for r in rider.values():
            self.assertEqual(r.asked, 1.0)
            self.assertAlmostEqual(r.together, 0.857, places=2)

    def test_H1_a_rider_on_the_hosts_own_lane_is_a_leak_not_a_ride(self):
        # the rider's hand on the same side as the host's: both items on one lane, named for one
        lay = self.s.host.with_entities(add=[piece(self.s.host, r) for r in (
            "~b_cu/i0 inserter 4,4 N net=b_cu host=a_fe",
            "~b_cu/i1 long-handed-inserter 18,3 S net=b_cu host=a_fe")])
        j = judge(self.s.d, lay, self.s.t)
        self.assertFalse(j.verdict.complete)

    def test_H1_a_belt_that_names_no_rider_on_the_lane_it_rides_is_a_leak(self):
        lay = self.s.host.with_entities(add=[piece(self.s.host, r) for r in RIDER])
        j = judge(self.s.d, lay, self.s.t)
        self.assertGreater(j.verdict.leaking, 0)
        self.assertTrue(any("b_cu" in f.msg for f in j.findings))


class Recorded(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.s = shared()

    def test_H2_a_rider_names_its_host_in_the_layout_record(self):
        for k in ("~b_cu/i0", "~b_cu/i1"):
            self.assertEqual(self.s.shared.entities[k].attr("host"), "a_fe")

    def test_H2_the_host_survives_the_text_form(self):
        txt = fkp_text.dumps(self.s.shared, cat())
        back = fkp_text.loads(txt, cat())
        self.assertEqual(back.entities["~b_cu/i0"].attr("host"), "a_fe")
        self.assertEqual(back.entities["~a_fe/b10"].attr("net"), "b_cu|a_fe")

    def plan(self, lay, options=Options()):
        s = self.s
        return st.plan(s.d, lay, s.t, options, _judge_for(s.d, lay, s.t, cat()), (), cat())

    def test_H2_with_the_host_kept_the_rider_is_kept(self):
        p = self.plan(self.s.shared)
        self.assertEqual(p.word("a_fe"), st.KEEP, p.nets)
        self.assertEqual(p.word("b_cu"), st.KEEP, p.nets)

    def test_H2_a_host_that_must_be_grown_sends_its_rider_to_be_judged_again(self):
        lay = self.s.shared
        cut = [e.key for e in lay.entities.values()
               if e.owner == "~a_fe" and e.name == "transport-belt" and lay.xy(e)[0] == 23]
        self.assertEqual(len(cut), 1)
        lay = lay.with_entities(remove=cut)
        # the rider alone is whole (its hand picks upstream of the cut)
        self.assertTrue(all(r.met for r in self.s.rows(lay, "b_cu").values()))
        p = self.plan(lay)
        self.assertEqual(p.word("a_fe"), st.GROW, p.nets)
        self.assertEqual(p.word("b_cu"), st.GROW, p.nets)
        why = dict((n, w) for n, _x, w in p.nets)["b_cu"]
        self.assertIn("a_fe", why)

    def test_H2_a_host_the_script_skips_leaves_its_rider_kept(self):
        p = self.plan(self.s.shared, Options(skip=("a_fe",)))
        self.assertEqual(p.word("a_fe"), st.SKIP)
        self.assertEqual(p.word("b_cu"), st.KEEP, p.nets)

    def test_H2_a_host_unrouted_in_the_source_sends_its_rider_to_be_judged_again(self):
        from fk.router.standing import standing_layout
        src = SRC.replace("RATE", "0.5/s") + "unroute a_fe\n"
        d2 = design(src)
        t = asks(d2)
        lay = standing_layout(d2, self.s.shared)
        p = st.plan(d2, lay, t, Options(), _judge_for(d2, lay, t, cat()), (), cat())
        self.assertEqual(p.word("a_fe"), st.FRESH, p.nets)
        self.assertEqual(p.word("b_cu"), st.GROW, p.nets)

    def test_H2_a_rider_is_judged_on_the_layout_as_it_now_stands(self):
        # the host's belt cut upstream of the rider's pick: the rider is short as well
        lay = self.s.shared
        cut = [e.key for e in lay.entities.values()
               if e.owner == "~a_fe" and e.name == "transport-belt" and lay.xy(e)[0] == 10]
        lay = lay.with_entities(remove=cut)
        rows = self.s.rows(lay, "b_cu")
        self.assertFalse(all(r.met for r in rows.values()))


class Off(unittest.TestCase):
    """H3: the script turns sharing off for a net, a module or a build (``Options.share``)."""

    def mode(self, options, net, scope=""):
        from fk.router import crossing
        return crossing.settings_of(options, net, scope).share.mode

    def test_H3_sharing_is_on_unless_the_script_says_otherwise(self):
        self.assertEqual(self.mode(Options(), "a_fe"), "auto")

    def test_H3_off_for_a_build(self):
        o = Options(share=Scoped(False))
        self.assertEqual(self.mode(o, "a_fe"), "off")
        self.assertEqual(self.mode(o, "b_cu", "u/v"), "off")

    def test_H3_off_for_a_net(self):
        o = Options(share=Scoped(True, nets=(("a_fe", False),)))
        self.assertEqual(self.mode(o, "a_fe"), "off")
        self.assertEqual(self.mode(o, "b_cu"), "auto")

    def test_H3_off_for_a_module(self):
        o = Options(share=Scoped(True, modules=(("u", False),)))
        self.assertEqual(self.mode(o, "n", "u"), "off")
        self.assertEqual(self.mode(o, "n", "u/v"), "off")
        self.assertEqual(self.mode(o, "n", ""), "auto")
        self.assertEqual(self.mode(o, "n", "uu"), "auto")

    def test_H3_the_most_specific_scope_wins(self):
        o = Options(share=Scoped(False, modules=(("u", True),), nets=(("m", False),)))
        self.assertEqual(self.mode(o, "n", ""), "off")
        self.assertEqual(self.mode(o, "n", "u"), "auto")
        self.assertEqual(self.mode(o, "m", "u"), "off")

    def _routed_without_riders(self, options):
        s = self.s
        r = route(s.d, table=s.t, options=options)
        hosted = [e.key for e in r.layout.entities.values() if e.attr("host")]
        paired = [e.key for e in r.layout.entities.values()
                  if e.owner.startswith("~") and "|" in (e.attr("net") or "")]
        self.assertEqual(hosted, [])
        self.assertEqual(paired, [])
        self.assertTrue(all(rec.host is None and not rec.riders for rec in r.routes))
        self.assertTrue(judge(s.d, r.layout, s.t).verdict.complete)

    @classmethod
    def setUpClass(cls):
        cls.s = shared()

    def test_H3_a_build_with_sharing_off_lays_every_net_its_own_belt(self):
        self._routed_without_riders(Options(share=Scoped(False)))

    def test_H3_a_net_with_sharing_off_is_neither_host_nor_rider(self):
        self._routed_without_riders(Options(share=Scoped(True, nets=(("b_cu", False),))))
        self._routed_without_riders(Options(share=Scoped(True, nets=(("a_fe", False),))))

    def test_H3_a_module_with_sharing_off_lays_its_nets_their_own_belts(self):
        self._routed_without_riders(Options(share=Scoped(True, modules=(("", False),))))


class Seeded(unittest.TestCase):
    """H4: a seeded piece on a shared belt is fixed for both nets."""

    @classmethod
    def setUpClass(cls):
        cls.s = s = shared()
        lay = s.shared
        belts = [e.key for e in lay.entities.values()
                 if e.owner == "~a_fe" and e.name == "transport-belt" and lay.xy(e)[0] >= 4]
        cls.seeded = st.seed_pieces(lay, belts)
        cls.belts = belts

    def sig(self, lay, keys):
        return {k: (lay.entities[k].name, lay.xy(lay.entities[k]), lay.dir(lay.entities[k]),
                    lay.entities[k].attr("net"), lay.entities[k].owned_by) for k in keys}

    def test_H4_seeded_shared_belts_that_serve_both_nets_are_kept_for_both(self):
        s = self.s
        p = st.plan(s.d, self.seeded, s.t, Options(), _judge_for(s.d, self.seeded, s.t, cat()),
                    (), cat())
        self.assertEqual(p.word("a_fe"), st.KEEP, p.nets)
        self.assertEqual(p.word("b_cu"), st.KEEP, p.nets)
        r = route(s.d, self.seeded, s.t)
        self.assertEqual(self.sig(r.layout, self.belts), self.sig(self.seeded, self.belts))
        self.assertTrue(judge(s.d, r.layout, s.t).verdict.complete)

    def at(self, lay, keys):
        """The (name, cell, direction, net, owner) of each piece of ``keys`` that stands, by
        cell: a route may name its pieces again, so the cells are what is compared."""
        out = {}
        for k in keys:
            e = lay.entities.get(k)
            if e is not None:
                out[lay.xy(e)] = (e.name, lay.dir(e), e.attr("net"), e.owned_by, e.attr("seed"))
        return out

    def test_H4_a_host_alone_completed_leaves_the_seeded_shared_belts_standing(self):
        s = self.s
        lay = self.seeded.with_entities(remove=["~b_cu/i0", "~b_cu/i1"])
        cut = [k for k in self.belts if lay.xy(lay.entities[k])[0] == 23]
        lay = lay.with_entities(remove=cut)
        r = route(s.d, lay, s.t)
        keep = [k for k in self.belts if k not in cut]
        self.assertEqual(self.at(r.layout, keep), self.at(self.seeded, keep))
        self.assertTrue(judge(s.d, r.layout, s.t).verdict.complete)

    @xfail("H4: seeded belts that a rider stands on are replaced when the host is grown "
           "(a_fe's cut seeded belt, b_cu's hands standing with host=a_fe: every seeded belt "
           "of ~a_fe is replaced by a toolkit belt on another row, the rider laid its own belt)")
    def test_H4_a_host_grown_around_its_seeded_belts_leaves_them_for_both_nets(self):
        s = self.s
        lay = self.seeded
        cut = [k for k in self.belts if lay.xy(lay.entities[k])[0] == 23]
        lay = lay.with_entities(remove=cut)
        p = st.plan(s.d, lay, s.t, Options(), _judge_for(s.d, lay, s.t, cat()), (), cat())
        self.assertNotEqual(p.word("a_fe"), st.KEEP, p.nets)
        self.assertNotEqual(p.word("b_cu"), st.KEEP, p.nets)
        r = route(s.d, lay, s.t)
        keep = [k for k in self.belts if k not in cut]
        self.assertEqual(self.at(r.layout, keep), self.at(self.seeded, keep))
        j = judge(s.d, r.layout, s.t, routed=r)
        self.assertTrue(j.verdict.complete, [f.msg for f in j.findings])
