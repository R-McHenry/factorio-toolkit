"""fk.covers: power poles, roboports and beacons (SPEC part 16).

A cover is the entities that serve others across an area rather than along a route.

- ``areas``    supply, logistic, construction and effect areas, wire reaches, and the tests of
               "in the area" (Q4, Q9, G6)
- ``spots``    where a cover tool may place an entity: free cells, off the cells to stay off (Z5)
- ``power``    ``place_poles`` and ``check_power`` (Q1, Q6, Q12, Q13, M31)
- ``budget``   ``power_budget`` and ``check_power_budget``: what a power net's sources make
               against what its consumers draw (Q14)
- ``robots``   ``place_roboports`` and ``check_robots`` (Q1, Q5, Q7, Y12)
- ``beacons``  ``place_beacons`` and ``check_beacons`` (Q1, Q8)
- ``standing`` ``join_standing``: a reading's poles, roboports and sources of power in a
               layout, to pass in as standing (Q3, X1)
- ``result``   ``Cover``: a layout holding only the cover's own entities, with its findings

Each tool is a step (B8): it takes a layout and the targets to serve and returns a layout
holding only its own entities (Q1). It changes neither the layout it read nor a game. What
becomes of a cover is the player's choice (Q2). A tool decides from its inputs alone (Q3, U2):
it reads no committed layout and keeps nothing from an earlier compile; an entity the player wants
to stay is passed in as standing. It reports what it could not do and repairs nothing (Q10).
"""
from .result import Cover
from .power import place_poles, check_power
from .budget import power_budget, check_power_budget, PowerBudget
from .robots import place_roboports, check_robots
from .beacons import place_beacons, check_beacons
from .standing import join_standing

__all__ = ["Cover", "place_poles", "check_power", "place_roboports", "check_robots",
           "place_beacons", "check_beacons", "join_standing", "power_budget",
           "check_power_budget", "PowerBudget"]

# TEST: Q2 a cover can be merged into a layout, written alone, changed, replaced by an earlier
#       one, or dropped, and reaches a game only by a paste (X10, B3)
# TEST: Q3 two calls with equal inputs give equal covers whatever was built before
