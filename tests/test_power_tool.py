"""Power and roboports as tools a build script calls (12-08, agreed with Rory): power.poles,
power.check, robots.ports, robots.reach, stock.bill / read / short, Layout.with_, and the example
build script agent/docs/examples/build-power.py on the template game.

Offline, no router for the geometry; the example builds route two small nets. About ten seconds.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import fkp, power, robots, stock  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()
MEDIUM = "medium-electric-pole"


def two_machines():
    """Two assemblers and a plant pole to the east, in a 30x12 frame (origin cells)."""
    lay = fkp.Layout("factory", "t", box=(0, 0, 29, 11))
    lay.put("m/a", "assembling-machine-1", 3, 3, 0)
    lay.put("m/b", "assembling-machine-1", 12, 3, 0)
    lay.put("plant/p0", MEDIUM, 25, 8)
    for owner in ("m", "plant"):
        lay.covers[owner] = fkp.Cover(owner, "power", {})     # (owners for the invariants)
    return lay


class Poles(unittest.TestCase):
    def test_powers_two_machines_joined_to_the_root(self):
        lay = two_machines()
        before = fkp.dumps(lay)
        got = power.poles(lay, CAT, roots=["plant/p0"])
        self.assertEqual(fkp.dumps(lay), before)                 # the layout is not changed
        self.assertEqual(got.unpowered, [])
        self.assertEqual(got.networks, 1)
        self.assertEqual(got.bill, {MEDIUM: len(got.poles)})
        self.assertTrue(all(p.key.startswith("power/pole") for p in got.poles))
        self.assertEqual(got.poles, power.poles(lay, CAT, roots=["plant/p0"]).poles)
        built = lay.with_(got)
        self.assertEqual(built.covers["power"].kind, "power")
        self.assertEqual(fkp.invariants(built, CAT), [])
        self.assertEqual(power.check(built, CAT).unpowered, [])

    def test_a_kept_pole_stays_where_it_stands(self):
        lay = two_machines()
        lay = lay.with_([lay.entity("mine/p", "small-electric-pole", 5, 1)])
        lay.covers["mine"] = fkp.Cover("mine", "power", {})
        got = power.poles(lay, CAT, roots=["plant/p0"])
        self.assertNotIn("mine/p", [p.key for p in got.poles])
        built = lay.with_(got)
        self.assertEqual(built.entities["mine/p"], lay.entities["mine/p"])
        self.assertEqual(got.networks, 1)
        # outside keep, it is laid without and set aside for the script to take out
        aside = power.poles(lay, CAT, roots=["plant/p0"], keep=[])
        self.assertEqual(aside.set_aside, ["mine/p"])
        self.assertNotIn("mine/p", lay.with_(aside).entities)

    def test_the_second_kind_only_where_the_first_has_no_spot(self):
        # a one-tile column beside the machine: no 2x2 substation fits, a small pole does
        lay = fkp.Layout("factory", "n", box=(0, 0, 3, 2))
        lay.put("m/a", "assembling-machine-1", 1, 1, 0)
        got = power.poles(lay, CAT, kinds=("substation", "small-electric-pole"))
        self.assertEqual(got.unpowered, [])
        self.assertEqual(got.bill, {"small-electric-pole": 1})

    def test_a_boxed_in_machine_is_unpowered_with_a_reason(self):
        lay = fkp.Layout("factory", "b", box=(0, 0, 2, 2))
        lay.put("m/a", "assembling-machine-1", 1, 1, 0)
        got = power.poles(lay, CAT)
        self.assertEqual(got.poles, [])
        self.assertEqual([k for k, _why in got.unpowered], ["m/a"])
        self.assertIn("frame", got.unpowered[0][1])


class Check(unittest.TestCase):
    def test_unpowered_machines_and_separate_networks(self):
        lay = two_machines()
        lay = lay.with_([lay.entity("x/p", MEDIUM, 3, 6)])
        lay.covers["x"] = fkp.Cover("x", "power", {})
        got = power.check(lay, CAT)
        self.assertEqual([k for k, _w in got.unpowered], ["m/b"])
        self.assertIn("nearest", got.unpowered[0][1])
        self.assertEqual(got.networks, 2)
        self.assertEqual(got.splits, [["x/p"]])
        self.assertEqual((got.new, got.bill), ([], {}))


class Ports(unittest.TestCase):
    def test_a_roboport_for_the_chest_and_what_it_reaches(self):
        lay = two_machines()
        lay = lay.with_([lay.entity("c/r", "requester-chest", 5, 9)])
        lay.covers["c"] = fkp.Cover("c", "robots", {})
        got = robots.ports(lay, CAT, mode="logistic")
        self.assertEqual(got.uncovered, [])
        self.assertEqual(got.bill, {"roboport": 1})
        self.assertEqual([p.key for p in got.ports], ["robots/port0"])
        self.assertEqual(robots.ports(lay.with_(got), CAT, mode="logistic").ports, [])   # it reaches the chest
        # nothing out of its construction area in a 30x12 frame; without it, everything is
        self.assertEqual(robots.reach(lay.with_(got), CAT), [])
        self.assertEqual(len(robots.reach(lay, CAT)), len(lay.entities))

    def test_a_chest_no_spot_reaches(self):
        lay = fkp.Layout("factory", "c", box=(0, 0, 1, 1))
        lay.put("c/r", "requester-chest", 0, 0)
        got = robots.ports(lay, CAT, mode="logistic")
        self.assertEqual([k for k, _w in got.uncovered], ["c/r"])


class Stock(unittest.TestCase):
    def test_bill_and_short(self):
        lay = two_machines()
        self.assertEqual(stock.bill(lay, CAT), {"assembling-machine-1": 2, MEDIUM: 1})
        self.assertEqual(stock.short({MEDIUM: 5}, {MEDIUM: 2}), {MEDIUM: 3})
        self.assertEqual(stock.short({MEDIUM: 5}, {MEDIUM: 9}), {})
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(stock.read(d))
            os.makedirs(os.path.join(d, "out"))
            with open(os.path.join(d, "out", "stock.json"), "w") as fh:
                json.dump({"stock": {MEDIUM: 4}, "read_at": time.time()}, fh)
            self.assertEqual(stock.read(d).items, {MEDIUM: 4})


GEARS = """
inbox = Chest<requester, item=iron-plate, rate=1.25/s> @(62, 2)
gears = AsmRow<n=2, recipe=iron-gear-wheel>           @(66, 2)
box   = Chest<provider, limit=4>                      @(62, 12)

net plates_in: inbox -> gears
net gear:      gears -> box
"""


class TheExample(unittest.TestCase):
    """build-power.py on the template game: as it is, and with a small factory 60 tiles east of
    the kit, which needs a roboport and a pole line to the plant's."""

    def build(self, game):
        env = dict(os.environ, PYTHONPATH=ROOT)
        p = subprocess.run([sys.executable, "-m", "fkcore", "build", "build-power.py"],
                            cwd=game, env=env, capture_output=True, text=True,
                           timeout=300)
        with open(os.path.join(game, "out", "judge.txt"), encoding="utf-8") as fh:
            verdict = fh.read().strip().splitlines()[-1]
        with open(os.path.join(game, "out", "report_checks.txt"), encoding="utf-8") as fh:
            checks = fh.read()
        return p.returncode, p.stdout + p.stderr, verdict, checks

    def game(self, d, extra=""):
        game = os.path.join(d, "game")
        shutil.copytree(os.path.join(ROOT, "kickoff", "template", "game"), game)
        shutil.copy(os.path.join(ROOT, "agent", "docs", "examples", "build-power.py"), game)
        if extra:
            with open(os.path.join(game, "world.fk"), "a", encoding="utf-8") as fh:
                fh.write(extra)
        return game

    def test_it_builds_on_the_template(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, verdict, checks = self.build(self.game(d))
            self.assertEqual(code, 0, out)
            self.assertIn("verdict: complete", verdict)
            self.assertNotIn("NO_POWER", checks)

    def test_it_powers_a_factory_and_lays_the_same_poles_next_build(self):
        """exp10 finding 20: the tools' poles are not carried over, each build lays them again
        from its own layout: the same poles under the same keys, whatever the last build
        wrote."""
        with tempfile.TemporaryDirectory() as d:
            game = self.game(d, GEARS)
            code, out, verdict, checks = self.build(game)
            self.assertEqual(code, 0, out)
            self.assertIn("verdict: complete", verdict)
            self.assertNotIn("NO_POWER", checks)
            self.assertNotIn("power-split", checks)
            lay = fkp.load(os.path.join(game, "world.fkp"))
            first = sorted((k, e.name) + lay.xy(e) for k, e in lay.entities.items()
                           if k.startswith(("power/", "robots/")))
            self.assertTrue(any(k.startswith("robots/port") for k, *_r in first))
            self.assertTrue(any(n == MEDIUM for _k, n, *_r in first))
            code, out, _verdict, _checks = self.build(game)
            self.assertEqual(code, 0, out)
            lay = fkp.load(os.path.join(game, "world.fkp"))
            self.assertEqual(sorted((k, e.name) + lay.xy(e) for k, e in lay.entities.items()
                                    if k.startswith(("power/", "robots/"))), first)
            # a last build that wrote its poles elsewhere: they are not this build's input
            path = os.path.join(game, "world.fkp")
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            pole = next(e for k, e in lay.entities.items() if k.startswith("power/pole"))
            lines = [ln for ln in text.splitlines() if not ln.startswith(f"e {pole.key} ")]
            self.assertEqual(len(lines), len(text.splitlines()) - 1)
            x, y = lay.xy(pole)
            lines.append(f"e {pole.key} {pole.name} {x + 1},{y + 3}")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(lines) + "\n")
            code, out, _verdict, _checks = self.build(game)
            self.assertEqual(code, 0, out)
            lay = fkp.load(path)
            self.assertEqual(sorted((k, e.name) + lay.xy(e) for k, e in lay.entities.items()
                                    if k.startswith(("power/", "robots/"))), first)

    def test_small_poles_when_medium_are_short(self):
        with tempfile.TemporaryDirectory() as d:
            game = self.game(d, GEARS)
            os.makedirs(os.path.join(game, "out"))
            with open(os.path.join(game, "out", "stock.json"), "w") as fh:
                json.dump({"stock": {MEDIUM: 1, "small-electric-pole": 200},
                           "read_at": time.time()}, fh)
            code, out, verdict, checks = self.build(game)
            self.assertEqual(code, 0, out)
            self.assertIn("small poles instead", out)
            self.assertNotIn("NO_POWER", checks)
            lay = fkp.load(os.path.join(game, "world.fkp"))
            names = {e.name for k, e in lay.entities.items() if k.startswith("power/")}
            self.assertEqual(names, {"small-electric-pole"})


if __name__ == "__main__":
    unittest.main()
