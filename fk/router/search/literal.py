# carried: partial, from prototype/fkcore/literal.py
"""The part of fkcore.literal the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations


#: a port's side: the frame edge, as a heading (N E S W = 0..3)
SIDES = {"n": 0, "e": 1, "s": 2, "w": 3}


