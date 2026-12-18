"""Facts read from the game itself (Factorio 2.1.27): sizes, recipes, rates, reaches, fluid boxes,
blueprint fields. SPEC F2, Q9, C3: rates of belts, inserters and pumps, areas and wire reaches
come from here and nowhere else.

- ``catalog``: the measured catalog (entities, recipes, fluid boxes) and its ``Catalog`` reader.
- ``facts``: facts.json reads: energy, fuels, resources, modules, steam, circuit reach, signals.
- ``arms``: inserter pickup/drop vectors and the research that widens them.
- ``quality``: quality levels and their effect on entity figures.
- ``pack``: the chosen mod pack (env FK_PACK) and its non-prototype facts; default vanilla.
- ``learned``: an optional overlay of machines learned from a game; default none.
- ``railtiles``: the tiles a rail piece occupies.
- ``cliffs``: the cells each cliff occupies; ``cliff_blocks``: what a cliff refuses each kind, what
  an underground passes under, the cliff grid; ``pumps``: where an offshore pump may stand.
- ``rates``: one place for belt, inserter, pump rates and wire, supply, logistic and beacon reaches.
"""
