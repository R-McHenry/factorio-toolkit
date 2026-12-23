"""The judge at the ports: what arrives there (J1), and a Literal its module's ports speak for
(J10)."""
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


if __name__ == "__main__":
    unittest.main()
