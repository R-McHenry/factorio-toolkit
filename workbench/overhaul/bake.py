"""Freezes a module: what the toolkit laid inside it (belts, hands, pipes, poles) becomes a part of it, so a bigger design
only has the roads between modules to lay."""
import json, os, re, sys, time, concurrent.futures as cf
from author import *
def lines(fkp, inst='m'):
    """What the toolkit laid itself, as entity lines."""
    o = []
    for l in open(fkp):
        q = re.match(r'e (~\S+|\S*) (\S+) (-?\d+),(-?\d+)(.*)', l)
        if not q or 'laid/' in q[1] or not (q[1].startswith('~') or 'pole' in q[2]): continue
        r = ' '.join(w for w in q[5].split() if not w.startswith(('net=', 'own=', 'power=', 'host='))); o.append(f'{q[2]} {q[3]},{q[4]} {r}'.rstrip())
    return o
def bake(a):
    k, m, lib = a; W, H = m['size']; f = f'tries/bake_{k}.fk'
    def put(m2, path):
        names = []
        def add(u):
            for v in lib[u].get('uses', ()): add(v)
            if lib[u]['text'] not in names: names.append(lib[u]['text'])
        for u in m2.get('uses', ()): add(u)
        open(path, 'w').write('\n'.join([HEAD] + names + [m2['text'], f'box (0, 0) ({W - 1}, {H - 1})', f'm = {m2["name"]} @(0, 0)']) + '\n')
    done = m.get('from')                                                        # already compiled whole: take that
    put(m, f)
    try:
        ok, bad = (True, []) if done else judge_file(f, f + 'p', W, H)
        if not ok: return k, None, bad[:1]
        L = lines(done or f + 'p'); open(f'baked/{k}.ent', 'w').write('\n'.join(L) + '\n'); i = m['text'].rindex('\n}'); m2 = dict(m, text=m['text'][:i] + f'\n  laid = Literal<file="{HERE}/baked/{k}.ent"> @(0, 0)' + m['text'][i:], baked=len(L)); put(m2, f); t = time.time(); ok, bad = judge_file(f, f + 'p', W, H); n = len(lines(f + 'p'))
        return (k, m2, (len(L), n, round(time.time() - t, 2))) if ok else (k, None, ['baked: ' + str(bad[:2])])
    except Exception as e: return k, None, [f'{type(e).__name__} {e}'[:300]]
def bake_all(path, out, names=None):
    lib = json.load(open(path)); B = json.load(open(out)) if os.path.exists(out) else {}
    with cf.ProcessPoolExecutor(int(os.environ.get('N', 2))) as ex:
        for k, m, w in ex.map(bake, [(k, m, {**lib, **B}) for k, m in lib.items() if k not in B and (not names or k in names)]):
            if m: B[k] = m
            else: print('  not', k, str(w)[:300], flush=True)
    json.dump(B, open(out, 'w'), indent=1); return B
if __name__ == '__main__': t = time.time(); B = bake_all(sys.argv[1], sys.argv[2], sys.argv[3:]); print(len(B), 'baked', f'{time.time() - t:.0f} s')
