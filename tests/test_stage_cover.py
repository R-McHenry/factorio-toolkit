"""91-stage-cover (11-22): staging one design with ``dnp``. A plan builds the full design, marks
the later parts DNP, builds again and pastes the step files in order under one name; a row of an
earlier step that a later one lacks is ordered out. So the covers of a build with parts DNP lay
the rows of the build with nothing DNP, some of them ``dnp=1``, and what is committed stays.

t1 (C:\\fk-exp\\ready\\t1): the stage came with three medium poles the full design did not have
(the last pass could not use a sealed unit's DNP poles and laid bridges beside them), a roboport
built for four chests of a later stage, and one maker more in the committed mall moved three of
its poles (a unit's poles were laid fresh each build)."""
import unittest

from fkcore import flow, fkp, robots
from fkcore.catalog import Catalog
from fkcore.cover import cover_power, cover_power_units

from tests.test_cover import ROW, L, audit

CAT = Catalog.load()
DX = (0, 20, 40)


def rows(dnp_units=(), more=""):
    """Three sealed rows of four assemblers side by side, and a built machine of the top level
    under the middle one."""
    text = "e top/m assembling-machine-1 26.5,10.5 recipe=iron-gear-wheel\n" + more
    for k, dx in enumerate(DX):
        for line in ROW.strip().splitlines():
            _e, key, name, pos, *rest = line.split()
            x, y = pos.split(",")
            mark = " dnp=1" if k in dnp_units else ""
            text += f"e u{k}/{key} {name} {float(x) + dx},{y} {' '.join(rest)}{mark}\n"
    units = [(f"u{k}", (dx, 0, dx + 16, 7), ("Row", 0)) for k, dx in enumerate(DX)]
    return L(text, "58x13"), units


def spots(poles, built=None):
    return {(p.key, p.name, p.x, p.y) for p in poles
            if built is None or bool(p.attrs.get("dnp")) != built}


def built_grid(lay, poles):
    """(unpowered keys, wire components) of what stands in the game: the built rows only."""
    game = fkp.loads(fkp.dumps(lay))
    game.entities = {k: e for k, e in lay.entities.items() if not e.attrs.get("dnp")}
    return audit(game, [fkp.Entity(p.key, p.name, p.x, p.y, None, {})
                        for p in poles if not p.attrs.get("dnp")])


class StagePowerTest(unittest.TestCase):
    def test_a_stage_has_the_full_designs_poles_and_no_other(self):
        lay, units = rows()
        full, rep = cover_power_units(lay, CAT, units)
        self.assertEqual((rep.dnp, built_grid(lay, full)), (0, ([], 1)))
        for dnp in ({1}, {2}, {1, 2}, {0, 1}):
            for pinned in ((), full):                 # the stage built first, and after the full
                lay, units = rows(dnp)
                stage, rep = cover_power_units(lay, CAT, units, pinned=pinned)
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
        inside = [p for p in stage if 20 <= p.x < 36 and p.y < 7]
        self.assertTrue([p for p in inside if not p.attrs.get("dnp")])
        self.assertTrue([p for p in inside if p.attrs.get("dnp")])

    def test_cover_power_lends_and_reports_what_it_builds(self):
        # the flat step: a DNP pole of the layout is no node unless lent; lent, it is built in
        # place of a new pole when the built part needs it, and left DNP when it does not
        text = ("e a/m0 assembling-machine-1 2.5,2.5\n"
                "e u/p0 medium-electric-pole 4.5,2.5 dnp=1\n"
                "e u/p1 medium-electric-pole 12.5,2.5 dnp=1\n")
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
            poles, _rep = cover_power_units(lay, CAT, units, pinned=pinned)
            if before is not None:
                self.assertEqual(spots(poles), spots(before), dnp)
                self.assertLessEqual(spots(before, built=True), spots(poles, built=True), dnp)
            self.assertEqual(built_grid(lay, poles), ([], 1), dnp)
            pinned = before = poles
        self.assertFalse([p for p in poles if p.attrs.get("dnp")])

    def test_one_machine_more_in_a_unit_moves_no_committed_pole(self):
        lay, units = rows()
        full, _rep = cover_power_units(lay, CAT, units)
        more = "e u1/m4 assembling-machine-1 34.5,3.5 recipe=iron-gear-wheel\n"
        lay2, units = rows(more=more)
        fresh, _rep = cover_power_units(lay2, CAT, units)
        self.assertFalse(spots(full) <= spots(fresh))           # laid fresh, poles move
        grown, _rep = cover_power_units(lay2, CAT, units, pinned=full)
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
            stage, rep = cover_power_units(lay, CAT, units, pinned=pinned, trim=False)
            self.assertEqual(spots(stage), spots(full))
            self.assertEqual((rep.dnp, [p for p in stage if p.attrs.get("dnp")]), (0, []))
        lay = L("e a/m0 assembling-machine-1 2.5,2.5\n"
                "e b/m0 assembling-machine-1 30.5,2.5 dnp=1\n", "40x6")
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
        self.assertTrue(flow._trim({}, "cover power"))
        self.assertTrue(flow._trim({"trim": True}, "cover power"))
        self.assertTrue(flow._trim({"trim": "on"}, "cover power"))
        self.assertFalse(flow._trim({"trim": "off"}, "cover robots"))
        with self.assertRaises(flow.FlowError) as cm:
            flow._trim({"trim": "some"}, "cover power")
        self.assertIn("cover power --trim some: on (the default", str(cm.exception))


class CheckPowerTest(unittest.TestCase):
    """``cover power --check``: the design's own poles judged, none laid."""

    TEXT = ("e a/m0 assembling-machine-1 2.5,2.5\n"
            "e a/m1 assembling-machine-1 20.5,2.5\n"
            "e b/m0 assembling-machine-1 34.5,2.5 dnp=1\n"
            "e hp/p medium-electric-pole 4.5,2.5\n"
            "e power/p0 medium-electric-pole 18.5,2.5\n")

    def test_it_names_the_machine_no_pole_of_the_design_powers(self):
        from fkcore.cover import check_power
        lay = L(self.TEXT, "40x6")
        lines, checks = check_power(lay, CAT)
        self.assertEqual(lines, ["cover power power --check: no pole laid; 1 poles of the "
                                 "design, 1/2 built electric entities powered, 1 wire network"])
        self.assertEqual([(c.code, c.where) for c in checks], [("NO_POWER", "a/m1")])
        self.assertIn("assembling-machine-1 at 20.5,2.5 is in no pole's supply area (the "
                      "nearest is hp/p at 4.5,2.5, 16 tiles away)", checks[0].msg)
        # enough poles, in reach of each other: nothing to say; out of reach: power-split
        lay.add(fkp.Entity("hq/p", "medium-electric-pole", 22.5, 2.5, None, {}))
        lines, checks = check_power(lay, CAT)
        self.assertIn("2/2 built electric entities powered, 2 wire networks", lines[0])
        self.assertEqual([c.code for c in checks], ["power-split"])
        lay.add(fkp.Entity("hr/p", "medium-electric-pole", 13.5, 2.5, None, {}))
        self.assertEqual(check_power(lay, CAT)[1], [])

    def test_pinned_poles_that_suffice_get_no_pole_from_the_cover(self):
        lay = L(self.TEXT.replace("e power/p0 medium-electric-pole 18.5,2.5\n", "")
                + "e hq/p medium-electric-pole 13.5,2.5\ne hr/p medium-electric-pole 22.5,2.5\n"
                + "e hs/p medium-electric-pole 31.5,2.5\n", "40x6")
        poles, rep = cover_power(lay, CAT)
        self.assertEqual((poles, rep.covered, rep.total, rep.components), ([], 3, 3, 1))


def chests(far_dnp, port=True, near_dnp=False):
    text = ("e a/c0 passive-provider-chest 6.5,6.5" + (" dnp=1" if near_dnp else "") + "\n"
            "e b/c0 passive-provider-chest 150.5,6.5" + (" dnp=1" if far_dnp else "") + "\n")
    if port:
        text += "e hub/r roboport 12,8\n"
    return L(text, "160x14")


def own(lay):
    return sorted(((e.key, e.name, e.x, e.y, bool(e.attrs.get("dnp")))
                   for e in lay.entities.values() if e.owner == "robots"))


class StageRobotsTest(unittest.TestCase):
    def test_a_roboport_only_dnp_chests_need_is_dnp_and_stands_where_the_full_one_does(self):
        full, rep = robots.apply_robots(chests(False), CAT, storage="storage-chest")
        self.assertEqual(len(own(full)), 2)                     # r0 and its storage chest
        self.assertEqual((rep.chests, rep.covered, rep.dnp), (2, 2, 0))
        pinned = [e for e in full.entities.values() if e.owner == "robots"]
        for pins in ((), pinned):
            stage, rep = robots.apply_robots(chests(True), CAT, storage="storage-chest",
                                             pinned=pins)
            self.assertEqual([r[:4] for r in own(stage)], [r[:4] for r in own(full)])
            self.assertEqual([r[4] for r in own(stage)], [True, True])
            self.assertEqual((rep.chests, rep.covered, rep.dnp, rep.checks), (1, 1, 1, []))
            self.assertIn("1 only for DNP chests, laid out, not built", rep.summary())
            self.assertEqual(fkp.invariants(stage, CAT), [])
        # --trim off: laid the same, and built
        kept, rep = robots.apply_robots(chests(True), CAT, storage="storage-chest", trim=False)
        self.assertEqual((own(kept), rep.dnp), (own(full), 0))
        # the stage first, then the full design: the roboport stays and is built
        pinned = [e for e in stage.entities.values() if e.owner == "robots"]
        later, rep = robots.apply_robots(chests(False), CAT, storage="storage-chest",
                                         pinned=pinned)
        self.assertEqual(own(later), own(full))
        self.assertEqual(rep.pinned, 1)

    def test_a_committed_roboport_with_built_chests_in_its_square_too(self):
        # t1: r0 was laid for four far chests; with those DNP it stayed built, because built
        # chests the mall's own roboport serves stand in its square as well
        text = ("e a/c0 passive-provider-chest 6.5,6.5\n"
                "e a/c1 passive-provider-chest 40.5,6.5 dnp=1\n"
                "e hub/r roboport 12,8\n")
        lay = L(text, "60x14")
        pinned = [fkp.Entity("robots/r0", "roboport", 30, 4, None, {})]
        out, rep = robots.apply_robots(lay, CAT, pinned=pinned)
        self.assertEqual(own(out), [("robots/r0", "roboport", 30, 4, True)])
        self.assertEqual((rep.pinned, rep.dnp), (1, 1))
        # with no chest DNP it stays built, as it always did
        del lay.entities["a/c1"].attrs["dnp"]
        out, rep = robots.apply_robots(lay, CAT, pinned=pinned)
        self.assertEqual(own(out), [("robots/r0", "roboport", 30, 4, False)])

    def test_a_roboport_a_built_chest_needs_is_built(self):
        # both chests far from the layout's roboport, one of them DNP: one roboport, built
        text = ("e b/c0 passive-provider-chest 150.5,6.5\n"
                "e b/c1 passive-provider-chest 152.5,6.5 dnp=1\n"
                "e hub/r roboport 12,8\n")
        out, rep = robots.apply_robots(L(text, "160x14"), CAT)
        self.assertEqual([r[4] for r in own(out)], [False])
        self.assertEqual((rep.chests, rep.covered, rep.dnp), (1, 1, 0))

    def test_a_built_chest_only_a_dnp_roboport_reaches_gets_one_of_its_own(self):
        lay = chests(False, port=False)
        lay.add(fkp.Entity("hub/r", "roboport", 12, 8, None, {"dnp": 1}))
        lay.entities.pop("b/c0")
        out, rep = robots.apply_robots(lay, CAT)
        self.assertEqual([r[4] for r in own(out)], [False])
        self.assertEqual((rep.chests, rep.covered), (1, 1))

    def test_the_poles_only_a_dnp_roboport_needs_are_dnp(self):
        stage, _rep = robots.apply_robots(chests(True), CAT)
        poles, rep = cover_power(stage, CAT)
        far = [p for p in poles if p.x > 100]
        self.assertTrue(far)
        self.assertTrue(all(p.attrs.get("dnp") for p in far))
        self.assertTrue([p for p in poles if p.x < 20 and not p.attrs.get("dnp")])
        self.assertEqual(built_grid(stage, poles), ([], 1))


if __name__ == "__main__":
    unittest.main()
