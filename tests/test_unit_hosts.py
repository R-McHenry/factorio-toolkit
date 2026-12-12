"""Router 5.0, the finish's W11: what stands in a unit is a host. A plain net's search may enter
another net's belt on its free lane, ride it and pick off it (``unitroute.HostView`` hands every
search its ``lanesearch.Hosts``), and share another net's hand; the two are kept apart by what
really flows on each lane (the lane trace), never by a ``net=``:

- a ride is taken where it lays fewer carriers (the October bar: ``mall-shared.fk`` 9 of 9,
  ``line11.fk`` 12 of 12, each with ``shared`` lines);
- a ride is refused where a hand on the host would take the rider's item into a machine that is
  no consumer of it, or where the rider's own consumer would take the host's item (a chest);
- two nets from one chest into one assembler are one inserter, tagged with both;
- ``Ladder.share`` off lays every net on carriers of its own.

Every route here is also read back by a judge of its own (``wrong_picks``): on the lane trace
of what was laid, no hand takes off a belt an item its machine accepts and no net delivers
there."""
import os
import unittest

from fkcore import centres, connect, expand, fkp, lang, lanes, route, unitroute
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.routesettings import Choice, NetSettings

CAT = Catalog.load()
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_BELTS = ("transport-belt", "underground-belt", "splitter")

# an iron belt along y 5 from a chest to a gear maker; a copper chest beside its start and a
# copper consumer beside it 14 tiles on. Riding the iron belt's free lane is two belts and two
# hands; a belt of its own is eight between two long hands (twelve between short ones)
RIDE = """
fe   = Chest<requester, item=iron-plate, rate=2/s> @(0, 5)
g    = Assembler<recipe=iron-gear-wheel> @(27, 5)
cu   = Chest<requester, item=copper-plate, rate=1/s> @(4, 3)
k    = {consumer}
net fe_: fe -> g
net cu_: cu -> k
"""
CABLE = "Assembler<recipe=copper-cable> @(18, 1)"
CHEST = "Chest<provider> @(19, 3)"

# the same ground, the host a belt of copper cable into a circuit maker (which takes iron
# plates too, and is no consumer of the iron net): iron on that belt would end in the circuits
POISON = """
cab  = Chest<requester, item=copper-cable, rate=2/s> @(0, 5)
c    = Assembler<recipe=electronic-circuit> @(27, 5)
fe   = Chest<requester, item=iron-plate, rate=1/s> @(4, 3)
k    = Assembler<recipe=iron-gear-wheel> @(19, 2)
net cab_: cab -> c
net fe_: fe -> k
"""

# one chest and one assembler a tile apart: two nets, one gap
ONE_HAND = """
q   = Chest<requester, item="iron-plate,iron-gear-wheel"> @(5, 5)
e   = Assembler<recipe=transport-belt> @(8, 5)
net fe items iron-plate: q -> e
net gw items iron-gear-wheel: q -> e
"""


def build(text):
    """-> (flat, its placed layout as the router holds it)."""
    f = lang.parse(text, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    return flat, centres.enter(expand.expand_factory(flat, CAT)[0], CAT)


def routed(text, **kw):
    flat, lay = build(text)
    return flat, route.route_layout(flat, lay, CAT, **kw)


def from_file(name, **kw):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return routed(fh.read(), **kw)


def shared(r, net=None):
    return [ln for ln in r.lines if ln.startswith("shared")
            and (net is None or ln.split()[1] == f"{net}:")]


def carriers(r, net):
    return [e for e in r.layout.entities.values() if e.owner == f"~{net}"]


def wrong_picks(flat, layout):
    """[(hand, machine, items)]: every hand that would take off a belt an item its machine
    accepts and no net delivers there, by the lane trace of what the machines make and the
    chests hand out (``lanes.contents``), whatever any ``net=`` says."""
    g = connect.graph(list(layout.entities.values()), CAT)
    lg = lanes.build(g, CAT)
    makes = {k: [i for i in m.makes if not CAT.is_fluid(i)] for k, m in flat.machines.items()
             if m.makes and k in g.nodes}
    have = lanes.contents(lg, CAT, makes=makes)
    wants = {}
    for n in flat.nets.values():
        for k, i in n.consumers:
            wants.setdefault(k, set()).add(i)
    out = []
    for key, n in g.nodes.items():
        if n.kind != "inserter":
            continue
        pd = g.inserter_tiles(key)
        if pd is None:
            continue
        src, dst = g.at.get(tuple(pd[0])), g.at.get(tuple(pd[1]))
        if src is None or dst not in flat.machines or g.nodes[src].kind not in _BELTS:
            continue
        on = set(have.get((src, "L"), ())) | set(have.get((src, "R"), ()))
        m = flat.machines[dst]
        takes = CAT.hand_takes(m.prototype, m.takes)       # the game's (a furnace any ore)
        bad = {i for i in on if (takes is None or i in takes) and i not in wants.get(dst, ())}
        if bad:
            out.append((key, dst, sorted(bad)))
    return out


class Judged(unittest.TestCase):
    def assert_sound(self, flat, r):
        self.assertEqual(r.failed, {}, r.lines)
        self.assertEqual(fkp.invariants(centres.leave(r.layout, CAT), CAT, nets=flat.nets), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items() if x.status != "connected"},
                         {}, rep.lines())
        self.assertEqual([lk.text for lk in rep.leaks], [])
        self.assertEqual(wrong_picks(flat, r.layout), [])


class OctoberBarTest(Judged):
    def test_mall_shared_routes_nine_of_nine_on_shared_belts(self):
        # (5.2.1: the hands as carriers off: with them on, this design fails gear and is laid
        # again with carry=off, the same layout at twice the time)
        flat, r = from_file("mall-shared.fk", costs="carry=off")
        self.assert_sound(flat, r)
        self.assertEqual(len([ln for ln in r.lines if ln.startswith("routed")]), 9)
        # a net shares a corridor belt with another (which two is the search's choice: the
        # cheapest ride on the ground the nets before it left; iron and another while the
        # design asked its ends nothing, green on gear's belt at the machines' full speed)
        self.assertTrue([ln for ln in shared(r) if "'s belt" in ln], shared(r))
        self.assertTrue(r.rides, r.lines)
        # every host named is a net routed this build, and its belt names its rider by lane
        for net, hosts in r.rides.items():
            for h in hosts:
                self.assertIn(h, r.routed)
                self.assertTrue(any(net in fkp.net_names(e.attrs.get("net"))
                                    for e in carriers(r, h)), (net, h))

    def test_line11_routes_twelve_of_twelve_with_a_shared_line(self):
        # (5.2.1: the hands as carriers off: with them a carry hand is cheaper than the ride
        # this test is about)
        flat, r = from_file("line11.fk", costs="carry=off")
        self.assert_sound(flat, r)
        self.assertEqual(len([ln for ln in r.lines if ln.startswith("routed")]), 12)
        self.assertTrue(shared(r), r.lines)


class RideTest(Judged):
    def test_a_net_rides_the_free_lane_of_a_belt_that_passes_its_ends(self):
        flat, r = routed(RIDE.format(consumer=CABLE))
        self.assert_sound(flat, r)
        self.assertEqual(len(shared(r, "cu_")), 1, r.lines)
        self.assertIn("rides fe_'s belt", shared(r, "cu_")[0])
        self.assertEqual(r.rides, {"cu_": ["fe_"]})
        mine = carriers(r, "cu_")
        self.assertLess(len([e for e in mine if e.name == "transport-belt"]), 6, r.lines)
        # the host's belts say which lane is whose from where the rider comes on
        tags = {e.attrs["net"] for e in carriers(r, "fe_") if e.name == "transport-belt"}
        self.assertTrue(tags & {"fe_|cu_", "cu_|fe_"}, tags)
        # the iron hand at the belt's end stays the iron net's: it takes no copper into gears
        hands = [e for e in carriers(r, "fe_") if "inserter" in e.name]
        self.assertEqual({e.attrs["net"] for e in hands}, {"fe_"})

    def test_a_chest_that_would_take_the_hosts_item_refuses_the_ride(self):
        # the copper net's consumer is a chest: a hand from the iron belt into it would take
        # iron plates too, so no tile of that belt is a place to pick, and copper lays its own
        flat, r = routed(RIDE.format(consumer=CHEST))
        self.assert_sound(flat, r)
        self.assertEqual(shared(r), [], r.lines)
        self.assertEqual(r.rides, {})
        # a belt of its own the whole way from where its first hand drops to where its last
        # hand picks (since f652a77 the hands may be long ones, priced against short ones and
        # the belts: 8 belts and two long hands, where short hands took 12 belts)
        mine = carriers(r, "cu_")
        self.assertEqual({e.attrs["net"] for e in mine}, {"cu_"})
        belts = {(int(e.x), int(e.y)) for e in mine if e.name == "transport-belt"}
        g = connect.graph(list(r.layout.entities.values()), CAT)
        arms = [g.inserter_tiles(e.key) for e in mine if "inserter" in e.name]
        (a,) = {tuple(pd[1]) for pd in arms} & belts
        (b,) = {tuple(pd[0]) for pd in arms} & belts
        self.assertEqual(len(belts), abs(a[0] - b[0]) + abs(a[1] - b[1]) + 1, sorted(belts))
        self.assertGreater(len(belts), 2)               # a ride is two (the first test's)
        self.assertEqual({e.attrs["net"] for e in carriers(r, "fe_")}, {"fe_"})

    def test_a_hand_on_the_host_that_would_take_the_riders_item_refuses_the_ride(self):
        # the host belt ends at a circuit maker, which takes iron plates: iron on that belt
        # would end in a machine that is no consumer of the iron net
        flat, r = routed(POISON)
        self.assert_sound(flat, r)
        self.assertEqual(shared(r), [], r.lines)
        # (8 belts between two long hands, 12 between short ones; a ride is two)
        self.assertGreaterEqual(len([e for e in carriers(r, "fe_") if e.name == "transport-belt"]),
                                8)

    def test_the_host_view_says_why(self):
        # the same two refusals read off the hosts a search is handed, on the host's route alone
        for text, rider, word in ((RIDE.format(consumer=CHEST), "cu_", "no_pick"),
                                  (POISON, "fe_", "poison")):
            flat, lay = build(text)
            host = next(n for n in flat.nets if n != rider)
            r = route.route_layout(flat, lay, CAT, skip=[rider])
            js = route.jobs(flat, r.layout, CAT)
            world = unitroute.World(CAT, flat, js, lambda n: 1.0)
            w, h = r.layout.box[2] + 1, r.layout.box[3] + 1
            view = unitroute.HostView(world, list(r.layout.entities.values()),
                                      (0, 0, w + 2, h + 2), set(flat.nets))
            hosts = view(rider)
            belts = {(int(e.x), int(e.y)) for e in carriers(r, host)
                     if e.name == "transport-belt"}
            self.assertTrue(belts)
            if word == "poison":
                self.assertTrue(set(hosts.poison) & belts, (rider, hosts.poison))
            else:
                (machine, tiles), = hosts.no_pick.items()
                self.assertTrue(belts <= set(tiles), (machine, sorted(belts - set(tiles))))

    def test_share_off_lays_every_net_on_its_own_carriers(self):
        """SPEC H3: sharing turned off for the build (for one net or one module: untested)."""
        off = {"": NetSettings(share=Choice("off"))}
        flat, r = routed(RIDE.format(consumer=CABLE), net_settings=off)
        self.assert_sound(flat, r)
        self.assertEqual(shared(r), [])
        self.assertEqual(r.rides, {})
        self.assertEqual({e.attrs["net"] for e in carriers(r, "fe_")}, {"fe_"})
        self.assertGreaterEqual(len([e for e in carriers(r, "cu_") if e.name == "transport-belt"]),
                                8)
        flat, r = from_file("line11.fk", net_settings=off)
        self.assertEqual([ln for ln in shared(r) if "rides" in ln], [])
        # no belt of a plain net names a second net
        self.assertEqual({k: e.attrs.get("net") for k, e in r.layout.entities.items()
                          if k.startswith("~") and e.name in _BELTS
                          and "|" not in unitroute.route_net_of(k)
                          and len(fkp.net_names(e.attrs.get("net"))) > 1}, {})

    def test_a_ride_changes_neither_net_s_asks(self):
        """SPEC H1: copper rides iron's belt; the judge (``steps.judge`` on the ask table) owes
        each net what it owes them laid apart, and both meet their asks on the shared belt."""
        from fkcore import steps
        text = RIDE.format(consumer=CABLE)
        graded = {}
        for word, ladders in (("shared", None), ("apart", {"": NetSettings(share=Choice("off"))})):
            flat, r = routed(text, net_settings=ladders)
            j = steps.judge(flat, centres.leave(r.layout, CAT), CAT, steps.asks(flat, CAT))
            graded[word] = (bool(r.rides), {(x.net, x.connection, x.role): x.asked for x in j.rows},
                            [(x.net, x.connection) for x in j.rows if not x.met], j.verdict.complete)
        self.assertEqual(graded["shared"][0], True)
        self.assertEqual(graded["apart"][0], False)
        self.assertEqual(graded["shared"][1], graded["apart"][1])
        self.assertEqual(graded["shared"][2:], ([], True))

    def test_a_seeded_piece_on_a_shared_belt_stands_for_both(self):
        """SPEC H4: iron's belt seeded with one fast belt on the stretch copper rides: iron is
        laid through it, copper rides over it, and it stands where and as the seed put it
        (tagged with both nets), every ask met."""
        from fkcore import steps
        text = RIDE.format(consumer=CABLE)
        _flat, r = routed(text)
        b = r.layout.entities["~fe_/b10"]
        self.assertEqual(b.attrs["net"], "cu_|fe_")
        seed = centres.Entity(b.key, "fast-transport-belt", b.x, b.y, b.dir, {"net": "fe_"})
        flat, r = routed(text, seeds={"fe_": [seed]})
        self.assert_sound(flat, r)
        self.assertEqual((r.failed, r.rides), ({}, {"cu_": ["fe_"]}))
        e = r.layout.entities[b.key]
        self.assertEqual((e.name, e.x, e.y, e.dir, e.attrs["net"]),
                         ("fast-transport-belt", b.x, b.y, b.dir, "cu_|fe_"))
        self.assertTrue(steps.judge(flat, centres.leave(r.layout, CAT), CAT,
                                    steps.asks(flat, CAT)).verdict.complete)

    def test_sharing_off_for_a_net_a_module_or_a_build(self):
        """SPEC H3: ``Ladder.share`` off on a net (the rider's or the host's: neither rides nor
        is ridden), on a module (every net in it) or on the build lays the two nets on
        carriers of their own, where with sharing on copper rides iron's belt."""
        off = NetSettings(share=Choice("off"))
        text = RIDE.format(consumer=CABLE)
        _flat, r = routed(text)
        self.assertEqual(r.rides, {"cu_": ["fe_"]})
        for scope in ("cu_", "fe_", ""):
            with self.subTest(scope=scope or "the build"):
                flat, r = routed(text, net_settings={scope: off})
                self.assert_sound(flat, r)
                self.assertEqual((r.rides, shared(r), r.failed), ({}, [], {}))
        body = "\n".join("  " + ln for ln in text.strip().splitlines())
        mod = "module Mod {\n" + body + "\n}\nm = Mod @(0, 0)\n"
        _flat, r = routed(mod)
        self.assertEqual(r.rides, {"m/cu_": ["m/fe_"]})
        flat, r = routed(mod, net_settings={"m": off})
        self.assert_sound(flat, r)
        self.assertEqual((r.rides, shared(r), r.failed), ({}, [], {}))


# an iron-ore belt into a stone furnace; beside its start a chest of RIDER, and that item's
# consumer 14 tiles on (the review of 5.0, never-mix: a furnace takes any ore it smelts, plates
# into steel and any fuel, whatever its modelled recipe)
FURNACE = """
fe   = Chest<requester, item=iron-ore, rate=2/s> @(0, 5)
g    = Furnace<recipe=iron-plate> @(27, 5)
cu   = Chest<requester, item={rider}, rate=1/s> @(4, 3)
k    = {consumer}
net fe_: fe -> g
net cu_: cu -> k
"""
FURNACE_RIDERS = (("copper-ore", "Furnace<recipe=copper-plate> @(18, 2)"),
                  ("iron-plate", "Assembler<recipe=iron-gear-wheel> @(18, 1)"),
                  ("wood", "Assembler<recipe=wooden-chest> @(18, 1)"))


class FurnaceTest(Judged):
    def test_a_furnace_takes_what_the_game_lets_a_hand_put_in(self):
        takes = CAT.hand_takes("stone-furnace", {"iron-ore", "coal"})
        for item in ("iron-ore", "coal", "copper-ore", "stone", "iron-plate", "wood",
                     "copper-ore@rare"):
            self.assertIn(item, takes)
        self.assertNotIn("iron-gear-wheel", takes)
        # an electric furnace burns nothing; an assembler takes its recipe's
        self.assertNotIn("wood", CAT.hand_takes("electric-furnace", {"iron-ore"}))
        self.assertEqual(CAT.hand_takes("assembling-machine-1", {"iron-plate"}),
                         {"iron-plate"})
        self.assertIsNone(CAT.hand_takes("wooden-chest", None))

    def test_no_rider_passes_a_furnace_hand_with_an_item_it_would_take(self):
        for rider, consumer in FURNACE_RIDERS:
            with self.subTest(rider=rider):
                flat, r = routed(FURNACE.format(rider=rider, consumer=consumer))
                self.assert_sound(flat, r)
                self.assertEqual(r.rides, {}, r.lines)

    def test_the_leak_check_sees_a_furnace_hand_on_a_belt_of_two_nets(self):
        # route as the model alone would (the furnace takes its recipe's ore and fuel): the
        # rider rides past the iron furnace's hand; the check says SPILL
        model = Catalog.hand_takes
        Catalog.hand_takes = lambda self, name, takes: \
            None if takes is None else frozenset(takes)
        try:
            flat, r = routed(FURNACE.format(rider="copper-ore", consumer=FURNACE_RIDERS[0][1]))
        finally:
            Catalog.hand_takes = model
        self.assertEqual(r.rides, {"cu_": ["fe_"]}, r.lines)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertTrue(any("picks from" in lk.text for lk in rep.leaks),
                        [lk.text for lk in rep.leaks])
        self.assertTrue(wrong_picks(flat, r.layout))


# a circuit belt along y 7 and three small nets beside it that could each ride its free lane
# (the review of 5.0, never-mix, fuzz seed 41: a ride found on one ground was landed again from
# what the negotiation knew after another net had taken that lane, gears and wood on one lane)
RIDERS = """
h = Chest<requester, item=electronic-circuit, rate=1/s> @(0, 7)
hc = Assembler<recipe=constant-combinator> @(37, 7)
c0 = Chest<requester, item=iron-gear-wheel, rate=0.5/s> @(21, 9)
m0 = Assembler<recipe=burner-inserter> @(31, 10)
c1 = Chest<requester, item=wood, rate=0.5/s> @(15, 5)
m1 = Assembler<recipe=wooden-chest> @(31, 4)
c2 = Chest<requester, item=coal, rate=0.5/s> @(3, 5)
m2 = Assembler<recipe=grenade> @(22, 4)
net host: h -> hc
net r0: c0 -> m0
net r1: c1 -> m1
net r2: c2 -> m2
"""


def mixed_belt_lanes(flat, layout):
    """[(belt, lane, items)] every belt lane the lane trace puts two items on."""
    g = connect.graph(list(layout.entities.values()), CAT)
    makes = {k: [i for i in m.makes if not CAT.is_fluid(i)] for k, m in flat.machines.items()
             if m.makes and k in g.nodes}
    have = lanes.contents(lanes.build(g, CAT), CAT, makes=makes)
    return sorted((k, ln, sorted(v)) for (k, ln), v in have.items()
                  if len(v) > 1 and g.nodes[k].kind in _BELTS)


class TwoRidersTest(Judged):
    def test_two_riders_never_end_on_one_lane_of_a_host(self):
        flat, r = routed(RIDERS)
        self.assert_sound(flat, r)
        self.assertEqual(mixed_belt_lanes(flat, r.layout), [], (r.rides, r.lines))


class SharedHandTest(Judged):
    def test_two_nets_from_one_chest_into_one_assembler_are_one_inserter(self):
        flat, r = routed(ONE_HAND)
        self.assert_sound(flat, r)
        laid = [e for k, e in r.layout.entities.items() if k.startswith("~")]
        self.assertEqual([e.name for e in laid], ["fast-inserter"], r.lines)
        # which of the two lays the hand is the negotiation's choice; the hand is its own
        # carrier, tagged with it first and the rider after (the design's ``net=A+B``)
        (rider, (host,)), = r.rides.items()
        self.assertEqual({rider, host}, {"fe", "gw"})
        self.assertEqual(unitroute.route_net_of(
            next(k for k in r.layout.entities if k.startswith("~"))), host)
        self.assertEqual(laid[0].attrs["net"], f"{host}+{rider}")
        self.assertEqual(len(shared(r, rider)), 1, r.lines)
        self.assertIn("carries it too", shared(r, rider)[0])


class RecordTest(unittest.TestCase):
    def test_ride_tag_writes_the_rider_on_its_lane(self):
        self.assertEqual(unitroute.ride_tag("a", "b", False, True), "a|b")
        self.assertEqual(unitroute.ride_tag("a", "b", True, False), "b|a")
        self.assertEqual(unitroute.ride_tag("a|", "b", False, True), "a|b")
        self.assertEqual(unitroute.ride_tag("a|b", "b", False, True), "a|b")
        self.assertEqual(unitroute.ride_tag("a|b", "c", False, True), "a|b+c")

    def test_a_host_laid_again_marks_its_riders_stale(self):
        """SPEC H2: a rider records its host; the host laid again makes the rider stale."""
        state = unitroute.UnitState(CAT)
        belt = centres.Entity("~a/b0", "transport-belt", 2.5, 2.5, 4, {"net": "a"})
        state.land("a", [belt], "")
        ride = unitroute.Ride([((2, 2), (False, True))], key_at={(2, 2): "~a/b0"})
        self.assertEqual(ride.hosts, {"a"})
        mine = centres.Entity("~b/b0", "transport-belt", 2.5, 1.5, 8, {"net": "b"})
        state.land("b", [mine], "", ride)
        self.assertEqual(state.riders_of("a"), ["b"])
        self.assertEqual(state.stale(), [])
        # the rider's belt points into the host on purpose: no clash between the two
        self.assertEqual(unitroute.clashes(state, lambda n: ())[0], set())
        state.land("a", [belt], "")                 # laid again, even the same way
        self.assertEqual(state.stale(), ["b"])
        state.lift("b")
        self.assertEqual(state.stale(), [])

    def test_the_net_file_keeps_what_it_rides(self):
        from fkcore import design
        text = design.net_text("f", "b", "routed", rides=["a10", "a2"])
        self.assertIn("# rides: a2,a10\n", text)
        import tempfile
        with tempfile.TemporaryDirectory() as out:
            design.write_net(out, "f", "a2", "routed")
            design.write_net(out, "f", "b", "routed", rides=["a2"])
            self.assertEqual(design.read_net(design.net_path(out, "f", "b"))["rides"], ["a2"])
            self.assertEqual(design.read_net(design.net_path(out, "f", "a2"))["rides"], [])
            self.assertTrue(any("rides: a2" in ln for ln in design.status_lines(out, "f", "b")))
            self.assertTrue(any("ridden by: b" in ln
                                for ln in design.status_lines(out, "f", "a2")))


class BuildTest(unittest.TestCase):
    """The record through ``fk build``: the rider's net file says what it rides, a build that
    keeps both keeps that, and a build that lays the host again lays the rider again."""

    def setUp(self):
        import shutil
        import tempfile
        game = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "games", "redgreen")
        self.dir = tempfile.mkdtemp(prefix="fkhosts-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        for name in ("nauvis.surface", "nauvis.build.fkb"):
            shutil.copy(os.path.join(game, name), self.dir)
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(RIDE.format(consumer=CABLE))
        self.script = os.path.join(self.dir, "nauvis.build.fkb")
        self.out = os.path.join(self.dir, "out")

    def build(self, again=None, to="route"):
        from fkcore import script as scriptmod
        with open(self.script, encoding="utf-8") as fh:
            text = fh.read()
        text = "\n".join(ln.split(" --again ")[0] + (f" --again {again}" if again else "")
                         if ln.startswith("route ") else ln for ln in text.splitlines()) + "\n"
        with open(self.script, "w", encoding="utf-8") as fh:
            fh.write(text)
        scriptmod.run_fkb(self.script, cat=CAT, echo=lambda _line: None, to=to, resume=False)
        with open(os.path.join(self.out, f"{to}.txt"), encoding="utf-8") as fh:
            return fh.read()

    def recs(self):
        from fkcore import design
        return {n: (r["status"], r["rides"])
                for n, r in design.read_all(self.out, "main").items()}

    def test_the_rider_follows_its_host(self):
        """SPEC H2: the rider's net file records its host (``rides``), and a build that lays
        the host again lays the rider again (judged and routed anew), while one that lays the
        rider alone keeps the host."""
        from fkcore import design
        said = self.build()
        self.assertIn("shared    cu_: rides fe_'s belt", said)
        self.assertEqual(self.recs(), {"cu_": ("routed", ["fe_"]), "fe_": ("routed", [])})
        # nothing changed: both stand, and the file still says what rides what
        self.build()
        self.assertEqual(self.recs(), {"cu_": ("kept", ["fe_"]), "fe_": ("kept", [])})
        self.assertTrue(any("rides: fe_" in ln
                            for ln in design.status_lines(self.out, "main", "cu_")))
        self.assertTrue(any("ridden by: cu_" in ln
                            for ln in design.status_lines(self.out, "main", "fe_")))
        # the host is laid again: so is its rider
        said = self.build(again="fe_")
        self.assertIn("cu_: routed again: its host fe_ is laid again", said)
        self.assertEqual(self.recs(), {"cu_": ("routed", ["fe_"]), "fe_": ("routed", [])})
        # the rider alone is laid again: the host stands, and carries it as before
        said = self.build(again="cu_")
        self.assertEqual(self.recs(), {"cu_": ("routed", ["fe_"]), "fe_": ("kept", [])})
        checks = self.build(again="cu_", to="report_checks")
        self.assertIn("2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL", checks)

    def test_a_host_laid_again_in_the_route_step_takes_its_rider(self):
        """Review (never-mix[2], empirical[0]): the host is pinned when the route step starts and
        found stale inside it (a new consumer its growth can't join without a SPILL): it is laid
        again, on other tiles. Its rider was reported ``kept`` with ``0 failed`` while its belt
        pointed into bare ground and its hand picked from an empty tile.

        Test round 1 (12-07): the copper chest stands by the iron belt's first tiles, so copper
        boards where iron does and no branch point of the host is free of its rider. With the
        chest at 4,3 (the class's RIDE) the growth branches the host off upstream of where copper
        boards since 12b8eb9 (``test_a_host_grown_ahead_of_its_rider_keeps_it``)."""
        text = RIDE.format(consumer=CABLE).replace("@(4, 3)", "@(1, 3)")
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(text)
        said = self.build()
        self.assertIn("shared    cu_: rides fe_'s belt", said)
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(text.replace(
                "net fe_: fe -> g", "box  = Chest<provider> @(12, 7)\nnet fe_: fe -> g, box"))
        checks = self.build(to="report_checks")       # one build: a third would mend it
        with open(os.path.join(self.out, "route.txt"), encoding="utf-8") as fh:
            said = fh.read()
        self.assertIn("stale     fe_: routed again", said)
        self.assertNotIn("kept      cu_", said)
        self.assertIn("0 failed", said.splitlines()[1])
        self.assertIn("2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL", checks)

    def test_a_host_grown_ahead_of_its_rider_keeps_it(self):
        """PLAN-ROUTER step 3 (what stands is a host; a new end grows from the standing route):
        the new box branches off the iron belt upstream of where copper boards, so the host is
        patched, not laid again, and its rider stands as it was, with nothing mixed."""
        said = self.build()
        self.assertIn("shared    cu_: rides fe_'s belt", said)
        with open(os.path.join(self.dir, "main.fk"), "w", encoding="utf-8") as fh:
            fh.write(RIDE.format(consumer=CABLE).replace(
                "net fe_: fe -> g", "box  = Chest<provider> @(12, 7)\nnet fe_: fe -> g, box"))
        checks = self.build(to="report_checks")
        with open(os.path.join(self.out, "route.txt"), encoding="utf-8") as fh:
            said = fh.read()
        self.assertRegex(said, r"patched\s+fe_: 1 -> 2, box\.in1: a splitter in place of ~fe_/b")
        self.assertIn("kept      cu_", said)
        self.assertIn("0 failed", said.splitlines()[1])
        self.assertIn("2 nets: 2 connected, 0 open, 0 unrouted; 0 SPILL", checks)
        self.assertEqual(self.recs(), {"cu_": ("kept", ["fe_"]), "fe_": ("patched", [])})


if __name__ == "__main__":
    unittest.main()
