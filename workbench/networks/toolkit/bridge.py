"""A toolkit layout on the bench of networks/: the stations' own places are the sites."""
import collections, sys
import game, bench
from go import make, CAT, judge, asks
from fk.rail import ports as P, track as K
game.signal_at = lambda j, s: j                                  # the layout says where each signal stands
class Tr(collections.namedtuple('Tr', 'pieces signals stops supports name')):
    def stand(self, j): return j
Pc = collections.namedtuple('Pc', 'name x y d length a b')
St = collections.namedtuple('St', 'at pos d name limit')
def load(f, name, need=True):
    d, r = make(f); v = judge(d, r.layout, asks(d)).verdict; assert v.complete or not need, v
    L = r.layout; pieces, signals, stops, sites, n = {}, {}, [], [], collections.Counter()
    for key, e in sorted(L.entities.items()):
        if CAT.is_rail(e.name):
            p = P.piece_of(e, L.node, CAT); a, b = K.ends_of(p); pieces[p.name, p.x, p.y, p.d] = Pc(p.name, p.x, p.y, p.d, p.length, a, b)
        elif 'signal' in e.name: signals[P.centre(e, L.node, CAT)] = 'chain' if 'chain' in e.name else 'rail'
        elif e.name == 'train-stop':
            x, y, q = P.centre(e, L.node, CAT); k = dict(e.attrs)['station'][0]; i = f'{k}{n[k]}' if need else k; n[k] += 1
            stops.append((i, St(tuple(K.stop_joint(int(x), int(y), q)), (x, y), q, i, 1))); sites.append(bench.Site(i, k, x, y, 1))
    return bench.Scene(name, 0, 0, sites, []), Tr(pieces, signals, stops, (), name)
if __name__ == '__main__':
    import arms
    f, *tr = sys.argv[1:]; S, T = load(f, f.split('.')[0]); print(bench.cost(T), len(S.sites), 'stations')
    arms.go(f.split('.')[0], arms.grid(S, {'toolkit': T}, tuple(map(int, tr)), (11, 12, 13)), batch=9)
