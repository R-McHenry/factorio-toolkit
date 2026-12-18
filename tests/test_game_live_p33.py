"""Pass 33 against a private game: a circuit wire carried on the power poles (Y18, Y9, Y13).

A small powered layout (a solar panel and a lamp 24 cells apart, the power cover's poles between
them) with a red wire from a constant combinator to the lamp, placed by ``place_wires(ride=True)``,
is pasted; the lamp's red network is read back with the combinator's signal on it, and every
pole that stands is one of the cover's (no wire-only pole).

Skipped unless env ``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server for
the module, in a folder ``tests33-live-*`` under ``C:\\fk\\.game``, stopped in ``tearDownClass``;
about 10 s.
"""
import os
import shutil
import tempfile
import time
import unittest

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

AT = (200, 40, 0)                  # where the layout is pasted on the lab surface
SIGNAL = ('{"sections":[{"filters":[{"comparator":"=","count":42,"index":1,"name":"iron-plate",'
          '"quality":"normal","type":"item"}],"index":1}]}')

#: the red network on the lamp at (x, y): the iron-plate signal, or -1 for no network
READ = r"""
local s = game.get_surface('lab')
local l = s.find_entities_filtered{name = 'small-lamp', position = {%d + 0.5, %d + 0.5}}[1]
local n = l and l.get_circuit_network(defines.wire_connector_id.circuit_red)
rcon.print(n and n.get_signal({type = 'item', name = 'iron-plate'}) or -1)
"""
#: every electric pole in the box: "name x y" lines
POLES = r"""
local out = {}
for _, e in pairs(game.get_surface('lab').find_entities_filtered{
    area = {{%d, %d}, {%d, %d}}, type = 'electric-pole'}) do
  out[#out + 1] = e.name .. ' ' .. math.floor(e.position.x) .. ' ' .. math.floor(e.position.y)
end
rcon.print(table.concat(out, '\n'))
"""


def design_and_layout(cat):
    """The design's one wire and the layout with the cover's poles and the wire placed on them."""
    from fk.circuits.place import place_wires
    from fk.covers.power import place_poles
    from fk.design import WireEnd, WireNet
    from fk.geom import Node
    from fk.layout import Layout
    from fk.layout.ops import merge
    base = Layout(name="ride", node=Node("ride"))
    lay = base.with_entities(add=[
        base.entity("s/src", "constant-combinator", 0, 0, None, {"sections": SIGNAL}),
        base.entity("s/sun", "solar-panel", 0, 2),
        base.entity("s/lamp", "small-lamp", 24, 0)])
    lay = merge(lay, place_poles(lay, catalog=cat).layout)
    net = WireNet("sig", "red", (WireEnd("s/src", ""),), (WireEnd("s/lamp", ""),))
    d = type("D", (), {"wires": {"sig": net}})()
    return place_wires(d, lay, ride=True, catalog=cat)


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LiveRide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.facts.catalog import Catalog
        from fk.game.server import game_root
        from fk.planner import game as pgame
        cls.cat = Catalog.load()
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests33-live-", dir=game_root())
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

    def test_Y18_Y9_the_reader_sees_the_driver_over_the_power_poles(self):
        """Y18 Y9 Y13: pasted, the lamp's red network carries the combinator's 42 iron plates,
        and the poles standing are exactly the cover's, none placed for the wire."""
        from fk.game import write as gwrite
        wired = design_and_layout(self.cat)
        lay = wired.layout
        self.assertEqual(wired.findings, ())
        self.assertEqual([k for k in lay.entities if k.startswith("=")], [])
        rows = [w for w in lay.wires if w.net == "sig"]
        self.assertTrue(any(w.a.startswith("+") and w.b.startswith("+") for w in rows), rows)
        ch = gwrite.paste(self.game, lay, AT, name="ride", forced=True, catalog=self.cat)
        self.assertEqual([f.text() for f in ch.findings if not f.warning], [])
        self.game.run_to(self.game.tick() + 5)
        x, y = AT[0] + 24, AT[1]
        self.assertEqual(self.game.lua(READ % (x, y)).strip(), "42")
        b = lay.box(self.cat)
        got = sorted(t.strip() for t in self.game.lua(POLES % (
            AT[0] + b[0] - 2, AT[1] + b[1] - 2, AT[0] + b[2] + 3, AT[1] + b[3] + 3)).split("\n")
            if t.strip())
        want = sorted(f"{e.name} {AT[0] + lay.xy(e)[0]} {AT[1] + lay.xy(e)[1]}"
                      for k, e in lay.entities.items() if k.startswith("+"))
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
