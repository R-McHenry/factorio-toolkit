"""Two four-way junctions joined into a ring by two roads, a station on each of their other sides: does cutting them into
small blocks add a lock-up? `python3.12 t_deadlock4.py [layout ...]`; the largest take a few GB and minutes, one at a time."""
import sys, time
import model, flight
from junctions import *
from junctions import straight4, bend4, split4
def pair(m, names='ABAB', limit=1, change_lanes=False, n=14):
    """j1 east to j2 west by road `a`, j1 south to j2 south by road `b`; stations 0 j1 north, 1 j1 west, 2 j2 north, 3 j2 east."""
    big = m.ports['E'].kind == 'quad'; road, bend, size = (straight4, bend4, 19) if big else (straight2, bend2, 15); half = round(m.ports['E'].out[0] - 1)
    N = Net().add('j1', m); at = 'j1.E'; extra = 0
    if change_lanes:                                                  # a lane change before each junction, both ways
        N.mate(at, 'aq', road(n), 'W').mate('aq.E', 'al', change(), 'E').mate('al.W', 'a', road(n), 'W').mate('a.E', 'am', change(), 'W'); at = 'am.E'; extra = 14 + n + 15 * 2 - 14
        N.mate(at, 'ar', road(n), 'W'); at = 'ar.E'
    else: N.mate(at, 'a', road(n), 'W'); at = 'a.E'
    N.mate(at, 'j2', m, 'W'); far = round(N.port('j2.S').out[0] - N.port('j1.S').out[0])
    N.mate('j1.S', 'b1', bend(), 'S').mate('b1.W', 'b', road((far - 2 * size) // 2), 'W').mate('b.E', 'b2', bend(), 'S')
    for i, p in enumerate(('j1.N', 'j1.W', 'j2.N', 'j2.E')):
        N.mate(p, f'r{i}', road(n), 'W'); at = f'r{i}.E'
        if big: N.mate(at, f'd{i}', signalled(split4()), 'E'); at = f'd{i}.W'
        N.mate(at, f's{i}', split(), 'E').mate(f's{i}.W', f'st{i}', stub(names[i], limit=limit), 'P')
    T = N.finish(); assert not N.open, N.open
    return T
def track(nm, how, **kw):
    m = {**layouts()}[f'{nm} one block']()
    if how: m = signalled(m, 'few')
    T = pair(m, **kw)
    if how == 'rail': T.signals |= {j: 'rail' for x in ('j1', 'j2') for j in T.net.mods[x].inner}
    return T
CASES = {'3 trains': dict(limit=1, start=(0, 1, 2), slack=0), '3 trains, any way': dict(limit=1, start=(0, 1, 2), slack=1e9), '4 trains, 2 a station': dict(limit=2, start=(0, 1, 2, 3), slack=0),
         '4 trains, 2 a station, any way': dict(limit=2, start=(0, 1, 2, 3), slack=1e9),
         '3 trains, any way, lane changes': dict(limit=1, start=(0, 1, 2), slack=1e9, change_lanes=True)}
def run(nm, case, how, cap=60_000_000):
    c = CASES[case]; t = time.time(); T = track(nm, how, limit=c['limit'], change_lanes=c.get('change_lanes', False)); G = model.Graph(T); assert how == 'rail' or not G.short, G.short[:3]
    tab = flight.Table(G, c['slack']); r = tab.explore(c['start'], cap); r['set'] = {tuple(sorted(str(tab.standing(s)) for s in st)) for st in r.pop('still', ())}
    r['inside'] = len(flight.inside(tab, r.pop('used', ()))); r.update(blocks=G.nblocks, one=len(tab.states), time=time.time() - t); return r
if __name__ == '__main__':
    a = sys.argv[1:]; cap = 60_000_000
    if a and a[0].isdigit(): cap = int(a.pop(0)) * 1_000_000
    which = [x for x in a if x in CASES] or list(CASES)[:3]; hows = [x for x in a if x in ('one', 'few', 'rail')] or ['one', 'few', 'rail']
    for nm in [x for x in a if x in {**LAYOUTS, **LAYOUTS4, **RAISED}] or ['38 wide']:
        for case in which:
            print(f'two junctions, {nm}, {case}'); base = None
            for how in hows:
                r = run(nm, case, how if how != 'one' else None, cap); base = r if how == 'one' else base
                print(f"  {dict(one='one block', few='signalled', rail='WRONG ON PURPOSE: rail signals inside')[how]:38} {r['blocks']:3} blocks, {r['one']:5} states of one train, {r['states']:9} together{'' if r['full'] else ' (NOT ALL)'}, most moving {r.get('moving')}; "
                      + (f"dead {r['dead']}, locked standing {len(r['set'])}" + (f", of which not with one block {len(r['set'] - base['set'])}" if base and base['full'] else '') + '; ' if r['full'] else '') + f"may have to stop inside {r['inside']}; {r['time']:.0f} s", flush=True)
