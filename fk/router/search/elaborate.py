# carried: partial, from prototype/fkcore/elaborate.py
"""The part of fkcore.elaborate the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

from dataclasses import dataclass

@dataclass
class Check:
    code: str
    where: str
    msg: str
    line: int = 0

    def __str__(self):
        # 2.0.52: no fixed column. The codes run from `ok` to `not-where-designed`, and a padded
        # column of them was the loud look this release is about; the code now reads as the first
        # word of the line
        return f"{self.code} {self.where}: {self.msg}"


def ribbons(flat):
    """{ribbon name: [net, ...]} (2.1): every ``net each`` group and every ``bundle``, in belt
    order. A wide net (``width`` above 2) is a ribbon of one net, which the router deals out."""
    out = {g: list(ns) for g, ns in getattr(flat, "each", {}).items()}
    out.update({b: list(ns) for b, ns in getattr(flat, "bundles", {}).items()})
    return out


