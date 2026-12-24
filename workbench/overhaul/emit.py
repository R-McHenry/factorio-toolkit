"""A found factory as a design file, and as a module of its own for the next level."""
from author import HEAD, judge_file, mid
from search import *
def texts(lib, names):
    out = {}
    def add(k):
        for u in lib[k].get('uses', ()): add(u)
        out.setdefault(k, lib[k]['text'])
    for k in sorted(names): add(k)
    return list(out.values())
def made(S, n):
    """The rate at which a by-product's road leaves."""
    return sum(S.mods[a]['f'] * full(S.mods[a]['m'])[b] for a, b in n['src']) - n['flow']
def body(S, name):
    """The modules and nets; ``name(end, net, i)`` gives the written name of an end on the edge."""
    L = [f'{i} = {M["m"]["name"]} @({M["x"]}, {M["y"]}{f", rot {M["r"]}" if M["r"] else ""})' for i, M in S.mods.items()]
    for i, n in enumerate(S.nets): f = lambda v, side: ', '.join(name(e, n, i, side) if e[0] == 'edge' else f'{e[0]}.{e[1]}.a' for e in v); L.append(f'net n{i}: {f(n["src"], "in")} -> {f(n["dst"], "out")}')
    return L
def inlet_y(n, e): return e[1]
def design(S, goals, file):
    P = []; W, H = S.W, S.H
    for (x, y, h), item, rate, nm in goals: P.append(f'port {nm}: out {item} @({x}, {y}, {"nesw"[(h + 2) % 4]}) rate={rate:.6g}/s')
    def name(e, n, i, side):
        if side == 'out' and not n['waste']: return e[1]
        if side == 'in': P.append(f'port in{i}: in {n["item"]} @(0, {e[1]}, w)'); return f'in{i}'
        P.append(f'port by{i}: out {n["item"]} @({W - 1}, {e[1]}, e) rate={max(0.001, made(S, n)):.4g}/s'); return f'by{i}'
    B = body(S, name); open(file, 'w').write('\n'.join([HEAD] + texts(S.lib, {M['k'] for M in S.mods.values()}) + [f'box (0, 0) ({W - 1}, {H - 1})'] + P + B) + '\n')
def pack(S, goals, nm):
    """The factory as one module: sockets for its raw things, plugs for its product (o0 ...) and its by-products."""
    W, H = S.W, S.H; P = {}; I = []; O = []; F = {}; L = []
    for a, ((x, y, h), item, rate, n) in enumerate(goals): P[f'o{a}'] = (x, y, 1); O.append(item); F[f'o{a}'] = rate; L.append(f'  plug o{a}: One<item={item}> @({x}, {y}, e)')
    names = {g[3]: f'o{a}.a' for a, g in enumerate(goals)}
    def name(e, n, i, side):
        if side == 'out' and not n['waste']: return names[e[1]]
        if side == 'in': k = f'i{len(I)}'; I.append(n['item']); P[k] = (0, e[1], 3); F[k] = n['flow']; L.append(f'  socket {k}: One<item={n["item"]}> @(0, {e[1]}, w)'); return k + '.a'
        k = f'o{len(O)}'; O.append(n['item']); P[k] = (W - 1, e[1], 1); F[k] = max(0.001, made(S, n)); L.append(f'  plug {k}: One<item={n["item"]}> @({W - 1}, {e[1]}, e)'); return k + '.a'
    B = ['  ' + b for b in body(S, name)]
    return dict(name=nm, text='\n'.join([f'module {nm} box (0, 0) ({W - 1}, {H - 1}) {{'] + L + B + ['}']), size=[W, H], ports=P, inputs=I, outputs=O, recipe=None, n=1, full=F, uses=sorted({M['k'] for M in S.mods.values()}), machines=S.stats()['machines'])
