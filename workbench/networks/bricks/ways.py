"""How far apart are the stations of a network by rail? No game needed; the shortest ways, a foreign stop passed costs 2000 as in the game.
  ways(S, T) -> dict(mean tiles A to B and back, weighted as the traffic is; far: pairs only reached through another station; none: pairs with no way)"""
import heapq, collections
from kit import back
def ways(S, T, detail=False):
    at = collections.defaultdict(list)
    for p in T.pieces.values(): at[back(p.a)].append((p.b, p.length)); at[back(p.b)].append((p.a, p.length))
    sig = T.signals; ok = lambda j: j in sig or back(j) not in sig; stop = collections.defaultdict(list); own = {s.at: s.name.removeprefix('blind ') for _, s in T.stops}; [stop[s.name].append(s) for _, s in T.stops if not s.name.startswith('blind ')]
    W = {s.id: s.weight for s in S.sites}; K = {s.id: s.kind for s in S.sites}; tot = w0 = 0; far, none = [], []; load = collections.Counter()
    for a in W:
        # a train drives off either way from its stop
        D, P, q, L_ = {}, {}, [], {}
        for s in stop[a]:
            for j in (s.at, back(s.at)): D[j] = 0.; L_[j] = 0.; q.append((0., j))
        heapq.heapify(q)
        while q:
            d, j = heapq.heappop(q)
            if d > D[j] or not ok(j): continue
            for e, L in at.get(j, ()):
                c = d + L + (2000 if own.get(e, a) not in (a,) else 0)
                if c < D.get(e, 1e18): D[e] = c; P[e] = j; L_[e] = L_[j] + L; heapq.heappush(q, (c, e))
        for b in W:
            if K[b] == K[a]: continue
            d, j = min(((D.get(s.at, 1e18) - 2000, s.at) for s in stop[b]))
            if d > 1e17: none.append((a, b)); continue
            k = round((d - L_[j]) / 2000); d = L_[j]; w = W[a] * W[b]      # k foreign stops passed
            if k > 0: far.append((a, b))
            tot += w * d; w0 += w
            while j in P: load[j] += w; j = P[j]
    r = dict(mean=round(tot / max(1, w0)), far=len(far), none=len(none), pairs=sum(K[a] != K[b] for a in W for b in W))
    return (r, far, none, {j: v / w0 for j, v in load.items()}) if detail else r
