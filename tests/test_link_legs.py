"""The finish, target 2, group 3: a machine-to-machine link too short for its flow.

Three hands fit on the face between two machines one gap row apart: 7.50/s at a hand of 1.
Where the consumer asks more, the ladder lays the net again with a belt leg beside the link's
hands (``lanejob.Delta.legs``): kept where the judge's rate rises (open ground,
``tests/data/link-legs.fk``), and where it does not (a sealed GreenB cell,
``tests/data/greenb-stack.fk``) the link stays the root, says so, and the plates behind it
follow it."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import shortfall         # noqa: E402

from fkcore import avail, connect, expand, flowcut, lang, route   # noqa: E402
from fkcore.catalog import Catalog       # noqa: E402
from fkcore.elaborate import elaborate   # noqa: E402
from fkcore.ladder import Ladder         # noqa: E402

CAT = Catalog.load()


def routed(name, lad=None):
    path = os.path.join(ROOT, "tests", "data", name)
    with open(path, encoding="utf-8") as fh:
        f = lang.parse(fh.read(), path)
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    kw = {"ladders": {"": lad}} if lad is not None else {}
    r = route.route_layout(flat, lay, CAT, **kw)
    return flat, r, flowcut.judge_unit(flat, r.layout, CAT, None, None, failed=dict(r.failed))


class _Fresh(unittest.TestCase):
    def setUp(self):
        saved = avail._snapshot
        avail.install(None)
        self.addCleanup(setattr, avail, "_snapshot", saved)


def of(r, net, word):
    return [e for e in r.layout.entities.values() if e.owner == "~" + net and word in e.name]


class OpenGroundTest(_Fresh):
    def test_the_link_alone_is_short_at_its_three_hands(self):
        _flat, r, j = routed("link-legs.fk", Ladder(effort=0))
        (row,) = [x for x in j.rows if x["net"] == "k"]
        self.assertEqual((row["verdict"], row["by"]), ("router", "hand"))
        self.assertLess(row["got"], row["asked"])
        self.assertEqual((len(of(r, "k", "inserter")), of(r, "k", "belt")), (3, []))

    def test_the_ladder_lays_a_belt_leg_beside_the_hands_and_the_rate_is_met(self):
        flat, r, j = routed("link-legs.fk")
        self.assertEqual([shortfall.line(x) for x in j.rows], [])
        kept = [c for c in r.climbs if "kept" in c]
        self.assertTrue(any("k:copper-cable rung 1: " in c and "with a belt leg from c/m0 to g/m0"
                            in c for c in kept), r.climbs)
        # the link's hands stand (machine to machine: no belt at either end), the leg is more
        hands, belts = of(r, "k", "inserter"), of(r, "k", "belt")
        self.assertTrue(belts)
        self.assertGreater(len(hands), 3)
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n.status for n in rep.nets.values()}, {"connected"})
        self.assertEqual(rep.leaks, [])

    def test_the_first_lay_is_the_link_alone(self):
        # the leg is a ladder move: the first lay of a link is its hands, as it was
        _flat, r0, _j = routed("link-legs.fk", Ladder(effort=0))
        self.assertEqual(of(r0, "k", "belt"), [])


class SealedCellTest(_Fresh):
    def test_the_link_stays_the_root_and_says_what_was_tried(self):
        flat, r, j = routed("greenb-stack.fk")
        rows = {x["net"]: x for x in j.rows}
        k = rows["green/0/k"]
        self.assertEqual((k["verdict"], k["by"]), ("router", "hand"))
        self.assertFalse(shortfall.follows(k))
        self.assertTrue(k["binding"]["key"].startswith("~green/0/k/"))
        tried = [c for c in r.climbs if "green/0/k" in c and "with a belt leg from green/0/c/m0" in c]
        self.assertTrue(tried, r.climbs)
        self.assertFalse(any("kept" in c for c in tried), tried)
        self.assertEqual((len(of(r, "green/0/k", "inserter")), of(r, "green/0/k", "belt")), (3, []))
        # the plates into the two machines are short because the link is: they follow it
        for net in ("green/0/cu", "green/0/fe"):
            row = rows[net]
            self.assertEqual(row["verdict"], "router", shortfall.line(row))
            self.assertTrue(shortfall.follows(row), shortfall.line(row))
            self.assertIn("green/0/k:copper-cable", row["via"])
        # a Stack's own joints are written limited to quiet CLOG: no word of the source's
        joints = [n for n, o in flat.nets.items()
                  if o.limited and getattr(flat.insts.get(o.scope), "kind", None) == "Stack"]
        self.assertTrue(joints)
        for n in joints:
            self.assertIsNone(flowcut.limited_by(flat, n), n)
        self.assertEqual([x for x in j.rows if x["by"] == "limited"], [])


if __name__ == "__main__":
    unittest.main()
