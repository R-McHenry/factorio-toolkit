"""Junctions with signals inside, in the game: does each signal stand and govern as asked, and are the blocks and the
station-to-station paths the model's? (`build` also refuses a signal that could not be placed by hand.)"""
import game, model
from kit import *
from junctions import four, signalled, routes, LAYOUTS
def arms(m, n=14):
    """The junction with a two-track road, a split and a station on every side."""
    N = Net().add('c', m)
    for i, a in enumerate(m.ports): N.mate(f'c.{a}', f'r{a}', straight2(n), 'W').mate(f'r{a}.E', f's{a}', split(), 'E').mate(f's{a}.W', a, stub('AB'[i % 2]), 'P')
    return N
CASES = {
 'T single block': lambda: cross2('NES'), 'T fewest': lambda: signalled(cross2('NES')), 'T all that fit': lambda: signalled(cross2('NES'), 'all'),
 '4-way single block': lambda: cross2(), '4-way all that fit': lambda: signalled(cross2(), 'all')}
CASES |= {f'{nm} {how}': (lambda a=a, how=how: signalled(four(*a), how)) for nm, a in LAYOUTS.items() for how in ('few', 'all')}
from t_deadlock import ring
CASES |= {'ring of 4 T, fewest': lambda: ring('few'), 'ring of 4 T, all': lambda: ring('all')}
if __name__ == '__main__':
    game.clear()
    for nm, f in CASES.items():
        m = f(); T = m if isinstance(m, Track) else arms(m).finish(); G = model.Graph(T); s = nm + '#'; r = game.build(T, s)
        a, b, ok = game.agree(G, s); n, wrong = game.governs(T, s)
        P = game.paths(T, G, nm + '#p'); M = {(G.names[i], G.names[j]) for i, j in G.path}
        print(f'{nm:20} build {r}; {n} signals, {len(wrong)} wrong {wrong[:3]}; blocks game {a} model {b} same: {ok}; paths game {len(P)} model {len(M)} same: {P==M}')
