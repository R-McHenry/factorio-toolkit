"""A private server's state file names a pid; the pid counts only while the game runs it.

The system gives a dead process's pid to another program in time. A state file left behind
(a crash, a reboot) must neither hold the folder ("already running") nor have that program
killed by a stop. No game: this test's own process stands in for "another program".
"""
import json
import os
import shutil
import subprocess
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

    def test_a_child_that_ended_is_gone_before_it_is_waited_for(self):
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        try:
            self.assertTrue(S.alive(p.pid))
            self.assertTrue(S.kill(p.pid, wait_s=5))
        finally:
            p.kill()
            p.wait()

    def test_the_image_of_this_process_is_its_executable(self):
        img = S.image_of(os.getpid())
        self.assertIsNotNone(img)
        self.assertEqual(os.path.basename(img).lower(), os.path.basename(sys.executable).lower())

    def test_K10_a_game_started_apart_outlives_a_kill_of_its_starter_and_its_children(self):
        """K10: a planner that was up before a play is still up after the play is killed. The
        "game" here is a python that sleeps; the "play" starts it, then sleeps too."""
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        code = ("import sys, time; from fk.game import server as S\n"
                "S._launch_apart([sys.executable, '-c', 'import time; time.sleep(60)'], "
                "sys.argv[1], {'exe': sys.executable, 'port': 1}, sys.argv[2])\n"
                "print('up', flush=True); time.sleep(60)")
        starter = subprocess.Popen([sys.executable, "-c", code,
                                    os.path.join(self.root, "log"), self.srv.state_path],
                                   stdout=subprocess.PIPE, text=True, cwd=repo,
                                   creationflags=S.NO_WINDOW)
        self.addCleanup(starter.stdout.close)
        try:
            self.assertEqual(starter.stdout.readline().strip(), "up")
        finally:
            S.kill(starter.pid)
            starter.wait(10)
        pid = self.srv.read_state()["pid"]
        try:
            self.assertTrue(S.alive(pid))
            self.assertIsNone(S._Apart(pid).poll())
        finally:
            S.kill(pid)
        self.assertIsNotNone(S._Apart(pid).wait(10))

    def test_K10_a_planner_attached_to_is_started_apart(self):
        """K10: what `attach` gives starts the game apart; a planner a play starts is its own."""
        from unittest import mock
        from fk.planner import game as pgame
        planner = os.path.join(self.root, "planner")
        os.makedirs(planner)
        with open(os.path.join(planner, "state.json"), "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "exe": sys.executable, "rcon_port": 1}, f)
        with open(os.path.join(planner, "rcon.pw"), "w", encoding="utf-8") as f:
            f.write("x")
        with mock.patch.object(pgame.link, "connect"):
            self.assertTrue(pgame.attach(self.root).server.apart)
        self.assertFalse(self.srv.apart)


if __name__ == "__main__":
    unittest.main()
