"""With as many beacons round a lone machine as fit: how many inserters still reach it (each needs its own tile and the two behind it)?"""
import json, highspy
L = json.load(open('layouts.json'))
for k, v in L.items():
    w, h = map(int, k.split('x')); P = [(x, y) for x in range(-5, w + 3) for y in range(-5, h + 3) if not (x < w and x + 3 > 0 and y < h and y + 3 > 0)]; D = []
    for i in range(w): D += [[(i, -1 - a) for a in range(2)], [(i, h + a) for a in range(2)]]
    for j in range(h): D += [[(-1 - a, j) for a in range(2)], [(w + a, j) for a in range(2)]]
    H = highspy.Highs(); H.setOptionValue('output_flag', False); H.setOptionValue('threads', 1); H.setOptionValue('time_limit', 60.); b = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in P]; d = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in D]; T = {}
    for a, (x, y) in zip(b, P):
        for i in range(3):
            for j in range(3): T.setdefault((x + i, y + j), []).append(a)
    for a, c in zip(d, D):
        for z in c: T.setdefault(z, []).append(a)
    for a in T.values():
        if len(a) > 1: H.addConstr(sum(a[1:], a[0]) <= 1)
    H.addConstr(sum(b[1:], b[0]) >= v['alone']); H.maximize(sum(d[1:], d[0])); v['doors'] = round(sum(H.getSolution().col_value[len(P):])); print(k, v, H.modelStatusToString(H.getModelStatus()))
json.dump(L, open('layouts.json', 'w'))
