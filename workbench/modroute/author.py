"""Writes factory modules for the search: from a recipe and a machine count to a module with a socket per ingredient and
one plug. It tries shapes from small to large and keeps the first that the toolkit compiles whole, powered."""
import concurrent.futures as cf, functools, itertools, json, math, os, subprocess, sys
from fk.facts.catalog import Catalog
CAT = Catalog.load(); SPEED = {'assembling-machine-1': 0.5, 'assembling-machine-2': 0.75}
@functools.lru_cache(None)
def recipe(p):
    r = CAT.recipe(p); g = lambda v: {(i['name'] if isinstance(i, dict) else i[0]): (i['amount'] if isinstance(i, dict) else i[1]) for i in v} if isinstance(v, (list, tuple)) else dict(v)
    return g(r['ingredients']), g(r.get('results') or r.get('products')), r.get('energy') or r.get('time') or r.get('energy_required') or 0.5
def count(p, rate, machine='assembling-machine-1'):
    _, out, t = recipe(p); return max(1, math.ceil(rate * t / out[p] / SPEED[machine] - 1e-6))
def inputs(p, rate): i, o, _ = recipe(p); return {k: v * rate / o[p] for k, v in i.items()}
def name(p, n): return ''.join(w.capitalize() for w in p.split('-')) + f'X{n}'
def text(p, n, shape, machine='assembling-machine-1'):
    """`shape`: gap (free columns between machines), top (rows above the machines), low (rows under), side of the plug."""
    gap, top, low, lead, side = shape; ing = list(recipe(p)[0]); W = lead + n * 3 + (n - 1) * gap + 1; H = top + 3 + low
    x = [lead + 1 + i * (3 + gap) for i in range(n)]; o = (W - 1, H - 1, 'e') if side == 'e' else (0, H - 1, 'w')
    ms = ', '.join(f'm{i}.feed' for i in range(n)); L = [f'module {name(p, n)} box (0, 0) ({W - 1}, {H - 1}) {{']
    L += [f'  socket i{k}: One<item={q}> @(0, {k}, w)' for k, q in enumerate(ing)] + [f'  plug o: One<item={p}> @({o[0]}, {o[1]}, {o[2]})']
    L += [f'  m{i} = Assembler<entity={machine}, recipe={p}> @({c}, {top + 1})' for i, c in enumerate(x)]
    L += [f'  net f{k}: i{k}.a -> {ms}' for k in range(len(ing))] + [f'  net out: {", ".join(f"m{i}.take" for i in range(n))} -> o.a', '}']
    return '\n'.join(L), (W, H)
HEAD = 'import Assembler from "machines.fk"\ninterface One<item> {\n  a: out $item\n}\n'
MAKE = '''import sys
from fk.api import *
force(research="none")
d = elaborate(sys.argv[1]); t = asks(d); r = route(d, standing_layout(d), t); j = judge(d, r.layout, t, routed=r)
bad = [f"{f.code} {f.where} {f.msg}"[:160] for f in (*d.findings, *j.findings) if not f.warning]
box = tuple(int(v) for v in sys.argv[2].split(",")); off = frozenset((x, y) for x in range(-20, box[0] + 20) for y in range(-20, box[1] + 20) if not (0 <= x < box[0] and 0 <= y < box[1]))
c = place_poles(r.layout, keep_off=off); un = [f for f in c.findings if f.code not in ("no-source",)]
print("OK" if "complete" in str(j.verdict) and "incomplete" not in str(j.verdict) and not bad and not un else "NO", str(j.verdict)[:100], bad[:2], [f"{f.code} {f.msg}"[:120] for f in un][:2])
'''
def attempt(p, n, shape):
    t, (W, H) = text(p, n, shape); f = f'tries/{name(p, n)}_{"_".join(map(str, shape))}.fk'; os.makedirs('tries', exist_ok=True)
    ends = ''.join(f'i{k}, ' for k in range(len(recipe(p)[0])))
    open('tries/.make.py', 'w').write(MAKE); open(f, 'w').write(HEAD + t + f'\nbox (0, 0) ({W - 1}, {H - 1})\nm = {name(p, n)} @(0, 0)\n')
    try: r = subprocess.run([sys.executable, 'tries/.make.py', f, f'{W},{H}'], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired: return False, 'too slow', t, (W, H)
    return r.stdout.startswith('OK'), (r.stdout or r.stderr[-300:]).strip(), t, (W, H)
def shapes(p, n):
    k = len(recipe(p)[0]); S = [(g, top, low, lead, s) for g in (0, 1, 2) for top in range(max(2, k), k + 4) for low in (2, 3) for lead in (1, 2, 3) for s in 'e']
    return sorted(S, key=lambda s: (s[3] + n * 3 + (n - 1) * s[0] + 1) * (s[1] + 3 + s[2]))
def author(p, n, tries=24, show=False):
    """(text, size, shapes tried) of the smallest shape that works, or None."""
    S = shapes(p, n)[:tries]
    with cf.ThreadPoolExecutor(2) as ex:
        for i in range(0, len(S), 2):
            for s, (ok, why, t, wh) in zip(S[i:i + 2], ex.map(lambda s: attempt(p, n, s), S[i:i + 2])):
                if show: print(s, wh, why[:260])
                if ok: return t, wh, i + 2
if __name__ == '__main__':
    print(recipe('automation-science-pack'), recipe('iron-gear-wheel'))
    import time; t = time.time(); r = author(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), True); print(r and r[1:], f'{time.time() - t:.1f} s')
