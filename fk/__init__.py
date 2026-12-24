"""fk: a toolkit for designing Factorio factories and building them in a live game.

``SPEC.md`` is the design (D1): every promise has an id (D2), and the code that keeps a promise
names the id where it keeps it. ``tools/promises.py`` lists each id with its places.

The packages, in the order data moves through a compile:

- ``fk.geom``      cells, steps, edges, boxes, coordinate systems, the game boundary (part 2)
- ``fk.facts``     what the game's own data says: sizes, recipes, rates, reaches (F2, Q9)
- ``fk.physics``   the lane rules measured in the game (F1)
- ``fk.lang``      ``.fk`` text -> syntax (part 17, 19)
- ``fk.design``    syntax -> the design: instances, ports, nets, the player's entities (part 17)
- ``fk.layout``    the layout record, its text, its invariants, blueprints (part 13)
- ``fk.asks``      the ask table and the automatic ask (parts 5, 11)
- ``fk.router``    routes for nets: the problem posed in cells, searched, read back (parts 4, 7, 8)
- ``fk.judge``     what a route connects and carries; ends; the verdict (part 6)
- ``fk.covers``    power poles, roboports, beacons (part 16)
- ``fk.circuits``  signals, wires, placing wires, copper wires (part 19)
- ``fk.terrain``   the ground as data (part 20)
- ``fk.compile``     the steps, the run context, stores, patches, the default compile (parts 9, 10)
- ``fk.oracle``    a private game that tests a layout (O1-O7)
- ``fk.corpus``    the measure of the router (part 12)
- ``fk.picture``   a layout drawn as the game draws it (part 14)
- ``fk.game``      reading and writing a game (part 18)
- ``fk.planner``   plans, plays, the planner game, records, the ratio calculator (part 15)
- ``fk.library``   the ``.fk`` source shipped with the toolkit (M29)
- ``fk.api``       the one list of what a make script may use (B18)
- ``fk.cli``       the command line: prints what the functions return (B7)
"""
#: part of every saved step's key (U1, ``compile.content.code_key``): a result saved under
#: another version is not found again
__version__ = "0.5.0.dev0+work"

#: the supported game (C3). The corpus is measured again when this changes.
GAME_VERSION = "2.1"
