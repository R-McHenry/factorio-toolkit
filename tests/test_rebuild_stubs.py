"""A build over its own kept layout keeps the stubs that squeeze a feed onto one lane."""
import os
import shutil
import tempfile
import unittest

from fkcore import script as scriptmod
from fkcore.catalog import Catalog

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, "..", "corpus", "bay-yelbay")
SURFACE = """\
surface  small
mode     lab
terrain  none
catalog  base
place bay = main origin 0,0 rot 0 box 0,0 239,239
"""
SCRIPT = """\
unread          hand=fast-inserter pole=medium-electric-pole
read_surface    small
read_terrain    none
elaborate
place           --keep pinned
route           --only stale --effort normal --hand any --ug yellow
report_checks
write_layout
"""


class Rebuild(unittest.TestCase):
    def test_a_second_build_keeps_every_route_of_a_lane_pair_design(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        for name in os.listdir(ENTRY):
            if name.endswith(".fk"):
                shutil.copy(os.path.join(ENTRY, name), d)
        shutil.copy(os.path.join(ENTRY, "design.fk"), os.path.join(d, "main.fk"))
        for name, text in (("small.surface", SURFACE), ("small.build.fkb", SCRIPT)):
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        cat = Catalog.load()
        lines = []
        for _k in range(2):
            scriptmod.run_fkb(os.path.join(d, "small.build.fkb"), cat, echo=lambda _l: None,
                              resume=False)
            with open(os.path.join(d, "out", "route.txt"), encoding="utf-8") as fh:
                lines.append(next(ln for ln in fh if " routed, " in ln))
        self.assertIn("95 routed, 0 kept", lines[0])
        self.assertIn("0 routed, 95 kept", lines[1])
        self.assertIn(" 0 failed", lines[1])


if __name__ == "__main__":
    unittest.main()
