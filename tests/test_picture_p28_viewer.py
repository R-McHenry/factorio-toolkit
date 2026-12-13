"""The picture viewer's private game (fix pass 28, V1, V8): its write-data is under the project's
``.game`` folder like every private game's, and a viewer this toolkit did not start (another
process answering on the port) is neither used nor stopped. No game is started here: a stand-in
answers on a port of its own.
"""
import json
import os
import socket
import tempfile
import threading
import unittest
from unittest import mock

import importlib

P = importlib.import_module("fk.picture.picture")


def free_port():
    from fk.game.server import free_port as fp
    return fp()


class Foreign:
    """A stand-in viewer on ``port`` that answers ``status`` with a pid of its own and records
    every op it is sent."""

    def __init__(self, port, pid=424242):
        self.ops, self.pid = [], pid
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", port))
        self.sock.listen(8)
        self.t = threading.Thread(target=self.serve, daemon=True)
        self.t.start()

    def serve(self):
        while True:
            try:
                c, _a = self.sock.accept()
            except OSError:
                return
            with c:
                buf = b""
                while not buf.endswith(b"\n"):
                    chunk = c.recv(4096)
                    if not chunk:
                        break
                    buf += chunk
                if not buf:
                    continue
                op = json.loads(buf).get("op")
                self.ops.append(op)
                val = {"alive": True, "source": "someone-else", "pid": self.pid}
                c.sendall((json.dumps({"ok": True, "value": val}) + "\n").encode())

    def close(self):
        self.sock.close()


class ViewerFolder(unittest.TestCase):

    def test_V1_the_default_folder_is_under_the_projects_game_folder(self):
        from fk.game.server import game_root
        port = free_port()
        env = {k: v for k, v in os.environ.items() if k != "FK_VIEW_FOLDER"}
        env["FK_VIEW_PORT"] = str(port)
        with mock.patch.dict(os.environ, env, clear=True):
            folder = P._folder()
        self.assertEqual(os.path.dirname(folder), game_root())
        self.assertEqual(os.path.basename(folder), f"viewer-{port}")

    def test_V1_a_stated_folder_is_kept(self):
        with mock.patch.dict(os.environ, {"FK_VIEW_FOLDER": r"C:\somewhere\v"}):
            self.assertEqual(P._folder(), r"C:\somewhere\v")


class NotOurs(unittest.TestCase):

    def setUp(self):
        self.port = free_port()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.dict(os.environ, {"FK_VIEW_PORT": str(self.port),
                                         "FK_VIEW_FOLDER": self.tmp.name})
        p.start()
        self.addCleanup(p.stop)
        self.foreign = Foreign(self.port)
        self.addCleanup(self.foreign.close)

    def test_V8_a_viewer_another_process_started_is_not_used(self):
        why = P._viewer(factorio=os.path.join(self.tmp.name, "no-factorio.exe"))
        self.assertIsNotNone(why)
        self.assertIn("did not start", why)
        self.assertNotIn("stop", self.foreign.ops)

    def test_V8_stop_never_stops_a_viewer_another_process_started(self):
        self.assertFalse(P.stop())
        self.assertNotIn("stop", self.foreign.ops)

    def test_V8_the_viewer_this_folder_names_is_ours(self):
        with open(os.path.join(self.tmp.name, "state.json"), "w", encoding="utf-8") as f:
            json.dump({"state": "serving", "pid": self.foreign.pid}, f)
        self.assertTrue(P._ours(P._try({"op": "status"}, timeout=5)))


if __name__ == "__main__":
    unittest.main()
