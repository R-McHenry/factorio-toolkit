# carried: partial, from prototype/fkcore/templates.py
"""The part of fkcore.templates the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations


#: Items that pass by contact, with no carrier (2.0): a reactor heats the exchanger it touches.
#: A net of only these has no route; it is connected when its machines touch.
CONTACT = frozenset({"heat"})

