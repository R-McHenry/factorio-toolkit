"""68-paste: the paste engine (fkcore.paste) from snapshots, and the executors in fkcore.apply
against a fake game link: settings written by Lua on a drill (P1), turned by a direction write,
the free surface's fast-replace and its report lines (P2), foreign things held (P4)."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import adopt, apply as applymod, codec, compose, fkp, link, own, paste, scene, sense
from fkcore.catalog import Catalog
from tests.test_own import record_of, snapshot_of as _snapshot_of
from tests.test_sense import NETS, WATCH, find, live_as_designed, surface


def setUpModule():
    # no game answers a read here: a settings read (apply's diff) fails at once instead of
    # waiting link.FILE_WAIT (180 s since 3.2.1), which made every apply test take minutes
    from unittest import mock as _mock
    from fkcore import link as _link
    global _no_wait
    _no_wait = _mock.patch.object(_link, "FILE_WAIT", 0.2)
    _no_wait.start()


def tearDownModule():
    _no_wait.stop()


CAT = Catalog.load()
AREA = [0, -2, 50, 14]


def diff(s, live, rec=None, area=AREA):
    rep = sense.sense(s, live, CAT, list(area), WATCH, net_items=NETS, own=rec)
    rep.live = live
    return rep


def snapshot_of(live):
    """test_own's snapshot, with what a capture carries besides: a recipe, an underground's end
    and an upgrade mark."""
    base = _snapshot_of(live)

    def snap(r, surface_name, area, tag="snap", keep=True):
        got = base(r, surface_name, area, tag, keep)
        for row, t in zip(got["things"], live["things"]):
            for k, f in (("rc", "recipe"), ("ug", "ug"), ("up", "upgrade")):
                if t.get(f) is not None:
                    row[k] = t[f]
        return got
    return snap


def swap_thing(live, at_name, x, y, **kw):
    """The thing of ``name`` on cell x, y in ``live`` replaced by one made of ``kw``, standing in
    the same place: turned, its origin cell is the one of its game position facing the new way
    (a splitter turned a half turn on its two cells has another origin cell)."""
    live = copy.deepcopy(live)
    t = find(live, at_name, x, y)
    live["things"].remove(t)
    fields = {"name": t["name"], "type": t["type"], "x": t["x"], "y": t["y"],
              "direction": t["direction"], "tiles": t["tiles"], "ug": t.get("ug")}
    fields.update(kw)
    if fields["direction"] != t["direction"]:
        g = CAT.centre_of(t["name"], (t["x"], t["y"]), t["direction"])
        fields["x"], fields["y"] = CAT.origin_of(fields["name"], *g, fields["direction"])
    live["things"].append(scene.thing(**fields))
    return live


def move(plan, key_end):
    return next(m for m in plan.moves if (m.key or "").endswith(key_end))


class GroupsTest(unittest.TestCase):
    def test_the_game_s_groups(self):
        self.assertEqual(paste.swap("assembling-machine-1", "assembling-machine-2"), "upgrade")
        self.assertEqual(paste.swap("transport-belt", "fast-transport-belt"), "upgrade")
        self.assertEqual(paste.swap("transport-belt", "splitter"), "replace")
        self.assertEqual(paste.swap("transport-belt", "underground-belt"), "upgrade")
        self.assertEqual(paste.swap("wooden-chest", "iron-chest"), "upgrade")
        self.assertIsNone(paste.swap("inserter", "long-handed-inserter"))
        self.assertIsNone(paste.swap("wooden-chest", "transport-belt"))
        self.assertEqual(paste.swap("stone-furnace", "electric-furnace"), "replace")

    def test_what_a_direction_write_reaches(self):
        # measured, notes-68-paste 4
        self.assertEqual(paste.rotation(CAT, "transport-belt", 4, None, 0, None), 4)
        self.assertEqual(paste.rotation(CAT, "inserter", 8, None, 0, None), 8)
        self.assertEqual(paste.rotation(CAT, "splitter", 8, None, 0, None), 8)
        self.assertIsNone(paste.rotation(CAT, "splitter", 4, None, 0, None))
        # an underground: only the same flow reversed (its end flips with the turn)
        self.assertEqual(paste.rotation(CAT, "underground-belt", 8, "out", 0, "input"), 8)
        self.assertIsNone(paste.rotation(CAT, "underground-belt", 0, "out", 0, "input"))
        self.assertIsNone(paste.rotation(CAT, "pipe-to-ground", 4, None, 0, None))


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.s = surface()
        self.live = live_as_designed(self.s)
        self.rec = record_of(self.s)

    def test_an_identical_world_is_all_same(self):
        plan = paste.classify(diff(self.s, self.live, self.rec), self.s, CAT, own=self.rec)
        self.assertEqual(set(plan.counts()), {"same"})
        self.assertEqual(plan.line(), f"paste: {len(self.s.entities)} same")

    def test_turned_ones_are_turned_and_the_other_end_is_replaced(self):
        live = swap_thing(self.live, "transport-belt", 10, 0, direction=0)          # b0 E
        live = swap_thing(live, "splitter", 15, 6, direction=12)                    # s0 E
        live = swap_thing(live, "underground-belt", 12, 0, direction=12, ug="output")  # u0
        live = swap_thing(live, "underground-belt", 13, 0, ug="input")              # u1 out E
        plan = paste.classify(diff(self.s, live, self.rec), self.s, CAT, own=self.rec)
        self.assertEqual((move(plan, "~iron/b0").verdict, move(plan, "~iron/b0").dir), ("rotate", 4))
        self.assertEqual((move(plan, "~gear/s0").verdict, move(plan, "~gear/s0").dir), ("rotate", 4))
        self.assertEqual((move(plan, "~iron/u0").verdict, move(plan, "~iron/u0").dir), ("rotate", 4))
        self.assertEqual(move(plan, "~iron/u1").verdict, "replace")
        self.assertIn("other underground end", move(plan, "~iron/u1").why)

    def asm2(self):
        s = copy.deepcopy(self.s)
        s.entities["nauvis:mini/gears/m0"].name = "assembling-machine-2"
        return s

    def test_a_t2_over_the_toolkit_s_t1_is_an_upgrade(self):
        s = self.asm2()
        m = move(paste.classify(diff(s, self.live, self.rec), s, CAT, own=self.rec), "gears/m0")
        self.assertEqual((m.verdict, m.old, m.name), ("upgrade", "assembling-machine-1",
                                                      "assembling-machine-2"))

    def test_a_t2_over_a_foreign_t1_is_held_until_it_is_owned(self):
        s = self.asm2()
        rec = dict(self.rec)
        del rec[own.at("assembling-machine-1", 11, 3)]
        live = swap_thing(self.live, "assembling-machine-1", 11, 3, last_user="Rory_618")
        m = move(paste.classify(diff(s, live, rec), s, CAT, own=rec), "gears/m0")
        self.assertEqual((m.verdict, m.owner), ("refuse", "hand edit by Rory_618"))
        self.assertEqual(min(m.tiles), [10, 2])
        line = paste.foreign_line(m)
        self.assertIn("assembling-machine-1 stands there, hand edit by Rory_618; held", line)
        self.assertIn("fk adopt 10,2,12,4 --write", line)
        self.assertIn("fk own 10,2,12,4", line)
        # --over-foreign: the paste goes over it, an upgrade as for its own
        m = move(paste.classify(diff(s, live, rec), s, CAT, own=rec, over_foreign=True), "gears/m0")
        self.assertEqual(m.verdict, "upgrade")
        # fk own: in the record under an owned/ key, its last_user no longer makes it foreign
        rec[own.at("assembling-machine-1", 11, 3)] = own.Row(
            "nauvis:owned/10_2/assembling-machine-10", "assembling-machine-1", 11, 3)
        m = move(paste.classify(diff(s, live, rec), s, CAT, own=rec), "gears/m0")
        self.assertEqual(m.verdict, "upgrade")

    def test_a_splitter_over_the_toolkit_s_belts_is_a_replace(self):
        live = copy.deepcopy(self.live)
        live["things"].remove(find(live, "splitter", 15, 6))
        belts = [own.Row(f"nauvis:mini/old/b{k}", "transport-belt", 15, y, 4)
                 for k, y in enumerate((5, 6))]
        for b in belts:
            live["things"].append(scene.thing(name="transport-belt", type="transport-belt",
                                              x=b.x, y=b.y, direction=4))
        rec = record_of(self.s, *belts)
        m = move(paste.classify(diff(self.s, live, rec), self.s, CAT, own=rec), "~gear/s0")
        self.assertEqual((m.verdict, m.old), ("replace", "transport-belt"))
        self.assertEqual(len(m.under), 2)

    def test_another_group_in_the_way_is_cleared_and_a_foreign_ghost_holds_nothing(self):
        live = swap_thing(self.live, "transport-belt", 10, 0, name="wooden-chest",
                          type="container")
        rec = record_of(self.s, own.Row("nauvis:mini/old/c0", "wooden-chest", 10, 0))
        m = move(paste.classify(diff(self.s, live, rec), self.s, CAT, own=rec), "~iron/b0")
        self.assertEqual(m.verdict, "clear")
        ghost = swap_thing(self.live, "transport-belt", 10, 0, name="wooden-chest",
                           type="container", ghost=True)
        m = move(paste.classify(diff(self.s, ghost, self.rec), self.s, CAT, own=self.rec),
                 "~iron/b0")
        self.assertEqual(m.verdict, "clear")

    def test_the_drill_s_new_condition_is_a_settings_move_by_lua(self):
        s0, s1 = drill_design(), drill_design("if=iron-plate<5")
        rec = own.rows_of(s0)
        live = live_as_designed(s0)
        m = move(paste.classify(diff(s1, live, rec, (0, 0, 9, 9)), s1, CAT, own=rec), "m/m0")
        self.assertEqual((m.verdict, m.lua), ("settings", True))

    def test_a_free_surface_names_a_mark_nothing_carries_out(self):
        live = swap_thing(self.live, "assembling-machine-1", 11, 3,
                          upgrade="assembling-machine-2")
        plan = paste.classify(diff(self.s, live, self.rec), self.s, CAT, own=self.rec, free=True)
        (m,) = plan.of("stuck")
        self.assertIn("marked for upgrade to assembling-machine-2", m.why)
        plan = paste.classify(diff(self.s, live, self.rec), self.s, CAT, own=self.rec)
        self.assertEqual(plan.of("stuck"), [])


def drill_design(attrs=""):
    lay = fkp.loads("fkp 2 factory d\nbox 0,0 2,2\n"
                    f"e m/m0 electric-mining-drill 1,1 S resource=iron-ore {attrs}\n")
    return compose.compose(fkp.loads("fkp 2 surface nauvis\nplot d origin 0,0 rot 0 box 0,0 2,2\n"),
                           {"d": lay}, CAT)


class FakeGame:
    """The game as an apply asks it: decon orders, and the 68-paste writers answer ok."""

    def __init__(self, fail=()):
        self.calls, self.ordered, self.written, self.turned, self.fast = [], [], [], [], []
        self.destroyed, self.fail = [], set(fail)

    @staticmethod
    def data(body):
        part = body.rsplit("json_to_table(", 1)[1].split(")) do", 1)[0]
        return json.loads(json.loads(part))

    def lua(self, body):
        self.calls.append(body)
        if "order_deconstruction" in body:
            got = self.data(body)
            self.ordered += [tuple(t) for t in got]
            return str(len(got))
        if "get_or_create_control_behavior" in body:
            got = self.data(body)
            self.written += got
            return json.dumps(["ok"] * len(got))
        if "e.direction = t[4]" in body:
            got = self.data(body)
            self.turned += got
            return json.dumps(["ok"] * len(got))
        if "fast_replace = true" in body:
            got = self.data(body)
            self.fast += got
            return json.dumps(["refused" if t[0] in self.fail else "ok" for t in got])
        if "e.destroy() n = n + 1" in body:
            self.destroyed.append(body)
            return "1"
        if "g.revive()" in body:
            return "0 2" if self.fail else "0 0"
        if "type = 'entity-ghost'}) do if #o" in body:
            return json.dumps([["splitter", 15.5, 6, 4]])          # the game's position
        return "0"


def run(s, live, rec, free=False, area=None, after=None, **kw):
    """An apply against the fake game; ``after``: the world the snapshots after the paste find
    (default: as before it)."""
    r = FakeGame(kw.pop("fail", ()))
    first, then = snapshot_of(live), snapshot_of(after or live)

    def snap(r_, surface_name, area_, tag="snap", keep=True):
        return (first if tag.endswith("-before") else then)(r_, surface_name, area_, tag, keep)

    def ghosts(r_, surface_name, force, es, ws):
        return {"n": len(es), "missed": {}}
    with mock.patch.object(link, "snapshot", snap), \
            mock.patch.object(link, "paste", lambda *a, **k: "0"), \
            mock.patch.object(applymod.wiresmod, "run", return_value=None), \
            mock.patch.object(link, "ghosts", ghosts):
        rep = applymod.apply(r, s, CAT, area, free=free, policy=None if free else WATCH,
                             net_items=NETS, own=rec, force="lab" if free else None, **kw)
    return r, rep


class PlayExecutorTest(unittest.TestCase):
    def test_a_drill_s_new_condition_is_written_and_nothing_is_ordered_out(self):
        # P1's done line: a drill condition change reports written, nothing ordered out
        s0, s1 = drill_design(), drill_design("if=iron-plate<5")
        r, rep = run(s1, live_as_designed(s0), own.rows_of(s0))
        self.assertEqual(r.ordered, [])
        self.assertEqual(rep.resettled, [])
        (k, why), = rep.written
        self.assertEqual(k, "nauvis:d/m/m0")
        self.assertIn("by Lua, a paste writes none on a mining-drill", why)
        (name, x, y, cb), = r.written
        self.assertEqual((name, x, y), ("electric-mining-drill", 1.5, 1.5))
        self.assertTrue(cb["circuit_enabled"])
        self.assertEqual(cb["circuit_condition"]["constant"], 5)

    def test_a_turned_belt_is_turned_not_relaid(self):
        s = surface()
        live = swap_thing(live_as_designed(s), "transport-belt", 10, 0, direction=0)
        r, rep = run(s, live, record_of(s), after=live_as_designed(s))
        self.assertEqual(r.turned, [["transport-belt", 10.5, 0.5, 4]])
        self.assertEqual(rep.rotated, [("nauvis:mini/~iron/b0", "transport-belt", 4)])
        self.assertEqual(r.ordered, [])
        self.assertIn("rotated 1 (a direction write turns them where they stand)",
                      "\n".join(rep.lines()))

    def test_a_foreign_t1_holds_its_row_and_over_foreign_upgrades_it(self):
        s = surface()
        s.entities["nauvis:mini/gears/m0"].name = "assembling-machine-2"
        rec = record_of(s)
        live = swap_thing(live_as_designed(s), "assembling-machine-2", 11, 3,
                          name="assembling-machine-1", last_user="Rory_618")
        r, rep = run(s, live, rec)
        (m,) = rep.refused
        self.assertEqual(m.key, "nauvis:mini/gears/m0")
        self.assertNotIn("nauvis:mini/gears/m0", [row["src"] for row in rep.rows])
        self.assertFalse(any("order_upgrade" in c for c in r.calls))
        r, rep = run(s, live, rec, over_foreign=True)
        self.assertEqual(rep.refused, [])
        self.assertTrue(any("order_upgrade" in c for c in r.calls))
        self.assertIn("nauvis:owned/over-foreign/assembling-machine-10",
                      [row.key for row in rep.own.values()])
        self.assertTrue(any("taken by --over-foreign" in h for h in rep.hand))

    def test_hold_keeps_the_old_carriers_until_the_new_net_stands(self):
        s = surface()
        live = copy.deepcopy(live_as_designed(s))
        live["things"].remove(find(live, "transport-belt", 11, 0))          # ~iron/b1 not built
        old = own.Row("nauvis:mini/~iron/b99", "transport-belt", 16, 1, 4, "mini/iron")
        live["things"].append(scene.thing(name="transport-belt", type="transport-belt",
                                          x=16, y=1, direction=4))
        rec = record_of(s, old)
        r, rep = run(s, live, rec)
        self.assertIn(("transport-belt", 16.5, 1.5), r.ordered)
        r, rep = run(s, live, rec, hold=True)
        self.assertNotIn(("transport-belt", 16.5, 1.5), r.ordered)
        self.assertEqual(rep.held_carriers, [("transport-belt", 16, 1, 4)])   # its cell
        self.assertIn("hold: 1 old carriers stay up", "\n".join(rep.lines()))


class FreeExecutorTest(unittest.TestCase):
    def test_a_t2_over_its_own_t1_is_fast_replaced_not_destroyed(self):
        # P2's done line: asm-1 -> asm-2 on the lab keeps its contents (create_entity
        # fast_replace, spill=false: measured, notes-68-paste 2)
        s = surface()
        s.entities["nauvis:mini/gears/m0"].name = "assembling-machine-2"
        live = swap_thing(live_as_designed(s), "assembling-machine-2", 11, 3,
                          name="assembling-machine-1")
        rec = record_of(surface())
        r, rep = run(s, live, rec, free=True)
        self.assertEqual(r.fast, [["assembling-machine-2", 11.5, 3.5, None, None, False]])
        self.assertEqual(rep.upgraded, [("nauvis:mini/gears/m0", "assembling-machine-1",
                                         "assembling-machine-2")])
        self.assertEqual(r.destroyed, [])
        self.assertIn("upgraded 1 (swapped in place; settings, wires and contents stay)",
                      "\n".join(rep.lines()))

    def test_a_splitter_over_belts_is_replaced_with_their_items(self):
        s = surface()
        live = copy.deepcopy(live_as_designed(s))
        live["things"].remove(find(live, "splitter", 15, 6))
        belts = [own.Row(f"nauvis:mini/old/b{k}", "transport-belt", 15, y, 4)
                 for k, y in enumerate((5, 6))]
        for b in belts:
            live["things"].append(scene.thing(name="transport-belt", type="transport-belt",
                                              x=b.x, y=b.y, direction=4))
        r, rep = run(s, live, record_of(s, *belts), free=True)
        self.assertEqual(r.fast, [["splitter", 15.5, 6.0, 4, None, True]])
        self.assertEqual(rep.replaced, [("nauvis:mini/~gear/s0", "transport-belt", "splitter")])

    def test_what_will_not_revive_is_named(self):
        s = surface()
        s.entities["nauvis:mini/gears/m0"].name = "assembling-machine-2"
        live = swap_thing(live_as_designed(s), "assembling-machine-2", 11, 3,
                          name="assembling-machine-1")
        r, rep = run(s, live, record_of(surface()), free=True, fail={"assembling-machine-2"})
        self.assertTrue(any(k == "nauvis:mini/gears/m0" and "destroyed and laid new" in why
                            for k, why in rep.fresh))
        self.assertEqual(rep.unrevived, [("splitter", 15, 6)])                # its cell
        self.assertIn("not revived 2: something stands in their way (splitter 15,6",
                      "\n".join(rep.lines()))

    def test_foreign_things_hold_their_rows_on_the_lab_too(self):
        s = surface()
        live = swap_thing(live_as_designed(s), "transport-belt", 10, 0, name="wooden-chest",
                          type="container", last_user="Rory_618")
        r, rep = run(s, live, record_of(s), free=True)
        (m,) = rep.refused
        self.assertEqual(m.owner, "hand edit by Rory_618")
        self.assertIn("foreign mini/~iron/b0", "\n".join(rep.lines()))


if __name__ == "__main__":
    unittest.main()


class PasteWorld:
    """The world an ``fk paste`` meets: what stands (``things``, snapshot rows) and the game's
    superforced paste, which lands a row nowhere something of its name already stands and
    otherwise stands it up built (robots, or the revive, at once)."""

    def __init__(self, things=()):
        self.things = [dict(t) for t in things]
        self.pastes = []

    @staticmethod
    def row(name, x, y, d=0, ghost=False, lu=None, rc=None):
        """A snapshot row of ``name`` at game position (x, y), its box from its cells."""
        tiles = CAT.cells(name, CAT.origin_of(name, float(x), float(y), d or 0), d or 0)
        return {"n": name, "t": CAT.kind(name), "x": float(x), "y": float(y), "d": d or 0,
                "g": ghost, "force": "player", "lu": lu, "rc": rc,
                "box": [min(a for a, _b in tiles) + 0.1, min(b for _a, b in tiles) + 0.1,
                        max(a for a, _b in tiles) + 0.9, max(b for _a, b in tiles) + 0.9]}

    def snapshot(self, r, surface_name, area, tag="snap", keep=True):
        return {"tick": 99, "area": list(area), "things": [dict(t) for t in self.things]}

    def paste(self, r, surface, force, bp, at):
        rows, _desc, _wires = codec.parse_blueprint(bp)
        self.pastes.append(rows)
        n = 0
        for row in rows:
            d = row["direction"] or 0
            tiles = set(CAT.cells(row["name"],
                                  CAT.origin_of(row["name"], float(row["x"]), float(row["y"]), d),
                                  d))
            if any(set(map(tuple, scene.box_tiles(t["box"]))) & tiles for t in self.things):
                continue
            self.things.append(self.row(row["name"], row["x"], row["y"], row["direction"],
                                        rc=(row.get("attrs") or {}).get("recipe")))
            n += 1
        return str(n)

    def patches(self):
        return [mock.patch.object(link, "snapshot", self.snapshot),
                mock.patch.object(link, "paste", self.paste),
                mock.patch.object(link, "ghosts", return_value={"n": 0, "missed": {}}),
                mock.patch.object(applymod.wiresmod, "run", return_value=None)]


BLOCK = [{"src": "std/assembling-machine-10", "name": "assembling-machine-1", "x": 11.5,
          "y": 11.5, "direction": None, "attrs": {"recipe": "iron-gear-wheel"}},
         {"src": "std/iron-chest0", "name": "iron-chest", "x": 13.5, "y": 10.5, "direction": None,
          "attrs": {}}]


class PasteCommandTest(unittest.TestCase):
    """P3: fk paste on the engine (placements.paste_surface, apply.paste_at)."""

    def paste(self, world, rows=BLOCK, own_rec=None, free=False, **kw):
        r = FakeGame()
        area = (0, 0, 19, 19)
        stack = [p for p in world.patches()]
        for p in stack:
            p.start()
        try:
            return applymod.paste_at(r, "nauvis", "std", rows, CAT, area, free=free,
                                     force="player", own=own_rec, **kw)
        finally:
            for p in stack:
                p.stop()

    def test_twice_at_one_origin_places_0_and_writes_0(self):
        world = PasteWorld()
        rep, rec = self.paste(world)
        self.assertEqual(rep.pasted, 2)
        self.assertEqual(sorted(r.key for r in rec.values()),
                         ["nauvis:paste/std/assembling-machine-10", "nauvis:paste/std/iron-chest0"])
        rep, rec2 = self.paste(world, own_rec=rec)
        self.assertEqual((rep.pasted, rep.written, rep.decon, rep.upgraded), (0, [], 0, []))
        self.assertEqual(rep.plan.line(), "paste: 2 same")
        self.assertEqual(rec2, rec)

    def test_the_base_s_own_on_its_tiles_is_foreign_to_it_and_never_taken_up(self):
        # the base's design owns a chest where the paste puts its chest: held, not ordered out
        world = PasteWorld([PasteWorld.row("wooden-chest", 13.5, 10.5)])
        base = {own.at("wooden-chest", 13, 10): own.Row("nauvis:mini/x/c0", "wooden-chest",
                                                        13, 10)}
        rep, rec = self.paste(world, own_rec=base)
        (m,) = rep.refused
        self.assertEqual(m.key, "nauvis:paste/std/iron-chest0")
        self.assertIn("fk own 13,10,13,10", paste.foreign_line(m))
        self.assertEqual(rep.decon, 0)
        self.assertEqual(rec[own.at("wooden-chest", 13, 10)].key, "nauvis:mini/x/c0")
        self.assertEqual(rep.pasted, 1)

    def test_a_t2_paste_over_its_own_t1_upgrades_it(self):
        world = PasteWorld()
        _rep, rec = self.paste(world)
        t2 = [dict(BLOCK[0], name="assembling-machine-2"), BLOCK[1]]
        rep, _rec = self.paste(world, rows=t2, own_rec=rec)
        (m,) = rep.plan.of("upgrade")
        self.assertEqual((m.key, m.old, m.name), ("nauvis:paste/std/assembling-machine-10",
                                                  "assembling-machine-1", "assembling-machine-2"))

    def test_a_dropped_row_of_this_paste_is_taken_up_and_nothing_else(self):
        world = PasteWorld([PasteWorld.row("wooden-chest", 3.5, 3.5)])
        base = {own.at("wooden-chest", 3, 3): own.Row("nauvis:mini/x/c0", "wooden-chest", 3, 3)}
        _rep, rec = self.paste(world, own_rec=base)
        rep, rec = self.paste(world, rows=BLOCK[:1], own_rec=rec)
        self.assertEqual(rep.dropped, 1)                           # the chest of this paste
        self.assertIn(own.at("wooden-chest", 3, 3), rec)            # the base's stays its own
        self.assertNotIn(own.at("iron-chest", 13, 10),
                         {k for k, v in rec.items() if not v.key.startswith("nauvis:paste/")})


def gear_design(machine="assembling-machine-2"):
    """One gear assembler instance (``gears = Assembler<...>``) on a 5x5 factory."""
    lay = fkp.loads("fkp 2 factory g\nbox 0,0 4,4\n"
                    f"inst gears Assembler machine={machine} recipe=iron-gear-wheel origin 1,1 rot 0 "
                    "sig 0123456789\n"
                    f"e gears/m0 {machine} 2,2 recipe=iron-gear-wheel\n")
    return compose.compose(fkp.loads("fkp 2 surface nauvis\nplot g origin 0,0 rot 0 box 0,0 4,4\n"),
                           {"g": lay}, CAT)


class ForeignDoneTest(unittest.TestCase):
    """P4's done line: a T2 over a hand-built T1 is held with one line; after fk own the next
    build upgrades it; after fk adopt the design holds the T1 and the paste lays nothing."""

    def setUp(self):
        self.s = gear_design()
        t1 = live_as_designed(gear_design("assembling-machine-1"))
        for t in t1["things"]:
            t["last_user"] = "Rory_618"
        self.live = t1

    def test_held_then_owned_then_adopted(self):
        # held, one foreign line naming both ways out
        r, rep = run(self.s, self.live, {}, area=(0, 0, 4, 4))
        (m,) = rep.refused
        self.assertEqual(m.key, "nauvis:g/gears/m0")
        foreign = [ln for ln in rep.lines() if "foreign" in ln]
        self.assertEqual(len([ln for ln in foreign if "stands there" in ln]), 1, foreign)
        self.assertEqual(r.ordered, [])
        # fk own: the next build upgrades it
        rec, added, had = own.take({}, "nauvis", self.live["things"], (0, 0, 4, 4))
        self.assertEqual(([a.name for a in added], had), (["assembling-machine-1"], 0))
        self.assertTrue(added[0].key.startswith("nauvis:owned/0_0/"))
        r, rep = run(self.s, self.live, rec, area=(0, 0, 4, 4))
        self.assertEqual(rep.refused, [])
        (up,) = rep.plan.of("upgrade")
        self.assertEqual((up.old, up.name), ("assembling-machine-1", "assembling-machine-2"))
        # fk adopt: the instance's building becomes the T1 that stands, and nothing is laid
        plan = paste.classify(diff(self.s, self.live, {}, (0, 0, 4, 4)), self.s, CAT, own={})
        (p,) = adopt.machine_proposals(plan.of("refuse"), self.s, CAT, {"g": "g"})
        self.assertEqual((p.module, p.inst, p.line), ("g", "gears", "machine=assembling-machine-1"))
        game = tempfile.mkdtemp(prefix="fkadopt-")
        self.addCleanup(shutil.rmtree, game, True)
        with open(os.path.join(game, "g.fk"), "w", newline="\n") as fh:
            fh.write("gears = Assembler<recipe=iron-gear-wheel, machine=assembling-machine-2> "
                     "@(1, 1)\n")
        (done,) = adopt.write_retiers(game, [p])
        self.assertEqual(done[2], "gears = Assembler<recipe=iron-gear-wheel, "
                                  "machine=assembling-machine-1> @(1, 1)")
        s1 = gear_design("assembling-machine-1")        # the source built again
        r, rep = run(s1, self.live, {}, area=(0, 0, 4, 4))
        self.assertEqual(rep.plan.line(), "paste: 1 same")
        self.assertEqual((rep.refused, r.ordered, rep.written), ([], [], []))

    def test_an_instance_of_two_machines_is_not_rewritten(self):
        s = surface()
        s.entities["nauvis:mini/gears/m0"].name = "assembling-machine-2"
        live = live_as_designed(surface())
        for t in live["things"]:
            t["last_user"] = "Rory_618"
        plan = paste.classify(diff(s, live, {}), s, CAT, own={})
        props = adopt.machine_proposals(plan.of("refuse"), s, CAT, {"mini": "mini"})
        (p,) = [p for p in props if p.key.endswith("gears/m0")]
        self.assertIsNone(p.line)
        self.assertIn("gears has 2 of them", p.note)


class HeldReleaseTest(unittest.TestCase):
    def test_wait_built_orders_the_held_carriers_out_and_the_file_goes(self):
        game = tempfile.mkdtemp(prefix="fkheld-")
        self.addCleanup(shutil.rmtree, game, True)
        path = applymod.held_path(game, "nauvis")
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as fh:
            json.dump({"surface": "nauvis", "force": "player", "free": False,
                       "held": [["transport-belt", 1, 0, 4], ["transport-belt", 2, 0, 4]]}, fh)
        r = FakeGame()
        lines = applymod.release_held(r, game, "nauvis")
        self.assertEqual(r.ordered, [("transport-belt", 1.5, 0.5), ("transport-belt", 2.5, 0.5)])
        self.assertEqual(lines, ["held: 2 of 2 old carriers kept up by apply --hold ordered out "
                                 "now that the new rows stand"])
        self.assertFalse(os.path.exists(path))
        self.assertEqual(applymod.release_held(r, game, "nauvis"), [])


class FoundOnTheLaptopServerTest(unittest.TestCase):
    """What the engine probe (tools/paste_probe.py engine) found on a laptop server."""

    def test_fk_own_on_a_paste_s_tiles_lets_the_paste_upgrade_it(self):
        world = PasteWorld([PasteWorld.row("assembling-machine-1", 11.5, 11.5,
                                           rc="iron-gear-wheel")])
        t2 = [dict(BLOCK[0], name="assembling-machine-2"), BLOCK[1]]
        rep, rec = PasteCommandTest.paste(None, world, rows=t2, own_rec={})
        self.assertEqual(len(rep.refused), 1)
        live = scene.from_capture(world.snapshot(None, "nauvis", (0, 0, 19, 19)), CAT)
        rec, added, _had = own.take(rec, "nauvis", live["things"], (10, 10, 12, 12))
        self.assertEqual(len(added), 1)
        rep, rec = PasteCommandTest.paste(None, world, rows=t2, own_rec=rec)
        self.assertEqual(rep.refused, [])
        (m,) = rep.plan.of("upgrade")
        self.assertEqual(m.old, "assembling-machine-1")

    def test_an_upgrade_in_flight_stands_for_its_row(self):
        s = ClassifyTest.asm2(mock.Mock(s=surface()))
        rec = record_of(surface())
        del rec[own.at("assembling-machine-1", 11, 3)]              # the apply let it go
        live = swap_thing(live_as_designed(surface()), "assembling-machine-1", 11, 3,
                          upgrade="assembling-machine-2")
        m = move(paste.classify(diff(s, live, rec), s, CAT, own=rec), "gears/m0")
        self.assertEqual(m.verdict, "same")
        self.assertIn("ordered up to it", m.why)

    def test_a_paste_again_while_the_upgrade_is_in_flight_orders_nothing_out(self):
        world = PasteWorld([PasteWorld.row("assembling-machine-1", 11.5, 11.5,
                                           rc="iron-gear-wheel")])
        t2 = [dict(BLOCK[0], name="assembling-machine-2"), BLOCK[1]]
        rec = {own.at("assembling-machine-1", 11, 11): own.Row(
            "nauvis:owned/10_10/assembling-machine-10", "assembling-machine-1", 11, 11)}
        rep, rec = PasteCommandTest.paste(None, world, rows=t2, own_rec=rec)
        self.assertEqual(len(rep.plan.of("upgrade")), 1)
        world.things[0]["up"] = "assembling-machine-2"         # ordered up; no robot yet
        rep, rec = PasteCommandTest.paste(None, world, rows=t2, own_rec=rec)
        self.assertEqual((rep.plan.line(), rep.decon), ("paste: 2 same", 0))
