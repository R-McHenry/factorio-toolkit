"""A found factory as a design: its modules, its roads as belts, one net per road; then the toolkit compiles and judges it."""
import json, os, subprocess, sys, time
from author import HEAD
from solve import *
MK = '''import sys
from fk.api import *
force(research="none")
f, out = sys.argv[1:3]; d = elaborate(f); t = asks(d); r = route(d, standing_layout(d), t, options=Options(effort=Scoped(Effort(ground=True)))); j = judge(d, r.layout, t, routed=r)
bad = [f"{f.code} {f.where} {f.msg}"[:230] for f in (*d.findings, *j.findings) if not f.warning]
W, H = map(int, sys.argv[3:5]); off = frozenset((x, y) for x in range(-20, W + 20) for y in range(-20, H + 20) if not (0 <= x < W and 0 <= y < H))
c = place_poles(r.layout, keep_off=off); un = [f"{f.code} {f.msg}"[:200] for f in c.findings if f.code != "no-source"]
L = merge(r.layout, c.layout); L = getattr(L, 'layout', L); write_layout(L, out)
print(j.verdict); print("problems", len(bad), "power", len(un)); [print("  ", b) for b in (bad + un)[:8]]; print("entities", len(r.layout.entities), "poles", len(c.layout.entities))
'''
def texts(lib, names):
    """The modules these use, the inner ones first, each once."""
    out = {}
    def add(k):
        for u in lib[k].get('uses', ()): add(u)
        out.setdefault(k, lib[k]['text'])
    for k in sorted(names): add(k)
    return list(out.values())
def pack(S, goal, W, H, nm):
    """The found factory as one module of the library: a socket for every inlet, a plug for the outlet."""
    (x, y, h), item, rate, _ = goal; P = {'o': (W - 1, y, 1)}; ins = []; per = []; N = []
    for n, r in enumerate(S.roads):
        to = 'o.a' if r['to'][0] == 'edge' else f'{r["to"][0]}.{r["to"][1]}.a'
        if r['src'][0] == 'edge':
            (a, b, k), m = r['steps'][-1]; b = b + DIR[k][1] * m[1] if m[0] == 'under' else b; q = f'i{len(ins)}'; P[q] = (0, b, 3); ins.append(r['item']); per.append(r['rate'] / rate); src = q + '.a'
        else: src = f'{r["src"][0]}.o.a'
        N.append(f'  net r{n}: {src} -> {to}')
    L = [f'module {nm} box (0, 0) ({W - 1}, {H - 1}) {{'] + [f'  socket i{j}: One<item={q}> @(0, {P[f"i{j}"][1]}, w)' for j, q in enumerate(ins)] + [f'  plug o: One<item={item}> @({W - 1}, {y}, e)']
    L += [f'  {i} = {k} @({a}, {b}{f", rot {c}" if c else ""})' for i, k, a, b, c in S.makers] + N + ['}']
    return dict(product=item, n=0, rate=rate, per=per, text='\n'.join(L), size=[W, H], inputs=ins, ports=P, uses=sorted({m[1] for m in S.makers}))
def emit(S, goals, W, H, title):
    L = [HEAD] + [t + '\n' for t in texts(S.lib, {m[1] for m in S.makers})] + [f'box (0, 0) ({W - 1}, {H - 1})']
    E = [e for r in S.roads for e in ents(r['steps'])]; open(f'{title}.ent', 'w').write('\n'.join(E) + '\n')
    for (x, y, h), item, rate, (_, nm) in goals: L.append(f'port {nm}: out {item} @({x}, {y}, {"nesw"[(h + 2) % 4]}) rate={rate}/s')
    L += [f'{i} = {k} @({x}, {y}{f", rot {r}" if r else ""})' for i, k, x, y, r in S.makers]
    for n, r in enumerate(S.roads):
        to = r['to'][1] if r['to'][0] == 'edge' else f'{r["to"][0]}.{r["to"][1]}.a'
        if r['src'][0] == 'edge':
            (x, y, h), m = r['steps'][-1]; dx, dy = DIR[h]; y = y + dy * m[1] if m[0] == 'under' else y; L.append(f'port in{n}: in {r["item"]} @(0, {y}, w)'); src = f'in{n}'
        else: src = f'{r["src"][0]}.o.a'
        L.append(f'net r{n}: {src} -> {to}')
    open(f'{title}.fk', 'w').write('\n'.join(L) + '\n'); return len(E)
def compile_(title, W, H):
    mk = f"{title}.mk.py"; open(mk, "w").write(MK); t = time.time(); r = subprocess.run([sys.executable, mk, f'{title}.fk', f'{title}.fkp', str(W), str(H)], capture_output=True, text=True, timeout=110)
    return (r.stdout + r.stderr[-1500:]).strip() + f'\n{time.time() - t:.1f} s'
if __name__ == '__main__':
    lib = json.load(open('lib.json')); W, H = 70, 40; R = ((W - 1, 10, 3), 'automation-science-pack', 0.2, ('edge', 'red')); G = ((W - 1, 30, 3), 'logistic-science-pack', 0.25, ('edge', 'green'))
    for title, goals in (('red', [R]), ('green', [G]), ('both', [R, G])):
        if len(sys.argv) > 1 and title not in sys.argv[1:]: continue
        t = time.time(); S, n = run(lib, goals, W, H); print(title, f'try {n}: {len(S.makers)} factories, {len(S.roads)} roads, looked at {S.looked}, {time.time() - t:.2f} s'); emit(S, goals, W, H, title); print(compile_(title, W, H))
