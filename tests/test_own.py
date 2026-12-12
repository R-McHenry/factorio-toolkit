"""fkcore.own (1.2): the toolkit's own entities, what the applies pasted. The 0534 run kept its own
dropped rows under ``watch plots: keep``, left a moved plot's 166 entities standing as marked
outside every plot, and an emptied factory's 28 ghosts; the record makes them unowned."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from fkcore import apply as applymod, codec, compose, fkp, link, own, scene, sense
from fkcore import build as fb, buildrun
from fkcore.catalog import Catalog
from tests.test_sense import AREA, MINI, NETS, SURFACE, WATCH, find, live_as_designed, surface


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
# the record holds origin cells; a game read and a Lua order hold game positions
OLD_BELT = own.Row("nauvis:mini/~old/b0", "transport-belt", 16, 1, 4, "mini/old")
OLD_GHOST = own.Row("nauvis:mini/old/m0", "assembling-machine-1", 25, 3, None, None)


def record_of(s, *extra):
    rec = own.rows_of(s)
    for row in extra:
        rec[own.at(row.name, row.x, row.y)] = row
    return rec


def with_old(live, belt_user=None):
    """The design built, plus the old belt (in the plot) and the old ghost (sanctioned)."""
    live = copy.deepcopy(live)
    live["things"] += [scene.thing(name="transport-belt", type="transport-belt", x=16, y=1,
                                   direction=4, last_user=belt_user),
                       scene.thing(name="assembling-machine-1", type="assembling-machine",
                                   x=25, y=3, tiles=[[x, y] for x in (24, 25, 26)
                                                         for y in (2, 3, 4)], ghost=True)]
    return live


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkown-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_the_seed_is_the_last_written_fkp_files(self):
        with open(os.path.join(self.dir, "nauvis.fkp"), "w", newline="\n") as fh:
            fh.write(SURFACE.replace("box 0,0 6,6", "box 0,0 6,6 module=mini"))
        with open(os.path.join(self.dir, "mini.fkp"), "w", newline="\n") as fh:
            fh.write(MINI)
        rec = own.seed(self.dir, "nauvis", CAT)
        self.assertEqual(len(rec), 20)                           # mini's 19 and the roboport
        belt = rec[own.at("transport-belt", 10, 0)]
        self.assertEqual((belt.key, belt.net), ("nauvis:mini/~iron/b0", "mini/iron"))
        self.assertIsNone(rec[own.at("roboport", 2, 10)].net)
        own.save(self.dir, "nauvis", rec)
        self.assertEqual(own.load(self.dir, "nauvis"), rec)
        self.assertEqual(own.seed(tempfile.gettempdir() + "/no-such-game", "nauvis", CAT), {})

    def test_a_record_of_game_positions_is_refused(self):
        p = own.path(self.dir, "nauvis")
        os.makedirs(os.path.dirname(p))
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"surface": "nauvis", "sigs": True, "rows": [
                ["nauvis:m/~a/s0", "splitter", 6, 3.5, 8, "m/a"]]}, fh)
        with self.assertRaisesRegex(ValueError, "game positions"):
            own.load(self.dir, "nauvis", CAT)
        with self.assertRaises(ValueError):
            own.at("splitter", 5.5, 3)

    def test_an_apply_keeps_what_is_outside_and_what_still_stands(self):
        s = surface()
        far = own.Row("nauvis:mini/~old/b9", "transport-belt", 90, 3, 4, "mini/old")
        gone = own.Row("nauvis:mini/~old/b8", "transport-belt", 20, 9, 4, "mini/old")
        rec = record_of(s, OLD_BELT, far, gone)
        self.assertEqual({r.key for r in own.dropped(rec, s)},
                         {OLD_BELT.key, far.key, gone.key})
        after = own.update(rec, s, CAT, AREA, None, standing=[own.at("transport-belt", 16, 1)])
        self.assertIn(own.at("transport-belt", 90, 3), after)           # outside the scope
        self.assertIn(own.at("transport-belt", 16, 1), after)           # still stood: ordered out
        self.assertNotIn(own.at("transport-belt", 20, 9), after)        # gone already
        self.assertTrue(set(own.rows_of(s)) <= set(after))              # the design, pasted


class RequesterSettingsTest(unittest.TestCase):
    """A3 (2.0.4): a requester's request is a setting of the standing chest: a changed one is laid
    fresh by the next apply (raising max= in the source left the game's request as it was)."""

    SURF = "fkp 2 surface nauvis\nplot asks origin 0,0 rot 0 box 0,0 2,0\n"
    V = sense.Verdict("ok", "requester-chest", 0, 0, key="nauvis:asks/c/req0")

    def design(self, most=10, trash=False):
        req = {"sections": [{"index": 1, "filters": [
            {"index": 1, "name": "iron-plate", "quality": "normal", "comparator": "=",
             "count": 10, "max_count": most}]}]}
        if trash:
            req["trash_not_requested"] = True
        fac = fkp.Layout("factory", "asks", (0, 0, 2, 0))
        fac.put("c/req0", "requester-chest", 0, 0,
                attrs={"config": codec.config_text({"request_filters": req})})
        return compose.compose(fkp.loads(self.SURF), {"asks": fac}, CAT)

    def sig(self, s):
        return own.rows_of(s)[own.at("requester-chest", 0, 0)].sig

    def test_a_changed_max_or_trash_is_a_changed_signature(self):
        old = self.design()
        self.assertNotEqual(self.sig(old), self.sig(self.design(most=40)))
        self.assertNotEqual(self.sig(old), self.sig(self.design(trash=True)))
        self.assertEqual(self.sig(old), self.sig(self.design()))

    def test_resettled_names_a_chest_whose_request_changed(self):
        rec = own.rows_of(self.design())
        self.assertEqual(own.resettled(rec, self.design(), [self.V]), [])
        for changed in (self.design(most=40), self.design(trash=True)):
            self.assertEqual([v.key for v in own.resettled(rec, changed, [self.V])],
                             ["nauvis:asks/c/req0"])


class SenseTest(unittest.TestCase):
    def setUp(self):
        self.s = surface()
        self.live = with_old(live_as_designed(self.s))

    def run_sense(self, live, rec):
        return sense.sense(self.s, live, CAT, AREA, WATCH, net_items=NETS, own=rec)

    def test_without_the_record_they_are_kept(self):
        rep = self.run_sense(self.live, None)
        self.assertEqual(rep.counts().get("marked"), 2)

    def test_own_dropped_rows_are_nobody_whatever_the_policy(self):
        rep = self.run_sense(self.live, record_of(self.s, OLD_BELT, OLD_GHOST))
        nobody = {v.key: v for v in rep.verdicts if v.verdict == "unowned"}
        self.assertEqual(set(nobody), {OLD_BELT.key, OLD_GHOST.key})
        self.assertEqual({v.action for v in nobody.values()}, {"own"})
        self.assertEqual(rep.marks, [])                                  # nothing is kept
        self.assertIn("transport-belt at 16,1: the toolkit's own (nauvis:mini/~old/b0), "
                      "dropped from the design (plots); the next apply removes it", rep.changes)
        self.assertIn("a ghost of assembling-machine-1 at 25,3: the toolkit's own "
                      "(nauvis:mini/old/m0), dropped from the design (sanctioned); the next "
                      "apply removes it", rep.changes)

    def test_a_row_a_player_touched_is_a_foreign_change(self):
        live = with_old(live_as_designed(self.s), belt_user="Rory_618")
        rep = self.run_sense(live, record_of(self.s, OLD_BELT, OLD_GHOST))
        belt = next(v for v in rep.verdicts if (v.x, v.y) == (16, 1))
        self.assertEqual((belt.verdict, belt.actor), ("marked", "Rory_618"))

    def test_a_claim_still_explains_it(self):
        live = copy.deepcopy(live_as_designed(self.s))
        live["things"].append(scene.thing(name="iron-chest", x=31, y=1))
        rec = record_of(self.s, own.Row("nauvis:kit/c0", "iron-chest", 31, 1))
        rep = self.run_sense(live, rec)
        self.assertIn("claimed", rep.counts())
        self.assertNotIn("unowned", rep.counts())


class FakeRcon:
    """The game, as far as an apply asks: pastes, and decon orders counted."""

    def __init__(self):
        self.calls, self.ordered = [], []

    def lua(self, body):
        self.calls.append(body)
        if "order_deconstruction" in body:
            data = json.loads(json.loads(body.split("json_to_table(", 1)[1].split(")) do", 1)[0]))
            self.ordered += [tuple(t) for t in data]
            return str(len(data))
        return "0"


def snapshot_of(live):
    """A fake ``link.snapshot``: the scene's things as the game reports them, at their game
    positions (``CAT.centre_of`` of their cells) with their bounding boxes."""
    def snap(r, surface_name, area, tag="snap", keep=True):
        rows = []
        for t in live["things"]:
            gx, gy = CAT.centre_of(t["name"], (t["x"], t["y"]), t["direction"]) \
                if CAT.has_entity(t["name"]) else (t["x"], t["y"])
            row = {"n": t["name"], "t": t["type"], "x": gx, "y": gy, "d": t["direction"],
                   "g": t["ghost"], "dc": t["decon"], "force": t["force"]}
            if t.get("last_user"):
                row["lu"] = t["last_user"]
            if t.get("items"):
                row["it"] = dict(t["items"])
            xs, ys = [p[0] for p in t["tiles"]], [p[1] for p in t["tiles"]]
            row["box"] = [min(xs) + 0.1, min(ys) + 0.1, max(xs) + 0.9, max(ys) + 0.9]
            rows.append(row)
        return {"tick": 1, "area": list(area), "things": rows}
    return snap


class ApplyTest(unittest.TestCase):
    def setUp(self):
        self.s = surface()

    def run_apply(self, live, rec, area=None):
        r = FakeRcon()
        with mock.patch.object(link, "snapshot", snapshot_of(live)), \
                mock.patch.object(link, "paste", lambda *a, **k: "0"):
            rep = applymod.apply(r, self.s, CAT, area, policy=WATCH,
                                 net_items=NETS, own=rec)
        return r, rep

    def test_the_apply_orders_its_own_dropped_rows_out_ghosts_too(self):
        live = with_old(live_as_designed(self.s))
        rec = record_of(self.s, OLD_BELT, OLD_GHOST)
        r, rep = self.run_apply(live, rec)
        self.assertEqual(sorted(r.ordered), [("assembling-machine-1", 25.5, 3.5),
                                             ("transport-belt", 16.5, 1.5)])
        self.assertEqual((rep.decon, rep.dropped), (2, 2))
        self.assertIn("2 unowned entities ordered for deconstruction (2 of them the toolkit's own, "
                      "dropped from the design)", "\n".join(rep.lines()))
        self.assertIn(own.at("transport-belt", 16, 1), rep.own)        # until robots took it
        # robots took them up: the next apply finds nothing, and the record forgets them
        r, rep = self.run_apply(live_as_designed(self.s), rep.own)
        self.assertEqual((r.ordered, rep.dropped), ([], 0))
        self.assertEqual(set(rep.own), set(own.rows_of(self.s)))

    def test_a_moved_plot_s_old_ground_is_in_the_default_area(self):
        far = own.Row("nauvis:mini/~old/b9", "transport-belt", 90, 3, 4, "mini/old")
        rec = record_of(self.s, far)
        self.assertEqual(applymod.default_area(self.s, CAT, None, None)[2], 18)   # last cell
        self.assertEqual(applymod.default_area(self.s, CAT, None, rec)[2], 92)
        live = copy.deepcopy(live_as_designed(self.s))
        live["things"].append(scene.thing(name="transport-belt", x=90, y=3, direction=4))
        r, rep = self.run_apply(live, rec)
        self.assertEqual(r.ordered, [("transport-belt", 90.5, 3.5)])          # its game position
        self.assertEqual(rep.area[2], 92)

    def test_an_emptied_scope_still_takes_its_rows_up(self):
        live = with_old(live_as_designed(self.s))
        rec = record_of(self.s, OLD_BELT)
        r, rep = self.run_apply(live, rec, area=(16, 0, 17, 2))      # only the old belt's cells
        self.assertEqual(r.ordered, [("transport-belt", 16.5, 1.5)])

    def test_old_poles_stay_up_until_the_new_ones_stand(self):
        # 1.7 (Rory, 2026-10-21): scaffolding. The design's pole is still a ghost, so the old one
        # stays up and power keeps running; once the new one stands, the next apply takes it up
        live = copy.deepcopy(live_as_designed(self.s))
        find(live, "small-electric-pole", 13, 1)["ghost"] = True
        live["things"].append(scene.thing(name="small-electric-pole", type="electric-pole",
                                          x=16, y=3))
        old = own.Row("nauvis:mini/power/p7", "small-electric-pole", 16, 3, None, None)
        r, rep = self.run_apply(live, record_of(self.s, old))
        self.assertEqual((r.ordered, rep.held, rep.decon, rep.dropped), ([], 1, 0, 0))
        self.assertIn("scaffold: 1 old poles and roboports stay up until the design's own stand",
                      "\n".join(rep.lines()))
        self.assertIn(own.at("small-electric-pole", 16, 3), rep.own)       # still the toolkit's
        find(live, "small-electric-pole", 13, 1)["ghost"] = False         # the new one stands
        r, rep = self.run_apply(live, rep.own)
        self.assertEqual((r.ordered, rep.held, rep.dropped),
                         ([("small-electric-pole", 16.5, 3.5)], 0, 1))

    def test_an_old_pole_on_the_design_s_ground_or_a_ghost_goes_at_once(self):
        live = copy.deepcopy(live_as_designed(self.s))
        find(live, "small-electric-pole", 13, 1)["ghost"] = True
        live["things"].remove(find(live, "assembling-machine-1", 11, 3))  # m0 not built yet
        under = own.Row("nauvis:mini/power/p8", "small-electric-pole", 11, 3, None, None)
        ghost = own.Row("nauvis:mini/power/p9", "small-electric-pole", 16, 4, None, None)
        live["things"] += [
            scene.thing(name="small-electric-pole", type="electric-pole", x=11, y=3),
            scene.thing(name="small-electric-pole", type="electric-pole", x=16, y=4,
                        ghost=True)]
        r, rep = self.run_apply(live, record_of(self.s, under, ghost))
        self.assertEqual(sorted(r.ordered), [("small-electric-pole", 11.5, 3.5),
                                             ("small-electric-pole", 16.5, 4.5)])
        self.assertEqual(rep.held, 0)

    def test_a_hand_edit_on_a_design_tile_is_a_mismatch_the_build_refuses(self):
        # 2.0 (Rory, 2026-10-21): the first lead run's build pasted a splitter over his
        # self-feeding long-handed inserter on coal/~cfuel/s0's tile and said nothing. 3.1 (Rory
        # 11-08): a conflicting design is a MISMATCH, never a build over: the tile is refused, the
        # rest is pasted, and the owner is named (the game named no one on that map)
        live = copy.deepcopy(live_as_designed(self.s))
        live["things"].remove(find(live, "transport-belt", 10, 0))
        live["things"].append(scene.thing(name="long-handed-inserter", type="inserter",
                                          x=10, y=0))
        r, rep = self.run_apply(live, record_of(self.s))
        self.assertEqual(rep.hand, [])
        (c,) = rep.refused
        self.assertEqual((c.verdict, c.key, c.old, c.owner),
                         ("refuse", "nauvis:mini/~iron/b0", "long-handed-inserter", "unknown"))
        self.assertNotIn("nauvis:mini/~iron/b0", [row["src"] for row in rep.rows])
        self.assertEqual(len(rep.rows), 19)                    # the other 19 of 20 went
        self.assertNotIn(("long-handed-inserter", 10.5, 0.5), r.ordered)   # not taken up either
        text = "\n".join(rep.lines())
        self.assertIn("foreign: 1 design rows have something standing on them", text)
        self.assertIn("foreign mini/~iron/b0 (transport-belt at 10,0): long-handed-inserter "
                      "stands there, unknown; held, not pasted. fk adopt 10,0,10,0 --write",
                      text)
        named = copy.deepcopy(live)
        find(named, "long-handed-inserter", 10, 0)["last_user"] = "Rory_618"
        r, rep = self.run_apply(named, record_of(self.s))
        (c,) = rep.refused
        self.assertEqual(c.owner, "hand edit by Rory_618")

    def test_the_toolkits_own_under_a_design_tile_is_no_hand_edit(self):
        live = copy.deepcopy(live_as_designed(self.s))
        live["things"].remove(find(live, "transport-belt", 10, 0))
        live["things"].append(scene.thing(name="wooden-chest", type="container", x=10, y=0))
        mine = own.Row("nauvis:mini/old/c0", "wooden-chest", 10, 0, None, None)
        r, rep = self.run_apply(live, record_of(self.s, mine))
        self.assertEqual(rep.hand, [])

    def test_the_decon_list_finds_a_ghost_by_the_entity_it_stands_for(self):
        lua = link.lua_decon_list("nauvis", "player", [("assembling-machine-1", 25.5, 3.5)])
        self.assertIn("ghost_name = t[1]", lua)
        self.assertIn("type = 'entity-ghost'", lua)


class RelayTest(unittest.TestCase):
    """1.2, the 0534 run: a row whose inputs changed got belts on the same tiles, and the old
    net's items stayed on them (pipes and steel on a circuit belt; transport belts on a cable
    belt). A carrier pasted under another net that holds what its new net doesn't carry is
    ordered up before the paste, and the paste lays a fresh ghost on it."""

    def setUp(self):
        self.s = surface()
        old = own.Row("nauvis:mini/~iron/b2", "transport-belt", 14, 0, 4, "mini/copper")
        self.rec = record_of(self.s)
        self.rec[own.at("transport-belt", 14, 0)] = old
        self.live = copy.deepcopy(live_as_designed(self.s))
        belt = next(t for t in self.live["things"] if (t["x"], t["y"]) == (14, 0))
        belt["items"] = {"copper-plate": 5}

    def test_the_diff_says_a_carrier_was_laid_under_another_net(self):
        rep = sense.sense(self.s, self.live, CAT, AREA, WATCH, net_items=NETS, own=self.rec)
        v, = [v for v in rep.verdicts if v.wrong_items]
        self.assertEqual((v.verdict, v.renet, v.wrong_items), ("ok", "mini/copper",
                                                               ["copper-plate"]))
        self.assertIn("other-item copper-plate (laid under net mini/copper before: the next apply "
                      "takes it up and lays it fresh)", str(v))
        same = record_of(self.s)                                      # pasted under mini/iron
        rep = sense.sense(self.s, self.live, CAT, AREA, WATCH, net_items=NETS, own=same)
        self.assertEqual([v.renet for v in rep.verdicts if v.wrong_items], [None])

    def test_the_apply_orders_it_up_before_the_paste(self):
        r = FakeRcon()
        order = []
        with mock.patch.object(link, "snapshot", snapshot_of(self.live)), \
                mock.patch.object(link, "paste", lambda *a, **k: order.append("paste") or "0"):
            real = r.lua
            r.lua = lambda body: (order.append("decon") if "order_deconstruction" in body
                                  else None) or real(body)
            rep = applymod.apply(r, self.s, CAT, None, policy=WATCH,
                                 net_items=NETS, own=self.rec)
        self.assertEqual(r.ordered, [("transport-belt", 14.5, 0.5)])
        self.assertEqual(order, ["decon", "paste"])
        self.assertEqual(len(rep.relaid), 1)
        self.assertIn("1 carriers laid under another net held copper-plate: ordered up, and the "
                      "paste lays them fresh", "\n".join(rep.lines()))
        self.assertEqual(rep.own[own.at("transport-belt", 14, 0)].net, "mini/iron")
        self.assertEqual(applymod.rip_points(sense.sense(
            self.s, self.live, CAT, AREA, WATCH, net_items=NETS, own=self.rec)), [(14, 0)])

    def test_without_stale_items_nothing_is_taken_up(self):
        belt = next(t for t in self.live["things"] if (t["x"], t["y"]) == (14, 0))
        belt["items"] = {"iron-plate": 5}                       # what its new net carries
        r = FakeRcon()
        with mock.patch.object(link, "snapshot", snapshot_of(self.live)), \
                mock.patch.object(link, "paste", lambda *a, **k: "0"):
            rep = applymod.apply(r, self.s, CAT, None, policy=WATCH,
                                 net_items=NETS, own=self.rec)
        self.assertEqual((r.ordered, rep.relaid), ([], []))

    def test_the_fresh_ghost_on_the_old_belt_is_the_design(self):
        # after the apply: the old belt ordered out, the paste's ghost on it
        live = copy.deepcopy(self.live)
        belt = next(t for t in live["things"] if (t["x"], t["y"]) == (14, 0))
        belt["decon"] = True
        live["things"].append(dict(belt, ghost=True, decon=False, items={}))
        after = own.update(self.rec, self.s, CAT)
        rep = sense.sense(self.s, live, CAT, AREA, WATCH, net_items=NETS, own=after)
        at = {(v.verdict, v.key) for v in rep.verdicts if (v.x, v.y) == (14, 0)}
        self.assertEqual(at, {("ghost", "nauvis:mini/~iron/b2"),
                              ("unowned", "nauvis:mini/~iron/b2")})
        old = next(v for v in rep.verdicts if v.verdict == "unowned")
        self.assertEqual(old.detail, "the toolkit's own, ordered out: robots take it up")

    def test_the_snapshot_reads_the_fluid_in_a_pipe(self):
        lua = link.lua_snapshot("nauvis", (0, 0, 4, 4))
        self.assertIn("t == 'pipe' or t == 'pipe-to-ground' or t == 'pump'", lua)
        # 2.1.31: through fluidbox where the game has it, else get_fluid_contents (2.1.24 has no
        # LuaEntity.fluidbox, and the lab's diff crashed on it)
        self.assertIn("fbx[i]", lua)
        self.assertIn("e.get_fluid_contents()", lua)


class FlowSeedTest(unittest.TestCase):
    def test_write_layout_seeds_the_record_once(self):
        d = tempfile.mkdtemp(prefix="fkownflow-")
        self.addCleanup(shutil.rmtree, d, True)
        files = {"t.fk": "mine = MinerRow<n=1, resource=iron-ore> @(0, 0)\n"
                         "dst  = Chest<provider>                  @(20, 3)\n"
                         "net p: mine -> dst\n",
                 "nauvis.surface": "surface nauvis\nterrain none\n"
                                   "place t = t origin 0,0 rot 0 box 0,0 29,11\n"}
        for name, text in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

        def script(game):
            b = fb.read_surface(game, "nauvis", cat=CAT,
                                unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
            b = fb.read_terrain(b, "none")
            b = fb.elaborate(b, sized=False)
            b = fb.place(b)
            b = fb.route(b, only="stale", ug="yellow")
            b = fb.floorplan(b)
            return fb.write_layout(b)

        def build():
            ctx = buildrun.call(script, d, echo=lambda _l: None, resume=False)
            self.assertEqual(ctx.code, 0, ctx.log)
            with open(os.path.join(d, "out", "write_layout.txt"), encoding="utf-8") as fh:
                return fh.read()

        text = build()                                     # a new game: nothing written before
        self.assertIn("own: 0 entities of the last written .fkp files", text)
        self.assertNotIn("own:", build())                  # the record exists: never seeded again
        os.remove(own.path(d, "nauvis"))                   # a run from before 1.2
        text = build()
        rec = own.load(d, "nauvis")
        self.assertIn(f"own: {len(rec)} entities of the last written .fkp files", text)
        keys = {r.key for r in rec.values()}
        self.assertTrue({"nauvis:t/mine/m0", "nauvis:t/dst/c0", "nauvis:t/~p/i0"} <= keys, keys)
        # (whichever hand the route laid: 5.0 prices a long one against a short one, f652a77)
        hand = next(r for r in rec.values() if r.key == "nauvis:t/~p/i0")
        self.assertEqual(rec[own.at(hand.name, hand.x, hand.y)].net, "t/p")


if __name__ == "__main__":
    unittest.main()
