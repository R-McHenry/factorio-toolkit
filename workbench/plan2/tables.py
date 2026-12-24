"""Numbers for the README, straight from the saved plans, each solved again and audited."""
import glob, json, os, io, contextlib
from audit import *
def one(f):
    w, P, g = load(f); bad, out, made = audit(w, P, g['T']); b = io.StringIO()
    with contextlib.redirect_stdout(b): tell(w, P, g['T'], out, made)
    return g, P.ok() and not bad, bad, b.getvalue()
if __name__ == '__main__':
    for f in sys.argv[1:]:
        if not os.path.exists(f): print(f, 'missing'); continue
        g, ok, bad, s = one(f); print(f, round(g['total'], 2), 'HOLDS' if ok else 'BROKEN', bad or '', '| from', g.get('came', '')); print('    ' + '\n    '.join(x[:700] for x in s.split('\n')[:3]), flush=True)
