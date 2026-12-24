import subprocess, sys
sys.path.insert(0, 'railsrc')
from fk.rail.track import cells, Piece
from fk.facts import raildata as D
def lua(t):
    open('.f.lua', 'w').write(t); r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', '.f.lua', '--sim', '--folder', 'gamefolder'], capture_output=True, text=True, timeout=100); return (r.stdout + r.stderr).strip()
from fk.rail.track import Joint, SPOT, step
P = sorted({(p.name, p.d, p.x % 2, p.y % 2) for h in range(16) for s in 'SLR' for p in [step(Joint(*SPOT[h % 8], h), s)[0]]}); print(len(P), 'pieces')
print(lua('local s=game.surfaces.dbl; s.request_to_generate_chunks({1500,-900},2); s.force_generate_chunk_requests(); rcon.print("ground")'))
for what in ('stone-wall', 'transport-belt', 'steel-chest', 'pipe'):
    o = lua(f'''local s=game.surfaces.dbl; local o={{}} local b=1500 for _,p in ipairs{{{",".join(f'{{"{n}",{d},{x},{y}}}' for n, d, x, y in P)}}} do local X,Y=b+p[3],-900+p[4] local l=p[1].."|"..p[2].."|"..p[3].."|"..p[4].."|"
for i=-5,5 do for j=-5,5 do local w=s.create_entity{{name="{what}",position={{X+i+0.5,Y+j+0.5}},force="player"}} if not s.can_place_entity{{name=p[1],position={{X,Y}},direction=p[2],force="player"}} then l=l..(i+p[3])..","..(j+p[4]).." " end if w then w.destroy() end end end o[#o+1]=l end rcon.print(table.concat(o,"\\n"))''')
    if what == 'stone-wall': lua('rcon.print("x")')
    diff = 0
    for l in o.split('\n'):
        n, d, x, y, c = l.split('|'); g = {tuple(map(int, v.split(','))) for v in c.split()}; m = set(cells(Piece(n, int(x), int(y), int(d))))
        if g != m: diff += 1; print(' ', what, n, d, 'game also', sorted((a - int(x), b - int(y)) for a, b in g - m), 'table also', sorted((a - int(x), b - int(y)) for a, b in m - g))
    print(what, 'pieces that differ:', diff)
