"""fkcore.background: a build that runs on its own, says where it is, and stops when asked
(SPEC B6).

``fk build SCRIPT --background`` starts the build as a process of its own (no console window)
and returns at once. A build, in the background or not, keeps four files in the game folder's
``out/``:

- ``build.log``: every line the build says (a background build's standard output);
- ``build.progress``: one line for every step as it ends and one for every net the route step
  reaches, each with the time of day;
- ``build.json``: where the build is now (``state``: ``starting``, ``running``, ``done``;
  ``pid``; the step and the net it is on; ``exit`` once done);
- ``build.stop``: a stop request. ``fk build SCRIPT --stop`` writes it; the build takes it
  between two steps and between two nets of the route step, says so, and ends with exit 3.

``fk build SCRIPT --wait`` waits for the build these files describe and gives its exit code;
``fk status`` says the same state. All of them read the files: nothing is asked of the process
but whether it still lives.

**Between nets.** The router tells ``route.PROGRESS`` which net it is reaching (throttled by
``route.PROGRESS_EVERY`` seconds), and the route step sends that through the build's echo. A
``Watch`` sets the throttle to zero for its build and is the build's echo: every such line is a
progress line and a place where a stop request is taken. Nothing of the router is changed; the
nets routed before the stop keep their net files (``out/design``), so the next build finds them.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

from . import buildrun, route

__all__ = ["Watch", "start", "wait", "request_stop", "state", "status_lines", "running", "alive",
           "stopped_fresh",
           "LOG", "PROGRESS", "STATE", "STOP"]

LOG, PROGRESS, STATE, STOP = "build.log", "build.progress", "build.json", "build.stop"
#: a route progress line as the route step echoes it: "      <factory>: route: ..."
_NET = re.compile(r"^\s+(\S+): (route: .*)$")
#: how long a build may say ``starting`` with no process behind it before it is called dead (s)
START_GRACE = 60.0
CREATE_NO_WINDOW, CREATE_NEW_PROCESS_GROUP = 0x08000000, 0x00000200
_started = []


def _path(root, name):
    return os.path.join(root, "out", name)


def _write_state(root, st):
    path = _path(root, STATE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(st, fh, sort_keys=True)
        fh.write("\n")
    for _try in range(20):                 # a reader may hold the file for a moment (Windows)
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, path)


def state(root):
    """``out/build.json`` of the game folder ``root`` as a dict, or None when no build wrote one."""
    for _try in range(5):
        try:
            with open(_path(root, STATE), encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            time.sleep(0.05)               # being replaced
    return None


def alive(pid):
    """Whether process ``pid`` runs, asked of the system directly (no command is run)."""
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
            return bool(ok) and code.value == 259           # STILL_ACTIVE
        finally:
            k.CloseHandle(ctypes.c_void_p(h))
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def running(root, now=time.time):
    """The state of the build that runs in ``root`` now, or None: one whose file says
    ``running`` and whose process lives, or one started less than ``START_GRACE`` seconds ago."""
    st = state(root)
    if not st or st.get("state") == "done":
        return None
    if st.get("pid"):
        return st if alive(st["pid"]) else None
    return st if now() - float(st.get("began") or 0) < START_GRACE else None


class Watch:
    """One build's progress and its stop request. Give it to the build as ``watch`` and its
    ``echo`` as the build's echo; use it as a context manager around the build, then ``done``.

    ``root``: the game folder. ``echo``: where the build's lines go on (print). ``label``: what
    the state calls the build (its script and options)."""

    def __init__(self, root, echo=print, label="", clock=time.time):
        self.root, self._echo, self.label, self._clock = os.path.abspath(root), echo, label, clock
        self.st = {"state": "running", "pid": os.getpid(), "label": label, "began": clock(),
                   "step": None, "net": None, "steps": 0, "nets": 0, "exit": None}
        self._every = None
        self._progress = None

    # -- open and close -----------------------------------------------------------------------
    def __enter__(self):
        os.makedirs(os.path.join(self.root, "out"), exist_ok=True)
        try:
            os.remove(_path(self.root, STOP))           # a request left over is not for this build
        except OSError:
            pass
        self._progress = open(_path(self.root, PROGRESS), "w", encoding="utf-8", newline="\n")
        self._say(f"build {self.label}".rstrip())
        self._every, route.PROGRESS_EVERY = route.PROGRESS_EVERY, 0.0
        _write_state(self.root, self.st)
        return self

    def __exit__(self, kind, exc, tb):
        route.PROGRESS_EVERY = self._every
        if self.st["state"] != "done":
            # the build raised: its state says so, whatever is done with the error
            self.done(2 if kind is not None else 0,
                      f"{kind.__name__}: {exc}" if kind is not None else None)
        self._progress.close()
        return False

    def done(self, code, why=None):
        """The build ended with exit ``code``."""
        self.st.update(state="done", exit=int(code), ended=self._clock())
        if why:
            self.st["error"] = why
        self._say(f"done, exit {code}" + (f" ({why})" if why else ""))
        _write_state(self.root, self.st)
        try:
            os.remove(_path(self.root, STOP))
        except OSError:
            pass

    # -- what the build tells it --------------------------------------------------------------
    def _say(self, text):
        self._progress.write(f"{time.strftime('%H:%M:%S', time.localtime(self._clock()))} "
                             f"{text}\n")
        self._progress.flush()

    def stop_asked(self):
        return os.path.exists(_path(self.root, STOP))

    def before(self, name, label):
        """The step ``name`` is about to run. Raises ``buildrun.StopRequest`` when a stop was
        asked for."""
        name = getattr(name, "cmd", name)
        if self.stop_asked():
            raise buildrun.StopRequest(f"before {name}, step {label.strip()}")
        self.st.update(step=name, at=label.strip(), net=None, step_began=self._clock())
        _write_state(self.root, self.st)

    def after(self, name, label, summary, took):
        """A step ended; ``summary`` is its line."""
        self.st["steps"] += 1
        self._say(f"step {summary.strip()}" + (f"  [{took:.1f} s]" if took < buildrun.SLOW_STEP
                                                and took >= 0.05 else ""))

    def echo(self, line):
        """The build's echo: the line goes on; a line of the router reaching a net is a progress
        line too, and a stop asked for is taken there (``buildrun.StopRequest``)."""
        self._echo(line)
        m = _NET.match(line)
        if m is None:
            return
        self.st["nets"] += 1
        self.st["net"] = f"{m.group(1)}: {m.group(2)}"
        self._say(f"net  {self.st['net']}")
        _write_state(self.root, self.st)
        if self.stop_asked():
            raise buildrun.StopRequest(f"between nets ({m.group(1)}: {m.group(2)})")


# -- the commands ---------------------------------------------------------------------------------
def stopped_fresh(root):
    """Whether the last build of the game folder ``root`` was a ``--fresh`` one that did not reach
    its end (stopped on request, or gone without saying how it ended). Its route step wrote the
    files of the nets it laid under ``out/design`` and no layout: a build that reads the committed
    ``.fkp`` next would read those nets beside a layout they were not laid for (``cable`` of
    games/nauvis lost its route that way, docs/notes-spec-steps.md)."""
    st = state(root)
    if not st or "--fresh" not in str(st.get("label", "")).split():
        return False
    if st.get("state") == "done":
        return st.get("exit") == 3                       # buildrun.STOPPED
    return not (st.get("pid") and alive(st["pid"]))


def start(script, argv=(), echo=print, python=None):
    """Start ``fk build SCRIPT ARGV`` as a process of its own. -> (exit code, pid): (0, pid)
    started; (2, pid of the other) when a build already runs in that game folder."""
    root = os.path.dirname(os.path.abspath(script))
    other = running(root)
    if other:
        echo(f"fk build: a build already runs here (pid {other.get('pid') or '?'}, "
             f"{other.get('step') or 'starting'}): fk build --wait waits for it, --stop stops it")
        return 2, other.get("pid")
    os.makedirs(os.path.join(root, "out"), exist_ok=True)
    label = " ".join([os.path.basename(script)] + list(argv))
    _write_state(root, {"state": "starting", "pid": None, "label": label, "began": time.time(),
                        "step": None, "net": None, "steps": 0, "nets": 0, "exit": None})
    flags = {}
    if os.name == "nt":
        # no console window, and a process group of its own: closing the caller's console does
        # not take the build with it
        flags["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        flags["start_new_session"] = True
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONUNBUFFERED="1", FK_BACKGROUND="1")
    env["PYTHONPATH"] = os.pathsep.join([here] + [p for p in (env.get("PYTHONPATH") or "")
                                                  .split(os.pathsep) if p])
    with open(_path(root, LOG), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(f"\n== fk build {label} ({time.strftime('%H:%M:%S')})\n")
        fh.flush()
        p = subprocess.Popen([python or sys.executable, "-u", "-m", "fkcore", "build",
                              os.path.abspath(script)] + list(argv),
                             stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             cwd=root, env=env, **flags)
    _started.append(p)                      # kept: the build outlives this call
    echo(f"fk build: started in the background (pid {p.pid}). Its lines go to "
         f"{os.path.join('out', LOG)}, a line a step and a net to {os.path.join('out', PROGRESS)}; "
         "fk status says where it is, fk build --wait waits for it, fk build --stop stops it")
    return 0, p.pid


def request_stop(root, echo=print):
    """Ask the build in ``root`` to stop. -> 0 asked, 1 no build runs there."""
    st = running(root)
    if not st:
        echo("fk build --stop: no build runs here")
        return 1
    with open(_path(root, STOP), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    echo(f"fk build --stop: asked (pid {st.get('pid') or '?'}, at {st.get('step') or 'its start'}"
         "): it stops before its next step, or its next net in the route step")
    return 0


def wait(root, max_s=None, echo=print, sleep=time.sleep, clock=time.monotonic,
         every=0.5):                    # scan: seconds
    """Wait for the build in ``root`` to end, saying its log's new lines. -> its exit code; 1
    when ``max_s`` seconds pass first; 2 when no build was started, or it died without saying
    how it ended."""
    st = state(root)
    if st is None:
        echo("fk build --wait: no build was started here (out/build.json)")
        return 2
    end = None if max_s is None else clock() + max_s
    log = _path(root, LOG)
    try:
        at = os.path.getsize(log) if st.get("state") != "done" else None
    except OSError:
        at = 0
    while True:
        st = state(root) or st
        if at is not None:
            try:
                with open(log, encoding="utf-8", errors="replace") as fh:
                    fh.seek(at)
                    text = fh.read()
                    at = fh.tell()
                for line in text.splitlines():
                    echo(line)
            except OSError:
                pass
        if st.get("state") == "done":
            echo(f"fk build: done, exit {st.get('exit')}")
            return int(st.get("exit") or 0)
        if running(root) is None:
            st = state(root) or st
            if st.get("state") == "done":
                continue
            echo(f"fk build --wait: the build (pid {st.get('pid') or '?'}) is gone and did not "
                 f"say how it ended; its last step was {st.get('step') or 'none'}")
            return 2
        if end is not None and clock() >= end:
            echo(f"fk build --wait: still running after {max_s:.0f} s ({_where(st)})")
            return 1
        sleep(every)


def _where(st):
    at = f"step {st.get('at')} {st.get('step')}" if st.get("step") else "starting"
    return at + (f"; {st['net']}" if st.get("net") else "")


def status_lines(root, now=time.time):
    """What ``fk status`` says of the build in ``root``: [] when none was ever started."""
    st = state(root)
    if st is None:
        return []
    if st.get("state") == "done":
        ago = now() - float(st.get("ended") or now())
        return [f"build {st.get('label', '')}: done, exit {st.get('exit')}, {ago:.0f} s ago "
                f"({st.get('steps', 0)} steps, {st.get('nets', 0)} net lines)"
                + (f": {st['error']}" if st.get("error") else "")]
    if running(root, now) is None:
        return [f"build {st.get('label', '')}: gone (pid {st.get('pid') or '?'}) without saying "
                f"how it ended; its last step was {st.get('step') or 'none'}"]
    lines = [f"build {st.get('label', '')}: running {now() - float(st.get('began') or now()):.0f} s"
             f" (pid {st.get('pid') or '?'}), {_where(st)}"]
    if os.path.exists(_path(root, STOP)):
        lines.append("  a stop is asked for: it is taken before the next step or the next net")
    return lines
