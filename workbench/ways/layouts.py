"""The four ways of putting beacons with machines, laid down in the game and counted there. Writes layouts.json: per machine size, (beacons that reach one machine, beacons it pays for)."""
import json, time, highspy
from g import lua, play
def star(w, h):
    """Most machines of w x h round one beacon, none overlapping, all in reach (gap under 3)."""
    P = [(x, y) for x in range(-w - 2, 6) for y in range(-h - 2, 6) if not (x < 3 and x + w > 0 and y < 3 and y + h > 0)]; H = highspy.Highs(); H.setOptionValue('output_flag', False); H.setOptionValue('threads', 1); v = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in P]; T = {}
    for a, (x, y) in zip(v, P):
        for i in range(w):
            for j in range(h): T.setdefault((x + i, y + j), []).append(a)
    for a in T.values():
        if len(a) > 1: H.addConstr(sum(a[1:], a[0]) <= 1)
    H.maximize(sum(v[1:], v[0])); assert H.modelStatusToString(H.getModelStatus()) == 'Optimal'; s = H.getSolution().col_value; return [p for p, a in zip(P, s) if a > .5]
def alone(w, h):
    P = [(x, y) for x in range(-5, w + 3) for y in range(-5, h + 3) if not (x < w and x + 3 > 0 and y < h and y + 3 > 0)]; H = highspy.Highs(); H.setOptionValue('output_flag', False); H.setOptionValue('threads', 1); v = [H.addVariable(0, 1, type=highspy.HighsVarType.kInteger) for _ in P]; T = {}
    for a, (x, y) in zip(v, P):
        for i in range(3):
            for j in range(3): T.setdefault((x + i, y + j), []).append(a)
    for a in T.values():
        if len(a) > 1: H.addConstr(sum(a[1:], a[0]) <= 1)
    H.maximize(sum(v[1:], v[0])); assert H.modelStatusToString(H.getModelStatus()) == 'Optimal'; s = H.getSolution().col_value; return [p for p, a in zip(P, s) if a > .5]
def lay(n, things):
    """things: [(name, x, y, w, h)] by top left corner; the numbers the game gives back."""
    t = ','.join(f'{{"{a}",{x + w / 2},{y + h / 2}}}' for a, x, y, w, h in things)
    return lua(f'''local s=game.create_surface("{n}",{{width=300,height=300}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},4); s.force_generate_chunk_requests(); local bad=0 for _,t in ipairs{{{t}}} do local e=s.can_place_entity{{name=t[1],position={{t[2],t[3]}},force="player"}} and s.create_entity{{name=t[1],position={{t[2],t[3]}},force="player"}}; if not e then bad=bad+1 end end
local o={{}} for _,e in pairs(s.find_entities_filtered{{type={{"assembling-machine","furnace","rocket-silo"}}}}) do o[#o+1]=e.position.x.."/"..e.position.y.."/"..(e.beacons_count or 0) end rcon.print(bad.."|"..table.concat(o," "))''')
if __name__ == '__main__':
    out = {}; tag = f'L{int(time.time())}'
    for m, w, h in (('assembling-machine-3', 3, 3), ('electromagnetic-plant', 4, 4), ('foundry', 5, 5), ('recycler', 2, 4), ('rocket-silo', 9, 9)):
        S = star(w, h); a = lay(f'{tag}s{m}', [('beacon', 0, 0, 3, 3)] + [(m, x, y, w, h) for x, y in S]); A = alone(w, h); b = lay(f'{tag}a{m}', [(m, 0, 0, w, h)] + [('beacon', x, y, 3, 3) for x, y in A])
        best = None
        for off in range(3):                               # rows: machines side by side, a belt and an inserter tile between them and the beacons
            N = 18; T = [(m, i * w, 5, w, h) for i in range(N)] + [('beacon', off - 12 + 3 * i, yy, 3, 3) for i in range((N * w + 24) // 3) for yy in (0, 5 + h + 2)]
            c = lay(f'{tag}r{off}{m}', T); v = [int(z.split('/')[2]) for z in c.split('|')[1].split(' ')]; mean = sum(v) / len(v); best = max(best or (0, 0, 0), (mean, min(v), max(v)))
        sa = a.split('|'); sb = b.split('|'); print(m, 'star:', len(S), 'machines round one beacon, not laid', sa[0], 'each sees', {z.split('/')[2] for z in sa[1].split(' ')}, '| alone:', len(A), 'beacons, not laid', sb[0], 'seen', sb[1].split('/')[2], '| row, both sides: mean', best[0], 'from', best[1], 'to', best[2])
        out[f'{w}x{h}'] = {'star': len(S), 'alone': int(sb[1].split('/')[2]), 'row': best[0]}
    json.dump(out, open('layouts.json', 'w'))
