"""tools/shortfall.py on four bench jobs (5.0, W1): every root shortfall says what binds it, a
bound with its number or an element with its tile. Each job routes in well under a second."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import route_bench       # noqa: E402
import shortfall         # noqa: E402

from fkcore import expand, lang, route   # noqa: E402
from fkcore.catalog import Catalog       # noqa: E402
from fkcore.elaborate import elaborate   # noqa: E402

CAT = Catalog.load()
JOBS = {j.name: j for j in route_bench.JOBS}


def rows_of(name):
    job = JOBS[name]
    f = lang.parse(job.text, f"{name}.fk")
    flat = elaborate(f, dict(f.modules), CAT, name)
    lay, _notes = expand.expand_factory(flat, CAT)
    r = route.route_layout(flat, lay, CAT, bounds=job.bounds)
    return shortfall.analyse(flat, r.layout, CAT, bounds=job.bounds, failed=dict(r.failed))


class RootsTest(unittest.TestCase):
    def test_a_walled_in_chest_is_bound_by_its_sink(self):
        (row,) = rows_of("sink_bound")
        self.assertEqual((row["verdict"], row["by"]), ("design", "sink"))
        self.assertLess(row["number"], row["asked"])
        self.assertTrue(shortfall.named(row))

    def test_a_one_tile_gap_is_bound_by_its_corridor(self):
        (row,) = rows_of("corridor_bound")
        self.assertEqual((row["verdict"], row["by"]), ("design", "corridor"))
        self.assertTrue(shortfall.named(row))

    def test_a_route_one_belt_wide_under_20_a_second_names_the_lane_and_its_tile(self):
        (row,) = rows_of("hourglass")
        self.assertEqual(row["verdict"], "router")
        self.assertFalse(shortfall.follows(row))
        el = row["binding"]
        self.assertTrue(el["key"].startswith("~plates/"))
        self.assertEqual(len(el["pos"]), 2)
        self.assertLess(el["carries"], el["required"])
        self.assertGreaterEqual(row["bounds"]["source"], 20.0 - 1e-6)

    def test_no_router_bound_root_is_left_without_an_element(self):
        for name in ("alongside", "green_cell", "hourglass"):
            rows = rows_of(name)
            self.assertTrue(rows, name)
            head = shortfall.headline([rows])
            self.assertEqual(head["unnamed"], 0, name)
            for row in rows:
                self.assertIn("-bound: ", shortfall.line(row))


if __name__ == "__main__":
    unittest.main()
