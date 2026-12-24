"""A T whose far turns pass under the near track of the highway: that track goes up a ramp, over, and down again."""
from wall import *
import junctions, functools
def lifted_raw(side='S'):
    """Side road below (S); W port at -40, E port at 42, S port at 20. For a side road above the same turned half round."""
    m = Module('lifted', False)
    m.run((42, -1, 12), 'S' * 41)                                                          # the far track, on the ground all along
    e = m.run((-40, 3, 4), 'S' * 7 + 'U' + 'S' * 11 + 'U' + 'S' * 7); assert e == (42, 3, 4), e     # the near track, over the middle
    m.run((-40, 3, 4), 'RSL' + 'S' * 7 + 'RRRR'); e = m.run((1, 20, 0), 'RRRR' + 'S' * 7 + 'LSR'); assert e == (42, 3, 4), e
    m.run((14, -1, 12), 'LLLL' + 'S' * 4); m.run((1, 20, 0), 'S' * 4 + 'LLLL')
    m.supports = [(-8, 3, 4, 1), (10, 3, 4, 1)]
    m.ports = {'W': Port('double', 12, (-40, -1), (-40, 3)), 'E': Port('double', 4, (42, 3), (42, -1))}; m.single('S0', 1, 20, 8)
    if side == 'N':
        m = m.moved(2, 2, 2); P = m.ports; m.ports = {'W': P['E'], 'E': P['W'], 'N0': P['S0']}
    return m
@functools.lru_cache
def joint(side): return junctions.signalled(lifted_raw(side))
if __name__ == '__main__':
    m = lifted_raw(); Y = junctions.yard(m); g = len(Y.together(set())); m = junctions.signalled(m); print(len(Y.pairs), 'pairs, track allows', len(Y.most), 'one block', g, 'signalled', len(Y.together(m.inner)), 'signals', len(m.inner), 'track', round(sum(p.length for p in m.pieces.values())), {n: (p.out, p.inn) for n, p in m.ports.items()})
    m = lifted_raw('N'); print({n: (p.out, p.inn) for n, p in m.ports.items()})
