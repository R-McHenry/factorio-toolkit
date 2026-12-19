"""The library's power pieces (fk/library/power.fk): M41 and N5.

Two designs are compiled as a player writes them, with no effort asked: a pump, a boiler and two
engines, and the steam set of ``fk help design`` (a Stack of SteamCell). Each is routed and
judged complete, and its water runs in plain pipes on the surface.

The live test places the kit's nuclear plant by the recipe of ``fk help start`` on a planner
begun fresh from a kickoff, pastes it as ghosts, lets the robots construct it, and reads the
turbines in the second night, when no solar panel makes power. Skipped unless env
``FK_FACTORIO`` names the game's executable and ``FK_LIVE=1``. One server, in a folder of its own
under the repo's ``.game``, stopped in ``tearDownClass``; about 45 s.
"""
import os
import shutil
import tempfile
import time
import unittest

from tests import _judgekit as kit

EXE = os.environ.get("FK_FACTORIO")
LIVE = os.environ.get("FK_LIVE") == "1" and bool(EXE) and os.path.exists(EXE or "")

ENGINES = """\
import OffshorePump, Boiler, SteamEngine from "power.fk"
import Chest from "machines.fk"
pump = OffshorePump @(40, 6, rot 1)
b = Boiler<fuel=coal> @(10, 0)
e1 = SteamEngine @(10, -4)
e2 = SteamEngine @(10, -9)
store = Chest @(4, 6)
net water: pump.out -> b.water
net steam: b.steam -> e1.steam, e2.steam
net coal: store.take -> b.fuel
"""

STEAM_SET = """\
import OffshorePump, SteamCell from "power.fk"
import Chest from "machines.fk"
pump = OffshorePump @(40, 6, rot 1)
steam = Stack<cell=SteamCell, n=2, fuel=coal> @(10, 0)
store = Chest @(4, 6)
net water: pump.out -> steam[*].water
net coal: store.take -> steam[0].fuel_in
"""

#: the same set inside a module of the player's own: its inlet pipe on the cell inside its
#: water port, the boilers behind it
WRAPPED = """\
import OffshorePump, SteamCell from "power.fk"
module SteamSet<n = 2, fuel = []> box (-2, -11) ($n * 3 - 2, 2) {
  c = Literal<file="inlet.ent"> @(0, 0)
  row = Stack<cell=SteamCell, n=$n, fuel=$fuel> @(0, 0)
  port water: in water @(-2, 0, w)
  net w: water -> row[*].water
}
pump = OffshorePump @(-14, 6, rot 3)
steam = SteamSet<n=2, fuel=coal> @(0, 0)
net water: pump.out -> steam.water
"""

PLANT = """\
import StarterPlant, OffshorePump from "power.fk"
plant = StarterPlant @(%d, %d)
pump = OffshorePump @(%d, %d, rot %d)
net water: pump.out -> plant.water
"""

#: "turbines joules-made-last-tick reactor-temperature exchangers-making-steam ghosts"
READ = r"""
local s = game.get_surface('%s')
local made, turbines = 0, s.find_entities_filtered{name = 'steam-turbine'}
for _, e in pairs(turbines) do made = made + e.energy_generated_last_tick end
local r = s.find_entities_filtered{name = 'nuclear-reactor'}[1]
local hot = 0
for _, e in pairs(s.find_entities_filtered{name = 'heat-exchanger'}) do
  if e.temperature >= 500 then hot = hot + 1 end
end
rcon.print(#turbines .. ' ' .. made .. ' ' .. (r and r.temperature or -1) .. ' ' .. hot .. ' ' ..
  s.count_entities_filtered{type = 'entity-ghost'})
"""


def setUpModule():
    """F2: the coal reaches the boiler through a hand, so the force is stated."""
    from fk import force
    force.force("all")


def tearDownModule():
    from fk import force
    force.clear()


def compiled(src, files=None):
    """``src`` elaborated, routed with no option and judged: (design, routed, judged)."""
    d = kit.design(src, files, head=False)
    t = kit.asks(d)
    r = kit.route(d, table=t)
    return d, r, kit.judge(d, r.layout, t, routed=r)


def carried(judged):
    """{net: (routed, connected and met, what its route can carry)}"""
    return {n.net: (n.routed and n.connected and n.met and not n.leaks, round(n.got, 2))
            for n in judged.nets}


class Power(unittest.TestCase):
    def test_M41_a_pump_a_boiler_and_two_engines_are_routed_and_judged_complete(self):
        """M41: the boiler's water is a pipe to its fluid box, its steam reaches the engine
        standing on it and the engine behind that one with nothing placed. N5: the 30 cells
        of water are plain pipes."""
        _d, r, j = compiled(ENGINES)
        self.assertTrue(j.verdict.complete, [f.text() for f in j.findings if not f.warning])
        self.assertEqual(carried(j), {"water": (True, 60.0), "steam": (True, 60.0),
                                      "coal": (True, 0.45)})
        pieces = kit.counts(r.layout, "~water")
        self.assertEqual(set(pieces), {"pipe"}, pieces)
        self.assertEqual(kit.counts(r.layout, "~steam"), {})

    def test_M41_M42_the_steam_set_of_the_help_page_compiles_complete(self):
        """A Stack of SteamCell: one net waters every boiler through the boxes side by side, the
        coal goes from cell to cell on the cells' own belt, and each cell's steam is judged.
        M42: the same set behind a module's own inlet pipe on the cell inside its water port."""
        _d, r, j = compiled(STEAM_SET)
        self.assertTrue(j.verdict.complete, [f.text() for f in j.findings if not f.warning])
        self.assertEqual(carried(j), {"water": (True, 120.0), "coal": (True, 0.9),
                                      "steam/0/steam": (True, 60.0),
                                      "steam/1/steam": (True, 60.0)})
        self.assertEqual(set(kit.counts(r.layout, "~water")), {"pipe"})
        _d, r, j = compiled(WRAPPED, {"inlet.ent": "inlet: pipe -2,0\n"})
        self.assertTrue(j.verdict.complete, [f.text() for f in j.findings if not f.warning])
        self.assertEqual(carried(j)["water"], (True, 120.0))
        self.assertEqual(set(kit.counts(r.layout, "~water")), {"pipe"})


@unittest.skipUnless(LIVE, "needs FK_FACTORIO and FK_LIVE=1")
class LivePlant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fk.game.server import game_root
        from fk.planner import game as pgame
        os.makedirs(game_root(), exist_ok=True)
        cls.folder = tempfile.mkdtemp(prefix="tests-power-", dir=game_root())
        cls.game = pgame.start(cls.folder, kickoff=True, factorio=EXE)  # stops itself on failure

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

    def test_M41_the_kits_plant_is_constructed_by_robots_and_its_turbines_make_power(self):
        from fk import api
        from fk.game import read as gread, write as gwrite
        g, cat = self.game, kit.cat()
        ground = api.terrain_from_game(g, "-60,-50,40,30")
        stands = gread.read(g, catalog=cat)
        port = next(e for e in stands.layout.entities.values() if e.name == "roboport")
        rx, ry = stands.layout.xy(port)
        # the pump on the shore nearest the roboport, the plant's fuel chest 24 cells from it
        (px, py), pd = min(api.pump_places(ground),
                           key=lambda p: max(abs(p[0][0] - rx), abs(p[0][1] - ry)))
        off = set(ground.blocking()) | ground.cliffs | ground.trees
        for e in stands.layout.entities.values():
            off |= set(stands.layout.cells(cat, e))
        off = frozenset(off)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "plant.fk")
            with open(path, "w", encoding="utf-8") as f:
                f.write(PLANT % (rx - 20, ry - 22, px, py, pd // 4))
            d = api.elaborate(path)
        t = api.asks(d)
        r = api.route(d, api.standing_layout(d), t, options=api.Options(keep_off=off))
        j = api.judge(d, r.layout, t, routed=r)
        self.assertTrue(j.verdict.complete, [f.text() for f in j.findings if not f.warning])
        wired = api.place_wires(d, r.layout, keep_off=off)
        self.assertEqual([f.text() for f in wired.findings if not f.warning], [])
        layout, poles, _ports = api.join_standing(wired.layout, stands)
        cover = api.place_poles(layout, pole="medium-electric-pole", standing=poles, keep_off=off)
        layout = api.merge(layout, cover.layout)
        ch = gwrite.paste(g, layout, (0, 0, 0), name="plant", ghosts=True, catalog=cat)
        self.assertEqual([x for x in ch.lines if "short" in x or "research" in x], [])
        g.speed(1000)
        g.run_to(37500)                      # 10m25s: the middle of the second night
        turbines, made, temp, hot, ghosts = (float(v) for v in
                                             g.lua(READ % g.surface).split())
        print(f"\nplant at {rx - 20},{ry - 22}, pump at {px},{py}: {int(turbines)} turbines "
              f"make {made * 60 / 1000:.1f} kW at night, reactor {temp:.0f} degrees, "
              f"{int(hot)} exchangers hot, {int(ghosts)} ghosts left")
        self.assertEqual((turbines, hot, ghosts), (4, 2, 0))
        self.assertGreaterEqual(temp, 500)
        self.assertGreater(made, 0)


if __name__ == "__main__":
    unittest.main()
