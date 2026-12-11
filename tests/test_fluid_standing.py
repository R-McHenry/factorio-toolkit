"""4.0.33, standing pipes (the swarm's oil join, heron and birch, 2026-11-25): what stands in the
game and is no entity of the layout reaches the fluid router as blocked tiles, and it laid plain
pipes touching standing pipes of another fluid ("heavy pipes full of water and gas"). Now
``read-terrain --entities`` records where a pipe would join a standing one, the router lays none
there, and a pipe-to-ground stands where a pipe may not: at a port tile beside a foreign pipe.
The fixtures are the swarm's own files (tests/data/swarm_oil)."""
import math
import os
import unittest

from fkcore import centres, connect, expand, fkp, fluid_route, lang, literal, route, terrain
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()
DATA = os.path.join(os.path.dirname(__file__), "data", "swarm_oil")


def build(name, change=None):
    path = os.path.join(DATA, name)
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    f = lang.parse(change(src) if change else src, path)
    flat = elaborate(f, dict(f.modules), CAT)
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, centres.enter(lay, CAT)          # the router's side: game centres


def standing_block(lay):
    """The standing refinery block (std.json, at 0,19 of the plot) as a snapshot's rows (the
    game's side: each at its game position, its box the edges of its cells), and the tiles the
    layout owns (the four one-pipe Literals stand on pipes of it). ``lay``: the router's."""
    ents, _size, _origin = literal.import_entities(os.path.join(DATA, "oil7a", "std.json"),
                                                   "std", CAT)
    rows = []
    for e in ents:
        cell, d = e.xy(e.node), e.d(e.node)
        tiles = fkp.cells_of(CAT, e, e.node)
        xs, ys = [t[0] for t in tiles], [t[1] + 19 for t in tiles]
        gx, gy = CAT.centre_of(e.name, cell, d)
        rows.append({"n": e.name, "t": CAT.kind(e.name), "x": gx, "y": gy + 19, "d": d or 0,
                     "rc": e.attrs.get("recipe"),
                     "box": [min(xs), min(ys), max(xs) + 1, max(ys) + 1]})
    owned = set()
    for e in lay.entities.values():
        owned |= centres.tiles_of(CAT, e)
    return rows, owned


def ground(lay):
    """(blocked tiles, the router's ``standing``, {join tile: the standing tiles it joins})."""
    rows, owned = standing_block(lay)
    tiles, _names = terrain.obstacles(rows, owned)
    joins, ptg = terrain.fluid_joins(rows, owned, CAT)
    hot = {}
    for x, y, fx, fy in joins:
        hot.setdefault((x, y), set()).add((fx, fy))
    standing = ([((x, y), (fx, fy)) for x, y, fx, fy in joins],
                [((x, y), d) for x, y, d in ptg])
    return tiles, standing, hot


def laid(r):
    return [e for e in r.layout.entities.values() if e.key.startswith("~")]


def touching(r, hot):
    """The laid carriers that would join a standing one: a pipe on a join tile, or a
    pipe-to-ground whose open side is on the standing tile."""
    out = []
    for e in laid(r):
        t = (math.floor(e.x), math.floor(e.y))
        if t not in hot:
            continue
        if e.name == "pipe":
            out.append(e.key)
        else:
            dx, dy = fluid_route._STEP[int(e.dir or 0) % 16]
            if (t[0] + dx, t[1] + dy) in hot[t]:
                out.append(e.key)
    return sorted(out)


class StandingPipesTest(unittest.TestCase):
    def test_no_pipe_is_laid_touching_a_standing_one(self):
        """heron's module as heron placed it: before, 8 plain pipes on join tiles."""
        flat, lay = build("oil7b.fk")
        tiles, standing, hot = ground(lay)
        before = route.route_layout(flat, lay, CAT, blocked=tiles)
        self.assertEqual(len(touching(before, hot)), 8)        # the fault, as the swarm met it
        r = route.route_layout(flat, lay, CAT, blocked=tiles, standing=standing)
        self.assertEqual(touching(r, hot), [])
        # crude's port tile is beside the gas row: it gets a pipe-to-ground, open to its port
        at = {(e.x, e.y): e for e in laid(r)}
        end = at.get((11.5, 25.5))
        self.assertEqual((end.name, end.dir, end.net), ("pipe-to-ground", 8, "crude"))
        self.assertNotIn("crude", r.failed)
        # the water port is under crude's tunnel here: that net fails, it is not merged
        self.assertEqual(sorted(r.failed), ["water"])
        # the call's standing carriers were its own settings: a later build starts with none
        self.assertEqual(route.route_ctx(CAT).standing_pipes, ((), ()))
        self.assertFalse(hasattr(fluid_route, "_STANDING"))

    def test_the_module_routes_whole_with_the_refinery_two_tiles_up(self):
        flat, lay = build("oil7b.fk", lambda s: s.replace("@(10, 15)", "@(10, 13)"))
        tiles, standing, hot = ground(lay)
        r = route.route_layout(flat, lay, CAT, blocked=tiles, standing=standing)
        self.assertEqual(r.failed, {})
        self.assertEqual(touching(r, hot), [])
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {n: "connected" for n in ("crude", "water", "heavy", "light", "gas")})
        self.assertEqual(rep.leaks, [])

    def test_a_literal_s_pipes_group_as_the_game_joins_them(self):
        """The block as one Literal: its crude header, water row and gas row were one group of
        151 touching carriers (a pipe-to-ground beside a pipe joined them), so each port's net
        named them all and the judge refused the routes."""
        flat, lay = build("oil7b_std.fk")
        nets = {}
        for e in lay.entities.values():
            if e.key.startswith("std/") and e.net in ("crude", "water", "gas", "heavy"):
                nets[e.net] = nets.get(e.net, 0) + 1
        self.assertEqual(nets, {"water": 81, "crude": 42, "gas": 26, "heavy": 5})
        # water fails the first fluid pass and routes in the second order; the default 3 s for
        # that (route.GROUP_BUDGET) is wall clock, and one pass took 3 s with the suite's eight
        # workers running, so the second order was not tried: the budget here is not the test's
        r = route.route_layout(flat, lay, CAT, group_budget=60)
        self.assertEqual(r.failed, {})
        rep = connect.connect(r.layout, CAT, connect.endpoints(flat))
        self.assertEqual({n: x.status for n, x in rep.nets.items()},
                         {n: "connected" for n in ("crude", "water", "heavy", "light", "gas")})
        self.assertEqual([lk.text for lk in rep.leaks], [])
        # each port's tile is beside the block's other pipes: the net ends there underground
        ends = [e for e in laid(r) if e.name == "pipe-to-ground"]
        self.assertGreaterEqual(len(ends), 8)


class TerrainReadTest(unittest.TestCase):
    ROWS = [{"n": "pipe", "t": "pipe", "x": 5.5, "y": 5.5, "d": 0, "box": [5.2, 5.2, 5.8, 5.8]},
            {"n": "pipe-to-ground", "t": "pipe-to-ground", "x": 9.5, "y": 5.5, "d": 4,
             "box": [9.2, 5.2, 9.8, 5.8]},
            {"n": "transport-belt", "t": "transport-belt", "x": 1.5, "y": 1.5, "d": 0,
             "box": [1.2, 1.2, 1.8, 1.8]}]

    def test_join_tiles_of_what_stands(self):
        joins, ptg = terrain.fluid_joins(self.ROWS, set(), CAT)
        # a pipe: its four neighbours; a pipe-to-ground: its open side alone; a belt: nothing
        self.assertEqual(sorted(tuple(j) for j in joins),
                         [(4, 5, 5, 5), (5, 4, 5, 5), (5, 6, 5, 5), (6, 5, 5, 5), (10, 5, 9, 5)])
        self.assertEqual(ptg, [[9, 5, 4]])
        # what the design owns is no obstacle and offers nothing
        self.assertEqual(terrain.fluid_joins(self.ROWS, {(5, 5)}, CAT)[0], [[10, 5, 9, 5]])

    def test_the_file_keeps_them_and_a_merge_keeps_the_old_ones_outside(self):
        base = terrain.Terrain("nauvis", (0, 0, 20, 20))
        joins, ptg = terrain.fluid_joins(self.ROWS, set(), CAT)
        old = terrain.with_entities(base, {(5, 5), (9, 5)},
                                    {"tick": 1, "area": [0, 0, 20, 20], "count": 2, "names": {},
                                     "fluid": joins, "ptg": ptg})
        back = terrain.from_dict(old.to_dict())
        self.assertEqual(back.entities_read["fluid"], joins)
        new = terrain.with_entities(terrain.Terrain("nauvis", (0, 0, 8, 20)), set(),
                                    {"tick": 2, "area": [0, 0, 8, 20], "count": 0, "names": {},
                                     "fluid": [], "ptg": []})
        both = terrain.combine(old, new)
        # the pipe at 5,5 is gone in the new read of x 0..8; the pipe-to-ground at 9,5 stays
        self.assertEqual(both.entities_read["fluid"], [[10, 5, 9, 5]])
        self.assertEqual(both.entities_read["ptg"], [[9, 5, 4]])
        self.assertIn("standing pipes: a new pipe would join one on 1 tiles",
                      "\n".join(terrain.summary(both, "map")))

    def test_in_a_plot_s_frame(self):
        plot = fkp.Plot("f", 4, 4, 0, 8, 8)
        t = terrain.with_entities(terrain.Terrain("nauvis", (0, 0, 20, 20)), {(5, 5)},
                                  {"tick": 1, "area": [0, 0, 20, 20], "count": 1, "names": {},
                                   "fluid": [[6, 5, 5, 5]], "ptg": [[9, 5, 4]]})
        self.assertEqual(terrain.frame_fluid(t, plot, (8, 8)),
                         ((((2, 1), (1, 1)),), (((5, 1), 4),)))
        # a read from before 4.0.33 recorded none: the build has nothing to keep pipes off
        old = terrain.with_entities(terrain.Terrain("nauvis", (0, 0, 20, 20)), {(5, 5)},
                                    {"tick": 1, "area": [0, 0, 20, 20], "count": 1, "names": {}})
        self.assertIsNone(terrain.frame_fluid(old, plot, (8, 8)))
        self.assertIn("standing pipes: not recorded", "\n".join(terrain.summary(old, "map")))


if __name__ == "__main__":
    unittest.main()
