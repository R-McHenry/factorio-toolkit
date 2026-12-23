"""The model side of the guard: what a circuit can see of a state, and the rules held against every state.

A rule is a veto on single events. `ideal` knows the dead states (no circuit does); the rest look only at what a
wire can carry: which bays and link tracks are occupied, how many trains are booked to a stop, whether a train is
stopped at it."""
import collections, random
import nets, model
STARTS = {4: (0, 1, 3, 4), 5: (0, 1, 2, 3, 4)}
G = model.Graph(nets.hybrid(3).finish())
AB = [n[0] for n in G.names]                                        # which side each stop is on
link = {G.block[G.at[j][0][0]]: s for j, k in G.sig.items() if k == 'rail' and G.T.owner[G.at[j][0][0]] == 'link' for s in 'AB' if (j[2] == 12) == (s == 'A')}
def see(st):
    """What wires can carry: (bay occupied, trains booked, train stopped) for each stop, and the link's two tracks
    by the side they are entered from. A train that has been cleared to go is no longer counted at its stop."""
    occ, cnt, stp, lk = [0]*6, [0]*6, [0]*6, {'A': 0, 'B': 0}
    for t in st:
        if t[0] == 's': occ[t[1]] = cnt[t[1]] = stp[t[1]] = 1
        else:
            cnt[t[1]] += 1
            if t[2] == 0: occ[t[0]] = 1
            else: lk[AB[t[0]]] = 1
    return tuple(occ), tuple(cnt), tuple(stp), (lk['A'], lk['B'])
def wanted(o):
    """Bays that a train is booked to while another still stands in them."""
    occ, cnt, stp, _ = o; return [i for i in range(6) if occ[i] and cnt[i] and not stp[i]]
class Rules:
    """name -> may(state, event) for one number of trains."""
    def __init__(self, n):
        self.sim = model.Sim(G, STARTS[n], greedy=False); self.S, full = self.sim.explore(); assert full
        self.dead, self.doomed, self.stuck = self.sim.judge(self.S)
        self.exact = self._exact()
    def _exact(self):
        """The least a rule can hold if all it knows is `see` and it closes one bay's exit signal: every (picture,
        bay) for which SOME state with that picture dies when that bay's train goes."""
        return {(see(s), t[1] if t[0] == 's' else t[0]) for s, ev in self.S.items() for t, k, n in ev if n in self.dead}
    def may(self, name, s, e):
        t, kind, n = e; o = see(s); occ, cnt, stp, (la, lb) = o
        if name == 'none': return True
        if name == 'ideal': return n not in self.dead
        leaving = kind == 'move' and t[2] == 0; bay = t[0]
        if name == 'exact': return not (leaving and (o, bay) in self.exact)
        if name == 'through': return not (leaving and occ[t[1]])         # hold=False: onto the link only if the whole way is free
        w = wanted(o); wa = [i for i in w if AB[i] == 'A']; wb = [i for i in w if AB[i] == 'B']
        if name == 'gate2':                                          # both sides, reads the other track
            return not (leaving and (lb if AB[bay] == 'A' else la) and [i for i in w if AB[i] == AB[bay] and i != bay] and [i for i in w if AB[i] != AB[bay]])
        if name == 'gate1':                                          # one side only, blind to the link
            return not (leaving and AB[bay] == 'A' and [i for i in wa if i != bay] and wb)
        if name == 'gate0':                                          # the whole A side at once: one signal
            return not (leaving and AB[bay] == 'A' and wa and wb)
        if name == 'gateL':                                          # the whole A side, reading the other track
            return not (leaving and AB[bay] == 'A' and lb and wa and wb)
        if kind == 'go':
            to = next(x for x in n if x not in s)[1]
            if name == 'book2': return not occ[to]                   # no booking to a bay that is occupied
            if name == 'book1': return not (occ[to] and AB[to] == 'B')   # the same, B stations only
        return True
    def under(self, name):
        """The states reachable with the rule on, from the same start -> {state: [event kept]}, held back count."""
        seen, q = {self.sim.start: None}, collections.deque([self.sim.start]); held = tot = 0
        while q:
            s = q.popleft(); ev = self.S[s]; ok = [e for e in ev if self.may(name, s, e)]; held += len(ev) - len(ok); tot += len(ev); seen[s] = ok
            for _, _, n in ok:
                if n not in seen: seen[n] = None; q.append(n)
        return seen, held, tot
    def everywhere(self, name):
        """The same rule switched on in any state of the unguarded network that is not dead."""
        return {s: [e for e in ev if self.may(name, s, e)] for s, ev in self.S.items()}
def starved(S):
    """States in which some train, stopped or on its way, can never move again."""
    pred = collections.defaultdict(set)
    for s, ev in S.items():
        for _, _, n in ev: pred[n].add(s)
    can = {(s, e[0]) for s, ev in S.items() for e in ev}; q = list(can)
    while q:
        s, t = q.pop()
        for p in pred[s]:
            if t in p and (p, t) not in can: can.add((p, t)); q.append((p, t))
    return {s for s in S if any((s, t) not in can for t in s)}
def play(R, name, seed, steps, dwell=4.0):
    """Random play -> trips, steps at which something was held, events held, events offered, died."""
    rnd = random.Random(seed); s = R.sim.start; trips = hs = he = tot = 0
    for i in range(steps):
        ev = R.S[s]; ok = [e for e in ev if R.may(name, s, e)]
        if s in R.dead or not ok: return trips, hs, he, tot, i
        hs += len(ok) < len(ev); he += len(ev) - len(ok); tot += len(ev)
        t, k, n = rnd.choices(ok, [1 / dwell if e[1] == 'go' else 1 for e in ok])[0]
        trips += k == 'move' and sum(x[0] == 's' for x in n) > sum(x[0] == 's' for x in s); s = n
    return trips, hs, he, tot, None
