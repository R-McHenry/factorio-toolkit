"""The page, its bundle and the game's icons over HTTP on this machine (V18, V19). No game."""
import http.client
import json
import os
import re
import tempfile
import threading
import unittest
from unittest import mock

from fk.atlas import serve
from fk.atlas.bundle import Bundle
from fk.atlas.inputs import sort
from tests import _atlaskit as K


class Served(unittest.TestCase):
    def setUp(self):
        # Windows may hold a file just written for a moment (a scanner), which is not the server's doing
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.dir = K.base(tmp.name)
        at = os.path.join(self.dir, "running")
        mine = mock.patch.object(serve, "where", lambda: at)
        mine.start()
        self.addCleanup(mine.stop)
        K.write(os.path.join(self.dir, "page", "index.html"), "the page")
        K.write(os.path.join(self.dir, "secret.txt"), "not served")
        for name in ("belt", "empty-barrel", "accumulator"):
            K.write(os.path.join(self.dir, "icons", f"{name}.png"), f"icon {name}")
        b = Bundle(os.path.join(self.dir, "b"), sort([os.path.join(self.dir, "out", "one.fkp")]),
                   workers=1)
        b.refresh()
        self.assertTrue(b.wait(120))
        self.server = serve.Server(b, os.path.join(self.dir, "page"), every=0.05,
                                   icons=[os.path.join(self.dir, "icons")], say=lambda *_a: None)
        self.server.start()
        self.runs = threading.Thread(target=self.server.run)
        self.runs.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server._over.set()
        self.runs.join(20)
        self.assertFalse(self.runs.is_alive())

    def get(self, path, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=10)
        self.addCleanup(c.close)
        c.request("GET", path, headers={"Host": host} if host else {})
        r = c.getresponse()
        return r.status, r.read().decode()

    def test_V18_the_page_the_bundle_and_an_icon_and_nothing_else(self):
        self.assertEqual(self.get("/"), (200, "the page"))
        self.assertEqual(json.loads(self.get("/bundle/manifest.json")[1])["atlas"], 1)
        self.assertEqual(self.get("/icons/belt.png"), (200, "icon belt"))
        self.assertEqual(self.get("/icons/water-barrel.png"), (200, "icon empty-barrel"))
        self.assertEqual(self.get("/icons/electric-energy-interface.png"), (200, "icon accumulator"))
        self.assertEqual(self.get("/icons/no-such-thing.png")[0], 404)
        store = next(iter(os.listdir(os.path.join(self.dir, "b", "store"))))
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/bundle/../../secret.txt",
                     "/icons/..%5c..%5csecret.txt", "/icons/../secret.png", f"/bundle/store/{store}"):
            self.assertEqual(self.get(path)[0], 404, path)
        self.assertEqual(self.get("/", host="elsewhere.example")[0], 403)

    def test_V18_the_toolkits_own_page_is_whole(self):
        """Every file the page names is in its folder, and none is on another machine."""
        with mock.patch.dict(os.environ):
            os.environ.pop("FK_ATLAS_PAGE", None)
            home = serve.page_dir()
        self.assertEqual(home, os.path.join(os.path.dirname(serve.__file__), "page"))
        todo, seen = ["index.html"], set()
        while todo:
            name = todo.pop()
            seen.add(name)
            with open(os.path.join(home, name), encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(set(re.findall(r"https?://[^/'\"]+", text)) - {"http://www.w3.org"}, set())
            links = re.findall(r"""(?:from|import) *\(?["'](\.[^"'\s]+)["']""", text)
            if name == "index.html":
                links = re.findall(r'(?:src|href)="(?!data:)([^"]+)"', text)
            for x in links:
                to = os.path.normpath(os.path.join(os.path.dirname(name), x)).replace(os.sep, "/")
                todo += [to] if to not in seen else []
        have = {os.path.relpath(os.path.join(d, f), home).replace(os.sep, "/")
                for d, _s, files in os.walk(home) for f in files}
        self.assertEqual(have, seen)

    def test_V18_it_is_listed_while_it_runs_and_stop_ends_it(self):
        st, = serve.running()
        self.assertEqual((st["url"], st["name"]), (self.server.url, "b"))
        with mock.patch.object(serve, "alive", lambda pid: self.runs.is_alive()):
            self.assertEqual([s["name"] for s in serve.stop("b")], ["b"])
        self.assertFalse(self.runs.is_alive())
        self.assertEqual(serve.running(), [])

    def events(self):
        """(event, data) as an open page is told them."""
        c = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=60)
        self.addCleanup(c.close)
        c.request("GET", "/events")
        r, event = c.getresponse(), None
        while True:
            line = r.fp.readline().decode().strip()
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                yield event, json.loads(line[6:])

    def test_V19_an_input_that_cannot_be_read_and_then_can_is_said(self):
        path = os.path.join(self.dir, "out", "one.fkp")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        page = self.events()
        next(page)                                      # it is connected
        K.write(path, text + "no such line\n")
        self.assertTrue(next(d["why"] for e, d in page if e == "trouble"))
        self.assertTrue(next(d["why"] for e, d in self.events() if e == "trouble"))
        K.write(path, text)
        self.assertEqual(next(d["why"] for e, d in page if e == "trouble"), "")

    def test_V19_an_open_page_is_told_what_changed(self):
        page, files = self.events(), set()
        next(page)
        K.compile_to(self.dir, "one", {"item": "stone"})
        while "blocks/one/rates.json" not in files:
            event, data = next(page)
            if event == "changed":
                files |= set(data["files"])
        self.assertIn("manifest.json", files)
        design = json.loads(self.get("/bundle/blocks/one/design.json")[1])
        self.assertIn([["stone"]], [p["items"] for p in design["ports"]])


if __name__ == "__main__":
    unittest.main()
