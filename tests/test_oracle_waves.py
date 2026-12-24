"""Waves of biters against a layout in the oracle (O10): where things are put, what is refused, how a run is read; live, the example wall."""
import json
import os
import unittest
from unittest import mock

from fk import force
from fk.asks.step import asks
from fk.design.elaborate import elaborate
from fk.facts.catalog import Catalog
from fk.judge.calls import judge
from fk.oracle import waves as X
from fk.report import Misuse

LIVE = os.environ.get("FK_LIVE") == "1" and bool(os.environ.get("FK_FACTORIO"))
CAT = Catalog.load()
EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "defence")
BLACK = "physical-projectile-damage-3,weapon-shooting-speed-3,refined-flammables-1"
ROUNDS = {"gun-turret": "piercing-rounds-magazine"}


def setUpModule():
    force.force("none")


def tearDownModule():
    force.clear()


def wall(name="fire_wall"):
    """The example, its nets routed: every belt and pipe of it is the module's own."""
    from fk.api import Options, plan_routes, route, standing_layout
    d = elaborate(os.path.join(EXAMPLES, name + ".fk"))
    t = asks(d)
    base = standing_layout(d, None)
    r = route(d, base, t, options=Options(), plan=plan_routes(d, base, t))
    return d, r.layout, t, r


class Sending(unittest.TestCase):
    def test_O10_the_strip_the_base_and_the_start(self):
        land, base, start, across = X.strip((0, 0, 63, 9), "n", 60)
        self.assertEqual((land, base, start, across), ((0, -90, 63, 41), (32, 29), (32, -60), 64))
        land, base, start, across = X.strip((0, 0, 9, 63), "e", 60)
        self.assertEqual((land, base, start, across), ((-32, 0, 99, 63), (-20, 32), (69, 32), 64))

    def test_O10_what_is_refused_says_what_to_write(self):
        d, lay, _t, _r = wall()
        for kw, word in (({"waves": ()}, "size of each wave"), ({"waves": (0,)}, "size of each wave"), ({"side": "up"}, "n, e, s, w"),
                         ({"evolution": 2}, "from 0 to 1"), ({"distance": 20}, "45 tiles"), ({"ammo": {"rocket-turret": "rocket"}}, "the layout has none")):
            with self.assertRaises(Misuse) as got:
                X.run_waves(d, lay, catalog=CAT, research="none", **kw)
            self.assertIn(word, str(got.exception))

    def test_O10_how_a_run_is_read(self):
        """A game in which the first wave takes a turret and the second comes through: the third is not sent."""
        d, lay, _t, _r = wall()
        guns = [e for e in lay.entities.values() if e.name == "gun-turret"]
        x, y = X.S.game_pos(CAT, "gun-turret", lay.xy(guns[0]), lay.dir(guns[0]))
        reads = iter([{"killed": {"small-biter": 50}, "lost": [["gun-turret", x, y, 300, "big-spitter"], ["substation", 500, 500, 9, ""]], "last": 600,
                       "hurt": 90, "ammo": {"piercing-rounds-magazine": 7}, "fluid": 0, "energy": 1.25},
                      {"killed": {"small-biter": 20}, "lost": [], "last": 100, "hurt": 90, "ammo": {}, "fluid": 0, "energy": 0}])
        looks = iter([{"alive": 5, "base": 0, "dry": 2}, {"alive": 0, "base": 0, "dry": 0}, {"alive": 30, "base": 1, "dry": 0}])
        sent = []

        class Fake(mock.MagicMock):
            version = "2.1"
            __enter__ = lambda self: self                                                    # noqa: E731
            __exit__ = lambda self, *a: False                                                # noqa: E731

            def paste(self, layout, **kw):
                b = layout.box(CAT)
                things = {k: X_Thing(e.name, layout.xy(e), layout.dir(e)) for k, e in layout.entities.items()}
                return mock.MagicMock(box=(b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2), things=things)

            def force_line(self): return "force: none"

            def _send(self, lua):
                if "create_unit_group" in lua: sent.append(lua); return json.dumps({"small-biter": 50})
                if "killed = r.killed" in lua: return json.dumps(next(reads))
                if "alive = alive" in lua: return json.dumps(next(looks))
                return str(len(lay.entities))

        class X_Thing:
            def __init__(self, name, cell, d): self.name, self.cell, self.d = name, cell, d
        with mock.patch.object(X, "Oracle", Fake):
            m = X.run_waves(d, lay, waves=(50, 50, 50), catalog=CAT, research="none")
        self.assertEqual(len(sent), 2)
        self.assertFalse(m.held)
        self.assertEqual([(w.held, w.killed, w.lost, w.base) for w in m.waves], [(True, 50, (("gun-turret", 1),), 0), (False, 20, (), 1)])
        self.assertEqual([(n, w, s) for n, _at, w, s in m.lost], [("gun-turret", 1, 5.0)])       # what is not of the layout is not counted
        self.assertEqual([f.code for f in m.findings], ["turret-empty", "line-lost"])
        said = "\n".join(m.lines)
        self.assertIn("7 piercing-rounds-magazine", said)
        self.assertIn("LOST after 1 s", said)
        self.assertIn("up to 2 turrets at once had nothing to shoot, in 1 of the 2 seconds", said)

    def test_O10_M29_the_library_wall_joins_end_to_end(self):
        d, lay, t, r = wall()
        j = judge(d, lay, t, routed=r)
        self.assertTrue(j.verdict.complete, j.lines)
        self.assertFalse([f.text() for f in d.findings if not getattr(f, "warning", False)])
        count = {}
        for e in lay.entities.values():
            count[e.name] = count.get(e.name, 0) + 1
        self.assertEqual((count["flamethrower-turret"], count["gun-turret"], count["stone-wall"]), (8, 16, 128))


    def test_O10_M47_the_mined_wall_is_the_other_behind_mines(self):
        d, lay, t, r = wall("mined_wall")
        self.assertTrue(judge(d, lay, t, routed=r).verdict.complete)
        mines = {lay.xy(e) for e in lay.entities.values() if e.name == "land-mine"}
        self.assertEqual(len(mines), 128)
        self.assertEqual({y for _x, y in mines}, {0, 2, 4, 6})
        self.assertEqual(min(lay.xy(e)[1] for e in lay.entities.values() if e.name == "stone-wall"), 10)

    def test_O10_M40_the_keeper_holds_its_chest_back_and_switches_the_lasers(self):
        """The chest is in the network while the clock is past `wait`, the switch on while it is not, and the clock hangs on the tank."""
        from fk.api import place_wires
        d, lay, t, r = wall("kept_wall")
        self.assertTrue(judge(d, lay, t, routed=r).verdict.complete)
        e = {k.rsplit("/", 1)[-1]: (k, dict(x.attrs)) for k, x in lay.entities.items() if k.startswith("keep/")}
        text = str(e["stock"][1]) + str(e["sw"][1])
        self.assertIn("circuit_condition_enabled", text)
        self.assertEqual(text.count("signal-T"), 2)
        self.assertEqual(text.count("900"), 2)
        w = place_wires(d, lay)
        self.assertFalse([f.text() for f in w.findings])

    def test_O10_robots_need_a_port_and_a_chest(self):
        d, lay, _t, _r = wall()

        class Fake(mock.MagicMock):
            __enter__ = lambda self: self                                                    # noqa: E731
            __exit__ = lambda self, *a: False                                                # noqa: E731

            def paste(self, layout, **kw):
                self.kw = kw
                b = layout.box(CAT)
                return mock.MagicMock(box=(b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2), things={})

            def _send(self, lua): return "0 0" if "a.robots" in lua else "0"
        with mock.patch.object(X, "Oracle", Fake), self.assertRaises(Misuse) as got:
            X.run_waves(d, lay, catalog=CAT, research="none", robots=5)
        self.assertIn("0 roboports", str(got.exception))

    def test_O10_B18_the_ladder_of_scripts_hold(self):
        """It climbs until no seed holds, and prices what a wave takes."""
        from scripts.hold import holds
        d, lay, _t, _r = wall()

        def run(design, layout, waves, seed, **kw):
            n = waves[0]
            ok = n <= 100 or (n == 200 and seed == 1)
            return X.WaveRun(held=ok, waves=(X.Wave(size=n, held=ok, lost=(("gun-turret", 1),), ammo=(("piercing-rounds-magazine", 2),), hurt=600, energy=8),))
        got = holds(d, lay, sizes=(50, 100, 200, 400, 800), run=run)
        self.assertEqual((got.holds, got.most, got.front, [r.held for r in got.rungs]), (100, False, 64, [3, 3, 1, 0]))
        self.assertAlmostEqual(got.rungs[0].toll, 50 + 2 * 7.5 + 9 + 2, places=1)


@unittest.skipUnless(LIVE, "a real game: set FK_FACTORIO to factorio.exe and FK_LIVE=1")
class LiveWaves(unittest.TestCase):
    def test_O10_the_example_holds_and_a_wall_with_no_turret_does_not(self):
        d, lay, _t, _r = wall()
        m = X.run_waves(d, lay, waves=(100, 200), evolution=0.45, ammo=ROUNDS, fluid="crude-oil", research=BLACK, catalog=CAT)
        self.assertTrue(m.held, m.lines)
        self.assertEqual([w.killed for w in m.waves], [100, 200])
        again = X.run_waves(d, lay, waves=(100, 200), evolution=0.45, ammo=ROUNDS, fluid="crude-oil", research=BLACK, catalog=CAT)
        self.assertEqual(m.waves, again.waves)                                                # O4: the same call, the same result
        bare = lay.with_entities(remove=[k for k, e in lay.entities.items() if "turret" in e.name])
        m = X.run_waves(d, bare, waves=(30,), evolution=0.45, research="none", catalog=CAT)
        self.assertFalse(m.held)
        self.assertIn("line-lost", [f.code for f in m.findings])

    def test_O10_M40_robots_wait_for_the_fire_to_go_out(self):
        """The kept wall against one wave, robots mending after it; its lasers' switch and its chest are driven by the tank alone."""
        from fk.api import merge, place_poles, place_wires, power_ids, power_switches
        d, lay, t, _r = wall("kept_wall")
        lay = place_wires(d, lay).layout
        lay = merge(lay, place_poles(lay, ids=power_ids(d, lay), switches=power_switches(d)).layout)
        m = X.run_waves(d, lay, waves=(200,), evolution=0.45, table=t, warmup=200, research=BLACK + ",worker-robots-speed-2", catalog=CAT,
                        robots=25, stock={"land-mine": 300, "repair-pack": 50}, rest=75)
        self.assertTrue(m.held, m.lines)
        self.assertGreater(dict(m.waves[0].lost)["land-mine"], 20)
        self.assertEqual(m.waves[0].robots, 0, m.lines)
        self.assertLess(dict(m.waves[0].missing).get("land-mine", 0), 10, m.lines)

    def test_O10_the_designs_own_belt_and_pipe_feed_it(self):
        d, lay, t, _r = wall()
        m = X.run_waves(d, lay, waves=(200,), evolution=0.45, table=t, warmup=120, research=BLACK, catalog=CAT)
        self.assertTrue(m.held, m.lines)
        self.assertNotIn("turret-empty", [f.code for f in m.findings])
        self.assertIn("own nets brought is not counted", m.lines[1])


if __name__ == "__main__":
    unittest.main()
