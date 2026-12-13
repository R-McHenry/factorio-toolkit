"""A build that runs on its own, says where it is, and stops when asked (B6).

``fk build --background`` starts the build in a process of its own. ``fk build status`` reads
its progress file; ``fk build stop`` writes the stop request the run context takes between
steps and between nets.
"""
from __future__ import annotations

__all__ = ["start", "status", "request_stop", "wait"]


def start(script: str, out: str, *, fresh: bool = False, argv=()) -> dict:
    """Start a build in the background. Returns {"pid": ..., "out": ...}."""
    # STUB: the prototype's background.start: a detached `python -m fk build SCRIPT`, its state
    # in out/background.json
    raise NotImplementedError


def status(out: str) -> dict:
    """{"running": bool, "step": ..., "lines": [...]} from the progress file."""
    # STUB
    raise NotImplementedError


def request_stop(out: str) -> bool:
    """Ask a running build to stop: it stops between steps or between nets (B6)."""
    import os
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "stop"), "w").close()
    return True


def wait(out: str, seconds: float) -> dict:
    """Wait up to ``seconds`` for a background build to end; returns its status."""
    # STUB
    raise NotImplementedError
