"""J1: two fluids in one pipe segment are a fault, whoever placed the pieces."""
import unittest

from tests import _judgekit as kit

LITERAL = """\
import OffshorePump from "power.fk"
c = Literal<file="t.ent"> @(0, 0)
%s
"""
#: a turbine at 0,0 whose north connection (at 0,-2) has two pipes on it
ENT = "t: steam-turbine 0,0\np1: pipe 0,-3\np2: pipe 0,-4\n"

PIPED = """\
import OffshorePump, Tank, SteamTurbine from "power.fk"
pump = OffshorePump @(0, 0)
tank = Tank<fluid=water> @(10, 1)
t = SteamTurbine @(4, %d)
net water: pump.out -> tank.fill
"""


def setUpModule():
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


def judged(src, files=None, rows=None):
    d = kit.design(src, files, head=False)
    lay = kit.standing(d)
    if rows:
        lay = kit.lay(lay, rows)
    return kit.judge(d, lay)


class Mixed(unittest.TestCase):
    def test_J1_a_literals_water_pipe_on_a_turbine_is_a_finding(self):
        """No piece is on a net: the offshore pump's water and the turbine's steam speak."""
        j = judged(LITERAL % "pump = OffshorePump @(0, -5)", {"t.ent": ENT})
        self.assertFalse(j.verdict.complete)
        [f] = [f for f in j.findings if f.code == "fluid-mix"]
        for part in ("c/t (steam-turbine) at 0,0", "water of pump", "offshore pump", "0,-3", "0,-4"):
            self.assertIn(part, f.text())

    def test_J1_pipes_on_a_turbine_with_no_other_fluid_are_clean(self):
        j = judged(LITERAL % "", {"t.ent": ENT})
        self.assertTrue(j.verdict.complete, j.lines)

    def test_J1_a_water_nets_pipe_past_a_turbines_end_leaks(self):
        rows = [f"~water/p{x} pipe {x},1" for x in range(0, 9)] + ["~water/q pipe 8,0"]
        rows = [r + " net=water" for r in rows]
        j = judged(PIPED % 4, rows=rows)
        n = j.of("water")
        self.assertFalse(j.verdict.complete)
        self.assertEqual(j.verdict.leaking, 1, j.lines)
        text = " ".join(n.leaks)
        for part in ("(steam-turbine) at 4,4", "4,1", "4,2", "(net water)"):
            self.assertIn(part, text)
        self.assertTrue(judged(PIPED % 5, rows=rows).verdict.complete)      # one cell away


if __name__ == "__main__":
    unittest.main()
