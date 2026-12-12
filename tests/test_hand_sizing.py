"""3.9.5, inserter throughput (Rory 11-14, ..\\assessment-20261114\\INSERTERS.md): a link's
inserters are counted with no stock read too, the count is part of a sealed unit's compile key
(a unit stored at one hand a link is laid again), and the ``hands`` step names every hand that
still carries less than its link needs as a ``too-thin`` check, long-handed ones included."""
import math
import tempfile
import unittest
from unittest import mock

from fkcore import avail, centres, expand, handopts, hands, lanes, lang, route, routesettings
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

# two cable assemblers (2/s each) into one provider chest that asks for 4/s (rate=): two fast hands
CAB = """
module Cab box (0,0) (19,13) {
  q  = Chest<requester, item=copper-plate, rate=2> @(1, 6)
  a1 = Assembler<recipe=copper-cable> @(8, 3)
  a2 = Assembler<recipe=copper-cable> @(8, 10)
  b  = Chest<provider, rate=4> @(18, 6)
  net cu: q -> a1, a2
  net k: a1, a2 -> b
}
h = Cab @(2, 2)
"""


def placed(text):
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    # the router holds game centres: the layout it is given comes through centres.enter
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)


def hands_of(lay, net):
    return sorted(k for k, e in lay.entities.items()
                  if "inserter" in e.name and e.owner == "~" + net)


def hands_asked(sizing, net, key, side, hand="fast-inserter"):
    """How many ``hand`` inserters the flow the sizing asks at machine ``key``'s ``side`` of
    ``net`` takes (the finish, W16: the per-machine count the old engines kept is gone)."""
    rate = lanes.inserter_rate(hand, 1, 1, onto_belt=side == "out", cat=CAT)
    return max(1, math.ceil(sizing["need"].get((net, key, side), 0.0) / rate - 1e-9))


def compile_line(r):
    return next(ln for ln in r.lines if ln.startswith("compile"))


class _Fresh(unittest.TestCase):
    def setUp(self):
        # nothing read: a stock snapshot another test installed would size in its rungs
        saved = avail._snapshot
        avail._snapshot = avail.Snapshot()
        self.addCleanup(setattr, avail, "_snapshot", saved)


class SizingTest(_Fresh):
    def test_nothing_read_counts_in_the_fast_inserter(self):
        flat, lay = placed(CAB)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        self.assertEqual(hands_asked(r.sizing, "h/k", "h/b/c0", "in"), 2)
        self.assertGreaterEqual(len(hands_of(r.layout, "h/k")), 4)   # 1+ out of each, 2 in

    def test_a_unit_stored_at_one_hand_a_link_is_laid_again(self):
        flat, lay = placed(CAB)
        with tempfile.TemporaryDirectory() as store:
            # what every build did before: one hand a link. 5.0 step 2.3: the lane search has
            # no cap and lays an end's hands from its options,
            # so one hand a link is also every end asked as if no flow were known. The settings
            # are the same in both builds: the key moves by the hands alone
            real = route._end_options

            def one_hand(cat, net, key, side, rect=None, **k):
                _opts, rates, prices, _flow = real(cat, net, key, side, rect, **k)
                return handopts.options(None, rates, prices), rates, prices, None
            seen, parts_of = [], route.unit_parts

            def spy(*a, **k):
                seen.append(dict(parts_of(*a, **k) or ()))
                return parts_of(*a, **k)
            with mock.patch.object(route, "_end_options", one_hand), \
                    mock.patch.object(route, "unit_parts", spy):
                old = route.route_layout(flat, lay, CAT, store=store)
            self.assertEqual(old.failed, {})
            self.assertTrue(seen)
            self.assertTrue(all("sizing" not in p and "hand options" not in p
                                and "ladders" not in p for p in seen), seen)
            del seen[:]
            with mock.patch.object(route, "unit_parts", spy):
                new = route.route_layout(flat, lay, CAT, store=store)
            self.assertEqual(new.failed, {})
            # the options the lane search lays from are a part of the key (no link between two
            # machines is above one hand here, so no "sizing" part), and the settings are not
            # what moved it
            self.assertTrue(all("sizing" not in p and "hand options" in p
                                and "ladders" not in p for p in seen), seen)
            self.assertNotIn("1 from the compiled store", compile_line(new))
            self.assertGreater(len(hands_of(new.layout, "h/k")), len(hands_of(old.layout, "h/k")))
            again = route.route_layout(flat, lay, CAT, store=store)
            self.assertIn("1 from the compiled store", compile_line(again))
            self.assertEqual(hands_of(again.layout, "h/k"), hands_of(new.layout, "h/k"))

    def test_a_unit_with_one_hand_a_link_keys_as_before(self):
        # no link above one hand: no sizing part and no option list. Where the far row is off
        # the key does not move. With it "last" (the default) each of these ends is one a long
        # hand alone serves, priced against the short one and the belts in one search (the
        # finish's target 3), and the key names that and nothing more: ``(key, side, "far")``
        flat, lay = placed(CAB.replace("rate=2", "rate=0.5").replace(", rate=4", "").replace(
            "a2 = Assembler<recipe=copper-cable> @(8, 10)\n", "").replace("a1, a2", "a1"))
        seen = []
        real = route.unit_parts

        def spy(*a, **k):
            parts = real(*a, **k)
            seen.append(dict(parts or ()))
            return parts
        # at a hand of 2 every inserter type alone carries the cable (2/s): one hand, whichever
        off = {"": routesettings.NetSettings(hands=handopts.Settings(far=handopts.Choice("off")))}
        with mock.patch.object(route, "unit_parts", spy):
            route.route_layout(flat, lay, CAT, hand_size=(2, 2), net_settings=off)
        self.assertTrue(seen)
        self.assertTrue(all("sizing" not in p and "hand options" not in p for p in seen), seen)
        del seen[:]
        with mock.patch.object(route, "unit_parts", spy):
            route.route_layout(flat, lay, CAT, hand_size=(2, 2))
        self.assertTrue(seen)
        self.assertTrue(all("sizing" not in p for p in seen), seen)
        ends = [end for p in seen for _net, rows in p.get("hand options", ()) for end in rows]
        self.assertTrue(ends, seen)
        self.assertTrue(all(len(end) == 3 and end[2] == "far" for end in ends), ends)


class BulkTest(_Fresh):
    """3.9.6 (Rory 11-14): more than three hands a link, and the bulk inserter where it pays."""

    def test_a_link_takes_more_than_three_hands(self):
        # lay16's grove cable->circuit link, 9.61/s: four fast hands (2.5/s each), where three
        # was the cap. 5.0 step 2.3: the count is the cheapest hand option's (handopts) and has
        # no cap of its own: the machine's perimeter is the limit, and the search lays what fits
        flat, lay = placed(CAB)
        r = route.route_layout(flat, lay, CAT)
        self.assertEqual(r.sizing["hand"], 2.5)
        ctx = route.RouteCtx(hand_rate=r.sizing["hand"])                # the build's hand
        self.assertEqual(route._link_k("x", need=9.61, ctx=ctx), 4)
        self.assertEqual(route._link_k("x", need=40.0, ctx=ctx), 16)

    def test_a_link_asked_more_than_fits_lays_what_fits(self):
        # what replaces the cap: a link's hands stand between its two machines, a tile each, so
        # two 3x3 machines a tile apart hold three whatever the count asks
        from fkcore import lanesearch as ls
        got = ls.hand_link((0, 0, 3, 3), (4, 0, 7, 3), lambda q: True, k=16,
                           hands=("fast-inserter",))
        self.assertEqual(sorted(mv[0] for mv in got), [(3, 0), (3, 1), (3, 2)])

    def test_a_bulk_hand_of_one_counts_in_the_fast_inserter(self):
        # at a bulk hand of 1 a bulk inserter moves what a fast one does: no reason to lay it
        self.assertEqual(route._sizing_hand(CAT, ctx=route.route_ctx(CAT, hand_size=(1, 1))),
                         "fast-inserter")

    def test_the_bulk_inserter_counts_where_the_force_gives_it_a_bigger_hand(self):
        flat, lay = placed(CAB.replace("rate=2", "rate=9"))
        r = route.route_layout(flat, lay, CAT, hand_size=(3, 4))
        # fast at hand 3: 7.5/s; bulk at bulk hand 4: 10/s, so 9/s is one bulk hand
        self.assertEqual(r.sizing["hand"], 10.0)
        # (the chest's stated 9/s stands as its figure: SPEC A5)
        self.assertEqual(r.sizing["need"][("h/cu", "h/q/c0", "out")], 9.0)
        self.assertEqual(math.ceil(9.0 / r.sizing["hand"]), 1)
        # the hand sizes were that build's own (``RouteCtx.hand_size``): a later one starts at 1
        self.assertEqual(route.route_ctx(CAT).hand_size, (1, 1))

    def test_hands_takes_bulk_only_where_it_is_faster(self):
        self.assertEqual(hands.choose(5.0, False, hands.HANDS, 1, 1, CAT)[0], "fast-inserter")
        self.assertEqual(hands.choose(5.0, False, hands.HANDS, 1, 4, CAT)[0], "bulk-inserter")
        self.assertEqual(hands.choose(2.0, False, hands.HANDS, 1, 4, CAT)[0], "fast-inserter")


class ResearchedHandsTest(_Fresh):
    """4.0.8: a build that reads the force's hand sizes (out/force.json, which `fk sim play`
    writes where the plan pastes the build's layout) counts its links at them: capacity research
    means fewer hands, a bulk inserter where its bulk hand carries what a fast one can't, and
    fewer too-thin checks (Rory 11-14)."""

    SRC = """
q = Chest<requester, item=iron-plate, rate=9> @(1, 4)
c = Chest<provider, rate=9> @(16, 4)
net fe: q -> c
"""

    def build(self, force=None):
        import json
        import os
        import shutil
        import tempfile
        from fkcore import script as scriptmod
        d = tempfile.mkdtemp(prefix="fkhands-")
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "out"))
        for name, text in (("t.fk", self.SRC),
                           ("nauvis.surface", "surface nauvis\nterrain none\n"
                                              "place t = t origin 0,0 rot 0 box 0,0 29,11\n"),
                           ("nauvis.build.fkb", "unread hand=fast-inserter pole=medium-electric-pole\n"
                                                "read_surface nauvis\nread_terrain none\n"
                                                "elaborate\nplace --keep pinned\n"
                                                "route --only stale --hand any --ug yellow\nhands minimize --allow inserter,fast-inserter,bulk-inserter\n"
                                                "write_layout\n")):
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        if force:
            with open(os.path.join(d, "out", "force.json"), "w", encoding="utf-8") as fh:
                json.dump(dict(force, force="player", tick=216000, **{"from": "fk sim play"}), fh)
        code, ctx = scriptmod.run_fkb(os.path.join(d, "nauvis.build.fkb"), cat=CAT, echo=lambda _l: None, resume=False)
        self.assertEqual(code, 0, ctx.log)
        lay = ctx.layouts["t"]
        names = sorted(e.name for e in lay.entities.values()
                       if "inserter" in e.name and e.owner.startswith("~"))
        with open(os.path.join(d, "out", "hands.txt"), encoding="utf-8") as fh:
            thin = [ln.split(":")[1].strip() for ln in fh if ln.startswith("  too thin: ")]
        return names, thin

    def test_research_means_fewer_hands_and_bulk_where_it_pays(self):
        plain, thin1 = self.build()
        researched, thin2 = self.build({"hand": 3, "bulk_hand": 4})
        # at hand 1: 9/s asks four fast hands a side (2.5/s each). The provider gets its four,
        # one on every side (5.0 step 2.3: the hands are laid a leg at a time and the belt goes
        # round the chest; before, three). The requester stands a tile off the plot's edge and
        # fits three, and what that leaves short is a too thin line of the report
        self.assertEqual(plain, ["fast-inserter"] * 7, plain)
        self.assertEqual(thin1, ["net fe"])
        # hand 3, bulk hand 4: into the provider one bulk hand (10/s); out of the requester two
        # onto a yellow belt, a long-handed one (3.1/s) and a bulk one for the rest (6/s)
        self.assertEqual(researched, ["bulk-inserter", "bulk-inserter", "long-handed-inserter"],
                         researched)
        self.assertEqual(thin2, [])


class NoMallRuleTest(_Fresh):
    def test_a_malls_makers_are_sized_like_any_machine(self):
        # 12-07 (Rory): no mall rule. The compact mall's makers feed one chest of several
        # products; 3.9.5 left them out of the sizing (one hand each) while the judge asked the
        # feed chest's rate= of them. Every end is sized by the rate model now
        import os
        from fkcore.elaborate import elaborate_file
        path = os.path.join(os.path.dirname(__file__), "..", "agent", "docs", "examples",
                            "compact-mall.fk")
        flat = elaborate_file(path, CAT)
        ctx = route.route_ctx(CAT)
        need, _hand = route._sizing(flat, CAT, ctx=ctx)
        makers = {k for n in flat.nets.values() for k, _i in n.drivers
                  if k in flat.machines and not flat.machines[k].source}
        sized = {k for (_n, k, _s) in need}
        self.assertGreater(len(makers), 20)
        self.assertEqual(makers - sized, set())
        self.assertFalse(hasattr(route, "_mall_makers"))


class ThinCheckTest(_Fresh):
    """SPEC A1, A7: a hand short at the top rung is a ``too thin`` line of the hands step's
    report, a prediction and no finding: the judge grades the asks."""

    def test_a_hand_short_at_the_top_rung_is_a_too_thin_line(self):
        flat, lay = placed(CAB)
        # plain inserters alone (the far row off: with it, long-handed hands join them on the
        # chest and the line names those, ``test_a_long_handed_hand_is_named``)
        plain = handopts.Settings(far=handopts.Choice("off"))
        r = route.route_layout(flat, lay, CAT, hand="inserter",
                               net_settings={"": routesettings.NetSettings(hands=plain)})
        _new, lines, _changed = hands.assign(r.layout, flat, CAT, allow=("inserter",))
        thin = [ln for ln in lines if ln.startswith("  too thin: ")]
        self.assertTrue(thin, lines)
        self.assertTrue(any(ln.startswith("  too thin: net h/k: ") for ln in thin), thin)
        self.assertTrue(all("required where its inserter carries 0.86/s" in ln for ln in thin))

    def test_no_line_where_the_hands_carry_the_link(self):
        flat, lay = placed(CAB)
        r = route.route_layout(flat, lay, CAT)
        _new, lines, _changed = hands.assign(r.layout, flat, CAT)
        self.assertEqual([ln for ln in lines if ln.startswith("  too thin: net h/k: ")], [])

    def test_a_long_handed_hand_is_named(self):
        lay = mock.MagicMock()
        e = mock.MagicMock()
        e.attrs, e.owner = {"net": "n"}, "~n"
        lay.entities = {"~n/i0": e}
        (ln,) = hands._thin_lines(lay, [("~n/i0", 3.0, 1.2, "long-handed-inserter")])
        self.assertTrue(ln.startswith("  too thin: net n: "), ln)
        self.assertIn("its long-handed-inserter carries 1.20/s (ratio 2.50)", ln)

if __name__ == "__main__":
    unittest.main()
