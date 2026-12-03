"""4.1.1: portal mods in a game folder's sim (``sim\\portal-mods.txt``): hard-linked from the
client's portal folder, never copied, listed on beside the built-in mods."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fkcore import sim  # noqa: E402


class PortalModsTest(unittest.TestCase):
    def setUp(self):
        self.run = tempfile.mkdtemp(prefix="fkportal-")
        self.src = os.path.join(self.run, "portal")
        os.makedirs(self.src)
        self.addCleanup(shutil.rmtree, self.run, True)
        for f in ("robot_attrition_0.6.6.zip", "robot_attrition_0.7.0.zip", "other_1.0.0.zip"):
            with open(os.path.join(self.src, f), "wb") as fh:
                fh.write(b"zip " + f.encode())
        self.s = sim.Sim(os.path.join(self.run, "folder"))
        os.makedirs(self.s.root, exist_ok=True)
        self.env = mock.patch.dict(os.environ, {"FK_PORTAL_MODS": self.src, "FK_PACK": ""})
        self.env.start()
        self.addCleanup(self.env.stop)

    def write(self, text):
        with open(os.path.join(self.s.root, sim.PORTAL_MODS_FILE), "w", encoding="utf-8") as fh:
            fh.write(text)

    def test_none_keeps_factorios_own(self):
        self.assertEqual(sim.portal_mods(self.s.root), [])
        self.assertEqual(self.s._mods(), [])

    def test_linked_never_copied(self):
        self.write("robot_attrition 0.7.0   # Rory, 2026-12-03\n\n")
        self.assertEqual(sim.portal_mods(self.s.root), [("robot_attrition", "0.7.0")])
        notes = self.s._mods()
        self.assertIn("robot_attrition", notes[0])
        mods = os.path.join(self.s.write, "mods")
        dst = os.path.join(mods, "robot_attrition_0.7.0.zip")
        self.assertTrue(os.path.samefile(dst, os.path.join(self.src, "robot_attrition_0.7.0.zip")))
        with open(os.path.join(mods, "mod-list.json"), encoding="utf-8") as fh:
            on = {m["name"]: m["enabled"] for m in json.load(fh)["mods"]}
        self.assertTrue(all(on[n] for n in sim.BUILT_IN + sim.BUNDLED_21))
        self.assertTrue(on["robot_attrition"])
        self.assertNotIn("other", on)
        self.s._mods()                                   # again: the old link is taken down
        self.assertTrue(os.path.exists(os.path.join(self.src, "robot_attrition_0.7.0.zip")))

    def test_newest_without_a_version(self):
        self.assertEqual(sim.portal_zip("robot_attrition", None, self.src), "robot_attrition_0.7.0.zip")
        self.assertIsNone(sim.portal_zip("robot_attrition", "9.9.9", self.src))

    def test_missing_or_unlinkable_stops(self):
        self.write("robot_attrition 9.9.9\n")
        with self.assertRaises(sim.SimError):
            self.s._mods()
        self.write("robot_attrition\n")
        with mock.patch.object(os, "link", side_effect=OSError("cross-device")):
            with self.assertRaises(sim.SimError) as cm:
                self.s._mods()
        self.assertIn("never copied", str(cm.exception))
        self.assertFalse(os.path.exists(os.path.join(self.s.write, "mods", "robot_attrition_0.7.0.zip")))


if __name__ == "__main__":
    unittest.main()
