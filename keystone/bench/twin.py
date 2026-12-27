"""The cheap twin of a layout drawn on fast belts: the same pieces on the same cells, yellow belts, undergrounds and
splitters wherever the design's asks let it be, to be changed for the drawn one in place later.
    python3.12 keystone/bench/twin.py DESIGN.fk LAYOUT.fkp [-o OUT.fkp] [--scale F] [--prune SECONDS] [--margin M]
writes LAYOUT-first.fkp. Every net the judge finds met on the drawn layout must be met on the twin:
  1. all yellow, but for underground pairs that reach further than a yellow one (4 cells between);
  2. for each net, while the judge finds it short, the run of belt (between splitters and joins; a splitter is a
     run of its own) that holds a piece of the judge's min cut goes back to fast;
  3. then, while time lasts, each run put back is tried yellow again, and the whole twin is judged.
--margin M (0) trusts a yellow lane for 1-M of its rate only: the game fills no two lanes alike.
--scale F multiplies every ask by F (a phase that draws less than the design's full rates).
The judge is a capacity judge: it says what the belts can carry at the asks, not how a splitter shares at part
load, nor how long the belts take to fill (yellow runs at half the speed, so the first items are twice as long
on the way), nor what a yellow belt leaves unbuffered."""
import argparse, dataclasses, os, sys, time
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
from fk.judge import calls, carriers, flat as flatmod, flow, lanes, leaks as leaksmod, bare as baremod

YELLOW = {"fast-transport-belt": "transport-belt", "fast-underground-belt": "underground-belt",
          "fast-splitter": "splitter"}
FAST = {v: k for k, v in YELLOW.items()}

def scaled(table, f):
    if f == 1:
        return table
    rows = tuple(dataclasses.replace(r, figure=r.figure * f) for r in table.rows)
    nets = tuple(dataclasses.replace(n, total=n.total * f) for n in table.nets)
    return dataclasses.replace(table, rows=rows, nets=nets)

def renamed(layout, names):
    """``layout`` with entity ``key`` under the name ``names[key]``."""
    ents = {k: (dataclasses.replace(e, name=names[k]) if k in names else e) for k, e in layout.entities.items()}
    return layout._replace(entities=ents)

def runs_of(g):
    """{belt key: run id}, and the underground pairs as [(in, out, cells between)]."""
    belts = {k for k, n in g.nodes.items() if n.name in YELLOW}
    succ = {k: [b for b, via in g.succ.get(k, ()) if b in belts] for k in belts}
    pred = {k: [] for k in belts}
    for k, bs in succ.items():
        for b in bs:
            pred[b].append(k)
    up = {k: k for k in belts}
    def root(k):
        while up[k] != k:
            up[k] = up[up[k]]; k = up[k]
        return k
    pairs = []
    for a in belts:
        for b, via in g.succ.get(a, ()):
            if via == "ug":
                (ax, ay), (bx, by) = g.nodes[a].cell, g.nodes[b].cell
                pairs.append((a, b, abs(ax - bx) + abs(ay - by) - 1))
                up[root(a)] = root(b)
        if len(succ[a]) == 1:
            b = succ[a][0]
            if len(pred[b]) == 1 and "splitter" not in g.nodes[a].name and "splitter" not in g.nodes[b].name:
                up[root(a)] = root(b)
    return {k: root(k) for k in belts}, pairs

MARGIN = [0.0]       # the share of a yellow lane left spare

class Net:
    """One net read on its own part of the layout (the judge's scope), the belts' names changed as we go."""
    def __init__(self, flat, layout, cat, fn):
        self.flat, self.g, _ = calls._scoped(flat, layout, cat, [fn])
        # a Stack's far end left open (a mine strip's last `i`) reads to the judge as a source without limit, and
        # a chain cut off upstream still looks fed: where a net has sources that state a figure, only those count
        if any(c.role == flow.DRIVER and c.figure > 0 for c in fn.connections):
            fn = dataclasses.replace(fn, connections=tuple(
                c for c in fn.connections if not (flow.open_head(c))))
            give = sum(c.figure for c in fn.connections if c.role == flow.DRIVER)
            need = sum(c.figure for c in fn.connections if c.role != flow.DRIVER)
            if 0 < give < need:      # without the open end it cannot feed all: every taker asks its share
                fn = dataclasses.replace(fn, total=min(fn.total, give), connections=tuple(
                    c if c.role == flow.DRIVER else dataclasses.replace(c, figure=c.figure * give / need)
                    for c in fn.connections))
        self.fn, self.cat = fn, cat
        self.keys = [k for k, n in self.g.nodes.items() if n.name in YELLOW or n.name in FAST]

    def _derate(self, lg):
        yellow = {k for k in self.keys if self.g.nodes[k].name in FAST}
        for n, node in lg.nodes.items():
            if n[0] in yellow and node.kind in ("lane", "splitter"):
                node.cap *= 1 - MARGIN[0]
        for e in lg.edges():
            if (e.src[0] in yellow or e.dst[0] in yellow) and e.cap < 1e8:
                e.cap *= 1 - MARGIN[0]

    def read(self, fast):
        """(met, the belt keys on the min cuts that are yellow)"""
        for k in self.keys:
            n = self.g.nodes[k]
            big = n.name if n.name in YELLOW else FAST[n.name]
            name = big if k in fast else YELLOW[big]
            if name != n.name:
                self.g.nodes[k] = dataclasses.replace(n, name=name)
        lg = lanes.build(self.g, self.cat, self.flat)
        if MARGIN[0]:                   # a yellow lane is trusted for less than all it carries: a game fills no
            self._derate(lg)            # two lanes alike, and a lane at its brim cannot make up for the other
        _rows, jn, _fs = calls._grade(self.flat, lg, self.g, self.fn, leaksmod.leaks(lg, self.flat).get(self.fn.net, ()),
                                      None, None, carriers.long_pipes(self.g, self.cat), quick=True)
        met = bool(jn.routed and jn.connected and not jn.leaks and jn.met)
        cut = set()
        if not met:
            shared = flow.reserved_for(lg, self.flat, self.fn.net)
            ends, ok = flow._ends(lg, self.fn), lanes.usable(lg, self.fn.net)
            whole = flow._together(lg, ok, ends, shared)
            if whole.value < self.fn.total * 0.999:                 # the net's total does not pass: its one cut
                cut = {el.key for el in whole.cut}
                if not {k for k in cut if k in self.g.nodes and self.g.nodes[k].name in FAST}:
                    # the bind is on an edge (a splitter's half), which the cut does not list: what runs full
                    cut = {n[0] for n, q in whole.through.items() if q >= lg.nodes[n].cap / (2 if lg.nodes[n].kind == "splitter" else 1) - 1e-6}
            else:                                                   # a connection is short: the cuts of its own
                for els in flow.net_flow(lg, self.fn, shared).cuts.values():
                    cut |= {el.key for el in els}
        return met, jn, cut

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design"); ap.add_argument("layout"); ap.add_argument("-o", "--out")
    ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--prune", type=float, default=60.0)
    ap.add_argument("--margin", type=float, default=0.0, help="the share of a yellow lane left spare")
    a = ap.parse_args()
    MARGIN[0] = a.margin
    out = a.out or a.layout.replace(".fkp", "-first.fkp")
    T = time.time()
    def say(*x): print(f"[{time.time() - T:5.0f}s]", *x, flush=True)
    force(research="logistics")
    cat = Catalog.load()
    d = elaborate(a.design); t = scaled(asks(d), a.scale)
    drawn = standing_layout(d, a.layout)      # the routes of the file, on the design's own instances
    have = {k for k, e in drawn.entities.items() if e.name in YELLOW}
    base = judge(d, drawn, t)
    want = {n.net for n in base.nets if n.routed and n.connected and not n.leaks and n.met}
    say(f"drawn: {base.verdict.line()}; {len(want)} of {len(base.nets)} nets met, {len(have)} fast belt pieces")
    for n in base.nets:
        if n.net not in want:
            say("  not met as drawn, left as drawn:", n.net, n.reason[:100])

    g = carriers.graph(drawn, cat)
    run, pairs = runs_of(g)
    long = {k for a_, b, gap in pairs if gap > 4 for k in (a_, b)}
    members = {}
    for k, r in run.items():
        members.setdefault(r, set()).add(k)
    flat = flatmod.flatten(d, drawn, t)
    fixed = set(long) | (have - set(run))
    fast = set(fixed)
    nets = []
    for fn in flat.nets:
        net = Net(flat, drawn, cat, fn)
        mine = set(net.keys)
        if fn.net in want and not fn.fluid and not net.read(have)[0]:
            say(f"  {fn.net}: short as drawn once the open ends give nothing; left as drawn")
            want.discard(fn.net)
        if fn.net not in want:
            fast |= mine & have; fixed |= mine & have
        elif not fn.fluid and mine & have:
            nets.append(net)
    both = {a_: b for a_, b, _ in pairs}; both.update({b: a_ for a_, b, _ in pairs})
    for s_ in (fixed, fast):      # the two ends of a pair are one piece
        s_ |= {both[k] for k in s_ if k in both}
    say(f"{len(pairs)} underground pairs, {len(long) // 2} too long for yellow; {len(nets)} nets on belts")

    lifted = {}                       # run -> nets that put it back
    for i, net in enumerate(nets):
        for step in range(400):
            met, jn, cut = net.read(fast)
            if met:
                break
            hit = {run[k] for k in cut if k in run and k not in fast}
            if not hit:               # the cut is a hand (a drop onto a loaded lane): the belts it drops on
                hit = {run[b] for k in cut for b, via in net.g.succ.get(k, ()) if via == "drop" and b in run and b not in fast}
            if not hit:
                hit = {run[k] for k in net.keys if k in run and k not in fast}
                say(f"  {net.fn.net}: short and the cut names no yellow belt; all {len(hit)} runs of it to fast")
                if not hit:
                    say(f"  {net.fn.net}: STILL SHORT: {jn.got:g}/s of {jn.asked:g}/s"); break
            for r in hit:
                fast |= members[r]; lifted.setdefault(r, set()).add(i)
        if step > 3:
            say(f"  {net.fn.net}: {step} rounds")
        if i % 100 == 99:
            say(f"  {i + 1} nets")
    say(f"short lines put back: {len(lifted)} runs, {sum(len(members[r]) for r in lifted)} pieces")

    of = {}                           # run -> the nets that ride it
    for i, net in enumerate(nets):
        for k in net.keys:
            if k in run:
                of.setdefault(run[k], set()).add(i)
    # an underground pair is one step of its run; a run's steps in the order items travel
    mate = {a_: b for a_, b, _ in pairs}
    mate.update({b: a_ for a_, b, _ in pairs})
    def steps(r):
        inside = members[r]
        fed = {b for k in inside for b, _ in g.succ.get(k, ()) if b in inside}
        heads = [k for k in inside if k not in fed] or [min(inside)]
        out, seen = [], set()
        todo = list(heads)
        while todo:
            k = todo.pop(0)
            if k in seen:
                continue
            step = {k} | ({mate[k]} if k in mate else set())
            seen |= step; out.append(step)
            todo = [b for x in step for b, _ in g.succ.get(x, ()) if b in inside and b not in seen] + todo
        return out
    P = time.time(); tried = down = 0
    for r in sorted(lifted, key=lambda r: -len(members[r])):
        if time.time() - P > a.prune:
            break
        if not members[r] & (fast - fixed):
            continue
        tried += 1
        chain = steps(r)
        # flow grows along a belt that hands fill and falls along one they empty, so only a part of a run may
        # need to be fast: the longest head of it that can be yellow, then the longest tail (by halving)
        for order in (chain, chain[::-1]):
            lo, hi = 0, len(order)
            while lo < hi:
                m = (lo + hi + 1) // 2
                trial = fast - (set().union(*order[:m]) - fixed)
                if all(nets[i].read(trial)[0] for i in of[r]):
                    lo = m
                else:
                    hi = m - 1
            if lo:
                got = set().union(*order[:lo]) - fixed
                down += len(got & fast); fast -= got
    say(f"tried {tried} of {len(lifted)} runs again in yellow: {down} more pieces stayed so")

    names = {k: (e.name if k in fast else YELLOW[e.name]) for k, e in drawn.entities.items() if e.name in YELLOW}
    twin = renamed(drawn, names)
    # the same pieces joined the same way (a yellow underground must not find another mate)
    g2 = carriers.graph(twin, cat)
    edges = lambda gr: sorted((x, y, v) for x, y, v in gr.edges())
    same = edges(g) == edges(g2)
    say("joined as drawn:", same)
    j = judge(d, twin, t)
    short = [n for n in j.nets if n.net in want and not (n.routed and n.connected and not n.leaks and n.met)]
    say(f"twin: {j.verdict.line()}; nets met as drawn and not now: {len(short)}")
    for n in short[:20]:
        say("  SHORT", n.net, f"{n.got:g}/{n.asked:g}", n.reason[:100])

    lines = open(a.layout).read().split("\n")
    for i, line in enumerate(lines):
        if line.startswith("e "):
            w = line.split(" ")
            if names.get(w[1], w[2]) != w[2]:
                w[2] = names[w[1]]; lines[i] = " ".join(w)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w").write("\n".join(lines))
    c = Counter()
    for k in have:
        kind = drawn.entities[k].name[5:]
        c[kind, k in fast] += 1
    say("written", out)
    say("; ".join(f"{kind}: {c[kind, False]} yellow, {c[kind, True]} fast" for kind in sorted({k for k, _ in c})))
    if short or not same:
        sys.exit(1)

if __name__ == "__main__":
    main()
