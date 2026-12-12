"""12-12: a viewer start whose process is gone (its starter killed mid-start, a test job at its
timeout) leaves ``state.json`` at ``starting``; its lock is stale at once, so the next picture
starts a viewer instead of waiting 600 s for one that never serves."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fkcore import picture  # noqa: E402


class DeadStartTest(unittest.TestCase):
    def state(self, d, **kw):
        with open(os.path.join(d, "state.json"), "w", encoding="utf-8") as fh:
            json.dump(kw, fh)

    def test_a_start_whose_process_is_gone_is_stale(self):
        d = tempfile.mkdtemp(prefix="fkview-")
        self.addCleanup(shutil.rmtree, d, True)
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        self.state(d, state="starting", pid=gone.pid, port=7731)
        self.assertTrue(picture._dead_start(d))
        self.state(d, state="starting", pid=os.getpid(), port=7731)       # alive
        self.assertFalse(picture._dead_start(d))
        self.state(d, state="serving", pid=gone.pid, port=7731)           # not a start
        self.assertFalse(picture._dead_start(d))


if __name__ == "__main__":
    unittest.main()
