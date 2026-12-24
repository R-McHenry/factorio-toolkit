"""A rail module from the kit as an entity list (.ent) that a toolkit `Literal` can bring in."""
import sys
sys.path.insert(0, '/home/user/work/railport/fk-rail')
from fk.facts.catalog import Catalog
from kit import signal_at
CAT = Catalog.load(); D16 = 'N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW'.split()
def line(name, x, y, d, extra=''):
    cx, cy = CAT.origin_of(name, x, y, d); return f'{name} {cx},{cy}' + (f' {D16[d % 16]}' if d % 16 else '') + extra
def pieces(m): return [line(p.name, p.x, p.y, p.d) for p in m.pieces.values()]
def inner(m): return [line('rail-chain-signal', *at) for at in getattr(m, 'inner', {}).values()]
def track(T):
    """A whole network: rails, the signals of its kisses, those inside, stops."""
    o = [line(p.name, p.x, p.y, p.d) for p in T.pieces.values()]
    for j, k in T.signals.items():
        at = T.place.get(j) if getattr(T, 'place', None) else None
        o.append(line('rail-chain-signal' if k == 'chain' else 'rail-signal', *(at or signal_at(j, T.signals))))
    for _, s in T.stops: o.append(line('train-stop', *s.pos, s.d))
    return o
