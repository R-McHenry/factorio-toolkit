"""fkcore.hand (4.0.29): juniper's hand-written entity lists read as a Literal and checked.

The fixtures in ``tests/data/hand`` are copies of juniper's own files (swarm kit, 2026-11-24):
``power-fuel.txt`` (the uranium-processing yard whose centrifuge had no size in ``bp.py``, so its
ghost overlapped the input inserter, and whose inserter had no power until a pole was added),
``oil2-workshop.txt``, ``hand-yard1.txt`` (``rep`` blocks, requests, limits) and ``hand-seed.txt``;
``bp_reference.py`` is juniper's ``hand/bp.py`` as it was, the oracle for the ``.bp`` text.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zlib

from fkcore import hand
from fkcore.catalog import Catalog

CAT = Catalog.load()
DATA = os.path.join(os.path.dirname(__file__), "data", "hand")


def read(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return fh.read()


def kinds(res):
    return [p.split(" ", 1)[0] for p in res.problems]


def decode(bp):
    return json.loads(zlib.decompress(base64.b64decode(bp[1:])).decode())


class FuelYard(unittest.TestCase):
    def test_the_real_file_is_clean_but_for_the_belt_it_picks_from(self):
        res = hand.check(read("power-fuel.txt"), CAT)
        self.assertEqual(res.count, 13)
        self.assertEqual(kinds(res), ["PICKUP"])
        self.assertIn("line 2", res.problems[0])
        self.assertIn("439,102", res.problems[0])     # the ore belt end, built already

    def test_without_the_pole_the_inserter_is_reported_unpowered(self):
        text = read("power-fuel.txt").replace("medium-electric-pole 440 104\n", "")
        res = hand.check(text, CAT)
        dark = [p for p in res.problems if p.startswith("NO_POWER")]
        self.assertEqual(len(dark), 1, res.problems)
        self.assertIn("inserter 440 102 e", dark[0])
        self.assertIn("nearest is", dark[0])

    def test_a_centrifuge_at_its_catalog_size_is_caught_on_the_inserter(self):
        # a 3x3 at 440,101 covers 440..442 x 101..103, the input inserter's tile 440,102 too
        text = read("power-fuel.txt").replace("centrifuge 441 101", "centrifuge 440 101")
        res = hand.check(text, CAT)
        over = [p for p in res.problems if p.startswith("OVERLAP")]
        self.assertTrue(over, res.problems)
        self.assertIn("centrifuge 440 101", over[0])
        self.assertIn("inserter 440 102 e", over[0])

    def test_centres_come_from_the_catalog_not_a_table(self):
        res = hand.check(read("power-fuel.txt"), CAT)
        row = next(r for r in res.literal["entities"] if r["name"] == "centrifuge")
        self.assertEqual((row["x"], row["y"]), (442.5, 102.5))      # top-left 441,101 + 3/2

    def test_settings_travel_as_literal_fields(self):
        res = hand.check(read("power-fuel.txt"), CAT)
        rows = {(r["name"], r["x"], r["y"]): r for r in res.literal["entities"]}
        fast = rows[("fast-inserter", 442.5, 100.5)]
        self.assertEqual(fast["direction"], 8)          # moves north, so the blueprint faces south
        cfg = json.loads(fast["config"])
        self.assertEqual(cfg["filters"][0]["name"], "uranium-238")
        self.assertEqual(rows[("centrifuge", 442.5, 102.5)]["recipe"], "uranium-processing")
        req = json.loads(rows[("requester-chest", 446.5, 105.5)]["config"])
        self.assertEqual(req["request_filters"]["sections"][0]["filters"][0]["count"], 100)

    def test_the_literal_file_reads_back_through_the_toolkit(self):
        from fkcore import literal
        res = hand.check(read("power-fuel.txt"), CAT)
        self.assertEqual(len(res.entities), 13)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(res.literal, fh)
            ents, _size, _origin = literal.import_entities(path, "y", CAT)
            self.assertEqual(len(ents), 13)
            self.assertEqual(ents[1].attrs.get("recipe"), "uranium-processing")


class Reports(unittest.TestCase):
    def test_nothing_is_dropped_silently(self):
        text = ("inserter 1 1 e colour=red\n"            # a key that is not carried
                "wibble 3 3\n"                            # no such entity
                "assembling-machine-2 5 5 recipe=nonsense\n"
                "inserter 9 9 up\n"                       # no such direction
                "inserter x y\n"
                "rep 2 1 0\n"                             # never ended
                "end\n")
        res = hand.check(text, CAT)
        said = "\n".join(res.problems)
        self.assertIn("colour= is not carried", said)
        self.assertIn("unknown entity 'wibble'", said)
        self.assertIn("unknown recipe 'nonsense'", said)
        self.assertIn("'up' is no direction", said)
        self.assertIn("X and Y are numbers", said)
        self.assertEqual(res.count, 3)          # the unknown one is not in the Literal

    def test_rep_blocks_expand_as_bp_py_does(self):
        rows, problems = hand.parse("rep 3 0 2\ntransport-belt 5 5 n\nend\nlab 1 1\n")
        self.assertEqual(problems, [])
        self.assertEqual([(r.name, r.x, r.y) for r in rows],
                         [("transport-belt", 5, 5), ("transport-belt", 5, 7),
                          ("transport-belt", 5, 9), ("lab", 1, 1)])

    def test_an_inserter_into_a_pole_is_said(self):
        res = hand.check("inserter 5 5 e\nsmall-electric-pole 6 5\nsmall-electric-pole 4 4\n"
                         "wooden-chest 4 5\n", CAT)
        drop = [p for p in res.problems if p.startswith("DROP")]
        self.assertEqual(len(drop), 1, res.problems)
        self.assertIn("small-electric-pole", drop[0])
        self.assertIn("takes no items", drop[0])

    def test_real_files_overlaps(self):
        res = hand.check("pipe 420 100\npipe 420 100\n", CAT)
        self.assertEqual(kinds(res)[0], "OVERLAP")
        res = hand.check("accumulator -54 -81\nmedium-electric-pole -53 -80\n", CAT)
        self.assertEqual(kinds(res)[0], "OVERLAP")      # a 2x2 under a pole (juniper ful/power1)

    def test_the_report_names_the_checks_that_found_nothing_wrong(self):
        res = hand.check(read("oil2-workshop.txt"), CAT)
        self.assertTrue(res.lines("w")[0].startswith("hand w: 9 entities"))


class Undergrounds(unittest.TestCase):
    """4.0.34: the lane-splitter trap, two entrances back to back with their tunnels meeting."""

    def test_entrances_whose_tunnels_meet_are_said(self):
        res = hand.check("underground-belt 5 5 n type=input\n"
                         "underground-belt 5 4 s type=input\n", CAT)
        self.assertEqual(kinds(res), ["UG-FACING"])
        self.assertIn("line 1 `underground-belt 5 5 n type=input` and line 2", res.problems[0])
        self.assertIn("two entrances pointing at each other, 1 tile apart", res.problems[0])

    def test_tunnels_facing_away_are_not(self):
        res = hand.check("underground-belt 5 5 s type=input\n"
                         "underground-belt 5 4 n type=input\n", CAT)
        self.assertNotIn("UG-FACING", kinds(res))


class BlueprintText(unittest.TestCase):
    """The ``.bp`` is what ``hand/bp.py`` writes, so a paste step does not change."""

    def oracle(self, name):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(DATA, "bp_reference.py"), os.path.join(d, "bp.py"))
            shutil.copy(os.path.join(DATA, name), os.path.join(d, name))
            subprocess.run([sys.executable, "-I", "bp.py", name], cwd=d, check=True,
                           capture_output=True)
            with open(os.path.join(d, name.rsplit(".", 1)[0] + ".bp"), encoding="utf-8") as fh:
                return fh.read()

    def test_same_content_for_the_real_files(self):
        for name in ("power-fuel.txt", "oil2-workshop.txt", "hand-yard1.txt", "hand-seed.txt"):
            with self.subTest(name):
                res = hand.check(read(name), CAT)
                mine = hand.blueprint(res.pairs, name)
                self.assertEqual(decode(mine), decode(self.oracle(name)))
                self.assertEqual(mine, self.oracle(name))       # and the same text

    def test_cli_writes_it(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(DATA, "power-fuel.txt"), d)
            out = subprocess.run([sys.executable, "-m", "fkcore", "hand", "check",
                                  os.path.join(d, "power-fuel.txt"), "--bp"],
                                 capture_output=True, text=True,
                                 cwd=os.path.join(os.path.dirname(__file__), ".."),
                                 env=dict(os.environ, PYTHONPATH=os.path.join(
                                     os.path.dirname(__file__), "..")))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("13 entities", out.stdout)
            self.assertTrue(os.path.exists(os.path.join(d, "power-fuel.bp")))

#: a game snapshot's ``things`` (link.snapshot) around the fuel yard, as a laptop server gave them
#: (2026-11-25): the ore belt's end, a pole, a wooden chest's ghost and a tree
WORLD = [{"n": "transport-belt", "t": "transport-belt", "x": 439.5, "y": 102.5, "d": 4, "g": False},
         {"n": "medium-electric-pole", "t": "electric-pole", "x": 438.5, "y": 103.5, "d": 0,
          "g": False},
         {"n": "wooden-chest", "t": "container", "x": 442.5, "y": 99.5, "d": 0, "g": True},
         {"n": "tree-01", "t": "tree", "x": 446.2, "y": 102.1, "box": [445.8, 101.7, 446.6, 102.5]},
         {"n": "centrifuge", "t": "assembling-machine", "x": 442.5, "y": 102.5, "d": 0,
          "rc": "uranium-processing", "g": False}]


class AgainstTheWorld(unittest.TestCase):
    """4.0.30: what stands around the file counts."""

    def setUp(self):
        text = read("power-fuel.txt").replace("medium-electric-pole 440 104\n", "")
        self.res = hand.check(text, CAT, world=WORLD)

    def test_a_standing_pole_powers_and_a_standing_belt_gives(self):
        self.assertNotIn("NO_POWER", kinds(self.res))
        self.assertNotIn("PICKUP", kinds(self.res))

    def test_what_stands_on_a_file_tile_is_said(self):
        on = [p for p in self.res.problems if p.startswith("WORLD tile")]
        self.assertEqual(len(on), 1, self.res.problems)
        self.assertIn("steel-chest 442 99", on[0])
        self.assertIn("the world's wooden-chest at 442,99 (a ghost)", on[0])        # its cell
        self.assertTrue(any("tree-01 x1" in p for p in self.res.problems))

    def test_a_file_entity_that_stands_already_is_counted_not_reported(self):
        self.assertEqual(self.res.standing, 1)             # the centrifuge
        self.assertIn("1 of the file's stand already", self.res.lines("f")[0])

    def test_no_pole_anywhere_is_still_no_power(self):
        text = read("power-fuel.txt").replace("medium-electric-pole 440 104\n", "")
        res = hand.check(text, CAT, world=[w for w in WORLD if "pole" not in w["n"]])
        self.assertIn("NO_POWER", kinds(res))

    def test_at_moves_the_file_onto_the_world(self):
        # the inserter at 440,102: from the belt's end into the standing centrifuge
        res = hand.check("inserter 1 2 e\nsmall-electric-pole 1 1\n", CAT, world=WORLD,
                         at=(439, 100))
        self.assertEqual(res.problems, [])
        res = hand.check("wooden-chest 2 2\n", CAT, world=WORLD, at=(439, 100))
        self.assertIn("the world's centrifuge at 442,102", res.problems[0])   # its origin cell


def made(text):
    """What the Literal reader takes of a hand text, each entity with the game fields it makes."""
    rows, _wires, _names, _ports, _problems = hand.literal_rows(text, CAT)
    return sorted((n, x, y, d, json.dumps(hand.game_fields(n, d, a), sort_keys=True))
                  for n, x, y, d, a in rows)


class Dump(unittest.TestCase):
    """4.0.30: what stands, as hand lines; 4.0.32: centres and facings, the .fkp's words."""

    def bp_entities(self, name):
        f = hand.parse_file(read(name))
        return [dict(e, entity_number=k + 1)
                for k, (_r, e) in enumerate(hand.entities(f.rows, CAT))]

    def test_the_real_files_go_round(self):
        for name in ("power-fuel.txt", "oil2-workshop.txt", "hand-yard1.txt", "hand-seed.txt"):
            for centre in (True, False):
                with self.subTest(name=name, centre=centre):
                    lines, left = hand.dump(self.bp_entities(name), None, CAT, centre=centre)
                    self.assertEqual(left, [])
                    head = "positions centre\n" if centre else ""
                    self.assertEqual(made(head + "\n".join(lines)), made(read(name)))
                    self.assertFalse(any("raw=" in ln for ln in lines))

    def test_the_words_are_the_fkp_s(self):
        lines, _left = hand.dump(self.bp_entities("power-fuel.txt"), None, CAT)
        self.assertIn("fast-inserter 442.5 100.5 S filter=uranium-238", lines)
        self.assertIn("requester-chest 446.5 105.5 request=iron-plate:100", lines)
        self.assertIn("centrifuge 442.5 102.5 recipe=uranium-processing", lines)
        seed, _left = hand.dump(self.bp_entities("hand-seed.txt"), None, CAT)
        self.assertIn("inserter 5.5 1.5 W logistic=assembling-machine-1<12", seed)

    def test_a_setting_no_word_carries_travels_as_raw(self):
        e = {"entity_number": 1, "name": "assembling-machine-2",
             "position": {"x": 451.5, "y": 110.5}, "recipe": "iron-gear-wheel",
             "recipe_quality": "normal"}
        line, why = hand.line_of(e, CAT)
        self.assertIsNone(why)
        self.assertEqual(line, 'assembling-machine-2 451.5 110.5 recipe=iron-gear-wheel '
                               'raw={"recipe_quality":"normal"}')
        rows = hand.literal_rows("positions centre\n" + line, CAT)[0]
        self.assertEqual(hand.game_fields(rows[0][0], 0, rows[0][4]),
                         {"recipe": "iron-gear-wheel", "recipe_quality": "normal"})

    def test_a_field_a_word_only_half_says_travels_whole(self):
        e = {"name": "inserter", "position": {"x": 0.5, "y": 0.5},
             "control_behavior": {"connect_to_logistic_network": True, "logistic_condition": {
                 "first_signal": {"type": "item", "name": "coal"}, "comparator": "<",
                 "constant": 5}, "circuit_set_stack_size": True}}
        line, _why = hand.line_of(e, CAT)
        self.assertNotIn("logistic=", line)
        self.assertIn('"circuit_set_stack_size":true', line)
        rows = hand.literal_rows("positions centre\n" + line, CAT)[0]
        self.assertEqual(hand.game_fields("inserter", 0, rows[0][4]),
                         {"control_behavior": e["control_behavior"]})

    def test_world_positions_and_an_origin(self):
        e = [{"entity_number": 1, "name": "fast-inserter", "position": {"x": 0.5, "y": 0.5},
              "direction": 12, "use_filters": True,
              "filters": [{"index": 1, "name": "iron-gear-wheel", "quality": "normal",
                           "comparator": "="}]}]
        at = [[453.5, 110.5, "fast-inserter"]]
        self.assertEqual(hand.dump(e, at, CAT, origin=(450, 100))[0],
                         ["fast-inserter 3.5 10.5 W filter=iron-gear-wheel"])
        self.assertEqual(hand.dump(e, at, CAT, origin=(450, 100), centre=False)[0],
                         ["fast-inserter 3 10 e filter=iron-gear-wheel"])

    def test_centres_say_what_corners_cannot(self):
        ents = [{"name": "wibble", "position": {"x": 0.5, "y": 0.5}},
                {"name": "straight-rail", "position": {"x": 1, "y": 1}, "direction": 2}]
        lines, left = hand.dump(ents, None, CAT)
        self.assertEqual((lines, left), (["wibble 0.5 0.5", "straight-rail 1 1 NE"], []))
        lines, left = hand.dump(ents, None, CAT, centre=False)
        self.assertEqual((lines, len(left)), ([], 2))

    def test_a_whole_file_with_its_origin_ports_and_wires(self):
        from fkcore import codec
        rows = [{"src": "a/b0", "name": "transport-belt", "x": 10.5, "y": 20.5, "direction": 4,
                 "attrs": {}},
                {"src": "a/b1", "name": "transport-belt", "x": 11.5, "y": 20.5, "direction": 4,
                 "attrs": {}},
                {"src": "a/i0", "name": "inserter", "x": 11.5, "y": 21.5, "direction": 0,
                 "attrs": {"if": "iron-plate<10", "wire": "1,c0,1"}},
                {"src": "a/c0", "name": "wooden-chest", "x": 11.5, "y": 22.5, "direction": None,
                 "attrs": {}}]
        text, n, left = hand.dump_text(codec.blueprint(rows), None, CAT, origin=(10, 20),
                                       ports=True, head="a test")
        self.assertEqual((n, left), (4, []))
        self.assertEqual(text.splitlines(), [
            "# a test", "positions centre", "at 10,20",
            "transport-belt 0.5 0.5 E port=w1:w",
            "transport-belt 1.5 0.5 E port=e1:e",
            "inserter 1.5 1.5 if=iron-plate<10 as=c1",
            "wooden-chest 1.5 2.5 as=c2",
            "w red c1 c2"])
        f = hand.parse_file(text)
        b = hand.build(f, CAT)
        self.assertEqual((f.problems, f.at, b.wires), ([], (10, 20), [(2, 1, 3, 1)]))
        self.assertEqual(sorted(b.ports), ["e1", "w1"])


class Lines(unittest.TestCase):
    """4.0.32 (docs/DESIGN-ENTITY-LINES.md): the .fkp's words, names, ports, nets and wires on
    the line, and a file that says its own origin."""

    TEXT = """positions centre
at 100,200
transport-belt 0.5 0.5 E net=plate port=in:w
transport-belt 1.5 0.5 E net=plate
transport-belt 3.5 0.5 E net=plate
transport-belt 4.5 0.5 S net=other
inserter 1.5 1.5 N net=plate logistic=iron-plate<200 as=arm
assembling-machine-2 1.5 3.5 recipe=iron-gear-wheel as=gears
wooden-chest 4.5 3.5 bar=4 as=box
small-electric-pole 3.5 2.5
requester-chest 6.5 3.5 request=iron-plate:100|copper-plate:50
fast-inserter 5.5 3.5 E filter=iron-plate|copper-plate if=iron-plate>5
w red arm box
"""

    def test_the_old_words_and_the_new_make_the_same_entity(self):
        old = ("inserter 5 5 e lim=iron-plate<40\nfast-inserter 6 5 n filter=a,b\n"
               "underground-belt 7 5 e type=input\nrequester-chest 8 5 req=iron-plate:40,coal:5\n")
        new = ("positions centre\ninserter 5.5 5.5 W logistic=iron-plate<40\n"
               "fast-inserter 6.5 5.5 S filter=a|b\nunderground-belt 7.5 5.5 E ug=in\n"
               "requester-chest 8.5 5.5 request=iron-plate:40|coal:5\n")
        self.assertEqual(made(old), made(new))
        self.assertEqual(hand.parse(old)[1] + hand.parse(new)[1], [])

    def test_names_ports_and_wires(self):
        rows, wires, names, ports, problems = hand.literal_rows(self.TEXT, CAT)
        self.assertEqual(problems, [])
        self.assertEqual(names, {"arm": 4, "gears": 5, "box": 6})
        self.assertEqual(ports, {"in": {"carrier": 0, "side": "w"}})
        self.assertEqual(wires, [(4, 1, 6, 1)])
        self.assertEqual(rows[4], ("inserter", 1.5, 1.5, 0, {"logistic": "iron-plate<200",
                                                            "net": "plate"}))

    def test_a_design_ends_nets_on_them(self):
        from fkcore import literal
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.txt")
            with open(path, "w") as fh:
                fh.write(self.TEXT)
            ents, _size, _origin = literal.import_entities(path, "lit", CAT)
            self.assertEqual(literal.names_of(path, ents)["gears"], "lit/assembling-machine-20")
            self.assertEqual(literal.ports_of(path, ents, CAT),
                             {"in": ("lit/transport-belt0", "w")})
            self.assertEqual(ents[0].attrs["net"], "lit/plate")        # a named net is kept
            self.assertEqual(ents[4].attrs.get("wire"), "1,wooden-chest0,1")

    def test_named_nets_are_checked(self):
        res = hand.check(self.TEXT, CAT)
        nets = [p for p in res.problems if p.startswith("NET")]
        self.assertEqual(len(nets), 2, res.problems)
        self.assertIn("NET plate: its 4 carriers lie in 2 pieces", nets[0])
        self.assertIn("line 5 feeds line 6 (net other)", nets[1])
        self.assertEqual(res.at, (100, 200))
        joined = self.TEXT.replace("transport-belt 3.5 0.5 E net=plate",
                                   "transport-belt 2.5 0.5 E net=plate\n"
                                   "transport-belt 3.5 0.5 E net=plate").replace(
                                       "S net=other", "S net=plate")
        self.assertNotIn("NET", kinds(hand.check(joined, CAT)))

    def test_the_file_s_own_origin_places_it_in_the_world(self):
        text = ("positions centre\nat 439,100\ninserter 1.5 2.5 W\nsmall-electric-pole 1.5 1.5\n")
        res = hand.check(text, CAT, world=WORLD)       # the inserter at 440,102, as before
        self.assertEqual(res.problems, [])
        self.assertIn("its 0,0 at 439,100", res.lines("f")[0])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.txt")
            with open(path, "w") as fh:
                fh.write(text)
            self.assertEqual(hand.file_at(path), (439, 100))
            self.assertIsNone(hand.file_at(os.path.join(DATA, "power-fuel.txt")))

    def test_what_is_wrong_on_a_line_is_said(self):
        text = ("positions centre\ninserter 0.5 0.5 up\ninserter 1.5 0.5 if=nonsense\n"
                "wooden-chest 2.5 0.5 as=my-chest\nwooden-chest 3.5 0.5 port=x:up\n"
                "w red a b\ninserter 4.5 0.5 dir=UP\n")
        said = "\n".join(hand.check(text, CAT).problems)
        for want in ("'up' is no direction (N E S W", "a condition is", "as= is a word",
                     "port= is NAME:SIDE", "no entity is as=a", "dir=UP is no facing"):
            self.assertIn(want, said)

    def test_a_centre_that_does_not_fit_is_noted(self):
        res = hand.check("positions centre\nassembling-machine-2 5 5\n", CAT)
        self.assertTrue(any("doesn't fit its size" in n for n in res.notes), res.notes)

    def test_a_newer_file_s_bp_is_the_codec_s(self):
        from fkcore import codec
        self.assertTrue(hand.parse_file(read("hand-yard1.txt")).old)
        bp = hand.blueprint_text(self.TEXT, CAT)
        rows, _desc, wires = codec.parse_blueprint(bp)
        self.assertEqual((len(rows), wires), (10, [(4, 1, 6, 1)]))


class Eject(unittest.TestCase):
    """4.0.32: a built instance as lines, to own by hand."""

    LAYOUT = os.path.join(os.path.dirname(__file__), "data", "south-over-iron", "iron.fkp")

    def test_the_file_reads_back_as_the_instance_stood(self):
        from fkcore import fkp, literal
        lay = fkp.load(self.LAYOUT)
        text, n, origin = hand.eject(lay, CAT, "smelt")
        mine = [e for e in lay.entities.values()
                if e.owner == "smelt" or e.owner.startswith("~smelt/")]
        self.assertEqual((n, origin), (len(mine), (4, 4)))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "smelt.txt")
            with open(path, "w") as fh:
                fh.write(text)
            ents, _size, o = literal.import_entities(path, "smelt", CAT)
            names = literal.names_of(path, ents)

        def key(e, node, dx=0, dy=0):
            x, y = e.xy(node)
            return (e.name, x + dx, y + dy, e.d(node) or 0, e.attrs.get("recipe"),
                    (e.attrs.get("net") or "").split("/")[-1])
        # the Literal at @(4, 4) lays every entity where the instance's stood: a paste finds
        # them all standing as written (each at its origin cell)
        self.assertEqual(sorted(key(e, e.node, o[0] + origin[0], o[1] + origin[1]) for e in ents),
                         sorted(key(e, lay.node) for e in mine))
        self.assertEqual(names["m0"], "smelt/stone-furnace0")
        self.assertIn("net=plates", text)
        self.assertEqual(hand.parse(text)[1], [])

    def test_no_such_instance(self):
        from fkcore import capture, fkp
        with self.assertRaises(capture.CaptureError):
            hand.eject(fkp.load(self.LAYOUT), CAT, "nope")


class SimArgs(unittest.TestCase):
    def test_fk_sim_game_hand_names_the_file_from_where_the_caller_stands(self):
        from fkcore import sim

        class S:
            folder = game = None
        import unittest.mock as mock
        with mock.patch.object(sim, "_game_dir", lambda s: os.path.join("x", "game")):
            argv, _game = sim.game_argv(S(), ["hand", "check", os.path.join("hand", "a.txt")],
                                        cwd=os.path.abspath("kit"))
        self.assertEqual(argv[:3], ["hand", ".", "check"])
        self.assertEqual(argv[3], os.path.abspath(os.path.join("kit", "hand", "a.txt")))
        self.assertTrue(sim.game_reads(["hand", "check", "a.txt"]))


class AsALiteral(unittest.TestCase):
    """4.0.31: the hand text is a Literal file: ``Literal<file="x.txt">`` and ``fk paste x.txt``
    read it as they read a capture."""

    def test_the_literal_reader_takes_the_text(self):
        from fkcore import literal
        path = os.path.join(DATA, "oil2-workshop.txt")
        ents, size, origin = literal.import_entities(path, "shop", CAT)
        self.assertEqual((len(ents), size, origin), (9, (13, 4), (8, 9)))
        self.assertEqual(ents[0].attrs.get("recipe"), "advanced-circuit")
        self.assertEqual(literal.names_of(path, ents),
                         {"asm1": "shop/assembling-machine-20", "asm2": "shop/assembling-machine-10",
                          "asm3": "shop/assembling-machine-11"})

    def test_a_design_places_it_and_names_its_machines(self):
        from fkcore import lang
        from fkcore.elaborate import elaborate
        path = os.path.join(DATA, "oil2-workshop.txt").replace(chr(92), "/")
        f = lang.parse(f'shop = Literal<file="{path}">\n', os.path.join(DATA, "t.fk"))
        flat = elaborate(f, dict(f.modules), CAT)
        self.assertEqual(sorted(flat.literal_names["shop"]), ["asm1", "asm2", "asm3"])

    def test_paste_rows_are_the_file_at_its_origin(self):
        from fkcore import placements
        rows = placements.paste_rows(os.path.join(DATA, "power-fuel.txt"), "fuel", CAT, (0, 0))
        at = {(r["name"], r["x"], r["y"]): r for r in rows}
        self.assertIn(("centrifuge", 442.5, 102.5), at)           # world tiles, pasted at 0,0
        fast = at[("fast-inserter", 442.5, 100.5)]
        self.assertEqual(fast["direction"], 8)
        self.assertIn("uranium-238", json.dumps(fast["attrs"]))
        moved = placements.paste_rows(os.path.join(DATA, "power-fuel.txt"), "fuel", CAT, (10, 20))
        self.assertIn(("centrifuge", 452.5, 122.5), {(r["name"], r["x"], r["y"]) for r in moved})

    def test_the_sim_paste_reads_it(self):
        from fkcore import sim
        rows, wires = sim.Sim._rows(None, os.path.join(DATA, "hand-seed.txt"), CAT)
        self.assertEqual(wires, [])          # a hand file's wires ride on the rows
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[2]["attrs"].get("recipe"), "assembling-machine-1")
        self.assertEqual(rows[3]["attrs"].get("logistic"), "assembling-machine-1<12")

    def test_a_line_that_would_be_left_out_stops_the_read(self):
        from fkcore import literal
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.txt")
            with open(path, "w") as fh:
                fh.write("wooden-chest 1 1\nwibble 3 3\n")
            with self.assertRaises(literal.LiteralError) as cm:
                literal.import_entities(path, "x", CAT)
            self.assertIn("unknown entity 'wibble'", str(cm.exception))

    def test_a_blueprint_string_in_a_txt_is_still_one(self):
        res = hand.check(read("hand-seed.txt"), CAT)
        self.assertFalse(hand.is_hand(hand.blueprint(res.pairs)))
        self.assertTrue(hand.is_hand("# a comment\n\nwooden-chest 1 1\n"))
        self.assertFalse(hand.is_hand('{"entities": []}'))


if __name__ == "__main__":
    unittest.main()
