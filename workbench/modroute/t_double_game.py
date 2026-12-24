"""The general router's double tracks, laid in the game beside the walls: does each rail go down, does the game's train pathfinder drive each
track from end to end, and do the two tracks stay in blocks of their own?"""
import glob, pickle, re, subprocess, sys
from railparts import *
def lua(t):
    open('.q.lua', 'w').write(t); r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', '.q.lua', '--sim', '--folder', 'gamefolder'], capture_output=True, text=True, timeout=100); return (r.stdout + r.stderr).strip()
J = {k[0]: k for f in glob.glob('found_*.pkl') for k in pickle.load(open(f, 'rb'))}; good = 0
lua('if game.surfaces.dbl then game.delete_surface("dbl") end rcon.print("ok")'); print(lua('local s=game.create_surface("dbl",{width=4000,height=4000}); s.generate_with_lab_tiles=true; rcon.print("ok")'))
for k, (seed, B, T, one, cost) in enumerate(sorted(J.values())):
    ox, oy = 400 * (k % 6) - 1000, 300 * (k // 6) - 600; laid = faults(T)[1]; W = ','.join(f'{x+ox},{y+oy}' for x, y in B); Q = '},{'.join(','.join(f'{{"{p.name}",{p.x+ox},{p.y+oy},{p.d}}}' for p in t) for t in laid)
    o = lua(f'''local s=game.surfaces.dbl; s.request_to_generate_chunks({{{ox+50},{oy-50}}},5); s.force_generate_chunk_requests(); local w={{{W}}}
for i=1,#w,2 do s.create_entity{{name="stone-wall",position={{w[i]+0.5,w[i+1]+0.5}},force="player"}} end
local bad,out,F=0,{{}},{{}}; for q,t in ipairs{{{{{Q}}}}} do local E={{}} for _,p in ipairs(t) do
 if not s.can_place_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],force="player"}} then bad=bad+1 end
 local e=s.create_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],force="player"}}; if not e or e.position.x~=p[2] or e.position.y~=p[3] then bad=bad+1 end; E[#E+1]=e end
 local a,b=E[1],E[#E]; F[q]=a; local ok={{}} for _,d in pairs{{defines.rail_direction.front,defines.rail_direction.back}} do
  local r=game.train_manager.request_train_path{{starts={{{{rail=a,direction=d,is_front=true}}}},goals={{{{rail=b,direction=defines.rail_direction.front}},{{rail=b,direction=defines.rail_direction.back}}}},type="path"}}; ok[#ok+1]=r.found_path and math.floor(r.total_length+0.5) or "-" end
 out[#out+1]=#E.." rails path "..table.concat(ok,"/") end
rcon.print("bad "..bad.."; "..table.concat(out,"; ").."; one block "..tostring(F[1].is_rail_in_same_rail_block_as(F[2])))''')
    ok = o.startswith('bad 0') and o.count('path') == 2 and all(re.search(r'\d', q.split('path')[1]) for q in o.split(';')[1:3]) and o.endswith('false'); good += ok
    print(seed, one and round(one, 1), round(cost, 1), 'ok' if ok else 'BAD', o[:200])
print('good', good, 'of', len(J))
