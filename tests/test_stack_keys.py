"""SPEC U1, U2, A3: the cells of a stack share one through belt, so the cell at the foot is asked
every cell's flow on it and the cell at the head its own. What a cell's through port is asked, in
lanes of belt, is part of the cell's compile key (``route._asks_part``): cells asked alike are laid
as one, a cell asked more lanes is searched on its own (its climb differs). In the routed unit
the through belt's in-port is a node on the one lane the cells before it drop on
(``routed._through_lanes``), not on both."""
import os
import re
import unittest

from fkcore import expand, steps
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate_file

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "agent", "docs", "examples")


class StackKeys(unittest.TestCase):
    def test_stack_cells_key_by_the_lanes_through_them(self):
        """SPEC U1, U2: belt-switch's furnace stack (bay/c1/fea/0..12): fea/0's ore port is
        asked 17.5/s (three lanes of yellow belt), fea/2's 14.6/s (two), so fea/2 is searched,
        not laid as fea/0 (it was before the lanes were in the key); cells asked alike are
        still laid as a twin of a searched one."""
        flat = elaborate_file(os.path.join(EX, "belt-switch.fk"), CAT)
        lay = expand.expand_factory(flat, CAT)[0]
        r = steps.route(flat, lay, CAT)
        self.assertEqual(r.failed, {})
        twin, searched = {}, set()
        for ln in r.lines:
            m = re.match(r"routed\s+(bay/c1/fea/\d+)/\w+: .*laid as (\S+) laid it", ln)
            if m:
                twin[m.group(1)] = m.group(2)
                continue
            m = re.match(r"routed\s+(bay/c1/fea/\d+)/\w+: .*lane search", ln)
            if m:
                searched.add(m.group(1))
        self.assertIn("bay/c1/fea/0", searched)
        self.assertIn("bay/c1/fea/2", searched, twin)
        self.assertTrue(twin, searched)
        self.assertTrue(set(twin.values()) <= searched, (twin, searched))


if __name__ == "__main__":
    unittest.main()
