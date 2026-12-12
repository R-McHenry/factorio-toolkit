"""91-stage-cover (11-22): staging one design with ``dnp``. A plan builds the full design, marks
the later parts DNP, builds again and pastes the step files in order under one name; a row of an
earlier step that a later one lacks is ordered out. So the covers of a build with parts DNP lay
the rows of the build with nothing DNP, some of them ``dnp=1``, and what is committed stays.

t1 (C:\\fk-exp\\ready\\t1): the stage came with three medium poles the full design did not have
(the last pass could not use a sealed unit's DNP poles and laid bridges beside them), a roboport
built for four chests of a later stage, and one maker more in the committed mall moved three of
its poles (a unit's poles were laid fresh each build)."""
import unittest

from fkcore import fkp, robots
from fkcore import fkb as fkbmod, steps as stepsmod
from fkcore.catalog import Catalog
from fkcore.cover import cover_power, cover_power_units

from tests.test_cover import ROW, L, audit

CAT = Catalog.load()
DX = (0, 20, 40)


def rows(dnp_units=(), more=""):
    """Three sealed rows of four assemblers side by side, and a built machine of the top level
    under the middle one."""
    text = "e top/m assembling-machine-1 26,10 recipe=iron-gear-wheel\n" + more
    for k, dx in enumerate(DX):
        for line in ROW.strip().splitlines():
            _e, key, name, pos, *rest = line.split()
            x, y = pos.split(",")
            mark = " dnp=1" if k in dnp_units else ""
            text += f"e u{k}/{key} {name} {int(x) + dx},{y} {' '.join(rest)}{mark}\n"
    units = [(f"u{k}", (dx, 0, dx + 15, 6), ("Row", 0)) for k, dx in enumerate(DX)]
    return L(text, "58x13"), units


def spots(poles, built=None):
    """(key, name, x, y) of each pole, its origin cell read in the layout it was laid for."""
    return {(p.key, p.name, *p.xy(p.node)) for p in poles
            if built is None or bool(p.attrs.get("dnp")) != built}


def moved(ents, lay):
    """Entities of another layout made again in ``lay``, on the same cells (every layout here
    is laid in one frame)."""
    return [lay.entity(e.key, e.name, *e.xy(e.node), e.d(e.node), dict(e.attrs)) for e in ents]


def built_grid(lay, poles):
    """(unpowered keys, wire components) of what stands in the game: the built rows only."""
    game = fkp.loads(fkp.dumps(lay))
    game.entities = {k: e for k, e in game.entities.items() if not e.attrs.get("dnp")}
    return audit(game, [game.entity(p.key, p.name, *p.xy(p.node))
                        for p in poles if not p.attrs.get("dnp")])


class StagePowerTest(unittest.TestCase):
    def test_a_stage_has_the_full_designs_poles_and_no_other(self):
        lay, units = rows()
        full, rep = cover_power_units(lay, CAT, units)
        self.assertEqual((rep.dnp, built_grid(lay, full)), (0, ([], 1)))
        for dnp in ({1}, {2}, {1, 2}, {0, 1}):
            for pinned in ((), full):                 # the stage built first, and after the full
                lay, units = rows(dnp)
                stage, rep = cover_power_units(lay, CAT, units, pinned=moved(pinned, lay))
                self.assertEqual(spots(stage), spots(full), (dnp, bool(pinned)))
                asleep = [p for p in stage if p.attrs.get("dnp")]
                self.assertTrue(asleep, dnp)
                self.assertEqual(rep.dnp, len(asleep))
                # what is built is powered and one grid through built poles only
                self.assertEqual(built_grid(lay, stage), ([], 1), (dnp, bool(pinned)))

    def test_a_dnp_pole_of_a_unit_is_built_where_the_built_part_needs_it(self):
        # u1 is DNP and stands between u0 and u2: its poles join them, and one powers top/m.
        # 4.0.22 left them all DNP and laid new poles for both jobs
        lay, units = rows({1})
        stage, _rep = cover_power_units(lay, CAT, units)
        inside = [p for p in stage if 20 <= lay.xy(p)[0] < 36 and lay.xy(p)[1] < 7]
        self.assertTrue([p for p in inside if not p.attrs.get("dnp")])
        self.assertTrue([p for p in inside if p.attrs.get("dnp")])

    def test_cover_power_lends_and_reports_what_it_builds(self):
        # the flat step: a DNP pole of the layout is no node unless lent; lent, it is built in
        # place of a new pole when the built part needs it, and left DNP when it does not
        text = ("e a/m0 assembling-machine-1 2,2\n"
                "e u/p0 medium-electric-pole 4,2 dnp=1\n"
                "e u/p1 medium-electric-pole 12,2 dnp=1\n")
        lay = L(text, "40x6")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual((len(poles), rep.woken), (1, []))
        poles, rep = cover_power(lay, CAT, lend={"u/p0", "u/p1"})
        self.assertEqual((poles, rep.woken), ([], ["u/p0"]))

    def test_the_stages_in_order_keep_what_stands(self):
        # more DNP, then less, then none, each build pinning the one before: nothing moves, no
        # key changes, and the built rows only grow
        pinned, before = (), None
        for dnp in ({1, 2}, {2}, set()):
            lay, units = rows(dnp)
            poles, _rep = cover_power_units(lay, CAT, units, pinned=moved(pinned, lay))
            if before is not None:
                self.assertEqual(spots(poles), spots(before), dnp)
                self.assertLessEqual(spots(before, built=True), spots(poles, built=True), dnp)
            self.assertEqual(built_grid(lay, poles), ([], 1), dnp)
            pinned = before = poles
        self.assertFalse([p for p in poles if p.attrs.get("dnp")])

    def test_one_machine_more_in_a_unit_moves_no_committed_pole(self):
        lay, units = rows()
        full, _rep = cover_power_units(lay, CAT, units)
        more = "e u1/m4 assembling-machine-1 34,3 recipe=iron-gear-wheel\n"
        lay2, units = rows(more=more)
        fresh, _rep = cover_power_units(lay2, CAT, units)
        self.assertFalse(spots(full) <= spots(fresh))           # laid fresh, poles move
        grown, _rep = cover_power_units(lay2, CAT, units, pinned=moved(full, lay2))
        self.assertLessEqual(spots(full), spots(grown))         # pinned: they stay, keys too
        new = spots(grown) - spots(full)
        self.assertLessEqual(len(new), 1)
        top = max(int(p.key.rsplit("/p", 1)[1]) for p in full)
        self.assertTrue(all(int(k.rsplit("/p", 1)[1]) > top for k, *_rest in new))
        self.assertEqual(built_grid(lay2, grown), ([], 1))
        # nothing changed: nothing changes
        again, _rep = cover_power_units(lay, CAT, units, pinned=full)
        self.assertEqual(spots(again), spots(full))

    def test_trim_off_builds_the_whole_grid(self):
        # Rory 11-22: "one grid, that has got extra poles removed for the earlier stages, or
        # just always there": --trim off is the second, the same poles, every one built
        lay, units = rows()
        full, _rep = cover_power_units(lay, CAT, units)
        for pinned in ((), full):
            lay, units = rows({1, 2})
            stage, rep = cover_power_units(lay, CAT, units, pinned=moved(pinned, lay),
                                           trim=False)
            self.assertEqual(spots(stage), spots(full))
            self.assertEqual((rep.dnp, [p for p in stage if p.attrs.get("dnp")]), (0, []))
        lay = L("e a/m0 assembling-machine-1 2,2\n"
                "e b/m0 assembling-machine-1 30,2 dnp=1\n", "40x6")
        self.assertTrue([p for p in cover_power(lay, CAT)[0] if p.attrs.get("dnp")])
        self.assertFalse([p for p in cover_power(lay, CAT, trim=False)[0] if p.attrs.get("dnp")])

    def test_twins_with_the_same_committed_poles_still_share(self):
        # units alike, their committed poles alike: one is laid, the others take its poles. (A
        # unit with a pole of the last pass in its frame is laid on its own, to the same poles.)
        lay, units = rows()
        lay.entities.pop("top/m")
        full, rep = cover_power_units(lay, CAT, units)
        self.assertEqual(rep.units, (1, 2))
        again, rep = cover_power_units(lay, CAT, units, pinned=full)
        self.assertEqual(spots(again), spots(full))
        self.assertEqual(sum(rep.units), 3)
        self.assertGreaterEqual(rep.units[1], 1)


class TrimOptionTest(unittest.TestCase):
    def test_the_steps_option(self):
        self.assertTrue(stepsmod._trim({}, "cover power"))
        self.assertTrue(stepsmod._trim({"trim": True}, "cover power"))
        self.assertTrue(stepsmod._trim({"trim": "on"}, "cover power"))
        self.assertFalse(stepsmod._trim({"trim": "off"}, "cover robots"))
        with self.assertRaises(fkbmod.FkbError) as cm:
            stepsmod._trim({"trim": "some"}, "cover power")
        self.assertIn("cover power --trim some: on (the default", str(cm.exception))


class CheckPowerTest(unittest.TestCase):
    """``cover power --check``: the design's own poles judged, none laid."""

    TEXT = ("e a/m0 assembling-machine-1 2,2\n"
            "e a/m1 assembling-machine-1 20,2\n"
            "e b/m0 assembling-machine-1 34,2 dnp=1\n"
            "e hp/p medium-electric-pole 4,2\n"
            "e power/p0 medium-electric-pole 18,2\n")

    def test_it_names_the_machine_no_pole_of_the_design_powers(self):
        from fkcore.cover import check_power
        lay = L(self.TEXT, "40x6")
        lines, checks = check_power(lay, CAT)
        self.assertEqual(lines, ["cover power power --check: no pole laid; 1 poles of the "
                                 "design, 1/2 built electric entities powered, 1 wire network"])
        self.assertEqual([(c.code, c.where) for c in checks], [("NO_POWER", "a/m1")])
        self.assertIn("assembling-machine-1 at 20,2 is in no pole's supply area (the "
                      "nearest is hp/p at 4,2, 16 tiles away)", checks[0].msg)
        # enough poles, in reach of each other: nothing to say; out of reach: power-split
        lay.put("hq/p", "medium-electric-pole", 22, 2)
        lines, checks = check_power(lay, CAT)
        self.assertIn("2/2 built electric entities powered, 2 wire networks", lines[0])
        self.assertEqual([c.code for c in checks], ["power-split"])
        lay.put("hr/p", "medium-electric-pole", 13, 2)
        self.assertEqual(check_power(lay, CAT)[1], [])

    def test_pinned_poles_that_suffice_get_no_pole_from_the_cover(self):
        lay = L(self.TEXT.replace("e power/p0 medium-electric-pole 18,2\n", "")
                + "e hq/p medium-electric-pole 13,2\ne hr/p medium-electric-pole 22,2\n"
                + "e hs/p medium-electric-pole 31,2\n", "40x6")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual((poles, rep.covered, rep.total, rep.components), ([], 3, 3, 1))


if __name__ == "__main__":
    unittest.main()
