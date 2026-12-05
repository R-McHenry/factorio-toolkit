"""4.3.0: fk stats reads every graph the game keeps: pollution, kills, built and mined, an
electric network's power, on any surface. Fixtures are shaped like the reads on a copy of the
swarm's heron-long-313h (2.1, tick 67745170)."""
import contextlib
import io
import unittest

from fkcore import freereads, link
from fkcore import __main__ as cli

POLLUTION = {"tick": 67745170, "force": "player", "surface": "nauvis", "window": "1h",
             "source": "pollution", "pollution": 198748.4,
             "items": [{"name": "tile-proxy", "made_per_min": 0, "used_per_min": 2275.2,
                        "made": 0, "used": 136514, "made_total": 0, "used_total": 23423612},
                       {"name": "electric-mining-drill", "made_per_min": 1168.25,
                        "used_per_min": 0, "made": 70095, "used": 0, "made_total": 19775695,
                        "used_total": 0}]}

KILLS = {"tick": 67745170, "force": "player", "surface": "nauvis", "window": "1h",
         "source": "kills",
         "items": [{"name": "land-mine", "made_per_min": 9.12, "used_per_min": 12.48,
                    "made": 547, "used": 749, "made_total": 36679, "used_total": 62417},
                   {"name": "big-biter", "made_per_min": 15.87, "used_per_min": 0, "made": 952,
                    "used": 0, "made_total": 35463, "used_total": 0},
                   {"name": "laser-turret", "made_per_min": 0, "used_per_min": 3.42, "made": 0,
                    "used": 205, "made_total": 95, "used_total": 4842}]}

# the flows are J per tick: 9.62e6 J/tick is 577 MW
POWER = {"tick": 67745170, "force": "player", "surface": "nauvis", "window": "1min",
         "source": "power", "network": 1, "pole": ["medium-electric-pole", -260, -596],
         "items": [{"name": "steam-turbine", "made_per_min": 9.62e6, "used_per_min": 0,
                    "made_total": 2.618e14, "used_total": 0,
                    "made_series": [9.0e6, 1.0e7], "used_series": [0, 0]},
                   {"name": "roboport", "made_per_min": 0, "used_per_min": 2.35e6,
                    "made_total": 0, "used_total": 5.34e13,
                    "made_series": [0, 0], "used_series": [2.0e6, 2.7e6]},
                   {"name": "decider-combinator", "made_per_min": 0,
                    "used_per_min": 16.6666, "made_total": 0, "used_total": 1.72e7,
                    "made_series": [0, 0], "used_series": [16.6666, 16.6666]}]}

NETWORKS = {"tick": 67745170, "force": "player", "surface": "nauvis", "window": "1min",
            "source": "power", "items": {},
            "networks": [{"id": 5265, "poles": 180, "pole": ["medium-electric-pole", -240, -302],
                          "made": 0, "used": 0},
                         {"id": 1, "poles": 5160, "pole": ["medium-electric-pole", -260, -596],
                          "made": 9.75e6, "used": 9.72e6}]}


class StatsGraphsTest(unittest.TestCase):
    def test_pollution(self):
        lines = freereads.stats_lines(freereads.stats_from(POLLUTION))
        self.assertEqual(lines[0], "stats nauvis pollution: force player, window 1h, tick "
                                   "67745170: 2 sources (a free read: never an alert)")
        self.assertEqual(lines[1], "  pollution on nauvis now: 198748")
        self.assertEqual(lines[2].split()[:3], ["source", "emitted/min", "absorbed/min"])
        # the biggest flow first
        self.assertEqual(lines[3].split()[0], "tile-proxy")
        self.assertEqual(lines[4].split(), ["electric-mining-drill", "1168", "0", "70095", "0",
                                            "19775695", "0"])

    def test_kills(self):
        st = freereads.stats_from(KILLS)
        self.assertEqual(st.source, "kills")
        lines = freereads.stats_lines(st)
        self.assertIn("3 kinds", lines[0])
        self.assertEqual(lines[1].split()[:3], ["entity", "killed/min", "lost/min"])
        self.assertEqual([ln.split()[0] for ln in lines[2:]],
                         ["land-mine", "big-biter", "laser-turret"])

    def test_built_labels(self):
        st = freereads.stats_from(dict(KILLS, source="built"))
        self.assertEqual(freereads.stats_lines(st)[1].split()[:3],
                         ["entity", "built/min", "mined/min"])

    def test_items_unchanged(self):
        st = freereads.stats_from({"tick": 1, "force": "player", "surface": "vulcanus",
                                   "window": "1h", "items": [
                                       {"name": "tungsten-plate", "made_per_min": 54.26,
                                        "used_per_min": 9.03, "made": 3256, "used": 542,
                                        "made_total": 89076, "used_total": 45954}]})
        self.assertEqual(st.source, "item")
        lines = freereads.stats_lines(st)
        self.assertTrue(lines[0].startswith("stats vulcanus: force player, window 1h"))
        self.assertEqual(lines[1].split()[:3], ["item", "made/min", "used/min"])

    def test_power_network(self):
        lines = freereads.stats_lines(freereads.stats_from(POWER))
        self.assertEqual(lines[0], "stats nauvis power: network 1 (by the medium-electric-pole "
                                   "at -260,-596), force player, window 1min, tick 67745170: "
                                   "made 577 MW, used 141 MW (a free read: never an alert)")
        self.assertEqual(lines[2].split(), ["steam-turbine", "577", "MW", "0", "W", "262", "TJ",
                                            "0", "J"])
        self.assertEqual(lines[4].split()[:3], ["decider-combinator", "0", "W"])
        self.assertEqual(lines[4].split()[3:5], ["1", "kW"])
        self.assertIn("2 points of 30 s each", lines[5])
        self.assertEqual(lines[6].split(), ["steam-turbine", "made", "540MW", "600MW"])
        self.assertEqual(lines[9].split(), ["roboport", "used", "120MW", "162MW"])

    def test_power_networks(self):
        lines = freereads.stats_lines(freereads.stats_from(NETWORKS))
        self.assertIn("2 electric networks", lines[0])
        self.assertEqual(lines[2].split(), ["1", "5160", "585", "MW", "583", "MW",
                                            "medium-electric-pole", "at", "-260,-596"])
        self.assertEqual(lines[3].split()[:2], ["5265", "180"])
        self.assertIn("--network ID", lines[-1])

    def test_power_why(self):
        st = freereads.stats_from({"tick": 5, "force": "player", "surface": "nauvis",
                                   "window": "1min", "source": "power", "items": {},
                                   "why": "no electric network 999 on nauvis"})
        self.assertEqual(freereads.stats_lines(st), [
            "stats nauvis power: force player, tick 5: no electric network 999 on nauvis"])

    def test_watts(self):
        self.assertEqual(freereads.watts(9.62e6), "577 MW")
        self.assertEqual(freereads.watts(16.6666), "1 kW")
        self.assertEqual(freereads.watts(0), "0 W")

    def test_lua_per_source(self):
        cases = {"pollution": "game.get_pollution_statistics(s)",
                 "kills": "f.get_kill_count_statistics(s)",
                 "built": "f.get_entity_build_count_statistics(s)",
                 "fluid": "f.get_fluid_production_statistics(s)",
                 "item": "f.get_item_production_statistics(s)"}
        for source, stat in cases.items():
            lua = link.lua_stats("player", "vulcanus", None, "1h", "t", source=source, series=5)
            self.assertIn(f"local st = {stat}", lua)
            self.assertIn('game.get_surface("vulcanus")', lua)
            link.assert_safe(lua)
        self.assertIn("s.get_total_pollution()",
                      link.lua_stats("player", "nauvis", source="pollution"))
        # only items and fluids are checked against prototypes (kills name entities)
        self.assertIn("prototypes.item[n]", link.lua_stats("player", "nauvis"))
        self.assertNotIn("prototypes.", link.lua_stats("player", "nauvis", source="kills"))

    def test_lua_power(self):
        listing = link.lua_stats("player", "nauvis", source="power")
        self.assertIn("out.networks = list", listing)
        self.assertIn("pole.electric_network_statistics", listing)
        # a network's output is what it made: made reads the output side
        self.assertIn("made_total = st.get_output_count(n)", listing)
        by_id = link.lua_stats("player", "nauvis", source="power", network=5265)
        self.assertIn("local nets, want = {}, 5265", by_id)
        at = link.lua_stats("player", "nauvis", source="power", at=(-260, -596), series=10)
        self.assertIn("within 1.5 tiles of -260,-596", at)
        self.assertIn("count = false", at)
        for lua in (listing, by_id, at):
            link.assert_safe(lua)
            for line in lua.splitlines():
                code = line.strip()
                self.assertFalse("--" in code and not code.startswith("--"), code)
        with self.assertRaises(link.LinkError):
            link.stats(None, "player", "nauvis", source="heat")

    def test_cli_refusals(self):
        for args, want in ((["--kills", "--power"], "one graph at a time"),
                           (["--kills", "--network", "3"], "go with --power"),
                           (["--power", "--at", "1"], "--at is X,Y"),
                           (["--power", "--network", "1", "--at", "1,2"], "not both"),
                           (["--series", "5"], "--series needs --items")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                code = cli.main(["stats", "kickoff/template/game"] + args)
            self.assertEqual(code, 2, args)
            self.assertIn(want, err.getvalue(), args)


if __name__ == "__main__":
    unittest.main()
