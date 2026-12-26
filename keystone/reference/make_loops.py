"""Loops for the grid: out/loops.fkp. The net grew as a tree: on h17.json 44 poles each held 25 others and more alone, one of them the whole east, and a raid breaks poles. Chains of poles are laid where one more way round
relieves the most, till no single pole's loss darkens more than a few. python3.12 keystone/make_loops.py [NAME READING ...]"""
import math, sys
from base import *
sys.setrecursionlimit(10000)
def grid(st, frames):
    P, A = {}, {}
    def take(l):
        key = {k: tuple(l.xy(e)) for k, e in l.entities.items() if is_pole(e)}
        for k, c in key.items(): P[c] = l.entities[k].name; A.setdefault(c, set())
        for w in l.wires:
            if w.colour == "copper" and w.a in key and w.b in key: A[key[w.a]].add(key[w.b]); A[key[w.b]].add(key[w.a])
    for r in st.readings: take(r.layout)
    for f in frames: take(read_layout(os.path.join(OUT, f + ".fkp")))
    return P, A
def comps(A, ban=None):
    lab, n = {}, []
    for s in A:
        if s == ban or s in lab: continue
        q = [s]; lab[s] = len(n); k = 0
        while q:
            u = q.pop(); k += 1
            for v in A[u]:
                if v != ban and v not in lab: lab[v] = len(n); q.append(v)
        n.append(k)
    return lab, n
def cuts(A):
    """pole -> (labels without it, how many it alone keeps lit)"""
    out = {}
    for p in A:
        if len(A[p]) < 2: continue
        lab, n = comps(A, p)
        mine = sorted({lab[v] for v in A[p]}, key=lambda i: -n[i])
        if len(mine) > 1:
            m = sum(n[i] for i in mine[1:])
            if m >= 12: out[p] = (lab, m)
    return out
REACH = {"small-electric-pole": 7, "medium-electric-pole": 8.8, "big-electric-pole": 8.8, "substation": 8.8}
PORTS = set()
def chain(a, b, busy):
    d = math.dist(a, b); n = max(1, math.ceil(d / 7.6)); out, last = [], a
    for i in range(1, n):
        x, y = (round(a[q] + (b[q] - a[q]) * i / n) for q in (0, 1))
        c = min(((x + u, y + v) for u in range(-3, 4) for v in range(-3, 4) if (x + u, y + v) not in busy and built_from(PORTS, (x + u, y + v)) and math.dist((x + u, y + v), last) <= 8.8), key=lambda c: math.dist(c, (x, y)), default=None)
        if c is None: return None
        out.append(c); last = c
    return out if math.dist(last, b) <= 8.8 else None
if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "loops"; st = Stands(*(sys.argv[2:] or ["h17.json"])); fr = os.environ.get("WITH", "").split() if len(sys.argv) > 2 else [f for f in ("m11a_frame", "m11b_frame", "m11c_frame", "m11d_frame", "shop_frame") if os.path.exists(os.path.join(OUT, f + ".fkp"))]
    P, A = grid(st, fr); lab, n = comps(A); top = max(range(len(n)), key=lambda i: n[i]); A = {k: v for k, v in A.items() if lab[k] == top}; print(len(A), "poles in the net of", len(P))
    busy = set(st.cells) | HARD | reserved(*[f.replace("_frame", s) for f in fr for s in ("_frame", "", "_ports", "_gp", "_mine")]); E, W = [], []
    # nor on what later stages bring, nor where no robot comes
    LATER = ["arms_rounds", "coal_turn", "labs_more", "pad", "pad_frame", "m7_home", "mall_more", "mall_up", "fuel_tap", "rockets", "silostore", "swarm_works", "calcite_tap", "heavybarrel"] + [f"ring_more{i}" for i in range(4)] + [m + p for m in ("m10a", "m10b", "m10c", "m10d", "m11a", "m11b", "m11c", "m11d", "shop") for p in ("", "_frame", "_ports", "_fuel", "_gp", "_mine", "_water")]
    if len(sys.argv) > 2: busy |= reserved(*LATER)
    PORTS = {tuple(r.layout.xy(e)) for r in st.readings for e in r.layout.entities.values() if e.name == "roboport"} | {tuple(l.xy(e)) for f in fr for l in [read_layout(os.path.join(OUT, f.replace("_frame", s) + ".fkp")) for s in ("_frame", "_ports") if os.path.exists(os.path.join(OUT, f.replace("_frame", s) + ".fkp"))] for e in l.entities.values() if e.name == "roboport"}
    # OUT=x0,y0,x1,y1: poles in there are about to go (M10c clears M4's circuits): what they alone held together is joined round them first
    if os.environ.get("CLEAR"):
        x0, y0, x1, y1 = map(int, os.environ["CLEAR"].split(",")); site = rect(x0, y0, x1, y1); busy |= rect(x0 - 3, y0 - 1, x1, y1)
        A = {k: {v for v in w if v not in site} for k, w in A.items() if k not in site}
        while True:
            lab, n = comps(A); big = max(range(len(n)), key=lambda i: n[i]); far = [c for c in A if lab[c] != big and n[lab[c]] > 3]
            if not far: break
            best = min(((math.dist(a, b), a, b) for a in far for b in A if lab[b] == big), key=lambda t: t[0]); cand = sorted(((math.dist(a, b), a, b) for a in far for b in A if lab[b] == big), key=lambda t: t[0])[:4000]
            for d, a, b in cand:
                c = [] if d <= min(REACH[P[a]], REACH[P[b]]) else chain(a, b, busy)
                if c is not None: break
            else: print("no way round for", len(far)); break
            for x in c: P[x] = "medium-electric-pole"; A[x] = set(); busy.add(x); E.append(x)
            for u, v in zip([a] + c, c + [b]): A[u].add(v); A[v].add(u); W.append((u, v))
            print("joined", a, "to", b, "over", len(c))
    for step in range(40):
        C = cuts(A); worst = max((m for _, m in C.values()), default=0); print(step, len(C), "poles carry 12 and more alone, the worst", worst, "| new poles", len(E))
        if worst < 30: break
        best = None; K = list(A)
        for i, a in enumerate(K):
            for b in K[i + 1:]:
                d = math.dist(a, b)
                if d > 62 or d < 3: continue
                gain = sum(m for p, (l, m) in C.items() if p != a and p != b and l[a] != l[b]) / (3 + d / 7.6)
                if gain > 20 and (best is None or gain > best[0]):
                    c = [] if d <= min(REACH[P[a]], REACH[P[b]]) else chain(a, b, busy)
                    if c is not None: best = (gain, a, b, c)
        if not best: break
        _, a, b, c = best
        for x in c: P[x] = "medium-electric-pole"; A[x] = set(); busy.add(x); E.append(x)
        for u, v in zip([a] + c, c + [b]): A[u].add(v); A[v].add(u); W.append((u, v))
    old = {x for w in W for x in w} - set(E); idx = {c: f"l{i}" for i, c in enumerate(E)} | {c: f"s{i}" for i, c in enumerate(sorted(old))}
    open(os.path.join(OUT, out + ".fkp"), "w").write(f"fkp 3 {out}\n" + "".join(f"e {k} {P[c]} {c[0]},{c[1]}\n" for c, k in idx.items()) + "".join(f"w 0 copper {idx[a]} {idx[b]}\n" for a, b in W)); print(len(E), "poles,", len(W), "wires")
