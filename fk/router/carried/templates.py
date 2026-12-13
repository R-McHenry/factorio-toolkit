# carried: partial, from prototype/fkcore/templates.py
"""The part of fkcore.templates the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations


#: Items that pass by contact, with no carrier (2.0): a reactor heats the exchanger it touches.
#: A net of only these has no route; it is connected when its machines touch.
CONTACT = frozenset({"heat"})


#: the core kinds that are one machine each, placed where written: the router lays their belts,
#: pipes and inserters, and every net of the machine gets a role of its own (2.1: one list for
#: ``expand`` and ``elaborate``; a kind resolves to one of these or not)
SINGLE = ("Machine", "Entity", "Chest", "Pumpjack", "OffshorePump", "Pole", "Boiler",
          "SteamEngine", "InfinityPipe", "Lab", "Reactor", "HeatExchanger", "SteamTurbine",
          "Constant", "Roboport", "Decider", "Arithmetic", "Pump")


