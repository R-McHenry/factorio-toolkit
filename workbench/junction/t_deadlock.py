"""A ring of four T junctions with a station off each: does cutting the junctions into small blocks add a lock-up?
Every state the trains can reach is listed, with trains part way through a junction (flight.py)."""
import sys, time, collections
from multiprocessing import Pool
import model, flight
from kit import *
from junctions import signalled
def ring(how=None, names='ABAB', limit=1):
    """`loop()` of t_blocks.py. `how`: None as it was, 'few' or 'all' signals inside, 'rail': a wrong junction on purpose,
    with rail signals inside in place of chain signals."""
    J = {s: cross2(s) for s in ('NES', 'NWS')}
    if how: J = {s: signalled(m, 'all' if how == 'all' else 'few') for s, m in J.items()}
    N = Net().add('t0', J['NES'])
    N.mate('t0.E','a',straight2(14),'W').mate('a.E','t1',J['NWS'],'W').mate('t1.S','b',straight2(14),'W').mate('b.E','t2',J['NWS'],'N')
    N.mate('t2.W','c',straight2(14),'W').mate('c.E','t3',J['NES'],'E').mate('t3.N','d',straight2(14),'W')
    for i, (t, p) in enumerate((('t0','N'),('t1','N'),('t2','S'),('t3','S'))): N.mate(f'{t}.{p}',f'r{i}',straight2(14),'W').mate(f'r{i}.E',f's{i}',split(),'E').mate(f's{i}.W',f'st{i}',stub(names[i],limit=limit),'P')
    T = N.finish(); assert not N.open
    if how == 'rail': T.signals |= {j: 'rail' for j in T.place}
    return T
def against(T):
    """The signals that let a train into a road of the ring the wrong way round: barring them leaves t0, t1, t2, t3."""
    return [(*P.inn, (P.h + 8) % 16) for r in 'abcd' for P in [T.net.mods[r].ports['E']]]
ALL = [(None, True), ('few', True), ('all', True), ('rail', True), ('few', False)]
CASES = [('stations A B A B, 3 trains', 'ABAB', 1, (0, 1, 2), {}, ALL), ('stations A A B B, 3 trains', 'AABB', 1, (0, 1, 2), {}, ALL),
         ('A A B B, either way round, 3 trains', 'AABB', 1, (0, 1, 2), dict(slack=1e9), ALL),
         ('A A B B, 2 trains a station, 4 trains', 'AABB', 2, (0, 1, 2, 3), {}, ALL[:2]),
         ('A A B B, 2 trains a station, all driven the same way round, 4 trains', 'AABB', 2, (0, 1, 2, 3), dict(bar=against), [ALL[0], ALL[1], ALL[3]])]
def where(tab, st):
    """A dead state in words that do not depend on the signals inside."""
    return tuple(sorted(map(str, (tab.standing(s) for s in st))))
def job(a):
    c, how, reserve = a; nm, names, limit, start, how_far, _ = CASES[c]; t = time.time(); G = model.Graph(ring(how, names, limit)); tab = flight.Table(G, reserve=reserve, **{k: v(G.T) if callable(v) else v for k, v in how_far.items()})
    r = tab.explore(start, 60_000_000); r['time'] = time.time() - t; r['blocks'] = G.nblocks; r['one'] = len(tab.states); r['short'] = len(G.short)
    r['inside'] = len(flight.inside(tab, r.get('used', ()))); r['set'] = {where(tab, s) for s in r.pop('still', ())}; r.pop('used', 0); return a, r
if __name__ == '__main__':
    which = [int(x) for x in sys.argv[1:]] or range(len(CASES))
    label = {(None, True): 'one block', ('few', True): 'signalled (fewest)', ('all', True): 'all that fit', ('rail', True): 'WRONG ON PURPOSE: rail signals inside', ('few', False): 'IF CHAIN SIGNALS DID NOT RESERVE'}
    with Pool(2) as p: R = dict(p.imap_unordered(job, [(c, *k) for c in which for k in CASES[c][5]]))
    for c in which:
        print(CASES[c][0]); base = R[c, None, True]
        for k in CASES[c][5]:
            r = R[c, *k]
            print(f'  {label[k]:38} {r["blocks"]:3} blocks, {r["one"]:5} states of one train, {r["states"]:9} together{"" if r["full"] else " (NOT ALL)"}, most moving at once {r.get("moving")}; ' +
                  (f'dead {r["dead"]}, locked standing {len(r["set"])}, of which not in the first {len(r["set"] - base["set"]) if base["full"] else "?"}; ' if r['full'] else '') + f'may have to stop inside {r["inside"]}; {r["time"]:.0f} s')
