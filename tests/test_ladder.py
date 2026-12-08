"""The finish, W13 and W14: the ladder's climb (``fkcore.ladder.climb``, ``route``'s
``climb_unit``), its width and tier rungs among them.

The climb's own rules on made-up judges (which rung is next under a ladder, a try kept only
where the judge's rate rises and no other net falls, what a stop says), then one test a mode on
routed layouts: off stops the rung, a fixed value is honoured, accept turns router into
accepted, and a weight of 10 on the far row lays no long hand where a short set fits."""
import unittest
from unittest import mock

from fkcore import avail, connect, expand, flowcut, handopts, ladder, lang, route
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate
from fkcore.ladder import Choice, Ladder

CAT = Catalog.load()


class _Judge:
    """A judge with the rates a test gives it: {(net, item): (asked, got, by)}."""

    def __init__(self, rates):
        self.asks = {k: v[0] for k, v in rates.items()}
        self.got = {k: v[1] for k, v in rates.items()}
        self.ports = {}
        self.shorts = [flowcut.Short(n, i, a, g, "router", by, row={})
                       for (n, i), (a, g, by) in rates.items() if flowcut.is_short(a, g)]

    def roots(self):
        return list(self.shorts)


def el(kind, key="~a/x0", lane=""):
    return flowcut.CutEl((key, lane), kind, (3, 4), 5.0, 2.5, "at capacity")


def climb(states, kind, lad=None, moves=None, effort=3, frozen=None):
    """Climb over ``states``: a list of rate tables, the judge reading the one at ``at[0]``;
    ``moves``: {rung: [(what, step)]}, a try moving ``at`` by ``step`` (0: it lays nothing).
    -> (shorts, kept, the rungs asked, log)."""
    at, asked, log = [0], [], []
    lad = lad or Ladder()

    def acts(_j, _s, _el, rung):
        asked.append(rung)
        out = []
        for what, step in (moves or {}).get(rung, ()):
            def do(step=step):
                if not step:
                    return "nothing to lay"
                at[0] += step
                return lambda: at.__setitem__(0, at[0] - step)
            out.append(ladder.Try("a", what, do))
        return out or "nothing there"

    _j, shorts, kept = ladder.climb(lambda: _Judge(states[at[0]]), acts, lambda _n: lad, effort,
                                    None, log, cut=lambda _j, _n, _i: [el(kind)],
                                    would=lad.would, frozen=frozen)
    return shorts, kept, asked, log


#: rungs 2 to 4 turned on (Rory 12-07: only rung 1 climbs by default); width and tier stay off
ON = Ladder(lanes=Choice("auto"), branch=Choice("auto"), ground=Choice("auto"))
#: the same, and an off rung's row says what the rung would buy (``would``)
WOULD = Ladder(lanes=Choice("auto"), branch=Choice("auto"), ground=Choice("auto"), would=True)


SHORT = {("a", "x"): (5.0, 2.5, "hand"), ("b", "y"): (1.0, 1.0, "")}
MET = {("a", "x"): (5.0, 5.0, ""), ("b", "y"): (1.0, 1.0, "")}
ROBBED = {("a", "x"): (5.0, 5.0, ""), ("b", "y"): (1.0, 0.4, "lane")}
SAME = dict(SHORT)


class RungsTest(unittest.TestCase):
    def test_only_rung_one_climbs_by_default(self):
        # Rory 12-07 ("concessions to finish sooner"): rungs 2 to 6 are the designer's to turn on
        lad = Ladder()
        self.assertEqual(ladder.next_rung("hand", lad), (1, "go"))
        self.assertEqual(ladder.next_rung("hand", lad, {1}), (3, "off"))
        for kind, rung in (("lane", 2), ("splitter", 3), ("belt", 5)):
            self.assertEqual(ladder.next_rung(kind, lad), (rung, "off"))
        # the ground rung's default negotiates as the nets are laid, and is no climb
        self.assertEqual(lad.ground.mode, ladder.NEGOTIATE)
        self.assertEqual(ladder.next_rung("hand", Ladder(branch=Choice("auto")), {1, 3}),
                         (4, "off"))
        self.assertEqual(ladder.next_rung("hand", Ladder(ground=Choice("auto")), {1, 3}),
                         (4, "go"))
        self.assertFalse(lad.would)

    def test_the_rungs_of_an_element_lowest_first(self):
        lad = ON
        self.assertEqual(ladder.next_rung("hand", lad), (1, "go"))
        self.assertEqual(ladder.next_rung("hand", lad, {1}), (3, "go"))
        self.assertEqual(ladder.next_rung("hand", lad, {1, 3}), (4, "go"))
        self.assertEqual(ladder.next_rung("hand", lad, {1, 3, 4}), (None, "none"))
        self.assertEqual(ladder.next_rung("lane", lad), (2, "go"))
        # width and tier are off unless the designer turns them on: the row says what the
        # next rung would be
        self.assertEqual(ladder.next_rung("lane", lad, {2, 3}), (5, "off"))
        self.assertEqual(ladder.next_rung("belt", lad), (5, "off"))
        # the finish, W14: every rung has a move
        on = Ladder(width=Choice("auto"))
        self.assertEqual(ladder.next_rung("belt", on), (5, "go"))
        self.assertEqual(ladder.next_rung("belt", on, {5}), (6, "off"))
        self.assertEqual(ladder.next_rung("belt", Ladder(tier=Choice("red"))), (6, "go"))
        self.assertEqual(ladder.BUILT, 6)

    def test_a_setting_decides_its_rung(self):
        self.assertEqual(ladder.next_rung("lane", Ladder(branch=Choice("auto"))), (3, "go"))
        self.assertEqual(ladder.next_rung("lane", Ladder(lanes=Choice(accept=True))),
                         (2, "accept"))
        fixed = Ladder(hands=handopts.Settings(count=Choice(4)))
        self.assertEqual(ladder.next_rung("hand", fixed), (1, "fixed"))
        none = Ladder(hands=handopts.Settings(count=Choice("off")), branch=Choice("off"),
                      ground=Choice("off"))
        self.assertEqual(ladder.next_rung("hand", none), (1, "off"))


class ClimbTest(unittest.TestCase):
    def test_a_try_that_raises_the_rate_is_kept(self):
        shorts, kept, asked, log = climb([SHORT, MET], "hand", moves={1: [("two more hands", 1)]})
        self.assertEqual(shorts, [])
        self.assertEqual(kept, [("a", 1, "two more hands")])
        self.assertEqual(asked, [1])
        self.assertIn("kept (2.50 -> 5.00/s)", log[0])

    def test_a_try_that_takes_another_net_below_its_ask_is_undone(self):
        shorts, kept, asked, _log = climb([SHORT, ROBBED], "hand", ON,
                                          moves={1: [("two more hands", 1)]})
        self.assertEqual(kept, [])
        self.assertEqual(asked, [1, 3, 4])            # the rungs after it are asked in turn
        (s,) = shorts                                # and the unit stands as it was judged
        self.assertEqual((s.net, s.got, s.reason, s.rung), ("a", 2.5, "router", 4))
        self.assertIn("rung 1: two more hands: b fell below its ask (1.00 -> 0.40 of 1.00/s)",
                      s.why)
        self.assertIn("hand ~a/x0 @(3,4)", s.why)
        self.assertEqual(s.at, (3, 4))
        self.assertTrue(s.stop.startswith("router: gave up at rung 4: "))

    def test_a_try_that_does_not_raise_the_rate_is_undone(self):
        shorts, kept, _asked, _log = climb([SHORT, SAME], "lane", WOULD,
                                           moves={2: [("spread", 1)]})
        self.assertEqual(kept, [])
        self.assertIn("rung 2: spread: the judge's rate did not rise (2.50 -> 2.50/s)",
                      shorts[0].why)
        # past rungs 2 and 3 a lane's next rung is a second belt, off by default; here neither
        # it nor tier has a move (the review's ladder-judge[3]): turning them on buys nothing,
        # so the row stays the router's and says what was asked
        self.assertEqual((shorts[0].reason, shorts[0].rung), ("router", 5))
        self.assertIsNone(shorts[0].would)
        self.assertIn("no rung left would raise it (rung 5 (width) is off", shorts[0].why)
        # without the request no off rung is laid: the row is the designer's and says which
        shorts, _kept, asked, _log = climb([SHORT, SAME], "lane", ON,
                                           moves={2: [("spread", 1)]})
        self.assertEqual(asked, [2, 3])
        self.assertEqual((shorts[0].reason, shorts[0].rung), ("design", 5))

    def test_off_rungs_that_lay_nothing_or_do_not_help_leave_the_row_the_routers(self):
        # the review's ladder-judge[3]: every off rung left dry-run and none raised the rate
        none = climb([SHORT, SAME], "belt", WOULD, moves={5: [("a second belt", 0)],
                                                          6: [("a faster belt", 1)]})[0]
        self.assertEqual((none[0].reason, none[0].rung), ("router", 5))
        self.assertTrue(none[0].stop.startswith("router: gave up at rung 5: "), none[0].stop)
        self.assertIn("rung 5 (width) is off: it lays nothing (nothing to lay)", none[0].why)
        self.assertIn("tier fits and would not help", none[0].why)
        # one off rung that would raise it: the designer's
        part = {("a", "x"): (5.0, 4.0, "lane"), ("b", "y"): (1.0, 1.0, "")}
        some = climb([SHORT, SAME, part], "belt", WOULD, moves={5: [("a second belt", 1)],
                                                         6: [("a faster belt", 2)]})[0]
        self.assertEqual(some[0].reason, "design")
        # the dry budget ran out before every off rung was asked: the designer's, untried
        short = climb([SHORT, SAME], "belt", WOULD, effort=1, moves={5: [("a second belt", 1)],
                                                             6: [("a faster belt", 1)]})[0]
        self.assertEqual(short[0].reason, "design")

    def test_effort_bounds_the_tries_that_lay_something(self):
        shorts, _kept, _asked, _log = climb([SHORT, SAME, SAME], "hand", ON, effort=1,
                                            moves={1: [("one", 1)], 3: [("two", 1)]})
        self.assertIn("the unit's 1 climbs are used", shorts[0].why)
        _shorts, _kept, asked, _log = climb([SHORT], "hand", effort=0, moves={1: [("one", 1)]})
        self.assertEqual(asked, [])

    def test_off_stops_the_rung(self):
        lad = Ladder(lanes=Choice("off"), branch=Choice("off"), would=True)
        shorts, _kept, asked, _log = climb([SHORT, MET], "lane", lad, {2: [("spread", 1)]})
        # no rung is tried for keeps (the lanes try would have met it); width and tier, off
        # too, are asked what they would do (on request: ``would``)
        self.assertEqual(asked, [5, 6])
        self.assertEqual((shorts[0].reason, shorts[0].rung), ("design", 2))
        self.assertTrue(shorts[0].would.startswith("rung 2 (lanes) is off; "), shorts[0].would)
        self.assertIn("; rung 5 (width) is off: it has no move here (nothing there)",
                      shorts[0].would)

    def test_an_off_rung_reads_design_and_names_what_binds(self):
        # Rory 12-07: the default ladder climbs rung 1 only; a lane full is the lanes rung's,
        # off: nothing is tried or dry-run, and the line names the rung and the element
        shorts, kept, asked, _log = climb([SHORT, MET], "lane", None,
                                          {2: [("spread", 1)], 5: [("a second belt", 1)]})
        self.assertEqual((kept, asked), ([], []))
        (s,) = shorts
        self.assertEqual((s.reason, s.rung, s.would), ("design", 2, "rung 2 (lanes) is off"))
        self.assertEqual(s.stop, "design: rung 2 (lanes) is off: lane ~a/x0 @(3,4)")
        for kind, words in (("belt", "design: rung 5 (width) is off: belt ~a/x0 @(3,4)"),
                            ("splitter", "design: rung 3 (branch) is off: splitter ~a/x0 @(3,4)")):
            (s,) = climb([SHORT, MET], kind, None, {5: [("a second belt", 1)]})[0]
            self.assertEqual(s.stop, words)
        # a hand: rung 1 is tried; where it fails the next rung (branch) is off
        (s,) = climb([SHORT, SAME], "hand", None, {1: [("more hands", 1)]})[0]
        self.assertTrue(s.stop.startswith("design: rung 3 (branch) is off: hand ~a/x0 @(3,4): "
                                          "rung 1: more hands: the judge's rate did not rise"),
                        s.stop)

    def test_a_frozen_net_is_not_climbed_and_says_why(self):
        # a net that rides or is ridden, or one kept as laid: nothing tried, the line says so
        why = "a rides b's belt: a net that rides another net's belt is not climbed"
        (s,), kept, asked, _log = climb([SHORT, MET], "hand", ON, {1: [("more hands", 1)]},
                                        frozen=lambda _s, _el: ("router", why))
        self.assertEqual((kept, asked), ([], []))
        self.assertEqual((s.reason, s.rung), ("router", None))
        self.assertEqual(s.stop, f"router: hand ~a/x0 @(3,4): {why}")

    def test_an_off_width_rung_says_what_it_would_do_and_lays_nothing(self):
        # the try is laid, judged and undone: the unit stands as it was, the row is the
        # designer's, and it says the setting would meet the ask
        shorts, kept, asked, _log = climb([SHORT, SAME, MET], "lane", WOULD,
                                          moves={5: [("a second belt", 2)]})
        self.assertEqual((kept, asked), ([], [2, 3, 5]))
        (s,) = shorts
        self.assertEqual((s.got, s.reason, s.rung), (2.5, "design", 5))
        self.assertEqual(s.would, "rung 5 (width) is off: width fits and would meet it "
                         "(2.50 -> 5.00/s)")
        self.assertTrue(s.stop.startswith("design: rung 5 (width) is off: width fits"), s.stop)

    def test_an_off_rung_that_would_not_meet_it_says_what_it_would_carry(self):
        part = {("a", "x"): (5.0, 4.0, "lane"), ("b", "y"): (1.0, 1.0, "")}
        shorts, kept, asked, _log = climb([SHORT, part, ROBBED], "belt", WOULD,
                                          moves={5: [("a second belt", 1)],
                                                 6: [("a faster belt", 2)]})
        self.assertEqual((kept, asked), ([], [5, 6]))
        self.assertIn("width fits and would carry 4.00 of 5.00/s", shorts[0].would)
        self.assertIn("; rung 6 (tier) is off: tier fits and would not help (b fell below its ask",
                      shorts[0].would)

    def test_what_an_off_rung_would_do_is_asked_as_often_as_the_unit_has_climbs(self):
        shorts, _kept, asked, _log = climb([SHORT, SAME], "belt", WOULD, effort=1,
                                           moves={5: [("a second belt", 1)],
                                                  6: [("a faster belt", 1)]})
        self.assertEqual(asked, [5])
        self.assertNotIn("(tier) is off", shorts[0].would)

    def test_a_fixed_hand_count_is_honoured(self):
        lad = Ladder(hands=handopts.Settings(count=Choice(2)))
        shorts, _kept, asked, _log = climb([SHORT, MET], "hand", lad, {1: [("more hands", 1)]})
        self.assertEqual(asked, [])                  # no hand is added to the designer's count
        self.assertEqual((shorts[0].reason, shorts[0].rung), ("design", 1))
        self.assertEqual(shorts[0].would, "rung 1 (hands): the hand count is fixed at 2 (more "
                         "hands at the hold is the next rung)")

    def test_accept_turns_router_into_accepted(self):
        lad = Ladder(branch=Choice(accept=True))
        shorts, _kept, asked, _log = climb([SHORT, SAME], "hand", lad, {1: [("more hands", 1)]})
        self.assertEqual(asked, [1])                 # the rung below it is tried first
        self.assertEqual((shorts[0].reason, shorts[0].rung), ("accepted", 3))
        self.assertTrue(shorts[0].stop.startswith("accepted at rung 3: "), shorts[0].stop)
        row = shorts[0].stopped()
        self.assertEqual(row["ladder"]["reason"], "accepted")


# -- on routed layouts ---------------------------------------------------------------------------
#: ten producers at 2/s to ten consumers on one net: 20/s, more than one belt carries (the
#: bench's ``hourglass``): the lane that is full is the router's, and no rung under the width
#: rung widens it
GLASS = "".join(f"p{i} = Chest<requester, item=iron-plate, rate=2/s> @(0, {2 * i})\n"
                f"c{i} = Chest<provider, rate=2/s> @(20, {2 * i})\n" for i in range(10)) \
    + "net plates: " + ", ".join(f"p{i}" for i in range(10)) + " -> " \
    + ", ".join(f"c{i}" for i in range(10)) + "\n"
#: the 11-23 landfill assembler (tests/test_hand_options.py): stone at 9.4/s into a 3x3 machine
_STONE = """
q = Chest<requester, item=stone, rate=STONE> @(2, 11)
a = Assembler<recipe=landfill> @(14, 10)
b = Chest<provider, rate=RATE> @(27, 11)
net st: q -> a
net lf: a -> b
"""


def stone(rate):
    """The landfill assembler asked for ``rate`` landfill a second, 50 stone each: the stone
    chest supplies that much (the ask table asks a machine at full speed, 50 stone/s, capped
    by what its net's drivers supply: SPEC A2, P1)."""
    return _STONE.replace("STONE", f"{50 * float(rate):g}").replace("RATE", str(rate))


STONE = stone("0.188")


def routed(src, lad=None, **kw):
    f = lang.parse(src, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    if lad is not None:
        kw["ladders"] = {"": lad}
    return flat, route.route_layout(flat, lay, CAT, **kw)


def carriers(r):
    return sorted((e.name, e.x, e.y, e.dir, str(e.attrs.get("config", "")))
                  for e in r.layout.entities.values() if e.key.startswith("~"))


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail.install(None)
        self.addCleanup(setattr, avail, "_snapshot", saved)


class ModesTest(_Fresh):
    BOX = (-8, -8, 29, 28)

    def root(self, r):
        (s,) = [s for s in r.shorts if not s.follows and not s.via]
        return s

    def test_the_default_ladder_stops_at_the_lanes_rung_and_says_so(self):
        # Rory 12-07: rung 1 only by default. The full lane is the lanes rung's, off: the row
        # is the designer's, names the lane that binds, and nothing is laid, judged or dry-run
        flat, r = routed(GLASS, bounds=self.BOX)
        s = self.root(r)
        self.assertEqual((s.net, s.reason, s.rung, s.would),
                         ("plates", "design", 2, "rung 2 (lanes) is off"))
        self.assertNotIn("fits", s.stop)             # no "width 4 would meet it" unasked
        _f, r0 = routed(GLASS, Ladder(effort=0), bounds=self.BOX)
        self.assertEqual(carriers(r), carriers(r0))  # and nothing of it stands
        self.assertFalse([l for l in r.lines if l.startswith("MAXFLOW")])
        self.assertFalse([c for c in r.climbs if "kept" in c or "rung 2:" in c])
        self.assertIsNotNone(s.at)
        line = next(l for l in r.lines if l.startswith("short "))
        self.assertIn("plates:iron-plate", line)
        self.assertRegex(line, r"; ladder: design: rung 2 \(lanes\) is off: lane ~plates/b\d+\.[LR] ")
        # the bench's and the tally's rows take the router's reason
        rows = flowcut.laddered(flowcut.analyse(flat, r.layout, CAT, bounds=self.BOX), r.shorts)
        (row,) = [x for x in rows if not flowcut.follows(x)]
        self.assertEqual((row["verdict"], flowcut.reason_of(row)), ("router", "design"))

    def test_on_request_the_row_says_what_width_would_do(self):
        flat, r = routed(GLASS, Ladder(lanes=Choice("auto"), branch=Choice("auto"),
                                       ground=Choice("auto"), would=True), bounds=self.BOX)
        s = self.root(r)
        self.assertEqual((s.net, s.reason, s.rung), ("plates", "design", 5))
        # the width rung was tried, judged and undone: the line says what it would do
        self.assertIn("rung 5 (width) is off: width 4 fits and would meet it (13.50 -> "
                      "20.00/s)", s.would)
        _f, r0 = routed(GLASS, Ladder(effort=0), bounds=self.BOX)
        self.assertEqual(carriers(r), carriers(r0))  # and nothing of it stands
        self.assertFalse([l for l in r.lines if l.startswith("MAXFLOW")])
        self.assertIn("rung 2: ", s.why)             # the rungs under it were asked
        self.assertIsNotNone(s.at)
        line = next(l for l in r.lines if l.startswith("short "))
        self.assertIn("plates:iron-plate", line)
        self.assertIn("; ladder: design: rung 5 (width) is off: width 4 fits", line)
        # the bench's and the tally's rows take the router's reason
        rows = flowcut.laddered(flowcut.analyse(flat, r.layout, CAT, bounds=self.BOX), r.shorts)
        (row,) = [x for x in rows if not flowcut.follows(x)]
        self.assertEqual((row["verdict"], flowcut.reason_of(row)), ("router", "design"))
        h = flowcut.headline([rows])
        self.assertEqual((h["design"], h["router"], h["accepted"]), (1, 0, 0))

    def test_off_stops_the_rung(self):
        _flat, r = routed(GLASS, Ladder(lanes=Choice("off"), branch=Choice("off")),
                          bounds=self.BOX)
        s = self.root(r)
        self.assertEqual((s.reason, s.rung), ("design", 2))
        self.assertIn("rung 2 (lanes) is off", s.would)
        self.assertNotIn("rung 2: ", s.why or "")    # nothing was laid again

    def test_accept_turns_router_into_accepted(self):
        flat, r = routed(GLASS, Ladder(lanes=Choice(accept=True)), bounds=self.BOX)
        s = self.root(r)
        self.assertEqual((s.reason, s.rung), ("accepted", 2))
        rows = flowcut.laddered(flowcut.analyse(flat, r.layout, CAT, bounds=self.BOX), r.shorts)
        h = flowcut.headline([rows])
        self.assertEqual((h["design"], h["router"], h["accepted"]), (0, 0, 1))
        self.assertIn("accepted: 1", flowcut.headline_text(h))
        # the join of W13 and W15: the net file's `accepted` line is Routed.accepted's
        self.assertEqual(list(r.accepted), [s.net])
        self.assertIn("accepted at rung 2", r.accepted[s.net])

    def test_width_on_lays_a_second_belt_where_one_is_full(self):
        # the finish, W14: runs added by the lane search from the source side of the lane
        # that binds to its sink side; kept, for the unit judge's rate rises to the ask
        flat, r = routed(GLASS, Ladder(width=Choice("auto")), bounds=self.BOX)
        self.assertEqual((r.failed, r.shorts, r.maxflow), ({}, [], {}))
        (kept,) = [c for c in r.climbs if "kept" in c]
        self.assertIn("plates:iron-plate rung 5: a second belt", kept)
        self.assertIn("kept (13.50 -> 20.00/s)", kept)
        line = next(l for l in r.lines if l.startswith("routed") and " plates: " in l)
        self.assertRegex(line, r"; ladder: \d+ runs? added, max-flow 13\.5 -> 20\.0 of 20\.0/s, "
                         r"by the game's rules 13\.5 -> 20\.0; ladder rung 5: a second belt")
        self.assertIn("MAXFLOW   plates: 20.0 of 20.0/s", "\n".join(r.lines))
        # a run comes first out of the splitter it leaves by
        mine = [e for e in r.layout.entities.values() if e.owner == "~plates"]
        self.assertTrue([e for e in mine if e.name == "splitter"
                         and "output_priority" in (e.attrs.get("config") or "")])
        self.assertEqual(len({e.key for e in mine}), len(mine))
        self.assertEqual(flowcut.analyse(flat, r.layout, CAT, bounds=self.BOX), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})
        self.assertEqual(rep.leaks, [])
        _f, again = routed(GLASS, Ladder(width=Choice("auto")), bounds=self.BOX)
        self.assertEqual(carriers(r), carriers(again))        # the same every run

    def test_a_fixed_width_is_the_most_belts_the_net_gets(self):
        _flat, r = routed(GLASS, Ladder(lanes=Choice("auto"), branch=Choice("auto"),
                                        width=Choice(1), would=True), bounds=self.BOX)
        s = self.root(r)
        self.assertEqual((s.reason, s.rung), ("design", 6))
        self.assertIn("rung 5: a second belt", s.why)
        self.assertIn("the width allowed is reached (1 belt across)", s.why)
        self.assertIn("rung 6 (tier) is off: tier red fits and would meet it", s.would)
        self.assertFalse([e for e in r.layout.entities.values() if e.name == "splitter"])

    def test_tier_on_lays_a_faster_belt_where_the_design_asks_more_than_yellow_carries(self):
        flat, r = routed(GLASS, Ladder(tier=Choice("auto")), bounds=self.BOX)
        self.assertEqual((r.failed, r.shorts), ({}, []))
        names = [e.name for e in r.layout.entities.values() if e.owner == "~plates"]
        self.assertIn("fast-transport-belt", names)          # the slowest tier that carries it
        self.assertNotIn("express-transport-belt", names)
        self.assertIn("transport-belt", names)               # and only where it is asked
        line = next(l for l in r.lines if l.startswith("routed") and " plates: " in l)
        self.assertRegex(line, r"; ladder: tier red on \d+ carriers; ladder rung 6: a faster tier")
        self.assertEqual(flowcut.analyse(flat, r.layout, CAT, bounds=self.BOX), [])

    def test_a_fixed_count_lays_that_many_hands_an_end(self):
        # the review's ladder-judge[4]: chest to chest, 2.50/s a hand. A count no minimal set
        # has laid one hand an end (2.50/s) and called it the designer's
        src = ("q = Chest<requester, item=stone, rate=RATE/s> @(2, 11)\n"
               "b = Chest<provider, rate=RATE/s> @(27, 11)\nnet st: q -> b\n")
        for rate, count, hands, got in ((9, 2, 2, 5.0), (9, 3, 3, 7.5), (5, 3, 3, 5.0)):
            lad = Ladder(hands=handopts.Settings(far=Choice("last"), count=Choice(count)))
            flat, r = routed(src.replace("RATE", str(rate)), lad)
            ends = [e.x < 14 for e in r.layout.entities.values() if "inserter" in e.name]
            self.assertEqual((ends.count(True), ends.count(False)), (hands, hands),
                             (rate, count))
            j = flowcut.judge_unit(flat, r.layout, CAT, None, None)
            self.assertAlmostEqual(j.got[("st", "stone")], got, places=2)
            if got < rate:                       # short with the designer's N hands standing
                (s,) = [s for s in r.shorts if not s.follows and not s.via]
                self.assertEqual((s.reason, s.rung), ("design", 1))
            else:
                self.assertEqual(r.shorts, [])

    def test_effort_zero_climbs_nothing(self):
        _flat, r = routed(GLASS, Ladder(effort=0), bounds=self.BOX)
        self.assertEqual((r.shorts, r.climbs), ([], []))
        self.assertFalse([l for l in r.lines if l.startswith("short ")])

    def test_a_weight_of_ten_on_far_lays_no_long_hand_where_a_short_set_fits(self):
        # 9.4/s is eleven plain inserters on the machine's near tiles: with the far row ten
        # times its price the set laid is that one, and no climb adds a long hand to it
        far = handopts.Settings(far=Choice("auto", weight=10.0))
        _flat, r = routed(STONE, Ladder(hands=far), hand="inserter")
        self.assertEqual(r.failed, {})
        at_m = [e.name for e in r.layout.entities.values()
                if e.owner == "~st" and "inserter" in e.name
                and max(abs(e.x - 14.5), abs(e.y - 10.5)) <= 3.5 and e.x > 8]
        self.assertEqual(set(at_m), {"inserter"}, at_m)
        self.assertEqual(len(at_m), 11)
        self.assertFalse([c for c in r.climbs if "kept" in c], r.climbs)

    def test_the_pinned_hand_bounds_what_the_drivers_hands_can_carry(self):
        # a chest asked for 12/s through plain inserters: four near tiles and the far row carry
        # 7/s at most, and the unit judge (which knows the hand the design pinned) says the
        # design binds; no rung is tried
        _flat, r = routed(stone("0.24"), hand="inserter")
        s = self.root(r)
        self.assertEqual((s.net, s.reason, s.by), ("st", "design", "sink"))
        self.assertEqual(s.stop, "")


class KeptTest(_Fresh):
    """A climb that is kept, on a layout: the sizing is made to ask too little (every link
    one hand, 40% of the flow), so the first lay is short at the router's own hands and the
    unit judge, which asks the design's nominal rate, says so."""

    def under(self):
        real = route._sizing

        def low(flat, cat, *, ctx, **kw):
            need, hand = real(flat, cat, ctx=ctx, **kw)
            return {k: v * 0.4 for k, v in need.items()}, hand
        return mock.patch.object(route, "_sizing", low)

    def test_rung_one_lays_the_hands_the_judge_asks_for(self):
        src = stone("0.1")          # 5/s of stone: two fast hands an end
        with self.under():
            flat, r = routed(src)
            _f, r0 = routed(src, Ladder(effort=0))
        hands = lambda x: sum(1 for e in x.layout.entities.values()      # noqa: E731
                              if e.owner == "~st" and "inserter" in e.name)
        self.assertEqual((hands(r0), hands(r)), (2, 4))
        self.assertEqual([s for s in r.shorts if s.net == "st"], [])
        (kept,) = [c for c in r.climbs if "kept" in c]
        self.assertIn("st:stone rung 1: ", kept)
        self.assertIn("kept (2.50 -> 5.00/s)", kept)
        self.assertIn("; ladder rung 1: ", next(l for l in r.lines if " st: " in l))
        self.assertEqual(flowcut.analyse(flat, r.layout, CAT), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})
        self.assertEqual(rep.leaks, [])

    def test_the_climb_is_the_same_every_run(self):
        src = stone("0.1")
        with self.under():
            _f, a = routed(src)
            _f, b = routed(src)
        key = lambda r: sorted((e.name, e.x, e.y, e.dir) for e in r.layout.entities.values())  # noqa: E731
        self.assertEqual(key(a), key(b))
        self.assertEqual(a.climbs, b.climbs)


if __name__ == "__main__":
    unittest.main()
