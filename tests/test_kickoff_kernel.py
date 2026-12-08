"""5.0.0 review (2026-12-08): a run's .toolkit is a git archive, and the Rust router kernel is built,
not tracked, so a run made from v5.0.0 had none. Its first route found pip's old fkroute 0.2.0 and
stopped on KernelMismatch. new_run and upgrade_run now take the built kernel along, and stop before
writing anything when it is not the one the toolkit names."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "kickoff"))
import new_run  # noqa: E402

BUILT = os.path.join(new_run.ROOT, new_run.KERNEL_FILE)


class KernelTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="fkkernel-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.run_dir = os.path.join(self.dir, "run")

    @unittest.skipUnless(os.path.exists(BUILT) and new_run.kernel_version(BUILT)
                         == new_run.kernel_wanted("HEAD"),
                         "no kernel built for HEAD (python tools/native_build.py)")
    def test_a_new_run_routes_on_the_kernel_its_toolkit_names(self):
        new_run.make(self.run_dir, local={})
        toolkit = os.path.join(self.run_dir, ".toolkit")
        self.assertTrue(os.path.exists(os.path.join(toolkit, new_run.KERNEL_FILE)))
        # as fk runs it: .toolkit on PYTHONPATH, site-packages (and any fkroute pip left) behind it
        code = "from fkcore import lanesearch; print(lanesearch.native_on())"
        got = subprocess.run([sys.executable, "-c", code], cwd=self.dir, capture_output=True,
                             text=True, env=dict(os.environ, PYTHONPATH=toolkit))
        self.assertEqual(got.stdout.strip(), "True", got.stderr[-400:])

    def test_a_kernel_of_another_version_stops_before_the_run_is_written(self):
        # a stale build, or none (it reads "missing"): either way, nothing is written
        with mock.patch.object(new_run, "kernel_version", return_value="0.0.0"):
            with self.assertRaises(SystemExit) as stop:
                new_run.make(self.run_dir, local={})
        self.assertIn("native_build.py", str(stop.exception))
        self.assertFalse(os.path.exists(self.run_dir))


if __name__ == "__main__":
    unittest.main()
