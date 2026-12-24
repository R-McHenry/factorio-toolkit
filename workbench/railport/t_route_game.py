"""Routes over random fields of walls, laid in the game. Does every rail go down where it should, beside real walls, and
does the game's own train pathfinder drive each track from its first rail to its last, the right way only?"""
import random, subprocess, sys, time, re
from fk.rail.route import *; from fk.rail.track import *
def lua(t, n='q'):
    open(f'.{n}.lua', 'w').write(t); r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', f'.{n}.lua', '--sim', '--folder', 'gamefolder'], capture_output=True, text=True, timeout=100)
    if r.returncode or 'rror' in r.stdout: raise SystemExit((r.stdout + r.stderr)[-1500:])
    return r.stdout.strip()
def field(r, n):
    B = set()
    for _ in range(n):
        x, y, w, h = r.randint(-30, 120), r.randint(-130, 20), r.randint(2, 13), r.randint(2, 13)
        B |= {(i, j) for i in range(x, x + w) for j in range(y, y + h)}
    keep = lambda x, y: (-10 <= x <= 8 and -14 <= y <= 3)
    return B, keep
if __name__ == '__main__':
    N = int(sys.argv[1]); jobs = []; bad = []; t0 = time.time()
    for seed in range(N):
        r = random.Random(seed); pair = seed % 2 == 1; B, keep = field(r, 45)
        h = r.choice((0, 4, 8, 12)); gx, gy = 2 * r.randint(25, 50), -2 * r.randint(20, 55); sx, sy = SPOT[h % 8]; b = Joint(gx + sx, gy + sy, h)
        B = {c for c in B if not keep(*c) and not (abs(c[0] - b.x) <= 12 and abs(c[1] - b.y) <= 12)}
        a = Joint(1, 0, 0); of = lambda j: turn(-4, 0, j.h // 4); two = lambda j: (j, Joint(j.x + of(j)[0], j.y + of(j)[1], j.h))
        t = time.time()
        try: R = route(two(a) if pair else a, two(b) if pair else b, frozenset(B))
        except NoRoute as e: print(seed, 'pair' if pair else 'single', 'no route:', e); continue
        jobs.append((seed, pair, h, B, R, time.time() - t))
    print(f'{len(jobs)} of {N} routed in {time.time() - t0:.1f} s; slowest {max(j[5] for j in jobs):.2f} s')
    lua('if game.surfaces.routes then game.delete_surface("routes") end rcon.print("ok")')
    lua(f'local s=game.create_surface("routes",{{width=4000,height=4000}}); s.generate_with_lab_tiles=true; s.request_to_generate_chunks({{0,0}},1); rcon.print("ok")')
    for k, (seed, pair, h, B, R, _) in enumerate(jobs):
        ox, oy = 400 * (k % 6) - 1000, 300 * (k // 6) - 600
        W = ','.join(f'{x+ox},{y+oy}' for x, y in B); T = '},{'.join(','.join(f'{{"{p.name}",{p.x+ox},{p.y+oy},{p.d}}}' for p in t) for t in R.pieces)
        o = lua(f'''local s=game.surfaces.routes; s.request_to_generate_chunks({{{ox+50},{oy-50}}},5); s.force_generate_chunk_requests(); local w={{{W}}}
for i=1,#w,2 do s.create_entity{{name="stone-wall",position={{w[i]+0.5,w[i+1]+0.5}},force="player"}} end
local bad,n,out=0,0,{{}}; for q,t in ipairs{{{{{T}}}}} do local E={{}} for _,p in ipairs(t) do n=n+1
 if not s.can_place_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],force="player"}} then bad=bad+1 end
 local e=s.create_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],force="player"}}; if not e or e.position.x~=p[2] or e.position.y~=p[3] then bad=bad+1 end; E[#E+1]=e end
 local a,b=E[1],E[#E]; local ok={{}} for _,d in pairs{{defines.rail_direction.front,defines.rail_direction.back}} do
  local r=game.train_manager.request_train_path{{starts={{{{rail=a,direction=d,is_front=true}}}},goals={{{{rail=b,direction=defines.rail_direction.front}},{{rail=b,direction=defines.rail_direction.back}}}},type="path"}}; ok[#ok+1]=r.found_path and math.floor(r.total_length+0.5) or "-" end
 out[#out+1]="track "..q.." rails "..#E.." path "..table.concat(ok,"/") end
rcon.print("bad "..bad.."; "..table.concat(out,"; "))''')
        L = [round(sum(p.length for p in t)) for t in R.pieces]
        good = o.startswith('bad 0') and o.count('path') == len(L) and all(re.search(r'\d', q.split('path')[1]) for q in o.split(';')[1:])
        if not good: bad.append((seed, o))
        if k < 4 or not good: print(seed, 'pair' if pair else 'single', 'heading', h, len(B), 'walls, tiles', L, '|', o)
    print('good', len(jobs) - len(bad), 'of', len(jobs))
