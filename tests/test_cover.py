"""Power coverage (CORE-V1.md §4.2 "Coverage", §9): poles on free tiles, every electric entity
in a pole's supply area, every pole on one wire network.

Each case is a small hand-built layout in .fkp text (origin cells). A medium pole powers the 7x7
tiles around it (supply 3.5) and wires to poles up to 9 tiles away. :func:`audit` re-checks every
result from scratch, without the module's own geometry: from the game positions the catalog's
boundary gives (``centre_of``).
"""
import inspect
import math
import os
import random
import unittest

from fkcore import fkp
from fkcore.catalog import Catalog
from fkcore.cover import apply_cover, cover_power
from tests import plot_box

CAT = Catalog.load()
GAME = os.path.join(os.path.dirname(__file__), "..", "games", "spm10")
MEDIUM = "medium-electric-pole"


def L(text, size=None, name="t"):
    """A factory layout from ``e`` lines: an ``inst ... Literal`` line per owner is added."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    owners = sorted({l.split()[1].rsplit("/", 1)[0] for l in lines if l.startswith("e ")}
                    - {"power"})
    head = [f"fkp 2 factory {name}"] + ([f"box {plot_box(size)}"] if size else [])
    head += [f"inst {o} Literal origin 0,0 rot 0 sig -" for o in owners if not o.startswith("~")]
    return fkp.loads("\n".join(head + lines) + "\n")


def audit(lay, poles, keep_out=(), wires=True):
    """(unpowered keys, wire components) of ``lay`` plus ``poles``, checking that every new pole
    stands on free tiles inside the frame and carries no net. ``wires=False`` skips the wiring."""
    taken = set()
    for e in lay.entities.values():
        taken |= lay.cells(CAT, e)
    keep_out = set(keep_out)
    for p in poles:
        tiles = lay.cells(CAT, p)
        assert not tiles & taken, f"{p.key} stands on an entity"
        assert not tiles & keep_out, f"{p.key} stands on keep-out"
        if lay.box:
            b = lay.box
            assert all(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in tiles), p.key
        assert p.net is None and p.attrs == {} and lay.dir(p) is None, p.key
        taken |= tiles
    every = [e for e in lay.entities.values() if CAT.kind(e.name) == "electric-pole"] + list(poles)
    at = {id(p): CAT.centre_of(p.name, lay.xy(p)) for p in every}
    # A supply square has whole-tile edges: it powers an entity that shares a tile with it.
    area = []
    for p in every:
        s = CAT.pole_supply(p.name)
        px, py = at[id(p)]
        area.append({(x, y) for x in range(math.floor(px - s), math.ceil(px + s))
                     for y in range(math.floor(py - s), math.ceil(py + s))})
    unpowered = sorted(k for k, e in lay.entities.items() if CAT.is_electric(e.name)
                       and not any(lay.cells(CAT, e) & a for a in area))
    if not wires:
        return unpowered
    seen, groups = set(), 0
    for i in range(len(every)):
        if i in seen:
            continue
        groups += 1
        todo = [i]
        seen.add(i)
        while todo:
            a = every[todo.pop()]
            for j, b in enumerate(every):
                reach = min(CAT.pole_reach(a.name), CAT.pole_reach(b.name))
                (ax, ay), (bx, by) = at[id(a)], at[id(b)]
                if j not in seen and math.hypot(ax - bx, ay - by) <= reach + 1e-9:
                    seen.add(j)
                    todo.append(j)
    return unpowered, groups


ROW = """
    e r/i0 fast-inserter 1,1 N net=a
    e r/i1 fast-inserter 4,1 N net=a
    e r/i2 fast-inserter 7,1 N net=a
    e r/i3 fast-inserter 10,1 N net=a
    e r/m0 assembling-machine-1 1,3 recipe=iron-gear-wheel
    e r/m1 assembling-machine-1 4,3 recipe=iron-gear-wheel
    e r/m2 assembling-machine-1 7,3 recipe=iron-gear-wheel
    e r/m3 assembling-machine-1 10,3 recipe=iron-gear-wheel
    e r/o0 fast-inserter 1,5 N net=g
    e r/o1 fast-inserter 4,5 N net=g
    e r/o2 fast-inserter 7,5 N net=g
    e r/o3 fast-inserter 10,5 N net=g
""" + "".join(f"e r/a{x} transport-belt {x},0 E net=a\n" for x in range(12)) \
    + "".join(f"e r/g{x} transport-belt {x},6 W net=g\n" for x in range(12))

# Two assemblers 29 tiles apart in a strip three tiles high: their poles are 23 apart.
GAP = """
    e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel
    e m/b assembling-machine-1 30,1 recipe=iron-gear-wheel"""


class CoverTest(unittest.TestCase):
    def test_single_machine(self):
        lay = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel", "6x6")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual([(p.key, p.name) + lay.xy(p) for p in poles],
                         [("power/p0", MEDIUM, 3, 0)])           # the most, then north, then west
        self.assertEqual((rep.poles, rep.total, rep.covered, rep.components, rep.uncovered),
                         (["power/p0"], 1, 1, 1, []))
        self.assertEqual((rep.bridges, rep.pruned, rep.existing, rep.checks), (0, 0, 0, []))
        self.assertEqual(audit(lay, poles), ([], 1))
        self.assertEqual(rep.summary(), "cover power power pole=medium-electric-pole: 1 poles "
                         "(0 bridging, 0 existing); 1/1 electric entities covered; "
                         "1 wire component")

    def test_pinned_poles_stay_and_new_ones_only_fill_gaps(self):
        # 1.7 (Rory, 2026-10-21: pin and patch): a rebuild that adds a machine keeps the poles that
        # stand and adds one only where the new machine has none (it used to re-lay all of them)
        lay = L(ROW, "12x7")
        first, _rep = cover_power(lay, CAT)
        grown = L(ROW + "e r/m4 assembling-machine-1 13,3 recipe=iron-gear-wheel\n", "16x7")
        # the committed poles, brought into the new layout's node
        first = [grown.entity(p.key, p.name, *lay.xy(p), attrs=dict(p.attrs)) for p in first]
        poles, rep = cover_power(grown, CAT, pinned=first)
        kept = {(p.key,) + grown.xy(p) for p in first}
        self.assertTrue(kept <= {(p.key,) + grown.xy(p) for p in poles})
        self.assertEqual(rep.pinned, len(first))
        self.assertEqual(audit(grown, poles), ([], 1))
        new = [p for p in poles if (p.key,) + grown.xy(p) not in kept]
        self.assertTrue(all(int(p.key.rsplit("p", 1)[1]) >= len(first) for p in new))
        self.assertIn(f"{len(first)} kept where they stand", rep.summary())

    def test_switching_the_pole_kind_lays_the_new_kind_everywhere(self):
        # 3.1 (Rory 11-08: the world never feeds a step): nothing the diff found built reaches
        # the cover, so a pinned pole of another kind is laid again in the new kind (2.0.1 had
        # kept a built medium pole from out/standing.json; what stands is the diff's difference)
        lay = L(ROW, "12x7")
        first, _rep = cover_power(lay, CAT)                       # medium poles
        poles, rep = cover_power(lay, CAT, pole="small-electric-pole", pinned=first)
        self.assertTrue(all(p.name == "small-electric-pole" for p in poles))
        self.assertEqual(rep.pinned, 0)
        self.assertEqual(audit(lay, poles), ([], 1))
        self.assertNotIn("standing", repr(inspect.signature(cover_power)))

    def test_a_pinned_pole_under_a_new_entity_goes(self):
        lay = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel", "6x6")
        first, _rep = cover_power(lay, CAT)                       # power/p0 at 3,0
        moved = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel\n"
                  "e m/c wooden-chest 3,0", "6x6")
        first = [moved.entity(p.key, p.name, *lay.xy(p)) for p in first]
        poles, rep = cover_power(moved, CAT, pinned=first)
        self.assertEqual(rep.pinned, 0)
        self.assertNotIn((3, 0), {moved.xy(p) for p in poles})
        self.assertEqual(audit(moved, poles), ([], 1))

    def test_a_pinned_pole_that_powers_nothing_goes(self):
        lay = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel", "24x6")
        far = [lay.entity("power/p0", MEDIUM, 3, 0), lay.entity("power/p1", MEDIUM, 20, 0)]
        poles, rep = cover_power(lay, CAT, pinned=far)
        self.assertEqual([(p.key,) + lay.xy(p) for p in poles], [("power/p0", 3, 0)])
        self.assertEqual((rep.pinned, rep.pruned), (1, 2))        # p1, and the bridge laid to it

    def test_apply_adds_the_poles_and_the_record(self):
        lay = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel", "6x6")
        out = apply_cover(lay, CAT)
        self.assertEqual(fkp.dumps(out, CAT), (
            "fkp 2 factory t\nbox 0,0 5,5\ninst m Literal origin 0,0 rot 0 sig -\n"
            "cover power power pole=medium-electric-pole\n"
            "e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel\n"
            "e power/p0 medium-electric-pole 3,0\n"))
        self.assertNotIn("power/p0", lay.entities)                # the input is left alone
        self.assertEqual(lay.covers, {})

    def test_a_row_of_assemblers_with_inserters(self):
        lay = L(ROW, "12x7")
        poles, rep = cover_power(lay, CAT)
        # Rows 0, 2-4 and 6 are full; the inserter rows each need two poles of their own.
        self.assertEqual((len(poles), rep.total, rep.covered, rep.components), (4, 12, 12, 1))
        self.assertEqual(audit(lay, poles), ([], 1))
        self.assertEqual({lay.xy(p)[1] for p in poles}, {1, 5})
        self.assertEqual(fkp.invariants(apply_cover(lay, CAT), CAT), [])

    def test_every_pole_prototype(self):
        lay = L("e m/a assembling-machine-1 4,4 recipe=iron-gear-wheel", "10x10")
        for pole in ("small-electric-pole", MEDIUM, "big-electric-pole", "substation"):
            with self.subTest(pole=pole):
                poles, rep = cover_power(lay, CAT, pole=pole)
                self.assertEqual((len(poles), rep.covered, rep.components), (1, 1, 1))
                self.assertEqual(audit(lay, poles), ([], 1))
                self.assertEqual(fkp.invariants(apply_cover(lay, CAT, pole=pole), CAT), [])

    def test_a_gap_wider_than_the_wire_reach_is_bridged(self):
        lay = L(GAP, "33x3")
        poles, rep = cover_power(lay, CAT)
        # One pole per machine, 23 tiles apart; two bridge poles make three hops of at most 9.
        self.assertEqual((len(poles), rep.bridges, rep.covered, rep.components), (4, 2, 2, 1))
        self.assertEqual(audit(lay, poles), ([], 1))
        self.assertEqual(rep.checks, [])
        xs = sorted(lay.xy(p)[0] for p in poles)
        self.assertEqual((xs[0], xs[-1]), (3, 26))
        self.assertTrue(all(b - a <= 9 for a, b in zip(xs, xs[1:])))

    def test_a_gap_nothing_can_bridge_is_reported(self):
        wall = [(x, y) for x in range(10, 21) for y in range(3)]   # 11 keep-out columns
        lay = L(GAP, "33x3")
        poles, rep = cover_power(lay, CAT, keep_out=wall)
        self.assertEqual((len(poles), rep.covered, rep.components), (2, 2, 2))
        self.assertEqual(audit(lay, poles, wall), ([], 2))
        self.assertEqual(rep.splits, [["power/p1"]])
        self.assertEqual(rep.lines(), [
            "power-split cover power: power/p1 (1 pole) cannot be wired to the main grid: no chain "
            "of free spots at most 9 tiles apart joins them"])
        self.assertFalse(rep.ok)
        self.assertEqual(fkp.invariants(apply_cover(lay, CAT, keep_out=wall), CAT), [])

    def test_an_entity_with_every_nearby_tile_taken_is_reported(self):
        ring = "\n".join(f"e b/b{k} transport-belt {x},{y} E net=a"
                         for k, (x, y) in enumerate((x, y) for y in range(3) for x in range(3)
                                                    if (x, y) != (1, 1)))
        lay = L(ring + "\ne i/x fast-inserter 1,1 N net=a", "3x3")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual((poles, rep.total, rep.covered, rep.components), ([], 1, 0, 0))
        reason = ("all 49 spots a medium-electric-pole could power it from are taken: 9 on "
                  "entities (b, i); 40 outside the 3x3 frame")
        self.assertEqual(rep.uncovered, [("i/x", reason)])
        self.assertEqual(rep.lines(), ["NO_POWER i/x: " + reason])
        self.assertEqual(fkp.invariants(apply_cover(lay, CAT), CAT), [])

    def test_keep_out_blocks_like_an_entity(self):
        lay = L("""
            e i/x fast-inserter 0,0 N net=a
            e m/a assembling-machine-1 20,1 recipe=iron-gear-wheel""")       # no frame
        near = [(x, y) for x in range(-3, 4) for y in range(-3, 4) if (x, y) != (0, 0)]
        poles, rep = cover_power(lay, CAT, keep_out=near)
        self.assertEqual((len(poles), rep.total, rep.covered), (1, 2, 1))
        self.assertEqual(audit(lay, poles, near), (["i/x"], 1))
        self.assertEqual(rep.uncovered, [("i/x", "all 49 spots a medium-electric-pole could power "
                                          "it from are taken: 1 on entities (i); 48 keep-out")])

    def test_a_pick_later_poles_make_redundant_is_pruned(self):
        # Greedy takes x=6 first (four inserters), then x=1 and x=10 for the ends, which power
        # those four as well and wire to each other (9 apart): x=6 goes again.
        lay = L("\n".join(f"e i/x{x} fast-inserter {x},0 N net=a" for x in (0, 3, 4, 8, 9, 12)),
                "13x1")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual([lay.xy(p) for p in poles], [(1, 0), (10, 0)])
        self.assertEqual((rep.pruned, rep.covered, rep.components), (1, 6, 1))
        self.assertEqual(audit(lay, poles), ([], 1))


class UnitsTest(unittest.TestCase):
    """2.1.35: poles laid per sealed unit, alike units alike, one last pass joining them."""

    def test_alike_units_take_the_first_ones_poles_and_the_grid_is_one(self):
        from fkcore.cover import cover_power_units
        text = ""
        for k, dx in enumerate((0, 20, 40)):
            for line in ROW.strip().splitlines():
                _e, key, name, pos, *rest = line.split()
                x, y = pos.split(",")
                text += f"e u{k}/{key} {name} {int(x) + dx},{y} {' '.join(rest)}\n"
        lay = L(text, "52x7")
        units = [(f"u{k}", (dx, 0, dx + 11, 6), ("Row", 0)) for k, dx in enumerate((0, 20, 40))]
        poles, rep = cover_power_units(lay, CAT, units)
        self.assertEqual(rep.units, (1, 2))
        self.assertEqual(audit(lay, poles), ([], 1))
        self.assertEqual((rep.covered, rep.total, rep.components), (36, 36, 1))
        inside = [sorted((lay.xy(p)[0] - dx, lay.xy(p)[1]) for p in poles
                         if dx <= lay.xy(p)[0] < dx + 12)
                  for dx in (0, 20, 40)]
        self.assertEqual(inside[0], inside[1])
        self.assertEqual(inside[1], inside[2])
        self.assertEqual(len({p.key for p in poles}), len(poles))
        self.assertTrue(all(p.key.startswith("power/p") for p in poles))

    def _rows(self, dnp_units):
        text = ""
        for k, dx in enumerate((0, 20, 40)):
            for line in ROW.strip().splitlines():
                _e, key, name, pos, *rest = line.split()
                x, y = pos.split(",")
                more = " dnp=1" if k in dnp_units else ""
                text += f"e u{k}/{key} {name} {int(x) + dx},{y} {' '.join(rest)}{more}\n"
        units = [(f"u{k}", (dx, 0, dx + 11, 6), ("Row", 0)) for k, dx in enumerate((0, 20, 40))]
        return L(text, "52x7"), units

    def _built_grid(self, lay, poles, dnp_units):
        # what stands in the game: the built entities and the built poles only
        built = lay.copy(entities={k: e for k, e in lay.entities.items()
                                   if int(k[1]) not in dnp_units})
        return audit(built, [p for p in poles if not p.attrs.get("dnp")])

    def test_a_twin_with_other_cells_built_is_not_alike(self):
        # 4.0.1 (onebase 11-13, the Science island): the twin key left out each entity's dnp,
        # so a built unit alike to an all-DNP one laid first took its DNP poles (its machines
        # dark in the game), and a DNP unit alike to a built one took built poles for nothing
        from fkcore.cover import cover_power_units
        for dnp in ({0}, {1}):
            lay, units = self._rows(dnp)
            poles, rep = cover_power_units(lay, CAT, units)
            self.assertEqual(rep.units, (2, 1), dnp)
            for k, dx in enumerate((0, 20, 40)):
                inside = [p for p in poles if dx <= lay.xy(p)[0] < dx + 12
                          and 0 <= lay.xy(p)[1] < 7]
                marks = {bool(p.attrs.get("dnp")) for p in inside}
                if k in dnp:
                    self.assertIn(True, marks, (dnp, k))
                else:
                    self.assertEqual(marks, {False}, (dnp, k))
            # in the game the built units are powered and one grid, through built poles only
            # (the second onebase gap: a DNP pole is no wire)
            self.assertEqual(self._built_grid(lay, poles, dnp), ([], 1), dnp)

    def test_an_entity_no_spot_inside_its_unit_powers_is_a_check_line(self):
        # 43-hierarchy (PLAN-ORGANIC D3; FRICTION 11-08): a beacon filling its sealed cell's
        # frame leaves no pole spot inside it. That crashed `_why_not` (size None for a cell);
        # now it is a `no-pole-spot` line naming the entity and the frame, the last pass still
        # powers it from outside, and a twin cell gets the line too
        from fkcore.cover import cover_power_units
        text = ("e c0/b beacon 1,1\n"
                "e c1/b beacon 11,1\n"
                "e m/a assembling-machine-1 6,6 recipe=iron-gear-wheel\n")
        lay = L(text, "20x10")
        units = [("c0", (0, 0, 2, 2), ("Cell", 0)), ("c1", (10, 0, 12, 2), ("Cell", 0))]
        poles, rep = cover_power_units(lay, CAT, units)
        self.assertEqual(rep.units, (1, 1))
        spots = [c for c in rep.checks if c.code == "no-pole-spot"]
        self.assertEqual([c.where for c in spots], ["c0/b", "c1/b"])
        self.assertNotIn("NO_POWER", [c.code for c in rep.checks])
        self.assertIn("no free tile inside c0's 3x3 frame at 0,0 holds a medium-electric-pole "
                      "that powers it (", spots[0].msg)
        self.assertIn("outside the 3x3 frame at 0,0", spots[0].msg)
        self.assertIn("a sealed module powers its own frame", spots[0].msg)
        self.assertIn("c1's 3x3 frame at 10,0", spots[1].msg)
        self.assertEqual(audit(lay, poles), ([], 1))


class ExistingPolesTest(unittest.TestCase):
    def test_existing_poles_power_and_anchor_the_grid(self):
        lay = L("""
            e lit/m assembling-machine-1 1,1 recipe=iron-gear-wheel
            e lit/p0 medium-electric-pole 3,0
            e m/b assembling-machine-1 20,1 recipe=iron-gear-wheel""", "23x3")
        poles, rep = cover_power(lay, CAT)
        # m/b's pole stands as near lit/p0 as it can (16, 13 tiles off); one pole bridges.
        self.assertEqual((len(poles), rep.bridges, rep.existing), (2, 1, 1))
        self.assertEqual((rep.covered, rep.components), (2, 1))
        self.assertEqual(audit(lay, poles), ([], 1))
        out = apply_cover(lay, CAT)
        self.assertEqual(out.entities["lit/p0"], lay.entities["lit/p0"])

    def test_a_rerun_replaces_its_own_poles_and_keeps_the_rest(self):
        lay = L("""
            e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel
            e m/b assembling-machine-1 1,8 recipe=iron-gear-wheel
            e power/p0 medium-electric-pole 9,9
            e power/tie small-electric-pole 4,8""", "12x12")
        lay.covers["power"] = fkp.Cover("power", "power", {"pole": "small-electric-pole"})
        out = apply_cover(lay, CAT)
        self.assertEqual(fkp.invariants(out, CAT), [])
        self.assertEqual(out.covers["power"].params, {"pole": MEDIUM})
        self.assertIn("power/tie", out.entities)                   # hand-placed: a wire node
        self.assertNotEqual(out.xy(out.entities["power/p0"]), (9, 9))
        bare = L("""
            e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel
            e m/b assembling-machine-1 1,8 recipe=iron-gear-wheel""")
        self.assertEqual(audit(bare, [bare.entity(e.key, e.name, *out.xy(e), attrs=e.attrs)
                                      for e in out.entities.values() if e.owner == "power"]),
                         ([], 1))
        self.assertEqual(fkp.dumps(apply_cover(out, CAT)), fkp.dumps(out))     # idempotent

    def test_bad_arguments_raise(self):
        lay = L("e m/a assembling-machine-1 1,1 recipe=iron-gear-wheel")
        with self.assertRaises(ValueError):
            cover_power(lay, CAT, pole="assembling-machine-1")
        with self.assertRaises(ValueError):
            cover_power(lay, CAT, owner="m")                     # an inst path
        lay.covers["bots"] = fkp.Cover("bots", "robots", {})
        with self.assertRaises(ValueError):
            cover_power(lay, CAT, owner="bots")


class DeterminismTest(unittest.TestCase):
    def test_the_same_input_gives_the_same_poles(self):
        lay = fkp.load(os.path.join(GAME, "redgreen.fkp"))
        first, rep = cover_power(lay, CAT)
        again, _ = cover_power(lay, CAT)
        self.assertEqual(first, again)
        keys = list(lay.entities)
        random.Random(7).shuffle(keys)
        shuffled = fkp.Layout(lay.level, lay.name, lay.box, dict(lay.insts), dict(lay.covers),
                              entities={k: lay.entities[k] for k in keys}, node=lay.node)
        self.assertEqual(cover_power(shuffled, CAT)[0], first)    # whatever the entity order
        self.assertEqual(fkp.dumps(apply_cover(shuffled, CAT)), fkp.dumps(apply_cover(lay, CAT)))


class ElectricTest(unittest.TestCase):
    def test_is_electric(self):
        electric = ["assembling-machine-1", "electric-mining-drill", "pumpjack", "big-mining-drill",
                    "electric-furnace", "recycler", "fast-inserter", "long-handed-inserter",
                    "lab", "roboport", "beacon", "radar", "small-lamp", "laser-turret", "pump"]
        burner = ["burner-inserter", "burner-mining-drill", "stone-furnace", "steel-furnace",
                  "boiler", "offshore-pump", "transport-belt", "iron-chest", MEDIUM]
        self.assertEqual([n for n in electric if not CAT.is_electric(n)], [])
        self.assertEqual([n for n in burner if CAT.is_electric(n)], [])

    def test_a_pumpjack_and_an_electric_furnace_get_power(self):
        lay = L("""
            e o/j pumpjack 1,1 N
            e s/f electric-furnace 12,1 recipe=iron-plate
            e s/g stone-furnace 20,1 recipe=iron-plate""", "22x3")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual((rep.total, rep.covered, rep.components), (2, 2, 1))
        self.assertEqual(audit(lay, poles), ([], 1))


class RedgreenTest(unittest.TestCase):
    """games/spm10/redgreen.fkp: 14 rows, 566 entities, no routes yet."""

    @classmethod
    def setUpClass(cls):
        cls.lay = fkp.load(os.path.join(GAME, "redgreen.fkp"))
        cls.poles, cls.rep = cover_power(cls.lay, CAT)

    def test_counts(self):
        rep = self.rep
        self.assertEqual((len(self.lay.insts), len(self.lay.entities)), (14, 566))
        self.assertEqual((len(rep.poles), rep.bridges, rep.total, rep.covered, rep.components),
                         (35, 1, 185, 183, 1))
        self.assertEqual(audit(self.lay, self.poles), (["iron_mine/m2", "iron_mine/m3"], 1))
        print(f"\nredgreen covered: {rep.summary()}")

    def test_only_drills_no_free_tile_can_reach_stay_dark(self):
        # The MinerRow sits on the frame's top edge with its drills packed at pitch 3: the two
        # inner north drills have drills, the ore belt and the frame edge on every tile within
        # reach of a medium pole. Every other electric entity has a free spot and gets power.
        reason = ("all 81 spots a medium-electric-pole could power it from are taken: 54 on "
                  "entities (iron_mine); 27 outside the 46x43 frame")
        self.assertEqual(self.rep.uncovered, [("iron_mine/m2", reason), ("iron_mine/m3", reason)])
        self.assertEqual([c.code for c in self.rep.checks], ["NO_POWER", "NO_POWER"])
        free = [(x, y) for x in range(46) for y in range(43)]
        everywhere = [self.lay.entity(f"x/{x}_{y}", MEDIUM, x, y) for x, y in free]
        taken = set()
        for e in self.lay.entities.values():
            taken |= self.lay.cells(CAT, e)
        everywhere = [p for p in everywhere if self.lay.xy(p) not in taken]
        self.assertEqual(audit(self.lay, everywhere, wires=False),
                         [k for k, _r in self.rep.uncovered])

    def test_apply_cover_keeps_the_layout_well_formed(self):
        out = apply_cover(self.lay, CAT)
        self.assertEqual(fkp.invariants(out, CAT), [])
        self.assertEqual(len(out.entities), 566 + 35)
        self.assertEqual(out.covers["power"], fkp.Cover("power", "power", {"pole": MEDIUM}))
        self.assertEqual(fkp.loads(fkp.dumps(out, CAT)), out)       # the writer takes it


if __name__ == "__main__":
    unittest.main()
