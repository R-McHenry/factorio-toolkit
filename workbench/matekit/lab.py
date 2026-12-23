"""matekit.lab: belt modules laid in Factorio, fed and drained through their open edges, and read back."""
import os, subprocess, sys, collections
from mate import *
HERE = os.path.dirname(os.path.abspath(__file__)); FOLDER = os.path.join(HERE, 'gamefolder')
D = (0, 4, 8, 12); PROTO = {'belt': 'transport-belt', 'in': 'underground-belt', 'out': 'underground-belt', 'split': 'splitter'}
def lua(text, name='q'):
    p = os.path.join(HERE, '.' + name + '.lua'); open(p, 'w').write(text)
    r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', p, '--sim', '--folder', FOLDER], capture_output=True, text=True, timeout=100)
    if r.returncode or 'Error' in r.stdout: raise RuntimeError((r.stdout + r.stderr)[-900:])
    return r.stdout.strip()
def play(t):
    p = os.path.join(HERE, '.end.plan'); open(p, 'w').write(f'end +{t}\n')
    subprocess.run([sys.executable, '-m', 'fk', 'sim', 'play', p, '--fresh', '--record', 'k', '--folder', FOLDER], capture_output=True, text=True, timeout=300, check=True)
def clear(): lua('for _,s in pairs(game.surfaces) do if s.name:find("#") then game.delete_surface(s) end end rcon.print("ok")')
def whole(net):
    """All the cells of a net as one module, and its open edges."""
    m = Module('net'); 
    for q in net.mods.values(): m.cells.update(q.cells); m.pair.update(q.pair)
    return m, {r: net.edge(r) for r in net.kisses()[1]}
def ends(net, run):
    """Straight belts, `run` tiles long, before every open input lane and after every open output lane."""
    m, open_ = whole(net); feeds, drains = [], []
    for r, e in open_.items():
        o = STEP[e.side]
        for i, (c, way, items) in enumerate(e.cells()):
            line = [(c[0] + o[0] * k, c[1] + o[1] * k) for k in range(1, run + 1)]
            for q in line:
                if q in m.cells: raise MateError(f'the test belt at {r} runs into {q}')
                m.cells[q] = ('belt', (e.side + 2) % 4 if way == 'in' else e.side)
            (feeds if way == 'in' else drains).append((r, i, line, items))
    return m, feeds, drains
def lay(m, name, fill=()):
    """`fill`: (cell, lane 1 or 2, item, how many of 4). Returns the pieces that did not go down as asked."""
    P = []
    for c, (k, h) in m.cells.items():
        if k == 'split':
            q = m.pair[c]
            if q < c: continue
            P.append(('splitter', (c[0] + q[0]) / 2 + .5, (c[1] + q[1]) / 2 + .5, D[h], ''))
        else: P.append((PROTO[k], c[0] + .5, c[1] + .5, D[h], {'in': 'input', 'out': 'output'}.get(k, '')))
    xs, ys = zip(*m.cells); r = int(max(max(xs) - min(xs), max(ys) - min(ys)) / 64) + 2
    return lua(f'''local s=game.create_surface("{name}",{{width=3000,height=3000}}); s.generate_with_lab_tiles=true
s.request_to_generate_chunks({{{(min(xs)+max(xs))/2},{(min(ys)+max(ys))/2}}},{r}); s.force_generate_chunk_requests(); local bad={{}}
for _,p in ipairs{{{",".join('{"%s",%g,%g,%d,"%s"}' % p for p in P)}}} do local e=s.create_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],type=p[5]~="" and p[5] or nil,force="player"}}
 if not e or e.direction~=p[4] or e.position.x~=p[2] or e.position.y~=p[3] then bad[#bad+1]=p[1].." "..p[2]..","..p[3] end end
local n=0; for _,f in ipairs{{{",".join('{%g,%g,%d,"%s",%d}' % (c[0] + .5, c[1] + .5, l, i, n) for c, l, i, n in fill)}}} do local e=s.find_entity("transport-belt",{{f[1],f[2]}})
 for k=0,f[5]-1 do if e.get_transport_line(f[3]).insert_at(k*0.25,{{name=f[4],count=1}}) then n=n+1 end end end
rcon.print((#bad==0 and "ok " or "bad: "..table.concat(bad,"; ").." ")..n)''')
def links(m, name):
    """The game's own joins, as {(cell, cell it feeds)}, splitter halves taken together."""
    o = lua(f'''local s=game.surfaces["{name}"]; local o={{}}; for _,e in pairs(s.find_entities_filtered{{type={{"transport-belt","underground-belt","splitter"}}}}) do
 local t=e.belt_neighbours.outputs; if e.type=="underground-belt" and e.belt_to_ground_type=="input" and e.underground_belt_neighbour then t={{e.underground_belt_neighbour}} end
 for _,q in pairs(t) do o[#o+1]=e.position.x..","..e.position.y..">"..q.position.x..","..q.position.y end end rcon.print("L "..table.concat(o," "))''')
    return {tuple(tuple(map(float, v.split(','))) for v in x.split('>')) for x in o.split()[1:]}
def model_links(m):
    at = lambda c: ((c[0] + m.pair[c][0]) / 2 + .5, (c[1] + m.pair[c][1]) / 2 + .5) if c in m.pair else (c[0] + .5, c[1] + .5)
    return {(at(a), at(c)) for c, src in m.links().items() for a, _ in src}
def contents(names, boxes):
    """{(surface, key, lane, item): count} for `boxes` {(surface, key): [cells]}."""
    B = ','.join('{"%s","%s",{%s}}' % (s, k, ','.join('{%g,%g}' % (c[0] + .5, c[1] + .5) for c in cs)) for (s, k), cs in boxes.items())
    o = lua(f'''local o={{}}; for _,b in ipairs{{{B}}} do local s=game.surfaces[b[1]]; local n={{}}; for _,c in ipairs(b[3]) do local e=s.find_entity("transport-belt",c)
 for l=1,2 do for _,q in pairs(e.get_transport_line(l).get_contents()) do local k=l.."|"..q.name; n[k]=(n[k] or 0)+q.count end end end
 for k,v in pairs(n) do o[#o+1]=b[1].."|"..b[2].."|"..k.."|"..v end end rcon.print("C\\n"..table.concat(o,"\\n"))''')
    return {(a, b, int(c), d): int(e) for a, b, c, d, e in (l.split('|') for l in o.split('\n')[1:])}
