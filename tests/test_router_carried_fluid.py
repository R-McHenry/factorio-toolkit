"""A module's pipes fed by its own machines are carried as they stand (SPEC N1, S3): the gas of
`Refinery<n=2>` netted to a port away from it. The row's far segment has no pipe coming in, only its own
refineries, and was routed again, onto its own pipes."""
import os
import tempfile
import unittest

from fk.api import (Effort, Options, Scoped, asks, elaborate, force, judge, route,
                    standing_layout)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE = '''import Refinery from "%s"
box (0, 0) (110, 40)
refinery = Refinery<n=2> @(20, 5)
port gas: out petroleum-gas @(0, 12, w)
net c: refinery.gas -> gas
''' % os.path.join(ROOT, "keystone", "blocks", "oil.fk")


class CarriedFluid(unittest.TestCase):
    def test_a_refinery_rows_gas_routes_to_a_port_away_from_it(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.fk")
            with open(path, "w") as f:
                f.write(SOURCE)
            force(research="logistics")
            design = elaborate(path)
            table = asks(design)
            effort = Effort(lanes=True, ground=True)
            routed = route(design, standing_layout(design), table,
                           options=Options(effort=Scoped(default=effort)))
            judged = judge(design, routed.layout, table, routed=routed)
        self.assertTrue(judged.verdict.complete,
                        [f.msg for f in judged.findings if not f.warning][:3])


if __name__ == "__main__":
    unittest.main()
