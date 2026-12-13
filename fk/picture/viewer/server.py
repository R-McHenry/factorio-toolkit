"""The viewer server: the viewer kept running between pictures, on a local port (SPEC section 14).

    python -m fk.picture.viewer.server --folder DIR [--port 7731] [--idle 600]

``fk.picture`` starts it when no viewer answers and talks to it; nobody else needs to.
Protocol: one JSON object a line each way on 127.0.0.1. Requests ``{"op": "picture" | "state"
| "status" | "stop", ...}``; replies ``{"ok": true, "value": ...}`` or ``{"ok": false, "error"}``.

``DIR/state.json`` says where it is: ``starting``, ``serving`` (with ``port``, ``pid``,
``source``: the fingerprint of the viewer's code it runs), ``unavailable`` (with ``reason``:
SPEC V8) or ``stopped``. It stops by itself after ``--idle`` seconds without a request; the idle
timer is the process's life only and never touches a picture.
"""
import argparse
import json
import os
import socketserver
import sys
import threading
import time
import traceback
from pathlib import Path

from . import source_fingerprint
from .viewer import Viewer, ViewerError

PORT = 7731
LOCK = threading.Lock()
V = None
SERVER = None
LAST = [time.time()]
#: the viewer's code as it was when this process started (a later edit makes it stale)
SOURCE = source_fingerprint()


def write_state(folder, **state):
    p = Path(folder) / "state.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, p)


def handle(req):
    op = req.get("op")
    if op == "status":
        return {"alive": V.alive(), "source": SOURCE, "pid": os.getpid()}
    if op == "state":
        return V.state()
    if op == "picture":
        return V.picture(req["bp"], req["anchor"], req["extent"], req["box"], req["zoom"],
                         req["path"], terrain=req.get("terrain"),
                         ground=req.get("ground", "landfill"), paint=req.get("paint") or ())
    if op == "stop":
        threading.Thread(target=SERVER.shutdown, daemon=True).start()
        return "stopping"
    raise ValueError(f"unknown op {op!r}")


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            LAST[0] = time.time()
            try:
                with LOCK:
                    out = {"ok": True, "value": handle(json.loads(line))}
            except ViewerError as e:
                out = {"ok": False, "error": str(e), "viewer": True}
            except Exception as e:
                out = {"ok": False, "error": f"{type(e).__name__}: {e}",
                       "trace": traceback.format_exc()}
            LAST[0] = time.time()
            self.wfile.write((json.dumps(out) + "\n").encode())
            self.wfile.flush()


def _idle(seconds):
    while True:
        time.sleep(5)
        if not LOCK.locked() and time.time() - LAST[0] > seconds:
            SERVER.shutdown()
            return
        if V is not None and not LOCK.locked() and not V.alive():
            SERVER.shutdown()
            return


def main(argv=None):
    global V, SERVER
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", required=True)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--idle", type=float, default=600)
    ap.add_argument("--exe")
    a = ap.parse_args(argv)
    folder = Path(a.folder)
    folder.mkdir(parents=True, exist_ok=True)
    write_state(folder, state="starting", pid=os.getpid(), port=a.port)
    V = Viewer(folder, **({"exe": a.exe} if a.exe else {}))
    try:
        V.start()
    except ViewerError as e:
        write_state(folder, state="unavailable", reason=str(e), pid=os.getpid())
        return 1
    except Exception as e:
        write_state(folder, state="unavailable", reason=f"{type(e).__name__}: {e}",
                    pid=os.getpid())
        return 1
    socketserver.ThreadingTCPServer.allow_reuse_address = False
    try:
        SERVER = socketserver.ThreadingTCPServer(("127.0.0.1", a.port), Handler)
    except OSError as e:
        V.stop()
        write_state(folder, state="unavailable", reason=f"port {a.port}: {e}", pid=os.getpid())
        return 1
    write_state(folder, state="serving", port=a.port, pid=os.getpid(), source=SOURCE)
    threading.Thread(target=_idle, args=(a.idle,), daemon=True).start()
    try:
        SERVER.serve_forever()
    finally:
        V.stop()
        write_state(folder, state="stopped", pid=os.getpid())
    return 0


if __name__ == "__main__":
    sys.exit(main())
