"""fk.game: working with a game (SPEC part 18; W1).

- ``link``      the RCON link to a game
- ``game``      ``Game``: a handle on one game (the live game, the planner, the oracle), through
                which every read and write goes
- ``reading``   ``Reading``: what one read of an area returns (X1)
- ``read``      the one read of a game: an area in, a reading out (X1)
- ``found``     the nets that stand, worked out from a reading alone (X3)
- ``match``     a reading's entities matched to a layout's by cell and name (X4, L2)
- ``views``     inspect, walk, compare, census, stock: functions of a reading and maybe a layout
                (X2, X5, X6)
- ``alerts``    a game's alerts read at once from what stands (K25, K32)
- ``compare``   the three lists of a comparison, and resolving each difference either way
                (X7-X9)
- ``write``     the paste of a layout and of one entity, removal, the named free actions,
                generic Lua (X10-X16, W1)
- ``record``    the one record of what the toolkit's writes pasted in a game (X17)
- ``lua/``      the Lua each call sends

A game is written only by the paste and the named calls of ``write`` (W1). No write registers a
handler or a command, and every game call takes seconds at most (X15).
"""
from .game import Game, open_game
from .reading import Reading, Seen

__all__ = ["Game", "open_game", "Reading", "Seen"]

# TEST: W1 the only functions that send a write to a game are those of fk.game.write
