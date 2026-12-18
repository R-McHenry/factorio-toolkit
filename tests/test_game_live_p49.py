"""Pass 49 against a private game: a bill and two gated makers (fk/library/stock.fk; Y5, Y8).

A small powered design is pasted: a StockReader (a roboport reading its network's contents), a
storage chest in its network, a Bill of 100 iron plates and 20 gears, a NetMaker that obeys the
bill's `go` and one that obeys its `short`. With the network empty, `short` is on and `go` off:
the first maker's hand is disabled and the second's enabled. Once the chest holds the bill, it
is the other way round.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, in a folder under ``C:\\fk\\.game\\lib49``, stopped in ``tearDownClass``; about 15 s.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

AT = (320, 80, 0)                  # where the design is pasted on the lab surface

RIG = """\
# free power and a storage chest of the roboport's network (the test's own)
power: electric-energy-interface 1,1
store: storage-chest 2,0
"""

DESIGN = """\
import StockReader, Bill, NetMaker from "stock.fk"
module Rig box (0, 0) (2, 1) {
  c = Literal<file="rig.ent"> @(0, 0)
}
rp = StockReader @(0, 0)
rig = Rig @(3, -2)
kit = Bill<bill=[{index: 1, type: item, name: iron-plate, quality: normal, comparator: "=", count: 100},
                 {index: 2, type: item, name: iron-gear-wheel, quality: normal, comparator: "=", count: 20}]> @(7, 0)
mk = NetMaker<recipe=iron-gear-wheel, sig=signal-G, sigtype=virtual, cmp=">", limit=0> @(14, 0)
mk2 = NetMaker<recipe=iron-gear-wheel, sig=signal-S, sigtype=virtual, cmp=">", limit=0> @(18, 0)
wire stock red: rp.stock -> kit.stock
wire go red: kit.go -> mk.gate
wire short red: kit.short -> mk2.gate
"""

#: "G S disabledA disabledB statusA statusB plates" for the hands at (x1, y) and (x2, y)
READ = r"""
local s = game.get_surface('lab')
local function at(name, x, y) return s.find_entities_filtered{name = name, position = {x + 0.5, y + 0.5}}[1] end
local function sig(e, t, n)
  local net = e and e.get_circuit_network(defines.wire_connector_id.circuit_red)
  return net and net.get_signal({type = t, name = n}) or 0
end
local names = {}
for k, v in pairs(defines.entity_status) do names[v] = k end
local a, b, r = at('inserter', %d, %d), at('inserter', %d, %d), at('roboport', %d, %d)
rcon.print(sig(a, 'virtual', 'signal-G') .. ' ' .. sig(b, 'virtual', 'signal-S') .. ' ' ..
  tostring(a.get_control_behavior().disabled) .. ' ' .. tostring(b.get_control_behavior().disabled) ..
  ' ' .. (names[a.status] or '?') .. ' ' .. (names[b.status] or '?') .. ' ' .. sig(r, 'item', 'iron-plate'))
"""
FILL = r"""
local s = game.get_surface('lab')
local c = s.find_entities_filtered{name = 'storage-chest', position = {%d + 0.5, %d + 0.5}}[1]
c.insert{name = 'iron-plate', count = 100}
c.insert{name = 'iron-gear-wheel', count = 20}
rcon.print(c.get_item_count('iron-plate'))
"""


def design_and_layout(cat, folder):
    """The design elaborated in ``folder``, with the power cover's poles and its wires placed."""
    from fk.circuits.place import place_wires
    from fk.covers.power import place_poles
    from fk.design import elaborate
    from fk.layout.ops import merge
    with open(os.path.join(folder, "rig.ent"), "w", encoding="utf-8") as f:
        f.write(RIG)
    path = os.path.join(folder, "bill.fk")
    with open(path, "w", encoding="utf-8") as f:
        f.write(DESIGN)
    d = elaborate(path, catalog=cat)
    lay = merge(d.layout, place_poles(d.layout, catalog=cat).layout)
    return d, place_wires(d, lay, catalog=cat)


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveBill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        base = os.path.join(game_root(), "lib49")
        os.makedirs(base, exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="live-", dir=base)
        cls.game = pgame.start(cls.folder, factorio=EXE)       # stops what it started on failure

    @classmethod
    def tearDownClass(cls):
        from fk.planner import game as pgame
        try:
            cls.game.stop()
        finally:
            gone = pgame.running(cls.folder) is None
            for _ in range(20 if gone else 0):
                shutil.rmtree(cls.folder, ignore_errors=True)
                if not os.path.exists(cls.folder):
                    break
                time.sleep(0.25)
            assert gone, f"the planner of {cls.folder} still runs"

    def test_Y8_the_bill_opens_one_maker_and_shuts_the_other(self):
        """Y8 Y5: empty network: short on, go off (the go maker's hand disabled, the short
        maker's enabled); the chest filled with the bill: go on, short off, the other way."""
        from fk.game import write as gwrite
        d, wired = design_and_layout(self.cat, self.folder)
        self.assertEqual([f.text() for f in d.findings], [])
        self.assertEqual(wired.findings, ())
        ch = gwrite.paste(self.game, wired.layout, AT, name="bill", forced=True, catalog=self.cat)
        self.assertEqual([f.text() for f in ch.findings if not f.warning], [])
        x, y = AT[0], AT[1]
        args = (x + 15, y - 2, x + 19, y - 2, x, y)
        self.game.run_to(self.game.tick() + 30)
        before = self.game.lua(READ % args).split()
        self.game.lua(FILL % (x + 5, y - 2))
        self.game.run_to(self.game.tick() + 30)
        after = self.game.lua(READ % args).split()
        print("\nbefore", before, "\nafter ", after)
        self.assertEqual(before[:4], ["0", "1", "true", "false"])
        self.assertEqual(after[:4], ["1", "0", "false", "true"])
        self.assertEqual(after[6], "100")


if __name__ == "__main__":
    unittest.main()
