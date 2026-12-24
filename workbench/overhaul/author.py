"""Writes a module for a recipe: n machines in a row, a socket for each thing it takes, a plug for each thing it makes. It
tries shapes from small to large and keeps the first that the toolkit compiles whole, with room for its poles."""
import concurrent.futures as cf, itertools, json, os, sys, time
from book import *
HEAD = 'interface One<item> {\n  a: out $item\n}\n'
def mid(n): return ''.join(c if c.isalnum() else '_' for c in n)
def machine(r):
    """A module for the machine of a recipe, with a port for each product, and for each fluid."""
    x0, y0 = -(r.w // 2), -(r.h // 2); B = f'@cells box ({x0}, {y0}) ({x0 + r.w - 1}, {y0 + r.h - 1})'; solid = any(q not in FLUID for q in r.i)
    f = f', fuel={r.fuel}' if r.fuel else ''; L = [f'module K_{mid(r.name)} box ({x0}, {y0}) ({x0 + r.w - 1}, {y0 + r.h - 1}) {{', f'  m = Literal<file="{HERE}/ents/{"burner" if r.fuel else "crafter"}.ent", entity={r.machine}, recipe={r.name}{f}> @(0, 0)']
    if solid: L.append(f'  port feed: in {B}')
    L += [f'  port f{k}: in {q} {B}' for k, q in enumerate(r.i) if q in FLUID] + [f'  port t{k}: out {q} {B}' for k, q in enumerate(r.o)]
    return '\n'.join(L + ['}'])
def rows(things, start, step):
    """A row on the edge for each: two fluids do not stand side by side, their pipes would join."""
    y = start; out = []; last = False
    for q in things:
        if out and last and q in FLUID: y += step
        out.append(y); last = q in FLUID; y += step
    return out
def text(r, n, shape):
    gap, top, low, lead, tail, how = shape; W = lead + n * r.w + (n - 1) * gap + tail; H = top + r.h + low; I = list(r.i); O = list(r.o)
    if how == 'split' and len(O) > 1: yo = [H - 1] + rows(O[1:], 0, 1)
    else: yo = rows(O, H - 1, -1)
    yi = rows(I, 0, 1); nm = f'M_{mid(r.name)}_{n}'
    if max(yi) >= H or min(yo) < 0 or len(set(yo)) < len(yo): return None
    L = [f'module {nm} box (0, 0) ({W - 1}, {H - 1}) {{'] + [f'  socket i{k}: One<item={q}> @(0, {y}, w)' for k, (q, y) in enumerate(zip(I, yi))] + [f'  plug o{k}: One<item={q}> @({W - 1}, {y}, e)' for k, (q, y) in enumerate(zip(O, yo))]
    L += [f'  m{i} = K_{mid(r.name)} @({lead + i * (r.w + gap) + r.w // 2}, {top + r.h // 2})' for i in range(n)]; al = lambda p: ', '.join(f'm{i}.{p}' for i in range(n))
    L += [f'  net x{k}: i{k}.a -> {al(f"f{k}" if q in FLUID else "feed")}' for k, q in enumerate(I)] + [f'  net y{k}: {al(f"t{k}")} -> o{k}.a' for k in range(len(O))] + ['}']
    P = {f'i{k}': (0, y, 3) for k, y in enumerate(yi)} | {f'o{k}': (W - 1, y, 1) for k, y in enumerate(yo)}
    return dict(name=nm, text=machine(r) + '\n' + '\n'.join(L), size=[W, H], ports=P, inputs=I, outputs=O, recipe=r.name, n=n, uses=[])
_api = None
def judge_file(f, out, W, H, poles='small-electric-pole'):
    """Compile a design file here: (fine?, what is wrong)."""
    global _api
    if _api is None: import fk.api as _api; _api.force(research='none')
    A = _api; d = A.elaborate(f); t = A.asks(d); r = A.route(d, A.standing_layout(d), t, options=A.Options(effort=A.Scoped(A.Effort(ground=True)))); j = A.judge(d, r.layout, t, routed=r)
    bad = [f'{x.code} {x.where} {x.msg}'[:220] for x in (*d.findings, *j.findings) if not x.warning]
    off = frozenset((x, y) for x in range(-20, W + 20) for y in range(-20, H + 20) if not (0 <= x < W and 0 <= y < H))
    try: c = A.place_poles(r.layout, keep_off=off, pole=['small-electric-pole', 'medium-electric-pole'], standing=[k for k, e in r.layout.entities.items() if 'electric-pole' in e.name]); bad += [f'{x.code} {x.msg}'[:200] for x in c.findings if x.code != 'no-source']; L = A.merge(r.layout, c.layout); L = getattr(L, 'layout', L)
    except Exception as e: bad.append(f'poles: {e}'[:200]); L = r.layout
    if out: A.write_layout(L, out)
    return bool(j.verdict.complete) and not bad, bad
def attempt(a):
    m, f = a; W, H = m['size']; open(f, 'w').write(HEAD + m['text'] + f'\nbox (0, 0) ({W - 1}, {H - 1})\nm = {m["name"]} @(0, 0)\n')
    try:
        from bake import lines; from hands import loose
        ok, bad = judge_file(f, f + 'p', W, H)
        if ok and loose(lines(f + 'p'), m): return False, ['a hand from belt to belt']
        return ok, bad
    except Exception as e: return False, [f'{type(e).__name__}: {e}'[:300]]
def shapes(r, n):
    k = len(r.i); S = []
    for gap, top, low, lead, tail, how in itertools.product((0, 1, 2), range(2, k + 4), (2, 3, 4), (1, 2, 3, 4), (1, 2, 3), ('split', 'low') if len(r.o) > 1 else ('low',)):
        if n == 1 and gap: continue
        m = text(r, n, (gap, top, low, lead, tail, how))
        if m: S.append((m['size'][0] * m['size'][1] + 0.1 * (lead + tail), len(S), m))
    return [m for _, _, m in sorted(S, key=lambda s: s[:2])]
def author(ex, r, n, tries=60, secs=40, show=False, width=2):
    """The smallest shape that works (and how many were tried), or None. Shapes of one size are sampled, not all tried."""
    S = shapes(r, n); step = []; a = 0
    while a < len(S): step.append(S[a]); a += 1 + a // 12                        # thinner as they grow
    t0 = time.time(); why = []
    for i in range(0, min(len(step), tries), width):
        if time.time() - t0 > secs: break
        B = step[i:i + width]
        for m, (ok, w) in zip(B, ex.map(attempt, [(m, f'tries/{m["name"]}_{i + j}.fk') for j, m in enumerate(B)])):
            if ok: m['tried'] = i + 1; return m
            why.append(w)
            if show: print('  ', m['size'], w[:2])
    print(f'   {r.name} x{n}: none of {len(why)} shapes; last: {why[-1][:2] if why else ""}'[:420]); return None
def library(want, path, show=False):
    """``want``: {(recipe, machines)}. Reads and adds to the file."""
    L = json.load(open(path)) if os.path.exists(path) else {}
    with cf.ProcessPoolExecutor(2) as ex:
        for rn, n in want:
            if f'M_{mid(rn)}_{n}' in L: continue
            t = time.time(); m = author(ex, BOOK[rn], n, show=show)
            if m: L[m['name']] = m; print(f'{m["name"]}: {m["size"][0]}x{m["size"][1]} at try {m["tried"]}, {time.time() - t:.1f} s', flush=True); json.dump(L, open(path, 'w'), indent=1)
    return L
if __name__ == '__main__':
    raw = {'angels-ore1', 'angels-ore3', 'wood'}; c, how = costs(raw); D = demand([('automation-science-pack', 0.2)], raw, how)
    library([(how[p], BOOK[how[p]].count(p, D[p])) for p in D if p not in raw], 'red.json')
