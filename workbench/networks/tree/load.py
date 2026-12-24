"""Load against what a piece can pass, worked out without the game: how long each block of a tree is kept from others in a trip, summed over the trips.
A train is let past a chain signal when it is a braking way off, or when it sets out from a stand, and then holds every block up to the next
one it may wait in; a block is given back when its tail has left. Speeds as measured (results/speed.json), nobody in the way."""
import collections, math, bisect, sys
import model
UP, DN, TOP, L = .0042, .0050, 1.38, 21
def profile(D):
    """Front at distance s after t ticks, for a drive of D tiles from stand to stand -> function s -> t, s -> v."""
    peak = min(TOP, math.sqrt(2 * D / (1 / UP + 1 / DN))); a = peak * peak / 2 / UP; b = D - peak * peak / 2 / DN
    def t(s):
        s = max(0., min(s, D))
        if s <= a: return math.sqrt(2 * s / UP)
        if s <= b: return peak / UP + (s - a) / peak
        return peak / UP + (b - a) / peak + (peak - math.sqrt(max(0., 2 * DN * (D - s)))) / DN
    def v(s): return math.sqrt(2 * UP * s) if s <= a else peak if s <= b else math.sqrt(max(0., 2 * DN * (D - s)))
    return t, v
def holds(G, a, b):
    """[(block, seconds held)] on the way from stop a to stop b, and the seconds of the drive."""
    js = G.joints(a, b); s = 0.; hops = []                            # (where, kind, block)
    ends = [];
    for i, (j, e) in enumerate(zip(js, js[1:])):
        k, ln = G.edge[j, e]
        if i and j in G.sig: hops.append((s, G.sig[j], G.block[k]))
        s += ln
    t, v = profile(s); out = [(G.home[a], t(hops[0][0] + L))] if hops else []; g = 0.   # its own bay from setting out
    for i, (at, kind, blk) in enumerate(hops):
        first = i == 0 or hops[i - 1][1] == 'rail'                     # a group begins: the blocks past the last waiting place
        if first: g = 0. if i == 0 else t(max(0., at - v(at) ** 2 / 2 / DN))
        end = hops[i + 1][0] if i + 1 < len(hops) else s
        out.append((blk, (t(end + L) if end + L < s else t(s)) - g))
    return [(b_, x / 60) for b_, x in out], t(s) / 60
def loads(T, S):
    """{block: seconds held a trip (mean over all trips of the scene)}, mean seconds of a drive, and a place in each block."""
    G = getattr(T, 'graph', None) or model.Graph(T); T.graph = G; G.edge = {(j, e): (k, ln) for j, v in G.at.items() for k, e, ln in v}; wt = {s.id: s.weight for s in S.sites}; kind = [n[0] for n in G.names]; H = collections.Counter(); tot = ride = 0.
    into = {k: sum(wt[n] for n in G.names if n[0] == k) for k in 'AB'}
    # leaving follows arriving, so a trip a -> b is drawn as often as a is reached and b picked: by weight at both ends
    for (a, b) in G.path:
        if kind[a] == kind[b]: continue
        p = wt[G.names[a]] * wt[G.names[b]] / into['A'] / into['B'] / 2; h, r = holds(G, a, b); tot += p; ride += p * r
        for blk, x in h: H[blk] += p * x
    at = {};
    for k, b in G.block.items(): at.setdefault(b, []).append((k[1], k[2]))
    at = {b: (round(sum(x for x, _ in v) / len(v)), round(sum(y for _, y in v) / len(v)), len(v)) for b, v in at.items()}
    return H, ride, at
if __name__ == '__main__':
    import evens
    for n, trips in (('h6', 22), ('h12', 34), ('h12 two tracks', 31.6), ('h24', 48.5), ('h24 two tracks', 46.8), ('h48', 68.6)):
        S, T = evens.make(n); H, ride, at = loads(T, S); home = set(T.graph.home)
        print(f'{n}: ride {ride:.1f} s; fullest blocks at {trips} trips a minute:', [(f'{trips / 60 * x:.0%}', at[b]) for b, x in H.most_common(60) if b not in home][:7])
