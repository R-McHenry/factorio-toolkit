"""The solver on `.fk` files: sizes read off the port formulas; and a port that does not follow its box is caught."""
import os, sys
from fkfam import *
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fk')
strip = family(f'{H}/strip1.fk', 'Strip1', 'a', 'b', length=Span(1, 1000)); bend = family(f'{H}/bend.fk', 'Bend', 'a', 'b', before=Span(1, 500), after=Span(1, 500))
turn = family(f'{H}/hard.fk', 'Turn4', 'a0', 'b0', leg=Span(1, 500))
for f in (strip, bend, turn): print(f.name, 'far port from near, half tiles: base', tuple(map(int, f.base)), 'per size', {k: tuple(map(int, v)) for k, v in f.per.items()}, 'turn', f.turn, '| sizes checked', f.prove(4))
# two open ports of a design: out of a strip at (0,0) length 27, into a strip that starts at (52, 31) heading south
a = ((2 * 27, 1), 1); b = ((2 * 52 + 1, 2 * 31), 0)
f, z = bridge([strip, bend], a, b); print('gap from (27,0) east to (52,31) south:', f.name, z)
try: print(strip.fit(a, ((2 * 50, 3), 3)))
except ParamError as e: print('refused:', e)
try: family(f'{H}/strip_bad.fk', 'Strip1', 'a', 'b', length=Span(1, 1000)).prove(4); sys.exit('ALLOWED the bad strip')
except ParamError as e: print('refused:', e)
