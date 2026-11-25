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
        self.assertIn("the world's wooden-chest at 442.5,99.5 (a ghost)", on[0])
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
        self.assertIn("the world's centrifuge at 442.5,102.5", res.problems[0])   # world tiles


class Dump(unittest.TestCase):
    """4.0.30: what stands, as hand lines."""

    def test_the_real_files_go_round(self):
        for name in ("power-fuel.txt", "oil2-workshop.txt", "hand-yard1.txt", "hand-seed.txt"):
            with self.subTest(name):
                res = hand.check(read(name), CAT)
                ents = [dict(e, entity_number=k + 1) for k, (_r, e) in enumerate(res.pairs)]
                lines, left = hand.dump(ents, None, CAT)
                self.assertEqual(left, [])
                back = hand.check("\n".join(lines), CAT)
                key = lambda e: (e["position"]["y"], e["position"]["x"], e["name"])
                self.assertEqual(sorted((e for _r, e in back.pairs), key=key),
                                 sorted((e for _r, e in res.pairs), key=key))
                self.assertFalse(any("raw=" in ln for ln in lines))

    def test_a_setting_no_key_carries_travels_as_raw(self):
        e = {"entity_number": 1, "name": "assembling-machine-2",
             "position": {"x": 451.5, "y": 110.5}, "recipe": "iron-gear-wheel",
             "recipe_quality": "normal"}
        line, why = hand.line_of(e, CAT)
        self.assertIsNone(why)
        self.assertEqual(line, 'assembling-machine-2 450 109 recipe=iron-gear-wheel '
                               'raw={"recipe_quality":"normal"}')
        rows, problems = hand.parse(line)
        self.assertEqual(problems, [])
        made = hand.entities(rows, CAT, problems)[0][1]
        self.assertEqual(made, {k: v for k, v in e.items() if k != "entity_number"})

    def test_world_positions_and_an_origin(self):
        e = [{"entity_number": 1, "name": "fast-inserter", "position": {"x": 0.5, "y": 0.5},
              "direction": 12, "use_filters": True,
              "filters": [{"index": 1, "name": "iron-gear-wheel", "quality": "normal",
                           "comparator": "="}]}]
        lines, _left = hand.dump(e, [[453.5, 110.5, "fast-inserter"]], CAT, origin=(450, 100))
        self.assertEqual(lines, ["fast-inserter 3 10 e filter=iron-gear-wheel"])

    def test_what_a_line_cannot_say_is_named(self):
        lines, left = hand.dump([{"name": "wibble", "position": {"x": 0.5, "y": 0.5}},
                                 {"name": "straight-rail", "position": {"x": 1, "y": 1},
                                  "direction": 2}], None, CAT)
        self.assertEqual(lines, [])
        self.assertEqual(len(left), 2)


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
        rows = sim.Sim._rows(None, os.path.join(DATA, "hand-seed.txt"), CAT)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[2]["attrs"].get("recipe"), "assembling-machine-1")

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
