"""How fast things are put down: by the player's own hands, and by construction robots. No solver here.

A thing a robot builds costs a flight from the stock to its place and back, and the power that takes. So how fast a
base is built is not a setting: it follows from the robots there are, how fast research lets them fly, how far they have to
go, and the roboports that charge them. Measured on 2.1.28 (``workbench/robots``): 26 cases of 10 to 200 robots, 1 to 4
roboports, 15 to 45 tiles, plain to +240% speed. This rule is within a fifth of 22 of them and within 35% of all.

Against sites the big run built from ghosts, with the way that fits 40 robots: 1,739 things 190 tiles off, 60 minutes (57 built);
2,059 things 340 tiles off, 127 (122); the second with 100 robots 51 (60), with 174 robots 29 (40). So it is hopeful for a large
swarm: a site also waits for its first roboports and its last pieces.

- A robot carries one thing a flight, whatever the cargo research says.
- A roboport gives about 1 MW to the robots over it, half of what its four places could: robots queue. So
  past some 40 to 90 robots a roboport more robots build no faster.
"""
from __future__ import annotations

import math

FLYER, PORT = "construction-robot", "roboport"
SPEED = 3.6                 # tiles a second without research
MOVE_MJ, HOVER_MW = 0.005, 0.003        # a tile flown, a second in the air
PORT_MW = 1.0               # what one roboport gives to robots
TURN = 1.0                  # seconds of a flight that are no way: leaving, taking up, putting down
WAIT = 2.0                  # seconds at a place that charges, a MJ
PORT_WAY = 85_000           # roboports go down along the way: things times tiles for one (4 for 1,739 things 190 tiles
                            # off, 8 for 2,059 at 340)
TREE = 4.0                  # wood a flight brings that takes a tree away
STOWED = 0.02               # a robot put into a roboport, as part of a thing put down: they go in by the stack
#: how far a place is from the stock: the mean way from the middle of a square, of a base ``SPREAD`` times the
#: ground of its machines, and never under ``NEAR``. Fields far out are further: say so (``trip=``)
SPREAD, NEAR = 4.0, 30.0


def trip(tiles, fixed=None) -> float:
    """Tiles from the stock to where a thing goes, in a base whose machines take ``tiles`` of ground."""
    return float(fixed) if fixed else max(NEAR, 0.383 * math.sqrt(SPREAD * max(0.0, tiles)))


def flight(way, faster=0.0) -> tuple:
    """(seconds, MJ) one robot spends on one thing ``way`` tiles off, with ``faster`` from research (0.35: +35%)."""
    air = 2 * way / (SPEED * (1 + faster))
    mj = 2 * way * MOVE_MJ + air * HOVER_MW
    return air + TURN + WAIT * mj, mj


def pace(robots, ports, way, faster=0.0) -> float:
    """Things a second so many robots build with so many roboports."""
    each, mj = flight(way, faster)
    return min(robots / each, ports * PORT_MW / mj)


__all__ = ["FLYER", "PORT", "PORT_MW", "PORT_WAY", "TREE", "STOWED", "trip", "flight", "pace"]
