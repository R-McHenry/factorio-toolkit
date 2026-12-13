# carried: partial, from prototype/fkcore/codec.py
"""The part of fkcore.codec the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import json

def config_text(fields):
    """Game fields as the canonical ``config`` attr: sorted keys, compact, ASCII JSON."""
    return json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


