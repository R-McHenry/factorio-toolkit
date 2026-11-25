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


if __name__ == "__main__":
    unittest.main()
