"""How many beacons can reach one machine that stands alone? Solved exactly: with nothing else near it, and with room left for two inserters and a
belt or chest tile behind each."""
import sys, highspy, itertools, json
def most(w, h, doors):
    span = 5; P = [(x, y) for x in range(-span, w + span - 2) for y in range(-span, h + span - 2) if not (x < w and x + 3 > 0 and y < h and y + 3 > 0) and x < w + 3 and x + 3 > -3 + 0 and y < h + 3 and y + 3 > -3]
    P = [(x, y) for x, y in P if max(x - w, -x - 3) < 3 and max(y - h, -y - 3) < 3]
    H = highspy.Highs(); H.setOptionValue('output_flag', False); H.setOptionValue('threads', 1); H.setOptionValue('time_limit', 20.0); v = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in P]; T = {}
    for a, (x, y) in zip(v, P):
        for i in range(3):
            for j in range(3): T.setdefault((x + i, y + j), []).append(a)
    D = []
    if doors:                                                     # a door: the tile by the machine and the two behind it, straight out
        for i in range(w): D += [[(i, -1), (i, -2)], [(i, h), (i, h + 1)]]
        for j in range(h): D += [[(-1, j), (-2, j)], [(w, j), (w + 1, j)]]
        d = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in D]; H.addConstr(sum(d[1:], d[0]) >= doors)
        for q, cs in zip(d, D):
            for c in cs: T.setdefault(c, []).append(q)
    for c, a in T.items():
        if len(a) > 1: H.addConstr(sum(a[1:], a[0]) <= 1)
    H.maximize(sum(v[1:], v[0])); s = H.getSolution().col_value; return round(sum(s[:len(P)])), H.modelStatusToString(H.getModelStatus())
if __name__ == '__main__':
    out = {}
    for n, w, h in (('3x3 (assembler, furnace, chemical plant)', 3, 3), ('4x4 (EM plant)', 4, 4), ('5x5 (foundry, cryo plant, refinery)', 5, 5), ('9x9 (rocket silo)', 9, 9), ('2x4 (recycler)', 2, 4)): a, b = most(w, h, 0), most(w, h, 2); out[f'{w}x{h}'] = a[0], b[0]; print(n, 'alone', a, 'with two doors', b, 'in a shared row', (w + 9) / 3, 'a side')
    json.dump(out, open('pack.json', 'w'))
