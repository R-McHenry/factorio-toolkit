"""kickoff/upgrade_run.py: the build script edits an upgrade makes (no run folder, no git)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "kickoff"))

import upgrade_run  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(__file__), "..", "kickoff", "template", "game",
                        "nauvis.build.fkb")
OLD = ("elaborate\nsize\nreport_checks\n"
       "write_layout                              # write the .fkp files (commit them)\n"
       "diff --scope stale\nreport_bom      --stock live\n"
       "apply           --scope stale\nstop_on         invariant\n")


def steps(text):
    return [line.split("#")[0].split()[0] for line in text.splitlines()
            if line.split("#")[0].split()]


class WriteLastTest(unittest.TestCase):
    """``write_layout`` just before ``apply`` in a script with game lines: the layout is written
    after every design step, before the paste."""

    def test_an_old_script_writes_just_before_the_paste(self):
        new = upgrade_run._write_last(OLD)
        self.assertEqual(steps(new), ["elaborate", "size", "report_checks", "diff", "report_bom",
                                      "write_layout", "apply", "stop_on"])
        self.assertIn("write_layout                              # write the .fkp files", new)
        self.assertIsNone(upgrade_run._write_last(new))

    def test_the_template_has_no_paste(self):
        with open(TEMPLATE, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIsNone(upgrade_run._write_last(text))
        self.assertFalse({"diff", "apply"} & set(steps(text)))

    def test_a_script_without_apply_or_with_it_first_is_left_alone(self):
        self.assertIsNone(upgrade_run._write_last("elaborate\nwrite_layout\ndiff\n"))
        self.assertIsNone(upgrade_run._write_last("diff\napply\nwrite_layout\n"))
        self.assertIsNone(upgrade_run._write_last("write_layout\n\n# a note\napply\n"))


class StopsTest(unittest.TestCase):
    """SPEC J6: the template's build stops on ``malformed`` alone, and an upgrade adds no stop."""

    def test_the_template_stops_on_malformed_alone(self):
        from fkcore import fkb as fkbmod
        with open(TEMPLATE, encoding="utf-8") as fh:
            lines = fkbmod.parse(fh.read(), TEMPLATE)
        self.assertEqual({a.lower() for ln in lines if ln.cmd == "stop_on" for a in ln.args},
                         {"malformed"})
        self.assertIsNone(upgrade_run._stops(OLD))


class PolesTest(unittest.TestCase):
    """2.0.14: an upgraded run's coverage step takes the pole the network can build."""

    def test_the_template_names_any_pole(self):
        with open(TEMPLATE, encoding="utf-8") as fh:
            text = fh.read()
        from fkcore import fkb as fkbmod
        opts = {ln.cmd: ln.args for ln in fkbmod.parse(text, TEMPLATE)}
        self.assertIn("any", opts["cover_power"])
        # 2.0.51: the template's world is one plot, and the plant's own pole line is in its design,
        # so floorplan has no bridge to lay; `_pole` still upgrades a run that has one
        self.assertEqual(opts["floorplan"], [])

    def test_a_tag_names_its_commit(self):
        """5.5.2: ``--sha vX`` records the commit the tag names, not the tag object's id."""
        import json
        import subprocess
        import tempfile
        root = os.path.join(os.path.dirname(__file__), "..")
        tag = subprocess.run(["git", "-C", root, "describe", "--tags", "--abbrev=0"],
                             capture_output=True, text=True, check=True).stdout.strip()
        commit = subprocess.run(["git", "-C", root, "rev-parse", "--short", f"{tag}^{{commit}}"],
                                capture_output=True, text=True, check=True).stdout.strip()
        with tempfile.TemporaryDirectory() as run:
            with open(os.path.join(run, "run.json"), "w", encoding="utf-8") as fh:
                json.dump({"toolkit_sha": "old"}, fh)
            plan = upgrade_run.upgrade(run, tag, dry=True, kernel=False)
        self.assertEqual(plan[0].rsplit(" ", 1)[1], commit)

    @unittest.skipUnless(os.name == "nt", "the runs live on the laptop")
    def test_a_busy_run_is_not_upgraded(self):
        """5.5.3: an upgrade refuses while the run's own bin\\fk.py runs (a build), naming it."""
        import json
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as run:
            os.makedirs(os.path.join(run, "bin"))
            with open(os.path.join(run, "bin", "fk.py"), "w", encoding="utf-8") as fh:
                fh.write("import time\ntime.sleep(30)\n")
            with open(os.path.join(run, "run.json"), "w", encoding="utf-8") as fh:
                json.dump({"toolkit_sha": "old"}, fh)
            p = subprocess.Popen([sys.executable, os.path.join(run, "bin", "fk.py"), "build"],
                                 creationflags=0x08000000)
            try:
                self.assertEqual([pid for pid, _c in upgrade_run.busy(run)], [p.pid])
                with self.assertRaises(SystemExit) as cm:
                    upgrade_run.upgrade(run, "HEAD", kernel=False)
                self.assertIn(f"pid {p.pid}", str(cm.exception))
            finally:
                p.kill()
                p.wait()
            self.assertEqual(upgrade_run.busy(run), [])

    def test_a_floorplan_with_no_bridge_keeps_none(self):
        """5.5.2: the template's floorplan lays no bridge, and an upgrade adds none."""
        with open(TEMPLATE, encoding="utf-8") as fh:
            self.assertIsNone(upgrade_run._pole(fh.read()))

    def test_a_named_pole_becomes_any(self):
        old = ("route           --only stale --effort normal\n"
               "cover power     --pole medium-electric-pole\n"
               "floorplan       --bridge-power\n")
        new = upgrade_run._pole(old)
        self.assertIn("cover power     --pole any\n", new)
        self.assertIn("floorplan       --bridge-power any\n", new)
        self.assertIsNone(upgrade_run._pole(new))
        sized = old.replace("--pole medium-electric-pole", "--pole small-electric-pole")
        self.assertIn("--pole any", upgrade_run._pole(sized))
        self.assertIn("--bridge-power any", upgrade_run._pole(old.replace(
            "--bridge-power", "--bridge-power substation")))
        self.assertTrue(upgrade_run._pole("cover power     --pole any\n"
                                          "floorplan       --bridge-power substation\n")
                        .endswith("--bridge-power any\n"))


class HandsStepTest(unittest.TestCase):
    """2.0.15: an upgraded run gets the hands step, right after its route line."""

    def test_the_template_runs_hands_after_route(self):
        from fkcore import fkb as fkbmod
        with open(TEMPLATE, encoding="utf-8") as fh:
            names = [ln.cmd for ln in fkbmod.parse(fh.read(), TEMPLATE)]
        self.assertEqual(names[names.index("route") + 1], "hands")

    def test_an_old_script_gets_the_step(self):
        new = upgrade_run._hands_step(
            "place           --keep pinned\nroute           --only stale --effort normal --hand any\n"
            "tier            minimize\n")
        self.assertIn("route           --only stale --effort normal --hand any\nhands           "
                      "minimize --allow inserter,fast-inserter,bulk-inserter", new)
        self.assertIsNone(upgrade_run._hands_step(new))
        self.assertIsNone(upgrade_run._hands_step("place\nelaborate\n"))


if __name__ == "__main__":
    unittest.main()
