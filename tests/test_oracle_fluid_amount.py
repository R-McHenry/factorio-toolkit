"""O2: a metered fluid driver never asks the game to add a float residue (corpus pass 14:
"Fluid amount has to be positive" at the warm-up reset of every routed fluid entry). No game."""
import json
import re
import unittest

from fk.design.model import DRIVER
from fk.oracle import standin as S
from fk.oracle.oracle import Connection, Oracle, carry, fluid_amount


class FakeFluidOracle(Oracle):
    """An Oracle whose game is one fluid segment that takes all but a float residue of what it is
    given, as a consumer that takes the whole meter does."""

    def __init__(self, conn):
        self._cat = None
        self.chunk = 120
        self.placements = [type("P", (), {"connections": {conn.name: conn}})()]
        self.sent = []

    def _send(self, body):
        m = re.search(r"\{'f', \{[^}]*\}, '[^']*', '(\w+)', ([^,]+), ", body)
        amount = float(m.group(2))
        self.sent.append(amount)
        put = max(0.0, amount - 4.86e-08) if amount else 0.0
        return json.dumps([{"have": {}, "put": put, "took": {}}])


class FluidAmount(unittest.TestCase):

    def test_carry_drops_residue(self):
        self.assertEqual(carry(1.7, 1.7 - 4.86e-08), 0.0)
        self.assertEqual(carry(3.0, 1.0), 1.0)          # at most one unit carried
        self.assertAlmostEqual(carry(1.0, 0.5), 0.5)

    def test_fluid_amount_floor(self):
        self.assertEqual(fluid_amount(4.86e-08), 0.0)
        self.assertEqual(fluid_amount(-1e-9), 0.0)
        self.assertEqual(fluid_amount(S.FLUID_FLOOR), S.FLUID_FLOOR)
        self.assertEqual(fluid_amount(3.4), 3.4)

    def test_meter_sends_no_residue(self):
        # O2 the lubricant driver of repro_fluid_amount: 1.7/s metered, its consumer takes it all
        c = Connection("lube_in", "lube_in", DRIVER, "fluid", items=("lubricant",),
                       unit=S.Unit("pipe", (0, 0)), mode="meter", figure=1.7, item="lubricant")
        o = FakeFluidOracle(c)
        for k in range(40):
            o._service(120, 600 + 120 * k)
        o._service(0, 600 + 120 * 40, reset=True)      # the warm-up's reset: dt 0
        for a in o.sent:
            self.assertTrue(a == 0.0 or a >= S.FLUID_FLOOR, a)
        self.assertGreater(sum(o.sent), 1.7 * 2 * 40 * 0.99)

    def test_lua_refuses_small_amounts(self):
        # the Lua side: every add is guarded by the floor, never by "> 0"
        lua = S.LUA_SERVICE
        self.assertNotIn("op[5] > 0", lua)
        self.assertNotIn("__FLOOR__", lua)
        self.assertIn(f"op[5] >= {S.FLUID_FLOOR!r}", lua)
        for line in lua.splitlines():
            if "add_fluid_segment_fluid" in line:
                self.assertIn(repr(S.FLUID_FLOOR), line)


if __name__ == "__main__":
    unittest.main()
