"""A script's own changes to a design (B12, N6, S4, S5, Y11).

Each call takes a design and returns a new one; the one it was given is unchanged (B19).
Anything a script changes is the player's (S1): a net it adds has ``owner="script"``.
"""
from __future__ import annotations

__all__ = ["add_instance", "add_net", "add_connection", "alter", "seed", "unroute", "hold",
           "unhold", "not_flowing"]


def add_instance(design, name, kind, params=None, *, at, parent="", catalog=None):
    """A new instance in a design (B12)."""
    # STUB
    raise NotImplementedError


def add_net(design, name, drivers, consumers, *, reach=None, scope=""):
    """A new net (B12)."""
    # STUB
    raise NotImplementedError


def add_connection(design, net, port, role, *, rate=None, intermittent=False):
    """A driver or a consumer added to a net that already stands (N6). A bus is a net built this
    way: inputs and outputs added to a net that has them."""
    # STUB
    # TEST: N6 after adding a consumer, the net's standing route is grown (S2), not laid again
    raise NotImplementedError


def alter(design, path, **fields):
    """An instance, a port or a net with some fields replaced (B12)."""
    # STUB
    raise NotImplementedError


def seed(design, net, entities):
    """These pieces stand, and the toolkit completes the route around them (S4): the script call
    with the meaning of the ``seed`` line."""
    # STUB
    raise NotImplementedError


def unroute(design, net):
    """Discard the route (S4)."""
    # STUB
    raise NotImplementedError


def hold(design, net):
    """The net's whole current route becomes the player's (S5)."""
    # STUB
    raise NotImplementedError


def unhold(design, net):
    """Give a held route back to the toolkit (S5)."""
    # STUB
    raise NotImplementedError


def not_flowing(design, *, machines=(), nets=()):
    """Mark machines or nets as not flowing for a judgement (Y11): what a circuit switches off.
    The ask table leaves them out."""
    # STUB
    raise NotImplementedError

# TEST: S4 seed and unroute mean the same in source and as a call
# TEST: B12 an altered design's changed things are the player's
