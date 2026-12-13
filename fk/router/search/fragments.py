# carried: partial, from prototype/fkcore/fragments.py
"""The part of fkcore.fragments the router still reads: the directions in sixteenths and the error
a template or module request raises. The template kinds (rows, arrays, the bus) are not carried:
the router is given every instance as a Literal of its machines.
"""
from __future__ import annotations

__all__ = ["FragmentError", "E", "S", "W", "N"]

E, S, W, N = 4, 8, 12, 0


class FragmentError(ValueError):
    pass
