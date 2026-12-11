"""A held or routed net's route printed as source (SPEC S4, S5): ``design.seed_lines`` gives the
``seed NET "PIECE", ...`` line the ``.fk`` grammar reads, from a net file's record or a layout's
rows of the net, and the line reads back to the same pieces."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fkcore import design, lang, steps  # noqa: E402
from fkcore.catalog import Catalog  # noqa: E402

CAT = Catalog.load()

TEXT = ("src = Chest<requester, item=iron-plate, rate=9/s> @(0, 0)\n"
        "g = AsmRow<n=2, recipe=iron-gear-wheel> @(8, 0)\n"
        "out = Chest<provider, rate=2/s> @(18, 4)\n"
        "net fe: src -> g\nnet gw: g -> out\n")


def read_back(lines):
    """{net: [piece]} of the seed lines as the .fk reader takes them and ``fk seed`` lays them."""
    body = lang.parse("\n".join(lines) + "\n", "seeds.fk").body
    return {net: [design._piece(e) for e in design.pieces(texts, net)]
            for net, texts, _line in body.seeds}


class RouteAsSource(unittest.TestCase):
    """SPEC S4: the lines a printed route gives parse back to the same pieces."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="fkseedsrc-")
        path = os.path.join(cls.dir, "t.fk")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(TEXT)
        mods = [steps.Module("t", "t", path)]
        flat = steps.elaborate(mods, CAT).flats["t"]
        lay = steps.place({"t": flat}, mods, CAT).layouts["t"]
        cls.lay = steps.route(flat, lay, CAT).layout

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, True)

    def own(self, net):
        return [e for e in self.lay.entities.values() if e.owner == f"~{net}"]

    def test_a_layouts_rows_of_a_net(self):
        for net in ("fe", "gw"):
            ents = self.own(net)
            self.assertTrue(ents, net)
            lines = design.route_source_of(self.lay, net)
            self.assertEqual(len(lines), 1)
            self.assertTrue(lines[0].startswith(f'seed {net} "'), lines[0])
            self.assertNotIn("net=", lines[0])
            got = read_back(lines)
            self.assertEqual(sorted(got[net], key=repr),
                             sorted((design._piece(e) for e in ents), key=repr))

    def test_a_net_files_record(self):
        out = os.path.join(self.dir, "out")
        ents = self.own("fe")
        design.write_net(out, "t", "fe", "held", ents, stamp=True)
        rec = design.read_net(design.net_path(out, "t", "fe"))
        lines = design.route_source(rec)
        self.assertEqual(sorted(read_back(lines)["fe"], key=repr),
                         sorted((design._piece(e) for e in rec["ents"]), key=repr))

    def test_undergrounds_splitters_and_a_quoted_net(self):
        texts = ["transport-belt 3,4 E", "underground-belt 4,4 E ug=in",
                 "underground-belt 8,4 E ug=out", "splitter 11,30 S"]
        for net in ("mall/fe", "a|b", "plain"):
            ents = design.pieces(texts, net)
            lines = design.seed_lines(net, ents)
            if net != "plain":
                self.assertTrue(lines[0].startswith(f'seed "{net}" '), lines[0])
            self.assertEqual(read_back(lines),
                             {net: [design._piece(e) for e in ents]})
        self.assertEqual(design.seed_lines("x", []), [])


if __name__ == "__main__":
    unittest.main()
