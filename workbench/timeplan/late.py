from free import *
g = json.load(open('start_b.json')); S = Free({'rocket-silo': 1, 'rocket-part': 100}, closure('rocket-silo'), 30).ready(g['T'], g['dt']); print('done, late', S.fixed(np.array(g['dt'])))
for k in S.op:
    if S.v[S.col['late', k]] > 1e-3: print('late', k, S.T[k], [round(S.v[S.col['f', k, t]], 3) for t in range(30)], D['technology'][k].get('research_trigger'), D['technology'][k].get('prerequisites'))
print('in the file but not here', set(g['T']) - set(S.T), 'here but not in the file', set(S.T) - set(g['T'])); print({k: D['technology'][k].get('research_trigger') for k in S.techs if D['technology'][k].get('research_trigger')})
