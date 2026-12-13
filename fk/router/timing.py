"""The router's own clock and counters (U6: reported, never stored).

Seconds and calls by stage, summed over a process: the crossing's stages, the carried kernel
calls, the balancer's placement search, the judge readings the router makes to keep a result.
``FK_ROUTER_TIMES=1`` prints the table when the process ends; ``snapshot``/``reset`` read and
clear it in code (the tests count the balancer's full routes by ``counts``).
"""
from __future__ import annotations

import atexit
import os
import time
from contextlib import contextmanager

__all__ = ["span", "count", "note", "counts", "seconds", "reset", "snapshot", "table"]

_secs: dict = {}
_calls: dict = {}
_LOUD = bool(os.environ.get("FK_ROUTER_TIMES"))


def note(text: str):
    """Print ``text`` when ``FK_ROUTER_TIMES`` is set (what a stage decided, for a reader)."""
    if _LOUD:
        print(f"[router] {text}", flush=True)


@contextmanager
def span(name: str):
    """Time the block under ``name`` (nested spans are timed each on its own)."""
    t0 = time.perf_counter()
    try:
        yield
    finally:
        _secs[name] = _secs.get(name, 0.0) + time.perf_counter() - t0
        _calls[name] = _calls.get(name, 0) + 1


def count(name: str, n: int = 1):
    """Count ``n`` more of ``name`` (no time)."""
    _calls[name] = _calls.get(name, 0) + n


def counts() -> dict:
    return dict(_calls)


def seconds() -> dict:
    return dict(_secs)


def reset():
    _secs.clear()
    _calls.clear()


def snapshot() -> tuple:
    return dict(_secs), dict(_calls)


def table(secs=None, calls=None) -> str:
    """The stages as text: name, seconds, calls; largest first."""
    secs = _secs if secs is None else secs
    calls = _calls if calls is None else calls
    names = sorted(set(secs) | set(calls), key=lambda n: (-secs.get(n, 0.0), n))
    rows = [f"{'stage':44s} {'seconds':>9s} {'calls':>7s}"]
    for n in names:
        rows.append(f"{n:44s} {secs.get(n, 0.0):9.2f} {calls.get(n, 0):7d}")
    return "\n".join(rows)


if _LOUD:
    atexit.register(lambda: print("\n-- router times --\n" + table(), flush=True))
