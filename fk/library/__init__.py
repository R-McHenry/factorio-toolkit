"""fk.library: the ``.fk`` source shipped with the toolkit (M29, R5).

It holds every machine, row, cell, switch and bus, each a module. A player reads it, copies it
and changes it. Nothing in it is known to the core by name: no module of ``fk`` outside this
folder names a library module (M6).

- ``machines.fk``  one machine with its ports: Assembler, Furnace, ChemPlant, Refinery, Lab,
                   Drill, Chest and the rest, each a module holding a Literal
- ``rows.fk``      rows of machines along a belt: cells for a ``Stack``
- ``bus.fk``       a bus: a net with inputs and outputs, to which more are added (N6); cells
                   that tap and load it along its length
- ``power.fk``     what makes power and moves fluid, one machine each with its fluid ports
                   (M41): OffshorePump, Boiler, SteamEngine, SteamTurbine, Reactor,
                   HeatExchanger, Pump, Tank, SolarPanel, Accumulator; SteamCell for a Stack
                   and StarterPlant, the kit's nuclear plant
- ``buffer.fk``    a buffer (M32, M33): a chest whose ports cut the flow, with a wire port that
                   reads what it holds; every end of a sushi net's belt is one (N9)
- ``switch.fk``    a power switch with its two power ports (M19, M26), and guards whose wires
                   are written in the module (Y5)
- ``stock.fk``     run-time decisions on the logistic network's stock, combinators and wires in
                   source (M40): StockReader, Bill, Gate, Refill, Drain, Duty, NetMaker,
                   NetTaker
- ``rail.fk``       trains (part 21): the interfaces Road and Line; Straight, Single, Bend and Loop; the
                   junctions Cross, Tee, Over, Split, Branch and Fork; Station, and Load and Unload, which
                   join a train to a belt. No rail is in it: the compile lays and signals every one
- ``train.lua``    trains by plan lines: put, list, orders, go, stop, remove (X14)
- ``defence.fk``   turrets and landmines: GunTurret, LaserTurret, FlameTurret, LandMine, MineStrip, MineBand; walls whose lengths join end
                   to end: FireWall, MinedWall; AttackClock and Keeper, robots and lasers that know when
                   a fight is on
- ``ents/``        the entity lists the modules' Literals bring in
- ``spider.lua``   the spider driven by plan lines (``game --file spider.lua go X,Y``, X14)
- ``platform.lua`` space platforms by plan lines: list, state, create, go, stop (X14, K26)
- ``kit/``         the kit kickoff (``kickoff.lua``) and the fresh map's settings (K10)

If a player could write a behaviour from the step data and the core's calls, it is a library
script and not part of the core; a new feature is written as a script first (R5):
``scripts/`` holds those.
"""
# TEST: M29 no file of fk outside fk/library contains the name of a library module
# TEST: R5 each script of fk/library/scripts uses only fk.api
