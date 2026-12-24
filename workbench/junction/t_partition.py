"""Junctions with signals inside, in the game: does each signal stand and govern as asked, and are the blocks and the
station-to-station paths the model's? (`build` also refuses a signal that could not be placed by hand.)"""
import game, model
from kit import *
from junctions import *
def arms(m, n=14):
    """The junction with a two-track road, a split and a station on every side."""
    N = Net().add('c', m)
    for i, a in enumerate(m.ports):
        at = f'c.{a}'
        if m.ports[a].kind == 'quad': N.mate(at, f'q{a}', straight4(n), 'W').mate(f'q{a}.E', f'l{a}', change(), 'E').mate(f'l{a}.W', f'd{a}', signalled(split4()), 'E'); at = f'd{a}.W'
        N.mate(at, f'r{a}', straight2(n), 'W').mate(f'r{a}.E', f's{a}', split(), 'E').mate(f's{a}.W', a, stub('AB'[i % 2]), 'P')
    return N
CASES = {
 'T single block': lambda: cross2('NES'), 'T fewest': lambda: signalled(cross2('NES')), 'T all that fit': lambda: signalled(cross2('NES'), 'all'),
 '4-way single block': lambda: cross2(), '4-way all that fit': lambda: signalled(cross2(), 'all')}
CASES |= {f'{nm} {how}': (lambda a=a, how=how: signalled(four(*a), how)) for nm, a in LAYOUTS.items() for how in ('few', 'all')}
from t_deadlock import ring
CASES |= {f'{nm} {how}': (lambda f=f, a=a, how=how: signalled(f(*a), how)) for f, D in ((fourfour, LAYOUTS4), (laid, RAISED)) for nm, a in D.items() for how in ('few', 'all')}
CASES |= {'ring of 4 T, fewest': lambda: ring('few'), 'ring of 4 T, all': lambda: ring('all')}
def rings():
    from t_deadlock4 import pair, track
    return {f'two {nm} in a ring': (lambda nm=nm: track(nm, 'few')) for nm in ('54 wide', '2x42 wide', '106 raised')} | {'two 2x42 in a ring, lane changes': lambda: pair(signalled(fourfour(*LAYOUTS4['2x42 wide'])), change_lanes=True)}
if __name__ == '__main__':
    import sys; game.clear(); game.lua('game.forces.player.research_all_technologies() rcon.print("ok")')
    for nm, f in (CASES | rings()).items():
        if sys.argv[1:] and not any(a in nm for a in sys.argv[1:]): continue
        m = f(); T = m if isinstance(m, Track) else arms(m).finish(); G = model.Graph(T); s = nm + '#'; r = game.build(T, s)
        a, b, ok = game.agree(G, s); n, wrong = game.governs(T, s)
        P = game.paths(T, G, nm + '#p'); M = {(G.names[i], G.names[j]) for i, j in G.path}
        print(f'{nm:20} build {r}; {n} signals, {len(wrong)} wrong {wrong[:3]}; blocks game {a} model {b} same: {ok}; paths game {len(P)} model {len(M)} same: {P==M}')
