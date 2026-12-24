from search import *
w = World({'rocket-part': 100}); g = json.load(open('r_mb3.json')); P = Plan(w, g['n'], .5); P.keep = [set(map(tuple, k)) for k in g['keep']]; b = P.shorten(g['T'], np.array(g['dt']) * 1.1, 45, log=lambda s: print(s, flush=True))
