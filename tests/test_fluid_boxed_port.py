"""SPEC B9 (a net the router can lay, it lays): a machine's fluid connection tile that is free but
walled in on its three other sides (puchain's acid: a belt's undergrounds either side of the PU
stack's port tile and a belt under it) is left by a pipe-to-ground on that tile, its open side on
the machine, jumping straight away from it. Before, no jump started on a connection tile and the
net failed: chain-puchain, bay-pubay (acid), chain-rfchain and bay-rfbay (lube)."""
import unittest

from fkcore import centres, connect, expand, fluid_route, lang
from fkcore.catalog import Catalog
from fkcore.elaborate import elaborate

CAT = Catalog.load()

TEXT = """
gas  = InfinityPipe<fluid=petroleum-gas, rate=30/s> @(5, 20)
plas = ChemPlant<recipe=plastic-bar> @(6, 8)
cq   = Chest<requester, item=coal, request=20> @(2, 8)
pbx  = Chest<storage> @(9, 8)
net g: gas -> plas
net c: cq -> plas
net p: plas -> pbx
"""


def placed():
    f = lang.parse(TEXT, "t.fk")
    flat = elaborate(f, dict(f.modules), CAT, "t")
    lay, _notes = expand.expand_factory(flat, CAT)
    return flat, lay


def tile(e):
    return (int(float(e.x)), int(float(e.y)))


class BoxedPortTest(unittest.TestCase):
    def test_a_walled_in_connection_tile_starts_a_pipe_to_ground(self):
        flat, cells = placed()
        lay = centres.enter(cells, CAT)               # the fluid router's side: game centres
        added, _how, failed = fluid_route.route(flat, lay, CAT, ["g"])
        self.assertEqual(failed, {})
        # the plant's gas connection tile: where the search from the plant's group starts (the
        # first carrier laid), one tile past the edge of the plant's 3x3
        plant = next(e for e in lay.entities.values() if e.name == "chemical-plant")
        px, py = tile(plant)
        cx, cy = tile(added["g"][0])
        self.assertEqual(max(abs(cx - px), abs(cy - py)), 2, (cx, cy, px, py))
        dx = (cx - px) // 2 if abs(cx - px) == 2 else 0
        dy = (cy - py) // 2 if abs(cy - py) == 2 else 0
        self.assertEqual(abs(dx) + abs(dy), 1)
        # wall it in: both sides and the tile straight on
        walls = {(cx + dx, cy + dy), (cx + dy, cy + dx), (cx - dy, cy - dx)}
        # and the plant's other input connections (the gas may take either): ground
        for _ in range(4):
            added, how, failed = fluid_route.route(flat, lay, CAT, ["g"], blocked=walls)
            self.assertEqual(failed, {}, how)
            first = tile(added["g"][0])
            if first == (cx, cy):
                break
            walls.add(first)
        ents = added["g"]
        self.assertFalse({tile(e) for e in ents} & walls)
        start = [e for e in ents if tile(e) == (cx, cy)]
        self.assertEqual([e.name for e in start], ["pipe-to-ground"])
        # its open side on the plant: facing back toward it
        back = {(0, -1): 0, (1, 0): 4, (0, 1): 8, (-1, 0): 12}[(-dx, -dy)]
        self.assertEqual(start[0].dir, back)
        out = lay.copy(entities=dict(lay.entities))
        for e in ents:
            out.add(e)
        rep = connect.connect(out, CAT, connect.endpoints(flat))
        self.assertEqual(rep.nets["g"].status, "connected")


class FluidJudgeTest(unittest.TestCase):
    def test_the_judge_grades_fluid_ends_by_their_pipes(self):
        """SPEC N4 (part 6 for fluids): the gas ends of a routed chemical plant are graded like
        any end: their figure carried where the pipes join them, nothing where no pipe does,
        and the net not-routed then."""
        from fkcore import steps
        flat, lay = placed()
        table = steps.asks(flat, CAT)
        r = steps.route(flat, lay, CAT)
        j = steps.judge(flat, r.layout, CAT, table)
        gas = j.of("g")
        self.assertEqual(len(gas), 2)
        self.assertTrue(all(x.got == x.asked and x.met for x in gas), gas)
        self.assertTrue(j.verdict.complete)
        bare = steps.judge(flat, lay, CAT, table)
        self.assertTrue(all(x.got == 0.0 and x.met is False for x in bare.of("g")))
        self.assertEqual(bare.nets["g"].status, "not-routed")


if __name__ == "__main__":
    unittest.main()
