"""Saving and resuming a play (K8).

A play from a ``from`` line saves checkpoints. A checkpoint's key is the ``from`` line and every
statement started by then: its place in the blocks, its words, and the content of the files it
read if it had acted. A rerun resumes from the newest checkpoint whose key the plan still gives,
at a tick not past its end; an edit to what had not started keeps it.
"""
from __future__ import annotations

__all__ = ["key_at", "save", "resume_point"]


def key_at(plan, states) -> str:
    """The checkpoint key of a play's state."""
    # STUB: fk.build.content.key over (from line, [(place, words, file keys if acted)])
    raise NotImplementedError


def save(game, plan, states, tick: int, folder: str):
    """Save a checkpoint: a save state of the planner game under its key."""
    # STUB
    raise NotImplementedError


def resume_point(plan, folder: str):
    """The newest checkpoint whose key the plan still gives, or None."""
    # STUB: from the prototype's sim.checkpoint / resume_point
    # TEST: K8 an edit to a statement that had not started keeps the checkpoint; one that had drops it
    raise NotImplementedError
