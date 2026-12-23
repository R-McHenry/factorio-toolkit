"""The judge at the ports: what arrives there (J1), a Literal its module's ports speak for (J10),
and a buffer, whose flow is cut at its ports (M34)."""
import os
import unittest

from tests._judgekit import codes, design, judge, lay, standing


def setUpModule():
    from fk import force
    force.force("none")


def tearDownModule():
    from fk import force
    force.clear()


#: ore on the left lane and coal on the right to a splitter, one half to a port of both lanes,
#: the other to a port that takes ore alone
SHARED = """
port ore, coal: in iron-ore | coal @(0, 1, w) rate=1/s
port o1, c1: out iron-ore | coal @(5, 1, e)
port o2: out iron-ore @(5, 0, e)
net x: ore -> o1, o2
net y: coal -> c1
"""


class Arrivals(unittest.TestCase):
    def test_J1_another_nets_items_at_a_port_are_a_leak_on_a_belt_named_for_both(self):
        d = design(SHARED, head=False)
        rows = [f"~x|y/{x} transport-belt {x},1 E net=x|y" for x in (0, 1, 4, 5)]
        rows += [f"~x|y/{x + 10} transport-belt {x},0 E net=x|y" for x in (4, 5)]
        rows += ["~x|y/s splitter 3,1 E net=x|y", "~x|y/2 transport-belt 2,1 E net=x|y"]
        j = judge(d, lay(standing(d), rows))
        f, = codes(j, "leak")
        self.assertEqual(f.where, "y")
        self.assertIn("where x is owed (.o2)", f.msg)
        self.assertEqual(j.verdict.leaking, 1)


LINE = '''
module Line box (0, 0) (0, 4) {
  k = Literal<file="line.ent"> @(0, 0)
  port i: in %(item)s @(0, 0, n)
  port o: out %(item)s @(0, 4, s)
%(net)s}
t = Line @(0, 0)
port a: in %(item)s @(0, -2, n) rate=1/s
port z: out %(item)s @(0, 6, s) rate=1/s
net x: a -> t.i
net y: t.o -> z
'''
BELTS = [f"transport-belt 0,{y} S" for y in range(5)]
TURNED = BELTS[:2] + ["transport-belt 0,2 N"] + BELTS[3:]
OUTSIDE = [f"~{n}/{k} transport-belt 0,{y} S net={n}" for n, k, y in
           (("x", 0, -2), ("x", 1, -1), ("y", 0, 5), ("y", 1, 6))]


def line(ent, net="", item="iron-ore", outside=OUTSIDE):
    d = design(LINE % {"item": item, "net": net}, {"line.ent": "\n".join(ent) + "\n"}, head=False)
    return judge(d, lay(standing(d), outside))


class Shut(unittest.TestCase):
    def test_J10_a_literal_behind_ports_is_read_at_its_ports(self):
        os.environ["FK_JUDGE_SCOPE_CHECK"] = "1"
        try:
            for ent in (BELTS, TURNED):
                j = line(ent)
                self.assertEqual((j.verdict.line(), [f.code for f in j.findings]),
                                 ("verdict: complete", []))
        finally:
            del os.environ["FK_JUDGE_SCOPE_CHECK"]

    def test_J10_a_net_between_the_ports_has_the_inside_read(self):
        net = "  net n: i -> o\n"
        whole = [r.replace("~y/", "~x/9").replace("net=y", "net=x") for r in OUTSIDE]
        self.assertTrue(line(BELTS, net, outside=whole).verdict.complete)
        j = line(TURNED, net, outside=whole)
        self.assertFalse(j.verdict.complete)
        self.assertEqual(j.verdict.unchecked, 1)

    def test_J10_where_no_net_names_a_port_items_are_followed(self):
        src = LINE.replace("net x: a -> t.i\nnet y: t.o -> z", "net x: a -> z")
        rows = [r.replace("~y/", "~x/9").replace("net=y", "net=x") for r in OUTSIDE]
        for ent, whole in ((BELTS, True), (TURNED, False)):
            d = design(src % {"item": "iron-ore", "net": ""}, {"line.ent": "\n".join(ent) + "\n"},
                       head=False)
            self.assertEqual(judge(d, lay(standing(d), rows)).verdict.complete, whole)

    def test_J10_pipes_behind_ports_join_no_net(self):
        src = LINE.replace("net x: a -> t.i\nnet y: t.o -> z", "net x: a -> t.i, z")
        ent = "\n".join(f"pipe 0,{y}" for y in range(5)) + "\n"
        rows = [f"~x/{y + 2} pipe 0,{y} net=x" for y in (-2, -1, 5, 6)]
        for net, joined in (("", False), ("  net n: i -> o\n", True)):
            d = design(src % {"item": "water", "net": net}, {"line.ent": ent}, head=False)
            self.assertEqual(judge(d, lay(standing(d), rows)).verdict.complete, joined)


#: four belts in a ring with a chest's ports, one source and two takers, and the design's own hands
RING = '''
module Ring%(buffer)s box (0, 0) (1, 1) {
  k = Literal<file="ring.ent"> @(0, 0)
  port put: in all @cells box (0, 0) (1, 1)
  port take: out all @cells box (0, 0) (1, 1)
  port count: wire a.circuit
}
r = Ring @(0, 0)
s = Src<item=iron-ore> @(-2, 0)
p = Dst<item=iron-ore> @(3, 0)
q = Dst<item=%(second)s> @(3, 1)
hands = Literal<file="hands.ent"> @(0, 0)
net on: s.take -> r.put rate=0.5/s
net o1: r.take -> p.fill rate=0.2/s
net o2: r.take -> q.fill rate=0.2/s
'''
ROUND = "a: transport-belt 0,0 E\nb: transport-belt 1,0 S\nc: transport-belt 1,1 W\nd: transport-belt 0,1 N\n"
HANDS = "inserter -1,0 W\ninserter 2,0 W\ninserter 2,1 W\n"


def ring(ent=ROUND, hands=HANDS, buffer=" buffer", second="iron-ore"):
    d = design(RING % {"buffer": buffer, "second": second}, {"ring.ent": ent, "hands.ent": hands})
    return judge(d, standing(d))


class Cut(unittest.TestCase):
    def setUp(self):
        os.environ["FK_JUDGE_SCOPE_CHECK"] = "1"
        self.addCleanup(os.environ.pop, "FK_JUDGE_SCOPE_CHECK")

    def test_M34_a_ring_of_belts_is_read_at_its_ports_as_a_chest_is(self):
        for ent in (ROUND, ROUND.replace("1,0 S", "1,0 N")):
            self.assertEqual(ring(ent).verdict.line(), "verdict: complete")
        self.assertTrue(ring(buffer="").verdict.complete)

    def test_J1_what_a_hand_takes_past_its_nets_items_is_a_leak(self):
        j = ring(second="copper-ore")
        self.assertEqual(sorted(f.where for f in codes(j, "leak")), ["o1", "o2"])

    def test_M34_a_hand_is_still_needed_at_the_port(self):
        j = ring(hands=HANDS.replace("inserter 2,1 W\n", ""))
        self.assertEqual([f.where for f in codes(j, "no-route")], ["o2"])

    def test_M34_the_belt_at_a_buffers_edge_is_two_nets(self):
        d = design('''
module Tank buffer box (0, 0) (5, 0) {
  c = Chest<entity=iron-chest> @(3, 0)
  k = Literal<file="tank.ent"> @(0, 0)
  port i: in iron-ore @(0, 0, w)
  port o: out iron-ore @(5, 0, e)
  port count: wire h.circuit
  net fill: i -> c.fill
  net empty: c.take -> o
}
t = Tank @(0, 0)
port a: in iron-ore @(-1, 0, w) rate=0.5/s
port z: out iron-ore @(6, 0, e) rate=0.5/s
net x: a -> t.i
net y: t.o -> z
''', {"tank.ent": "transport-belt 0,0 E\ntransport-belt 1,0 E\nh: inserter 2,0 W\n"
                    "inserter 4,0 W\ntransport-belt 5,0 E\n"})
        j = judge(d, lay(standing(d), ["~x/0 transport-belt -1,0 E net=x",
                                       "~y/0 transport-belt 6,0 E net=y"]))
        self.assertEqual((j.verdict.line(), sorted(n.net for n in j.nets)),
                         ("verdict: complete", ["t/empty", "t/fill", "x", "y"]))

    def test_M17_a_machine_in_the_middle_of_a_ring_is_not_the_rings_port(self):
        big = "".join(f"transport-belt {x},{y} {d}\n" for x, y, d in (
            (0, 0, "E"), (1, 0, "E"), (2, 0, "S"), (2, 1, "S"), (2, 2, "W"), (1, 2, "W"), (0, 2, "N"),
            (0, 1, "N")))
        d = design('''
module Ring buffer box (0, 0) (2, 2) {
  k = Literal<file="ring.ent"> @(0, 0)
  port put: in all @cells box (0, 0) (2, 2)
  port count: wire a.circuit
}
r = Ring @(0, 0)
m = Src<item=iron-ore> @(1, 1)
net n: m.take -> r.put rate=0.5/s
''', {"ring.ent": "a: " + big})
        self.assertEqual([f.where for f in codes(judge(d, standing(d)), "no-route")], ["n"])


if __name__ == "__main__":
    unittest.main()
