"""The planner at rest (K11).

A paused game still turns its loop at ``game.speed``: held at ``MAX_SPEED`` it takes most of a
processor core to do nothing, and at 1 about a fortieth of one. An answer over the link waits for
that loop, so at 1 it takes 17 ms and at ``MAX_SPEED`` under one: a play, which asks thousands of
times, keeps the planner fast between its runs of time as well.

So a planner is fast from the moment a process moves its time (``PlannerGame.wake``) until that
process is gone, and at ``REST_SPEED`` otherwise. The game knows who moves it by ``fk_mover``,
that process's id: a variable of the running game, in no save. What sees the process go is a
small process of its own (``watch``), one for each that moves time, started apart from it: a play
that is killed cannot put its planner to rest itself.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time

from ..game import link
from ..game import server as srv

__all__ = ["REST_SPEED", "MOVER", "mind", "watch"]

#: ``game.speed`` while nothing moves the planner's time
REST_SPEED = 1
#: the game's variable that holds the id of the process that moves its time
MOVER = "fk_mover"
#: how often the watching process looks (s)
LOOK_S = 1.0
#: the planners (their ``root``) this process has a watch on, and the process that is
_minded: set = set()

_WATCH = "import sys; sys.path.insert(0, sys.argv[1]); from fk.planner.rest import watch; " \
         "watch(sys.argv[2], int(sys.argv[3]))"


def mind(root: str):
    """See to it that the planner whose files are in ``root`` goes to rest once this process is
    gone, however it goes. Once for a process and planner."""
    root = os.path.abspath(root)
    if (os.getpid(), root) in _minded:
        return
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    srv._launch_apart([sys.executable, "-I", "-S", "-c", _WATCH, here, root, str(os.getpid())],
                      os.devnull, {"watches": os.getpid()}, os.path.join(root, "rest.json"))
    _minded.add((os.getpid(), root))


def watch(root: str, pid: int, look_s: float = LOOK_S) -> str:
    """Wait until process ``pid`` is gone, then put the planner in ``root`` to rest, after the
    ticks it was still given; a planner that is gone, or that another process has moved since, is
    left as it is. Returns which: ``rest``, ``gone`` or ``another``."""
    os.chdir(tempfile.gettempdir())             # hold on to no folder of the caller's
    while srv.alive(pid):
        time.sleep(look_s)
    st = srv.Server(root).read_state()
    if st is None:
        return "gone"
    try:
        with open(os.path.join(root, "rcon.pw"), encoding="utf-8") as f:
            rcon = link.connect("127.0.0.1", st["rcon_port"], f.read().strip())
        try:
            while True:
                # asked and done in one command: a process that moves time next is not slowed
                got = rcon.lua(f"if {MOVER} ~= {pid} then rcon.print('another') "
                               "elseif game.ticks_to_run > 0 then rcon.print('moving') "
                               f"else {MOVER} = nil game.speed = {REST_SPEED} "
                               "rcon.print('rest') end").strip()
                if got != "moving":
                    return got
                time.sleep(look_s)
        finally:
            rcon.close()
    except (OSError, link.LinkError):
        return "gone"


# TEST: K11 a planner is at rest until time is moved, stays fast while the process that moved it
#       lives, and is at rest again once that process has ended or was killed
