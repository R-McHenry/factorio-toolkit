"""49-pairleak (Rory, 2026-11-09, the T6 lab field: "the different materials are getting mixed
onto one lane"): two nets that meet at a cell's paired port are one belt wherever they go (the
implied ``lanes A | B``), and a net of them that also ends at a one-item belt end (a column's
pass-through ``r_out``) was served from that belt by a splitter with both lanes. 3.2.4 had the
elaborator name it (``pair-leak``); 4.0.5: the lane router serves such an end with its own net
alone (``NetJob.alone``, ``lanejob.build``), so the lanes come out right and no line is said."""
import os
import shutil
import tempfile
import unittest

from fkcore import fkp, lanes, steps
from fkcore import build as fb, buildrun
from fkcore.catalog import Catalog

CAT = Catalog.load()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = """import LabColumn from "cells.fk"
red   = Chest<requester, item=automation-science-pack, rate=1/s> @(0, 21)
green = Chest<requester, item=logistic-science-pack, rate=1/s> @(0, 24)
col = Stack<cell=LabColumn, n=2> @(4, 0)
net r: red -> col.r_in
net g: green -> col.g_in
"""


def SCRIPT(root):
    d = fb.read_surface(root, "nauvis", cat=CAT,
                        unread={"hand": "fast-inserter", "pole": "medium-electric-pole"})
    d = fb.read_terrain(d, "none")
    d = fb.elaborate(d, sized=False)
    d = fb.place(d)
    d = fb.route(d, only="stale", ug="yellow")
    d = fb.checks(d)
    return fb.write_layout(d)


class LabFieldTest(unittest.TestCase):
    """The kickoff template's LabColumn, two stacked: red and green on one-item pass-throughs,
    both feeding the lab cells' paired port."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkpairleak-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        shutil.copy(os.path.join(ROOT, "kickoff", "template", "game", "cells.fk"), self.dir)
        for name, text in (("t.fk", SRC),
                           ("nauvis.surface", "surface nauvis\nterrain none\n"
                                              "place t = t origin 0,0 rot 0 box 0,0 39,29\n")):
            with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        got = buildrun.call(SCRIPT, self.dir, echo=lambda _l: None, resume=False)
        self.assertEqual(got.code, 0)
        self.ctx = got

    def test_no_pack_reaches_the_other_packs_pass_through(self):
        codes = sorted({c.code for _s, c in self.ctx.found})
        self.assertNotIn("pair-leak", codes)
        # the trace over the laid field: each one-item pass-through carries its own pack only
        lay = fkp.load(os.path.join(self.dir, "t.fkp"))
        ents = list(lay.entities.values())
        flat = self.ctx.value.flats["t"]
        makes = {k: set(m.makes) for k, m in flat.machines.items() if k.startswith(("red", "green"))}
        got = lanes.contents(steps.lane_graph(lay, CAT), CAT, makes=makes)
        seen = {"r": set(), "g": set()}
        for e in ents:
            net = e.attrs.get("net") or ""
            if e.name == "transport-belt" and net in ("col/0/r", "col/0/g"):
                for ln in "LR":
                    seen[net[-1]] |= set(got.get((e.key, ln), ()))
        self.assertEqual(seen["r"], {"automation-science-pack"})
        self.assertEqual(seen["g"], {"logistic-science-pack"})

    def test_each_pack_forks_to_its_pass_through_before_the_two_meet(self):
        with open(os.path.join(self.dir, "out", "route.txt"), encoding="utf-8") as fh:
            line = next(l for l in fh.read().splitlines() if "col/0/r|col/0/g:" in l)
        self.assertIn("(col/0/r on the left lane, col/0/g on the right)", line)
        self.assertIn("col/0/r: ", line)
        self.assertIn("col/0/g: ", line)
        self.assertIn("0 splitters (col/0/r on the left lane", line)   # no split off the trunk


if __name__ == "__main__":
    unittest.main()
