"""fk.terrain: the ground as data (SPEC part 20).

The toolkit hands the player the ground as data and stops there. What the ground means for a
factory is worked out by the player, in the make script. No step reads a terrain file on its
own and the toolkit draws no conclusion from one (Z4): no module of ``fk`` outside this package,
``fk.picture`` (V3: drawing the ground) and ``fk.cli`` imports it.

- ``file``  the terrain file: its data and its plain text (Z1, Z3)
- ``read``  a game's map -> a terrain file; changes nothing and generates no chunk (Z2)
- ``memory``  the same out of the memory of a game that runs beside the toolkit (X23)
"""
from .file import Terrain, load, loads, dumps, save

__all__ = ["Terrain", "load", "loads", "dumps", "save"]

# TEST: Z4 no step imports fk.terrain; the router and the covers take only a set of cells (Z5)
