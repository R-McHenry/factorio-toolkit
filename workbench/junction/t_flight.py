"""The search with trains part way against `model.Sim`, on networks with one-block junctions, where Sim is right: do they
find the same locked states? (Sim's locked states are compared with those in which no train is on the move.)"""
import nets, model, flight
def same(nm, T, trains):
    G = model.Graph(T); s = model.Sim(G, trains, greedy=False); S, full = s.explore(); assert full
    dead = s.judge(S)[0]; r = flight.Table(G).explore(trains); assert r['full']
    words = lambda x, n: tuple(sorted(str(('s', t[1]) if t[0] == 's' else (t[0], t[1], t[n])) for t in x))
    A, B = {words(x, 2) for x in dead}, {words(x, 4) for x in r['still']}
    print(f'{nm}: Sim {len(S)} states, {len(dead)} locked; with trains part way {r["states"]} states, {r["dead"]} locked, {len(B)} of them at rest; the same: {A == B}')
if __name__ == '__main__':
    same('hybrid, waiting on the link, 3 trains', nets.hybrid(3).finish(), (0, 1, 3)); same('hybrid, waiting on the link, 4 trains', nets.hybrid(3).finish(), (0, 1, 3, 4))
    same('hybrid, no waiting on the link, 4 trains', nets.hybrid(3, hold=False).finish(), (0, 1, 3, 4)); same('tree, 4 trains', nets.tree().finish(), (0, 1, 2, 3))
