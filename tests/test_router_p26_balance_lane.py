"""The ``balance lane`` balancer tested by position (N3, N2, N4, C2): four chests at 5/s on one
side, four on the other, ``balance lane``, plain belts (20/s: two belts). The router places the
measured two-belt balancer with a lane mixer on each output (``fk/facts/data/balancers/b2-mix.txt``)
whole, at one place and turn; each output lane gets an even share of every driver by the judge's
connection test (the split matrix of the lane graph, ``fk.judge.reach``).

Earlier passes checked this by counting splitters (tests/test_promises_n4_balance.py); here the
balancer's pieces are found where the facts file puts them, and the shares are read lane by lane.
"""
import os
import unittest

from fk.router.result import FAILED
from tests._judgekit import cat
from tests.test_promises_n4_balance import PLAIN, go, record, wide


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


_HEAD = {"N": 0, "E": 1, "S": 2, "W": 3}
_FACTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fk", "facts",
                      "data", "balancers", "b2-mix.txt")


def facts_rows():
    """[(name, cx, cy, heading 0..3, as)] of the b2-mix facts file, read here (not through the
    router), flowing east."""
    rows = []
    with open(_FACTS, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line or line.startswith("positions"):
                continue
            w = line.split()
            a = [x.split("=", 1)[1] for x in w[4:] if x.startswith("as=")]
            rows.append((w[0], float(w[1]), float(w[2]), _HEAD[w[3]], a[0] if a else ""))
    return rows


def turned(rows, r):
    """The rows turned ``r`` quarter turns clockwise about the origin: [(name, cells, dir 0..15,
    as)], cells whole numbers (the game's tiles of each centre)."""
    c = cat()
    out = []
    for name, x, y, h, a in rows:
        for _ in range(r):
            x, y = -y, x
        hh = (h + r) % 4
        out.append((name, frozenset(c.tiles(name, x, y, hh * 4)), hh * 4, a))
    return out


def graph(d, lay, table):
    from fk.judge import carriers as carriersmod, flat as flatmod, lanes as lanesmod
    flat = flatmod.flatten(d, lay, table)
    g = carriersmod.graph(lay, cat())
    lg = lanesmod.build(g, cat(), flat)
    return lg, [n for n in flat.nets if n.net == "plates"][0]


class BalanceLaneByPosition(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.d, cls.t, cls.r, cls.j = go(wide(4, 5, "balance lane"), PLAIN)
        cls.lay = cls.r.layout
        cls.pieces = {(frozenset(cls.lay.cells(cat(), e)), cls.lay.dir(e)): e
                      for e in cls.lay.route_of("plates")}

    def place(self):
        """(turn, (dx, dy), {as: entity}) where the b2-mix balancer stands whole in the route,
        or None."""
        rows = facts_rows()
        splitters = [e for e in self.lay.route_of("plates") if e.name == "splitter"]
        for r in range(4):
            tpl = turned(rows, r)
            first = [t for t in tpl if t[0] == "splitter"][0]
            for s in splitters:
                if self.lay.dir(s) != first[2]:
                    continue
                cells = sorted(self.lay.cells(cat(), s))
                dx = cells[0][0] - min(first[1])[0]
                dy = cells[0][1] - min(first[1])[1]
                found = {}
                for name, tcells, dr, a in tpl:
                    key = (frozenset((x + dx, y + dy) for x, y in tcells), dr)
                    e = self.pieces.get(key)
                    if e is None or e.name != name:
                        break
                    found[a or e.key] = e
                else:
                    return r, (dx, dy), found
        return None

    def test_N3_the_route_holds_the_b2_mix_balancer_piece_for_piece(self):
        """Every row of b2-mix.txt (3 splitters, 26 belts) stands in the route at one offset and
        turn, each with the facts file's name and direction; nothing of it is missing."""
        rec = record(self.r, "plates")
        self.assertNotEqual(rec.state, FAILED, rec.reason)
        got = self.place()
        self.assertIsNotNone(got, "the b2-mix balancer does not stand whole in the route")
        _r, _off, found = got
        self.assertEqual(len(found), len(facts_rows()))
        self.assertEqual(sum(1 for e in found.values() if e.name == "splitter"), 3)
        # (pass 43: the balancer sizes are tried smallest first and the 2-belt one's first
        # flawless place is kept, where a dealing belt may split to two consumers: a splitter
        # of the dealing belts may stand beside the balancer's three)

    def test_N3_G1_the_balancer_stands_at_whole_cells_on_the_route_net(self):
        _r, _off, found = self.place()
        for e in found.values():
            x, y = self.lay.xy(e)
            self.assertIsInstance(x, int)
            self.assertIsInstance(y, int)
            self.assertEqual(e.attr("net"), "plates", e.key)

    def test_N3_C2_each_output_lane_of_the_balancer_gets_an_even_share_of_every_driver(self):
        """The judge's split (fk.judge.reach.spread): one unit of each driver's items puts 1/4
        on each of the 4 lanes of the balancer's two output belts (o0, o1)."""
        from fk.judge import lanes as lanesmod
        from fk.judge import reach
        _r, _off, found = self.place()
        lg, fn = graph(self.d, self.lay, self.t)
        ok = lanesmod.usable(lg, "plates")
        outs = [found["o0"].key, found["o1"].key]
        drivers = [c for c in fn.connections if c.role == "driver"]
        self.assertEqual(len(drivers), 4)
        for c in drivers:
            got = reach.spread(lg, reach._key(lg, c), ok)
            shares = [got.get((k, s), 0.0) for k in outs for s in "LR"]
            for v in shares:
                self.assertAlmostEqual(v, 0.25, places=9, msg=(c.port, shares))

    def test_N3_C2_the_connection_test_passes_with_even_shares_at_every_consumer_lane(self):
        from fk.judge import reach
        lg, fn = graph(self.d, self.lay, self.t)
        ok, missing = reach.connected(lg, fn)
        self.assertTrue(ok, missing)
        m = reach.split_matrix(lg, fn)
        self.assertEqual(len(m), 4 * 4 * 2)          # 4 drivers x 4 consumers x 2 lanes
        # every consumer lane gets an even share of every driver (pass 43: a dealing belt split
        # to two consumers gives each of its lanes 1/8 of every driver, the others 1/4)
        by = {}
        for (drv, end), v in m.items():
            by.setdefault(end, set()).add(round(v, 9))
        self.assertTrue(all(len(vs) == 1 for vs in by.values()), by)
        self.assertTrue(self.j.verdict.complete, [f.msg for f in self.j.findings])

    def test_N3_a_plain_balancer_fails_the_balance_lane_connection_test(self):
        """The same chests routed under the default word (no lane mixer) and judged as a
        ``balance lane`` net: the connection test says the lanes are not even."""
        _d, _t, plain, _j = go(wide(4, 5), PLAIN)
        from tests._judgekit import judge
        pl = plain.layout
        lay = self.lay.with_entities(
            add=[self.lay.entity(e.key, e.name, *pl.xy(e), pl.dir(e), e.attrs)
                 for e in pl.route_of("plates")],
            remove=[e.key for e in self.lay.route_of("plates")])
        j = judge(self.d, lay, self.t)
        self.assertFalse(j.verdict.complete)
        msgs = " ".join(f.msg for f in j.findings if f.code == "partly-connected")
        self.assertRegex(msgs, r"balance lane: only the (left|right) lane of ~plates/\S+ gets")


if __name__ == "__main__":
    unittest.main()
