"""5.0.11: fk sim on a POSIX host (the Linux game host): the portal mods folder, the planner's
niceness, its processes apart from the caller, and a killed child that is a zombie read as gone.
The mocked tests run anywhere; the last ones spawn real processes and run on POSIX only."""
import os
import subprocess
import sys
import unittest
from unittest import mock

from fkcore import sim


class PortalDirTest(unittest.TestCase):
    def test_linux_reads_dot_factorio(self):
        env = {k: v for k, v in os.environ.items() if k != "FK_PORTAL_MODS"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(sim.os, "name", "posix"):
            self.assertEqual(sim.portal_mods_dir(),
                             os.path.join(os.path.expanduser("~"), ".factorio", "mods"))

    def test_windows_reads_appdata(self):
        env = {k: v for k, v in os.environ.items() if k != "FK_PORTAL_MODS"}
        env["APPDATA"] = "AD"
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(sim.os, "name", "nt"):
            self.assertEqual(sim.portal_mods_dir(), os.path.join("AD", "Factorio", "mods"))

    def test_the_env_names_another(self):
        with mock.patch.dict(os.environ, {"FK_PORTAL_MODS": "/x/mods"}):
            for name in ("nt", "posix"):
                with mock.patch.object(sim.os, "name", name):
                    self.assertEqual(sim.portal_mods_dir(), "/x/mods")


class NiceTest(unittest.TestCase):
    def nice(self, name, value=None):
        env = {k: v for k, v in os.environ.items() if k != "FK_SIM_NICE"}
        if value is not None:
            env["FK_SIM_NICE"] = value
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(sim.os, "name", name):
            return sim.sim_nice()

    def test_posix_default_is_the_lowest(self):
        self.assertEqual(self.nice("posix"), 19)

    def test_the_env_sets_it(self):
        self.assertEqual(self.nice("posix", "5"), 5)
        self.assertIsNone(self.nice("posix", "0"))         # 0: the caller's own
        self.assertEqual(self.nice("posix", "40"), 19)      # clamped
        self.assertEqual(self.nice("posix", "x"), 19)       # unreadable: the default

    def test_windows_has_none(self):
        self.assertIsNone(self.nice("nt"))
        self.assertIsNone(self.nice("nt", "10"))


class SpawnKwTest(unittest.TestCase):
    def test_posix_own_session_and_niced(self):
        with mock.patch.object(sim.os, "name", "posix"), \
                mock.patch.dict(os.environ, {"FK_SIM_NICE": "19"}):
            kw = sim._spawn_kw()
        self.assertTrue(kw["start_new_session"])
        self.assertTrue(callable(kw["preexec_fn"]))
        self.assertNotIn("creationflags", kw)

    def test_posix_nice_off(self):
        with mock.patch.object(sim.os, "name", "posix"), \
                mock.patch.dict(os.environ, {"FK_SIM_NICE": "0"}):
            kw = sim._spawn_kw()
        self.assertEqual(kw, {"start_new_session": True})

    def test_windows_detached_and_windowless(self):
        with mock.patch.object(sim.os, "name", "nt"), \
                mock.patch.object(sim.subprocess, "DETACHED_PROCESS", 8, create=True), \
                mock.patch.object(sim.subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200, create=True), \
                mock.patch.object(sim, "_NO_WINDOW", 0x8000000):
            kw = sim._spawn_kw()
        self.assertEqual(kw, {"creationflags": 8 | 0x200 | 0x8000000})


class ZombieTest(unittest.TestCase):
    """A process answers signal 0 while it is a zombie; _alive reads its state."""

    def alive(self, stat, reaped=0):
        def waitpid(pid, flags):
            if reaped:
                return (pid, 9)
            raise ChildProcessError
        with mock.patch.object(sim.os, "name", "posix"), \
                mock.patch.object(sim.os, "kill", lambda pid, sig: None), \
                mock.patch.object(sim.os, "WNOHANG", 1, create=True), \
                mock.patch.object(sim.os, "waitpid", waitpid), \
                mock.patch("builtins.open", mock.mock_open(read_data=stat)):
            return sim._alive(1234)

    def test_running(self):
        self.assertTrue(self.alive("1234 (factorio) S 1 1234 ..."))

    def test_a_zombie_is_gone(self):
        self.assertFalse(self.alive("1234 (factorio) Z 1 1234 ..."))
        self.assertFalse(self.alive("1234 (a (b) c) Z 1 ..."))     # a name with brackets

    def test_a_reaped_child_is_gone(self):
        self.assertFalse(self.alive("1234 (factorio) S 1 ...", reaped=1))

    def test_no_signal_no_process(self):
        def kill(pid, sig):
            raise ProcessLookupError
        with mock.patch.object(sim.os, "name", "posix"), mock.patch.object(sim.os, "kill", kill):
            self.assertFalse(sim._alive(1234))


@unittest.skipIf(os.name == "nt", "real processes on a POSIX host")
class PosixProcessTest(unittest.TestCase):
    def test_a_killed_child_reads_gone_before_it_is_reaped(self):
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            self.assertTrue(sim._alive(p.pid))
            os.kill(p.pid, 9)
            for _ in range(40):
                if not sim._alive(p.pid):
                    break
                import time
                time.sleep(0.05)
            self.assertFalse(sim._alive(p.pid))
        finally:
            p.kill()
            p.wait()

    def test_a_spawned_process_is_niced_and_apart(self):
        with mock.patch.dict(os.environ, {"FK_SIM_NICE": "19"}):
            kw = sim._spawn_kw()
        p = subprocess.Popen([sys.executable, "-c",
                              "import os; print(os.getpriority(os.PRIO_PROCESS, 0), "
                              "os.getsid(0) == os.getpid())"], stdout=subprocess.PIPE, text=True,
                             **kw)
        out, _ = p.communicate(timeout=30)
        self.assertEqual(out.split(), ["19", "True"])


if __name__ == "__main__":
    unittest.main()
