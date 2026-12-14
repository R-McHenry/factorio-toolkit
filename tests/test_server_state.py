"""A private server's state file names a pid; the pid counts only while the game runs it.

The system gives a dead process's pid to another program in time. A state file left behind
(a crash, a reboot) must neither hold the folder ("already running") nor have that program
killed by a stop. No game: this test's own process stands in for "another program".
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

from fk.game import server as S


class StateFile(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="fk-state-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.srv = S.Server(self.root, exe=os.path.join(self.root, "factorio.exe"))

    def state(self, **st):
        with open(self.srv.state_path, "w", encoding="utf-8") as f:
            json.dump(st, f)

    def test_a_pid_another_program_now_runs_is_no_server(self):
        self.state(pid=os.getpid(), exe=r"C:\Games\Factorio\bin\x64\factorio.exe", port=1)
        self.assertIsNone(self.srv.read_state())
        self.assertIsNone(self.srv.pid)

    def test_an_old_state_file_with_no_exe_counts_only_a_factorio(self):
        self.state(pid=os.getpid(), port=1)
        self.assertIsNone(self.srv.read_state())

    def test_the_pid_counts_while_its_own_executable_runs_it(self):
        self.state(pid=os.getpid(), exe=sys.executable, port=1)
        self.assertEqual(self.srv.read_state()["pid"], os.getpid())

    def test_a_dead_pid_is_no_server(self):
        self.assertFalse(S.runs_game(0))
        self.assertFalse(S.runs_game(None, "factorio.exe"))

    def test_the_image_of_this_process_is_its_executable(self):
        img = S.image_of(os.getpid())
        self.assertIsNotNone(img)
        self.assertEqual(os.path.basename(img).lower(), os.path.basename(sys.executable).lower())


if __name__ == "__main__":
    unittest.main()
