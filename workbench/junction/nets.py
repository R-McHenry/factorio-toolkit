"""Test networks, each built only by mating ports."""
from kit import *
def tree(n=6):
    """One track, all chain signals: n dead-end stations, A and B by turns, on both sides of a trunk."""
    N = Net(); prev = None
    for i in range(n):
        last = i in (0, n - 1); side = i % 2
        if last: b = bend1()
        if i == 0: N.add('j0', bend1()); st = 'S'; nxt = 'W'
        elif i == n - 1:
            N.mate(prev, f'j{i}', bend1(), 'S' if side == 0 else 'W'); st = 'W' if side == 0 else 'S'; nxt = None
        else:
            N.mate(prev, f'j{i}', tee1(), 'W' if (side == 0) == (N.port(prev).h == 4) else 'E')
            st = 'S'; nxt = 'E' if (side == 0) == (N.port(prev).h == 4) else 'W'
        N.mate(f'j{i}.{st}', f'st{i}', stub('AB'[i % 2]), 'P')
        if nxt:
            N.mate(f'j{i}.{nxt}', f'g{i}', straight1(6), 'W'); prev = f'g{i}.E'
    return N
def hybrid(n=4, hold=True, link=20):
    """Two one-track trees (all A left, all B right) joined by a two-track link. `hold`: a train may wait on it."""
    N = Net(); N.add('sl', split(), 2)
    N.mate('sl.E', 'link', straight2(link, wait=hold), 'W'); N.mate('link.E', 'sr', split(), 'E')
    for side, s in (('A', 'sl.W'), ('B', 'sr.W')):
        prev = s
        for i in range(n):
            j = f'{side}j{i}'
            N.mate(prev, f'{side}g{i}', straight1(6), 'W')
            if i == n - 1: N.mate(f'{side}g{i}.E', j, bend1(), 'W'); st = 'S'
            else:
                a, b = ('W', 'E') if i % 2 == 0 else ('E', 'W'); N.mate(f'{side}g{i}.E', j, tee1(), a); st = 'S'; prev = f'{j}.{b}'
            N.mate(f'{j}.{st}', f'{side}{i}', stub(side), 'P')
    return N
