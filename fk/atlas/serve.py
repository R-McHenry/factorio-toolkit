"""The page, its bundle and the game's icons on this machine (V18, V19).

One process serves one bundle on ``127.0.0.1`` until it is stopped. Its addresses:

- ``/`` and the page's own files;
- ``/bundle/...``: the bundle as it is written;
- ``/icons/NAME.png``: from the installed game's folder, read at each request and kept nowhere;
- ``/events``: server-sent events. ``changed``, ``{"files": [...], "gone": [...]}``: bundle files
  written or taken away, the manifest first; ``working``, ``{"done", "waiting", "now"}``: how far the
  blocks are judged, sent at the start and whenever it moves; ``trouble``, ``{"why"}``: an input that
  cannot be read as it is now (the bundle stays as it was), and with an empty ``why`` once it can;
- ``/want/BLOCK``: judge this block next (a page asks when one is opened).

Each server keeps a small file in the computer's temporary folder (``where``): ``fk atlas status``
reads them, and ``fk atlas stop`` takes one away, which ends its server.
"""
from __future__ import annotations

import json
import os
import queue
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from ..compile.background import alive, read_json, write_json
from ..report import Misuse

__all__ = ["Server", "page_dir", "icon_dirs", "where", "running", "stop", "PORT"]

PORT = 7850                     # the first one tried; a taken one gives way to the next
_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
          ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
          ".json": "application/json; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml",
          ".txt": "text/plain; charset=utf-8", ".woff2": "font/woff2", ".ico": "image/x-icon"}


def page_dir(given: str | None = None) -> str:
    """The folder of the page's files: the one named, ``FK_ATLAS_PAGE``, or the toolkit's own. In
    a checkout where the page is worked on elsewhere, ``page.path`` (git-ignored) holds its folder."""
    here = os.path.dirname(os.path.abspath(__file__))
    own = os.path.join(here, "page")
    if not os.path.isdir(own) and os.path.isfile(os.path.join(here, "page.path")):
        with open(os.path.join(here, "page.path"), encoding="utf-8") as f:
            own = f.read().strip()
    for p in (given, os.environ.get("FK_ATLAS_PAGE"), own):
        if p:
            if os.path.isfile(os.path.join(p, "index.html")):
                return os.path.abspath(p)
            raise Misuse(f"atlas: {p} holds no page (index.html)",
                         advice="--page DIR, or the FK_ATLAS_PAGE variable, names the page's folder")
    raise AssertionError


def icon_dirs(factorio: str | None = None) -> tuple:
    """The folders of the installed game's icons; none where no game is found."""
    from ..game.server import default_factorio
    exe = default_factorio(factorio)
    if not exe:
        return ()
    folder = os.path.dirname(os.path.abspath(str(exe)))
    for _up in range(4):
        data = os.path.join(folder, "data")
        if os.path.isdir(data):
            break
        folder = os.path.dirname(folder)
    else:
        return ()
    out = []
    for mod in ("base", "space-age", "quality", "elevated-rails", "recycler"):
        icons = os.path.join(data, mod, "graphics", "icons")
        out += [d for d in (icons, os.path.join(icons, "fluid"), os.path.join(icons, "fluid", "barreling"))
                if os.path.isdir(d)]
    return tuple(out)


def drawn_as(name: str) -> str:
    """The icon file of a thing that has none of its own: the game tints one empty barrel for every
    fluid, and shows its energy interface as an accumulator."""
    if name == "barrel" or name.endswith("-barrel"):
        return "empty-barrel"
    return {"electric-energy-interface": "accumulator"}.get(name, name)


# -- the servers there are ---------------------------------------------------------------------

def where() -> str:
    """The folder of the running servers' files."""
    return os.path.join(tempfile.gettempdir(), "fk-atlas")


def running() -> list:
    """What each running server says of itself: ``pid``, ``url``, ``bundle``, ``paths``, ``began``."""
    out = []
    try:
        names = sorted(os.listdir(where()))
    except OSError:
        return out
    for n in names:
        if n.endswith(".json"):
            path = os.path.join(where(), n)
            st = read_json(path)
            if st and alive(st.get("pid")):
                out.append({**st, "file": path})
            else:
                _remove(path)
    return out


def stop(which: str | None = None, seconds: float = 10.0) -> list:
    """End the servers: the one of a bundle's folder, name or port, or every one with ``all``.
    With no word there must be just one. Returns those that ended."""
    have = running()
    if which is None and len(have) > 1:
        raise Misuse(f"atlas: {len(have)} are running", advice="fk atlas stop NAME|PORT|all   "
                     "(fk atlas status lists them)")
    if which is None or which == "all":
        mine = have
    else:
        here = os.path.normcase(os.path.abspath(which))
        mine = [s for s in have if which in (s["name"], str(s["port"]))
                or os.path.normcase(s["bundle"]) == here]
        if not mine:
            raise Misuse(f"atlas: none that runs is {which}", advice="fk atlas status")
    for s in mine:
        _remove(s["file"])
    end = time.monotonic() + seconds
    while time.monotonic() < end and any(alive(s["pid"]) for s in mine):
        time.sleep(0.1)
    return mine


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


# -- one server --------------------------------------------------------------------------------

class _Http(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"       # on Windows it would let two servers share a port


class Server:
    """``bundle``: a ``Bundle``. ``start`` binds the port; ``run`` serves until it is stopped."""

    def __init__(self, bundle, page: str, *, port: int | None = None, icons=None, say=print,
                 every: float = 1.0):
        self.bundle, self.page, self.say, self.every = bundle, page, say, every
        self.icons = icon_dirs() if icons is None else tuple(icons)
        self.port, self._asked = None, port
        self._pages, self._lock, self._over = [], threading.Lock(), threading.Event()
        self._http = self._file = None
        self._news = threading.Event()
        self._last = None
        self.trouble = ""               # why an input cannot be read just now
        bundle.told = self._news.set

    # -- its address ---------------------------------------------------------------------------

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/"

    def start(self):
        handler = type("Handler", (_Handler,), {"at": self})
        for port in ([self._asked] if self._asked else range(PORT, PORT + 50)):
            try:
                self._http = _Http(("127.0.0.1", port), handler)
                break
            except OSError:
                continue
        else:
            raise Misuse(f"atlas: port {self._asked or f'{PORT} to {PORT + 49}'} is taken",
                         advice="--port N names another; fk atlas status lists the pages that run")
        self.port = self._http.server_address[1]
        self._file = os.path.join(where(), f"{os.getpid()}-{self.port}.json")
        write_json(self._file, {
            "pid": os.getpid(), "port": self.port, "url": self.url, "name": self.bundle.name,
            "bundle": self.bundle.out.path, "began": time.time()})
        threading.Thread(target=self._http.serve_forever, daemon=True,
                         kwargs={"poll_interval": 0.2}).start()
        threading.Thread(target=self._tell, daemon=True).start()
        return self

    def run(self):
        """Keep the bundle as its inputs are, until ``fk atlas stop``, ``close`` or Ctrl-C."""
        wait = self.every
        try:
            while not self._over.wait(wait):
                if not os.path.exists(self._file):
                    break
                t = time.perf_counter()
                try:
                    if self.bundle.stale():
                        if self._over.wait(0.3):            # let a writer finish its files
                            break
                        self.bundle.refresh()
                    why = ""
                except Exception as exc:                    # a file half written, or gone
                    why = f"{type(exc).__name__}: {exc}"
                if why != self.trouble:
                    self.trouble = why
                    self._send("trouble", {"why": why})
                    self.say(f"atlas: {why}; the page stays as it was" if why
                             else "atlas: every input can be read again")
                # a look costs a little for each file: never more than a twentieth of the time
                wait = max(self.every, min(20.0, 20 * (time.perf_counter() - t))
                           if not self.trouble else 3.0)
        finally:
            self.close()

    def close(self):
        self._over.set()
        self._news.set()
        if self._http is not None:
            self._http.shutdown()
            self._http.server_close()
            self._http = None
        with self._lock:
            for q in self._pages:
                q.put(None)
        if self._file:
            _remove(self._file)
        self.bundle.close()

    # -- the pages that are open ---------------------------------------------------------------

    def _tell(self):
        """Say what changed, at most a few times a second."""
        while True:
            self._news.wait()
            if self._over.is_set():
                return
            time.sleep(0.15)
            self._news.clear()
            with self.bundle.lock:
                changed, gone = self.bundle.out.took()
            if changed or gone:
                first = [f for f in changed if f == "manifest.json"]
                self._send("changed", {"files": first + sorted(set(changed) - set(first)),
                                       "gone": sorted(gone)})
            now = self.bundle.progress()
            if now != self._last:
                self._last = now
                self._send("working", now)
            self.moved(now)

    def moved(self, now: dict):
        """Called as the blocks are judged; a command prints it."""

    def _send(self, event: str, data: dict):
        text = f"event: {event}\ndata: {json.dumps(data)}\n\n".encode()
        with self._lock:
            for q in self._pages:
                q.put(text)

    def events(self, write):
        """Feed one page through ``write`` until it goes away or the server ends."""
        q = queue.Queue()
        with self._lock:
            self._pages.append(q)
        try:
            write(b"retry: 1000\n\nevent: working\ndata: "
                  + json.dumps(self.bundle.progress()).encode() + b"\n\n")
            if self.trouble:
                write(b"event: trouble\ndata: " + json.dumps({"why": self.trouble}).encode() + b"\n\n")
            while not self._over.is_set():
                try:
                    text = q.get(timeout=15)
                except queue.Empty:
                    text = b": still here\n\n"
                if text is None:
                    return
                write(text)
        except OSError:
            pass                                    # the page was closed
        finally:
            with self._lock:
                self._pages.remove(q)

    def file_of(self, path: str) -> str | None:
        """The file an address names, or None. Nothing outside the page's, the bundle's and the
        icons' folders has an address."""
        parts = [p for p in unquote(path).split("/") if p]
        if any(p in (".", "..") or "\\" in p or ":" in p or p.startswith(".") for p in parts):
            return None
        if parts[:1] == ["icons"]:
            if len(parts) != 2 or not parts[1].endswith(".png"):
                return None
            names = (parts[1], drawn_as(parts[1][:-4]) + ".png")
            got = (os.path.join(d, n) for n in names for d in self.icons)
            return next((p for p in got if os.path.isfile(p)), None)
        if parts[:1] == ["bundle"]:
            from .bundle import STORE
            if parts[1:2] == [STORE]:
                return None
            got = os.path.join(self.bundle.out.path, *parts[1:])
        else:
            got = os.path.join(self.page, *(parts or ["index.html"]))
        return got if os.path.isfile(got) else None


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    at: Server

    def log_message(self, *_a):
        pass

    def _plain(self, code: int, text: str = ""):
        data = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        # a page of another site could name this address under a host of its own: only ours answers
        host = (self.headers.get("Host") or "").rpartition(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            return self._plain(403, "this server answers 127.0.0.1 and localhost only")
        path = urlsplit(self.path).path
        if path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

            def write(data):
                self.wfile.write(data)
                self.wfile.flush()
            return self.at.events(write)
        if path.startswith("/want/"):
            self.at.bundle.want(unquote(path[len("/want/"):]))
            self.send_response(204)
            self.end_headers()
            return None
        got = self.at.file_of(path)
        if got is None:
            return self._plain(404, f"nothing at {path}")
        for left in range(10, -1, -1):              # it may be replaced as it is read (Windows)
            try:
                with open(got, "rb") as f:
                    data = f.read()
                break
            except OSError:
                if not left:
                    return self._plain(503, "being written")
                time.sleep(0.05)
        self.send_response(200)
        self.send_header("Content-Type", _TYPES.get(os.path.splitext(got)[1].lower(),
                                                    "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=86400" if path.startswith("/icons/") else "no-store")
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(data)
            except OSError:
                pass
        return None

# TEST: V18 tests/test_atlas_serve.py the page, the bundle and an icon are served; a path that leaves
#       their folders, the store and another host's name are not
# TEST: V19 tests/test_atlas_serve.py an input that changes reaches an open page as `changed`
