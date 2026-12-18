"""Pass 58 against a private game: the library's Refill, Drain and Duty (fk/library/stock.fk).

A small powered design is pasted: a StockReader (a roboport reading its network's contents), a
storage chest in its network, Refill<iron-plate, low=100, high=200> (out signal-E), Drain<
iron-plate, low=100, high=200> (out signal-D) and Duty<period=60, on=20> (out signal-U), each out
wired red to the gate of a NetMaker of its own, so the signal is read on the maker's hand's red
network, with whether the hand is disabled.

The stock is driven by setting the chest's plates: 0, 150, 250, 150, 50, 150. Refill is on below
the band and holds on the way up (on, on, off, off, on, on); Drain the other way round (off, off,
on, on, off, off); each gated hand is disabled exactly when its signal is 0. Duty, read every tick
for 240 ticks, is on for 20 of each 60, in runs of exactly 20 on and 40 off.

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, in a folder under ``C:\\fk\\.game\\lib58``, stopped in ``tearDownClass``; about 15 s.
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
import StockReader, Refill, Drain, Duty, NetMaker from "stock.fk"
module Rig box (0, 0) (2, 1) {
  c = Literal<file="rig.ent"> @(0, 0)
}
rp = StockReader @(0, 0)
rig = Rig @(3, -2)
ref = Refill<item=iron-plate, low=100, high=200, out=signal-E> @(7, 0)
drn = Drain<item=iron-plate, low=100, high=200, out=signal-D> @(9, 0)
dut = Duty<period=60, on=20, out=signal-U> @(11, 0)
mk1 = NetMaker<recipe=iron-gear-wheel, sig=signal-E, sigtype=virtual, cmp=">", limit=0> @(16, 0)
mk2 = NetMaker<recipe=iron-gear-wheel, sig=signal-D, sigtype=virtual, cmp=">", limit=0> @(20, 0)
mk3 = NetMaker<recipe=iron-gear-wheel, sig=signal-U, sigtype=virtual, cmp=">", limit=0> @(24, 0)
wire stock red: rp.stock -> ref.stock, drn.stock
wire e red: ref.enable -> mk1.gate
wire d red: drn.enable -> mk2.gate
wire u red: dut.enable -> mk3.gate
"""

HEAD = r"""
local s = game.get_surface('lab')
local function at(name, x, y) return s.find_entities_filtered{name = name, position = {x + 0.5, y + 0.5}}[1] end
local function sig(e, t, n)
  local net = e and e.get_circuit_network(defines.wire_connector_id.circuit_red)
  return net and net.get_signal({type = t, name = n}) or 0
end
"""
#: "E D U disabled1 disabled2 disabled3 plates" for the three hands and the roboport
READ = HEAD + r"""
local a, b, c, r = at('inserter', %d, %d), at('inserter', %d, %d), at('inserter', %d, %d), at('roboport', %d, %d)
rcon.print(sig(a, 'virtual', 'signal-E') .. ' ' .. sig(b, 'virtual', 'signal-D') .. ' ' ..
  sig(c, 'virtual', 'signal-U') .. ' ' .. tostring(a.get_control_behavior().disabled) .. ' ' ..
  tostring(b.get_control_behavior().disabled) .. ' ' .. tostring(c.get_control_behavior().disabled) ..
  ' ' .. sig(r, 'item', 'iron-plate'))
"""
#: set the chest's iron plates to a count (the test drives the stock)
SET = HEAD + r"""
local c = at('storage-chest', %d, %d)
local have = c.get_item_count('iron-plate')
local want = %d
if want > have then c.insert{name = 'iron-plate', count = want - have}
elseif want < have then c.remove_item{name = 'iron-plate', count = have - want} end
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
    path = os.path.join(folder, "bands.fk")         # not stock.fk: that name is the import
    with open(path, "w", encoding="utf-8") as f:
        f.write(DESIGN)
    d = elaborate(path, catalog=cat)
    lay = merge(d.layout, place_poles(d.layout, catalog=cat).layout)
    return d, place_wires(d, lay, catalog=cat)


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveStock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game import write as gwrite
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        base = os.path.join(game_root(), "lib58")
        os.makedirs(base, exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="live-", dir=base)
        cls.game = pgame.start(cls.folder, factorio=EXE)       # stops what it started on failure
        try:
            cls.design, wired = design_and_layout(cls.cat, cls.folder)
            cls.wire_findings = wired.findings
            cls.paste = gwrite.paste(cls.game, wired.layout, AT, name="stock", forced=True,
                                     catalog=cls.cat)
        except BaseException:
            cls.tearDownClass()
            raise
        x, y = AT[0], AT[1]
        cls.args = (x + 17, y - 2, x + 21, y - 2, x + 25, y - 2, x, y)
        cls.chest = (x + 5, y - 2)
        cls.game.run_to(cls.game.tick() + 30)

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

    def read(self):
        return self.game.lua(READ % self.args).split()

    def test_Y5_the_design_pastes_clean(self):
        # the constant and the clock of Duty share their wire on purpose: a warning of the
        # library's own module, nothing else
        self.assertEqual([f.text() for f in self.design.findings if not f.warning], [])
        self.assertEqual(self.wire_findings, ())
        self.assertEqual([f.text() for f in self.paste.findings if not f.warning], [])

    def test_Y5_refill_and_drain_hold_their_band(self):
        """Y5: Refill on below 100 and on the way up to 200, off above 200 and on the way down
        to 100; Drain the other way round; each gated hand disabled exactly when its signal is
        0; the roboport reads the chest's plates."""
        expect = [(0, 1, 0), (150, 1, 0), (250, 0, 1), (150, 0, 1), (50, 1, 0), (150, 1, 0)]
        seen = []
        for n, e_want, d_want in expect:
            self.game.lua(SET % (self.chest[0], self.chest[1], n))
            self.game.run_to(self.game.tick() + 30)
            r = self.read()
            seen.append((n, r))
            self.assertEqual((int(r[0]), int(r[1])), (e_want, d_want), seen)
            self.assertEqual(r[3], "false" if e_want else "true", seen)
            self.assertEqual(r[4], "false" if d_want else "true", seen)
            self.assertEqual(int(r[6]), n, seen)
        print("\nstock, E D U hand1 hand2 hand3 plates:", seen)

    def test_Y5_duty_is_on_20_of_each_60_ticks(self):
        trace = []
        for _ in range(240):
            self.game.run_to(self.game.tick() + 1)
            trace.append(1 if int(self.read()[2]) else 0)
        runs = []
        for v in trace:
            if runs and runs[-1][0] == v:
                runs[-1][1] += 1
            else:
                runs.append([v, 1])
        print("\nDuty: on", sum(trace), "of 240 ticks; runs:", [tuple(r) for r in runs])
        self.assertTrue(76 <= sum(trace) <= 84, runs)
        for v, n in runs[1:-1]:                     # the first and last runs are cut by the read
            self.assertEqual(n, 20 if v else 40, runs)


if __name__ == "__main__":
    unittest.main()
