"""A run comes to a module's pipe port though the module passes the pipe on to an open port (M16, S3).

The module's own net ``i -> o`` is whole by the pipes it draws. As a part of the joined net it
took the tile outside ``i`` as its own, and the run from outside found its every tile taken.
"""
import unittest

from fk import force
from fk.router.options import Effort, Options, Scoped
from tests import _judgekit as J

SRC = """
import OffshorePump from "power.fk"
module M box (0, 0) (3, 0) {
  b = Literal<file="m.ent"> @(0, 0)
  port i: in water @(0, 0, w)
  port o: out water @(3, 0, e)
  net n: i -> o
}
box (-60, -20) (20, 20)
m = M @(0, 0)
lake = OffshorePump @(-40, 0, rot 3)
net water: lake.out -> m.i
"""


class ThroughPort(unittest.TestCase):
    def setUp(self):
        force.force(research="logistics")
        self.addCleanup(force.clear)

    def test_M16_S3_a_module_passing_its_pipe_on_to_an_open_port_is_reached(self):
        d = J.design(SRC, {"m.ent": "".join(f"pipe {x},0\n" for x in range(4))},
                     head=False)
        r = J.route(d, options=Options(effort=Scoped(default=Effort(lanes=True, ground=True))))
        self.assertEqual([f.msg for f in r.findings if f.code == "unrouted"], [])
        self.assertTrue(next(n for n in J.judge(d, r.layout, routed=r).nets if n.net == "water").routed)


class WireEnds(unittest.TestCase):
    def test_a_wire_end_names_its_side_on_a_key_without_a_slash_too(self):
        from fk.layout.text import split_end
        self.assertEqual(split_end("aa.out"), ("aa", "out"))
        self.assertEqual(split_end("m/aa.in"), ("m/aa", "in"))
        self.assertEqual(split_end("aa"), ("aa", None))


if __name__ == "__main__":
    unittest.main()
