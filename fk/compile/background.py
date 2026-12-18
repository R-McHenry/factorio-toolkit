"""A compile that runs on its own, says where it is, and stops when asked (B6).

``fk compile --background`` starts the compile in a process of its own. ``fk compile status`` reads
its progress file; ``fk compile stop`` writes the stop request the run context takes between
steps and between nets.

The files of a compile's ``out`` folder:

- ``progress.txt``: one line for every step as it ends (written by the run context, B6, U6);
- ``stop``: the stop request. The run context takes it before a step and between nets, says so
  and ends the compile; the next compile removes it (a request is for the compile it was sent to);
- ``compile.log``: what the background process printed (its standard output);
- ``background.json``: where the compile is: ``state`` (``starting``, ``running``, ``done``),
  ``pid``, ``began``, ``ended``, ``exit``, and ``progress_at``, the size ``progress.txt`` had when
  it began, so that a status reads this compile's lines only.

Nothing is asked of the process but whether it still lives. The child process is
``python -m fk compile SCRIPT --out OUT --child``: ``--child`` makes ``fk.cli`` call :func:`mark`
as the compile runs and ends (``running``, then ``done`` with the exit code).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

from ..report import Misuse

__all__ = ["start", "status", "request_stop", "wait", "mark", "alive", "STATE", "LOG", "STOP",
           "PROGRESS"]

STATE, LOG, STOP, PROGRESS = "background.json", "compile.log", "stop", "progress.txt"
#: how long a compile may say ``starting`` with no process behind it before it is called gone (s)
START_GRACE = 60.0
CREATE_NO_WINDOW, CREATE_NEW_PROCESS_GROUP = 0x08000000, 0x00000200
_started: list = []                 # kept: the compile outlives the call that started it


def _path(out, name):
    return os.path.join(out, name)


def _size(path) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _write(out, st: dict):
    path = _path(out, STATE)
    os.makedirs(out, exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, sort_keys=True)
        f.write("\n")
    for _try in range(20):          # a reader may hold the file for a moment (Windows)
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, path)


def _read(out) -> dict | None:
    for _try in range(5):
        try:
            with open(_path(out, STATE), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            time.sleep(0.05)        # being replaced
    return None


def mark(out: str, **fields) -> dict:
    """Update the state file of a compile (the child process calls this as it runs and ends)."""
    st = _read(out) or {}
    st.update(fields)
    _write(out, st)
    return st


def alive(pid) -> bool:
    """Whether process ``pid`` runs, asked of the system directly (no command is run)."""
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, int(pid))      # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
            return bool(ok) and code.value == 259       # STILL_ACTIVE
        finally:
            k.CloseHandle(ctypes.c_void_p(h))
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _running(st) -> bool:
    """Whether the compile the state describes still runs: a process that lives, or one started
    less than ``START_GRACE`` seconds ago that has not said its pid yet."""
    if not st or st.get("state") == "done":
        return False
    if st.get("pid"):
        return alive(st["pid"])
    return time.time() - float(st.get("began") or 0) < START_GRACE


def start(script: str, out: str, *, fresh: bool = False, argv=(), research=None) -> dict:
    """Start a compile in the background. Returns {"pid": ..., "out": ...}.

    Raises ``Misuse`` when a compile already runs with this ``out``.
    """
    out = os.path.abspath(out)
    st = _read(out)
    if _running(st):
        raise Misuse(f"a compile already runs with out {out} (pid {st.get('pid') or '?'}): "
                     "`fk compile status` says where it is, `fk compile stop` stops it")
    os.makedirs(out, exist_ok=True)
    try:
        os.remove(_path(out, STOP))
    except OSError:
        pass
    label = " ".join([os.path.basename(script) if script else "(default compile)", *argv])
    _write(out, {"state": "starting", "pid": None, "label": label, "began": time.time(),
                 "progress_at": _size(_path(out, PROGRESS)), "exit": None, "script": script or ""})
    flags = {}
    if os.name == "nt":
        # no console window, and a process group of its own: closing the caller's console does
        # not take the compile with it
        flags["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        flags["start_new_session"] = True
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    env["PYTHONPATH"] = os.pathsep.join([here] + [p for p in (env.get("PYTHONPATH") or "")
                                                  .split(os.pathsep) if p])
    cmd = [sys.executable, "-u", "-m", "fk", "compile"]
    if script:
        cmd.append(os.path.abspath(script))
    cmd += ["--out", out, "--child"]
    if fresh:
        cmd.append("--fresh")
    if research is not None:
        cmd += ["--research", str(research)]           # F2: the force the compile states
    cmd += list(argv)
    with open(_path(out, LOG), "a", encoding="utf-8", newline="\n") as log:
        log.write(f"\n== fk compile {label} ({time.strftime('%H:%M:%S')})\n")
        log.flush()
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             cwd=os.path.dirname(os.path.abspath(script)) if script else None,
                             env=env, **flags)
    _started.append(p)             # the child records its own pid in the state (no race)
    return {"pid": p.pid, "out": out}


def _tail(out, at, n=12) -> list:
    try:
        with open(_path(out, PROGRESS), encoding="utf-8", errors="replace") as f:
            f.seek(int(at or 0))
            lines = f.read().splitlines()
    except OSError:
        return []
    return lines[-n:]


def status(out: str) -> dict:
    """{"running": bool, "step": ..., "lines": [...]} from the progress file.

    Also ``state`` (``none`` when no background compile was started with this ``out``,
    ``running``, ``gone`` when the process is no longer there without saying how it ended, or
    ``done``), ``pid`` and ``exit`` (the exit code once done).
    """
    out = os.path.abspath(out)
    st = _read(out)
    if st is None:
        return {"running": False, "state": "none", "step": None, "pid": None, "exit": None,
                "lines": ["no background compile was started here"]}
    progress = _tail(out, st.get("progress_at"))
    step = progress[-1].split(":", 1)[0] if progress else None
    running = _running(st)
    state = "running" if running else ("done" if st.get("state") == "done" else "gone")
    secs = time.time() - float(st.get("began") or time.time())
    head = f"compile {st.get('label', '')}: {state}"
    if state == "running":
        head += f" {secs:.0f} s (pid {st.get('pid') or '?'})"
        if os.path.exists(_path(out, STOP)):
            head += "; a stop is asked for: taken before the next step or net"
    elif state == "done":
        head += f", exit {st.get('exit')}"
    else:
        head += f" (pid {st.get('pid') or '?'}) without saying how it ended"
    return {"running": running, "state": state, "step": step, "pid": st.get("pid"),
            "exit": st.get("exit"), "lines": [head, *progress]}


def request_stop(out: str) -> bool:
    """Ask a running compile to stop: it stops between steps or between nets (B6). False when no
    compile runs with this ``out``."""
    out = os.path.abspath(out)
    if not _running(_read(out)):
        return False
    os.makedirs(out, exist_ok=True)
    open(_path(out, STOP), "w").close()
    return True


def wait(out: str, seconds: float) -> dict:
    """Wait up to ``seconds`` for a background compile to end; returns its status."""
    end = time.monotonic() + seconds
    while True:
        s = status(out)
        if not s["running"] or time.monotonic() >= end:
            return s
        time.sleep(0.25)
