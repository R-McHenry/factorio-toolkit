"""A play that runs on its own, says where it is, and stops when asked (K36).

``fk sim play PLAN --background`` starts the play in a process of its own. ``fk sim status`` says
where the folder's play is, ``fk sim read`` prints what it has printed since the last read, and
``fk sim stop`` ends it (K6). A play in the foreground keeps the same files, so the three speak
to it too. One play runs on a planner at a time.

The files of a game folder's ``plays``:

- ``NAME.jsonl``: a play's record, on disk as the play goes (K37, ``fk.planner.record``);
- ``NAME.log``: every line the play printed, beside its record;
- ``play.json``: where the folder's play is: ``state`` (``starting``, ``running``, ``done``),
  ``pid``, ``plan``, ``record``, ``log``, ``began``, ``ended``, ``tick`` (the game's time when the
  play last turned from the game to its files), ``exit``, ``how`` (how it ended) and ``undone``
  (its never-done lines, K9);
- ``play.stop``: the stop request. The play takes it before its next run of time;
- ``play.read``: how far ``fk sim read`` has read the log.

Only the play's own process writes ``play.json`` once it runs, from the copy it holds
(``Running``); nothing is asked of that process but whether it still lives. The child process of
a background play is ``python -m fk sim play PLAN --child``.
"""
from __future__ import annotations

import os
import time

from ..compile.background import going, read_json, spawn, write_json
from ..report import Misuse

__all__ = ["Running", "claim", "start", "state", "running", "status", "read", "wait_until",
           "request_stop", "wait", "how_ended", "refuse_load", "log_of", "STATE", "STOP",
           "CURSOR", "LOOK_IN"]

STATE, STOP, CURSOR = "play.json", "play.stop", "play.read"
#: how a player looks in on a play that runs: the end of every line that refuses something
LOOK_IN = ("`fk sim status` says where it is, `fk sim read` prints its lines, `fk sim stop` "
           "ends it")
#: the play's own process writes the game's time into its state at most this often (s)
MARK_S = 0.5


def _path(folder, name) -> str:
    return os.path.join(os.path.abspath(folder), "plays", name)


def log_of(record: str) -> str:
    """The file a play's lines go to: beside its record, ``NAME.log`` for ``NAME.jsonl``."""
    return os.path.splitext(os.path.abspath(record))[0] + ".log"


def _hm(tick) -> str:
    from .play import hm
    return hm(tick)


def state(folder) -> dict | None:
    """``plays/play.json`` of a game folder, or None where no play was started there."""
    return read_json(_path(folder, STATE))


def running(folder) -> dict | None:
    """The state of the play that runs on the folder's planner now, else None."""
    st = state(folder)
    return st if going(st) else None


def _where(st) -> str:
    tick = st.get("tick")
    return "before its first look" if tick is None else f"at {_hm(tick)} (tick {tick})"


def _named(st) -> str:
    """A play as a refusal names it: its plan, its process and where it is."""
    return f"{st.get('plan') or '?'} (pid {st.get('pid') or '?'}, {_where(st)})"


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


class Running:
    """A play's state as the play's own process holds it. It is the ``stop`` a play asks
    before each run of time (``fk.planner.play.play``): it writes the game's time into the
    state and answers with ``fk sim stop``'s words once a stop is asked for. A state that cannot
    be written is skipped: the play goes on."""

    def __init__(self, folder, st: dict):
        self.folder, self.st = os.path.abspath(folder), dict(st)
        self.taken = False              # whether a stop request ended the play
        self._marked = 0.0

    def mark(self, **fields):
        self.st.update(fields)
        try:
            write_json(_path(self.folder, STATE), self.st)
            self._marked = time.monotonic()
        except OSError:
            pass

    def __call__(self, tick):
        if self.st.get("tick") is None or time.monotonic() - self._marked >= MARK_S:
            self.mark(tick=int(tick))
        else:
            self.st["tick"] = int(tick)
        if os.path.exists(_path(self.folder, STOP)):
            self.taken = True
            return "`fk sim stop`"
        return None

    def finish(self, exit: int, how: str, record=None):
        """The play has ended: its exit code, how it ended, and from its record (a
        ``PlayRecord``, where it has one) the tick it ended at and its never-done lines."""
        fields = {"state": "done", "ended": time.time(), "exit": int(exit), "how": how}
        if record is not None:
            fields["undone"] = list(record.undone)
            if record.ended is not None:
                fields["tick"] = int(record.ended)
        self.mark(**fields)
        _remove(_path(self.folder, STOP))


def _refuse_second(folder):
    st = running(folder)
    if st is not None:
        raise Misuse(f"a play already runs on this planner: {_named(st)}; one play runs on a "
                     f"planner at a time. {LOOK_IN}")


def _fresh(plan, record, **more) -> dict:
    record = os.path.abspath(record)
    return {"state": "running", "pid": os.getpid(), "plan": plan, "record": record,
            "log": log_of(record), "began": time.time(), "ended": None, "tick": None,
            "exit": None, "how": "", "undone": [], **more}


def claim(folder, *, plan: str, record: str, child: bool = False) -> Running:
    """Take the folder's planner for a play of this process: the state says it runs, with this
    process's pid. Refused (``Misuse``) while another play runs here. ``child``: this process
    is the one a background play was started in, and the state ``start`` wrote is its own."""
    st = state(folder) if child else None
    if st is None:
        _refuse_second(folder)
        st = _fresh(plan, record)
        for name in (STOP, CURSOR):
            _remove(_path(folder, name))
    mine = Running(folder, st)
    mine.mark(state="running", pid=os.getpid())
    return mine


def start(folder, words, *, plan: str, record: str) -> dict:
    """Start a play in a process of its own: ``python -m fk sim WORDS --child``, with no console
    window, its lines going to the log beside its record. Returns the play's state, with its
    ``pid``. Refused (``Misuse``) while a play runs on the folder's planner."""
    _refuse_second(folder)
    st = _fresh(plan, record, state="starting", pid=None)
    for name in (STOP, CURSOR):
        _remove(_path(folder, name))
    write_json(_path(folder, STATE), st)
    os.makedirs(os.path.dirname(st["log"]), exist_ok=True)
    p = spawn(["sim", *words, "--child"], st["log"], mode="w")
    return dict(st, pid=p.pid)          # the child writes its own pid into the state


def _actions(item):
    from .plan import Action, Block, Trigger
    if isinstance(item, Block):
        for x in item.items:
            yield from _actions(x)
    elif isinstance(item, Trigger):
        yield from _actions(item.do)
    elif isinstance(item, Action):
        yield item


def how_ended(plan, record, *, taken: bool = False) -> str:
    """How a play that did not fail ended (K6): ``fk sim stop``, a ``stop`` action, its end
    line, or every statement done."""
    if taken:
        return "stopped by `fk sim stop`"
    stops = {(a.line, a.text) for a in _actions(plan.body) if a.word == "stop"}
    for row in reversed(getattr(record, "actions", ())):
        if (row.line, row.words) in stops:
            return f"stopped by line {row.line}: {row.words}"
    return "at its end line" if plan.end is not None else "every statement done"


def _head(folder, st) -> str:
    """One line that says where a play is."""
    head = f"play {st.get('plan') or '?'}: "
    if going(st):
        secs = time.time() - float(st.get("began") or time.time())
        head += f"running {secs:.0f} s (pid {st.get('pid') or '?'}), {_where(st)}"
        if os.path.exists(_path(folder, STOP)):
            head += "; a stop is asked for: taken before its next run of time"
    elif st.get("state") == "done":
        head += f"ended {_where(st)}, {st.get('how') or 'without saying how'}; exit {st.get('exit')}"
    else:
        head += (f"its process (pid {st.get('pid') or '?'}) is gone without saying how it ended; "
                 f"it was {_where(st)}")
    return head


def _log_from(path, at: int = 0) -> tuple:
    """(the whole lines of a log from byte ``at`` on, the byte after the last of them). A line
    still being written is left for the next read."""
    try:
        with open(path, "rb") as f:
            if at > f.seek(0, os.SEEK_END):
                at = 0
            f.seek(at)
            data = f.read()
    except OSError:
        return [], at
    whole = data[:data.rfind(b"\n") + 1]
    lines = [ln.rstrip("\r") for ln in whole.decode("utf-8", "replace").split("\n")[:-1]]
    return lines, at + len(whole)


def _planner_line(folder) -> str:
    """The folder's planner in a line: whether it runs, and the game's time asked of the game
    itself where it answers."""
    from . import game as pgame
    st = pgame.running(folder)
    if st is None:
        return "planner: not running"
    tick = None
    try:
        g = pgame.attach(folder)
        try:
            tick = g.tick()
        finally:
            g.close()
    except Exception:                   # noqa: BLE001: being loaded or stopped just now
        pass
    return f"planner: running (pid {st.get('pid')})" + (
        f", the game is at {_hm(tick)} (tick {tick})" if tick is not None else "")


def status(folder, tail: int = 8) -> dict:
    """Where the folder's play is (K36): ``{"running", "state", "tick", "pid", "exit", "how",
    "undone", "lines"}``. ``state`` is ``none`` (no play was started here), ``running``,
    ``done``, or ``gone`` (its process is no longer there and did not say how it ended);
    ``lines`` are what a player reads: where the play is, the planner and the game's time, the
    play's files, the last ``tail`` lines it printed and, once it has ended, each never-done
    line (K9)."""
    st = state(folder)
    if st is None:
        return {"running": False, "state": "none", "tick": None, "pid": None, "exit": None,
                "how": "", "undone": (), "lines": ["no play was started here",
                                                 _planner_line(folder)]}
    run = going(st)
    kind = "running" if run else ("done" if st.get("state") == "done" else "gone")
    undone = tuple(st.get("undone") or ()) if kind == "done" else ()
    last = [ln for ln in _log_from(st.get("log") or "")[0] if ln not in undone]
    lines = [_head(folder, st), _planner_line(folder),
             f"lines: {st.get('log')}; record: {st.get('record')}"]
    lines += [f"  {ln}" for ln in last[-tail:]] if tail else []
    lines += [f"  {ln}" for ln in undone]
    return {"running": run, "state": kind, "tick": st.get("tick"), "pid": st.get("pid"),
            "exit": st.get("exit"), "how": st.get("how") or "", "undone": undone,
            "lines": lines}


def read(folder, *, all: bool = False, grep: str | None = None) -> dict:
    """What the folder's play has printed since the last read (K36): ``{"lines", "status"}``.
    ``lines`` are the whole lines of its log past the place the last read stopped at, and that
    place moves on, so a line is read once; ``all``: from the log's first line; ``grep``: only
    the lines that hold that text (the place moves on past the others too). ``status`` is one
    line that says where the play is."""
    st = state(folder)
    if st is None:
        return {"lines": [], "status": "no play was started here"}
    cur = read_json(_path(folder, CURSOR)) or {}
    at = 0 if all or cur.get("began") != st.get("began") else int(cur.get("at") or 0)
    lines, at = _log_from(st.get("log") or "", at)
    write_json(_path(folder, CURSOR), {"began": st.get("began"), "at": at})
    if grep:
        lines = [ln for ln in lines if grep in ln]
    return {"lines": lines, "status": _head(folder, st)}


def wait_until(folder, when: str, poll: float = 0.25):
    """Hold until the folder's play is at a game time or has ended (``fk sim read --until``):
    ``1h40m`` is a game time, ``+10m`` that long after where the play is now."""
    from .plan import ticks_of
    try:
        ticks = ticks_of(when.lstrip("+"))
    except ValueError as exc:
        raise Misuse(f"--until takes a game time (1h40m, or +10m from where the play is): {exc}") \
            from None
    target = None if when.startswith("+") else ticks
    while True:
        st = running(folder)
        if st is None:
            return
        tick = st.get("tick")
        if tick is not None:
            if target is None:
                target = tick + ticks
            if tick >= target:
                return
        time.sleep(poll)


def request_stop(folder) -> bool:
    """Ask the folder's play to end (K6). The play takes the request before its next run of
    time, and the run of time it is in is ended now: the planner's time is stopped where it
    is. False when no play runs here."""
    if running(folder) is None:
        return False
    os.makedirs(os.path.dirname(_path(folder, STOP)), exist_ok=True)
    open(_path(folder, STOP), "w").close()
    from . import game as pgame
    try:
        if pgame.running(folder) is not None:
            g = pgame.attach(folder)
            try:
                g.hold()
            finally:
                g.close()
    except Exception:                   # noqa: BLE001: the request stands without it
        pass
    return True


def wait(folder, seconds: float) -> dict:
    """Wait up to ``seconds`` for the folder's play to end; returns its status."""
    end = time.monotonic() + seconds
    while going(state(folder)) and time.monotonic() < end:
        time.sleep(0.1)
    return status(folder)


def refuse_load(folder, name: str):
    """A load of a save state restarts the planner: refused (``Misuse``) while a play of
    another process runs on it."""
    st = running(folder)
    if st is not None and st.get("pid") != os.getpid():
        raise Misuse(f"a play runs on this planner: {_named(st)}; loading save state {name} "
                     f"would restart the game under it. A view without --from reads the game "
                     f"as the play has it. {LOOK_IN}")


# TEST: K36 the state file's states (starting, running, done, gone) with no game
# TEST: K36 two reads return each line once; --all returns every line; a line still being
#       written waits for the next read
# TEST: K36 a second play is refused with a line that names the first
# TEST: K36 a stop request ends a play before its next run of time (K6)
# TEST: K36 a load of a save state under a running play of another process is refused
# TEST: K36 live: a plan with `end +2m` started in the background on a fresh kickoff planner:
#       status says running and then ended, read returns its lines, its table prints
