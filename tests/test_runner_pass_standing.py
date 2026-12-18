"""``join_standing``: a reading's poles and roboports in a compile's layout, for the cover tools
(Q3, X1). No game: ``tests._fake_link``.
"""
import unittest

from fk import api
from fk.game import read as R
from tests import _fake_link as F
from tests.test_game_read import at, CAT


def stands():
    """Three poles (two wired, one ordered out), a roboport, a roboport ghost and a chest."""
    d = F.dump(
        at("medium-electric-pole", (8, 11)),
        at("medium-electric-pole", (10, 14)),
        at("medium-electric-pole", (20, 14), dec=True),
        at("roboport", (8, 8)),
        at("roboport", (40, 8), g=True),
        at("storage-chest", (2, 8)),
        tick=600)
    p0, p1, p2 = d["rows"][0], d["rows"][1], d["rows"][2]
    d["wires"] = [
        ["medium-electric-pole", p0["x"], p0["y"], "pole_copper",
         "medium-electric-pole", p1["x"], p1["y"], "pole_copper", 1],
        ["medium-electric-pole", p1["x"], p1["y"], "pole_copper",
         "medium-electric-pole", p2["x"], p2["y"], "pole_copper", 1],
    ]
    return R.from_rows(d, (0, 0, 45, 25), catalog=CAT)


COMPILE = ("fkp compile\ninst m Maker origin 0,0 rot 0\n"
         "e m/a assembling-machine-1 14,20 recipe=iron-gear-wheel\n")


class JoinStandingTest(unittest.TestCase):
    def test_Q3_a_readings_poles_and_roboports_join_a_layout(self):
        """Q3 X1: the poles with the wires between them and the roboports, ghosts among them,
        nothing ordered out, nothing else; the keys come back for the cover tools."""
        lay, poles, ports = api.join_standing(api.layout_loads(COMPILE), stands(), catalog=CAT)
        self.assertEqual(poles, ("+stands/p0", "+stands/p1"))
        self.assertEqual(ports, ("+stands/r0", "+stands/r1"))
        got = {k: (e.name, tuple(lay.xy(e))) for k, e in lay.entities.items()}
        self.assertEqual(got, {
            "m/a": ("assembling-machine-1", (14, 20)),
            "+stands/p0": ("medium-electric-pole", (8, 11)),
            "+stands/p1": ("medium-electric-pole", (10, 14)),
            "+stands/r0": ("roboport", (8, 8)),
            "+stands/r1": ("roboport", (40, 8))})
        self.assertEqual([(w.colour, w.a, w.b) for w in lay.wires],
                         [("copper", "+stands/p0", "+stands/p1")])
        self.assertIn("stands", lay.covers)

    def test_Q3_the_joined_layout_writes_and_the_covers_count_what_stands(self):
        """Q3: the layout is one a plan pastes (it writes and reads back), and a power cover
        joins its poles to the standing ones in place of placing a grid of its own."""
        lay, poles, ports = api.join_standing(api.layout_loads(COMPILE), stands(), catalog=CAT)
        cover = api.place_poles(lay, pole="medium-electric-pole", standing=poles, catalog=CAT)
        # the standing roboports draw power too, so they are served with the compile's machine
        self.assertEqual(cover.served, ("+stands/r0", "+stands/r1", "m/a"), cover.findings)
        self.assertEqual(len(cover.networks), 1)            # one grid: the new poles are wired in
        done = api.merge(lay, cover.layout)
        back = api.layout_loads(api.layout_dumps(done))
        self.assertEqual(set(back.entities), set(done.entities))
        ends = {k for w in back.wires for k in (w.a, w.b)}
        self.assertTrue(set(poles) & ends and any(k.startswith("+power/") for k in ends), back.wires)
        robots = api.place_roboports(lay, "logistic", standing=ports, catalog=CAT)
        self.assertEqual(robots.findings, ())
        self.assertIn("join_standing", api.__all__)


if __name__ == "__main__":
    unittest.main()
