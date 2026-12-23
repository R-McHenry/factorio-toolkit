"""railkit.game: the same Track laid in Factorio, and the game's blocks held against the model's."""
import os, subprocess, sys, json, collections
from kit import signal_at
HERE = os.path.dirname(os.path.abspath(__file__)); FOLDER = '/home/user/work/guard/gamefolder'
def lua(text, name='q'):
    p = os.path.join(HERE, '.' + name + '.lua'); open(p, 'w').write(text)
    r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', p, '--sim', '--folder', FOLDER], capture_output=True, text=True, timeout=100)
    if r.returncode or 'Error' in r.stdout: raise RuntimeError((r.stdout + r.stderr)[-900:])
    return r.stdout.strip()
class batch:
    """Send what `lua` is given inside the block as one script; .out holds what each part printed."""
    def __enter__(self): global lua; self.q, self.real = [], lua; self.out = []; _set(lambda t, name='q': self.q.append(t) or 'ok'); return self
    def __exit__(self, *e):
        _set(self.real)
        if e[0] is None and self.q:
            r = self.real('local out={} local real=rcon; ' + '\n'.join('(function() local rcon={print=function(x) out[#out+1]=tostring(x) end}; ' + t + '\nend)();' for t in self.q) + ' real.print(table.concat(out,"\\1"))'); self.out = r.split('\1')
            bad = [x for x in self.out if x.startswith('bad')]; assert not bad and len(self.out) == len(self.q), (bad, len(self.out), len(self.q))
def _set(f): global lua; lua = f
def play(t):
    """Run the game on: '10m', or a whole number of ticks."""
    if isinstance(t, int): t = f'{t/60+0.001:.4f}s'
    p = os.path.join(HERE, '.end.plan'); open(p, 'w').write(f'end +{t}\n')
    r = subprocess.run([sys.executable, '-m', 'fk', 'sim', 'play', p, '--fresh', '--record', 'k', '--folder', FOLDER], capture_output=True, text=True, timeout=300)
    if r.returncode: raise RuntimeError(f'play +{t}: ' + (r.stdout + r.stderr)[-600:])
def clear(): lua('for _,s in pairs(game.surfaces) do if s.name:find("#") then game.delete_surface(s) end end rcon.print("ok")')
def build(T, name, trains=(), dwell=(60, 400), seed=1):
    """Lay the track on a surface of its own; `trains`: the stops (by index) a train starts at."""
    xs = [p.x for p in T.pieces.values()]; ys = [p.y for p in T.pieces.values()]; cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    r = int(max(max(xs)-min(xs), max(ys)-min(ys)) / 64) + 2
    P = ','.join('{"%s",%g,%g,%d}' % k for k in T.pieces)
    S = ','.join('{"%s",%g,%g,%d}' % ('rail-chain-signal' if k == 'chain' else 'rail-signal', *signal_at(j, T.signals)) for j, k in T.signals.items())
    ST = ','.join('{%g,%g,%d,"%s",%d,%g,%g}' % (*s.pos, s.d, s.name, s.limit, s.at[0], s.at[1]) for _, s in T.stops)
    return lua(f'''local s=game.create_surface("{name}",{{width=3000,height=3000}}); s.generate_with_lab_tiles=true
s.request_to_generate_chunks({{{cx},{cy}}},{r}); s.force_generate_chunk_requests(); local bad={{}}
local function put(n,x,y,d) local e=s.create_entity{{name=n,position={{x,y}},direction=d,force="player"}}; if not e or e.position.x~=x or e.position.y~=y or (e.direction~=d and not n:find("rail",1,true)) then bad[#bad+1]=n.." "..x..","..y end; return e end
for _,p in ipairs{{{P}}} do put(p[1],p[2],p[3],p[4]) end
for _,p in ipairs{{{S}}} do put(p[1],p[2],p[3],p[4]) end
local st={{{ST}}}; for _,p in ipairs(st) do local e=put("train-stop",p[1],p[2],p[3]); e.backer_name=p[4]; e.trains_limit=p[5] end
local names={{}}; for _,p in ipairs(st) do names[p[4]]=true end; local order={{}}; for n in pairs(names) do order[#order+1]=n end; table.sort(order)
local V={{[0]={{0,1}},[4]={{-1,0}},[8]={{0,-1}},[12]={{1,0}}}}; local rnd=game.create_random_generator({seed*99991+7})
for _,i in ipairs{{{','.join(str(t+1) for t in trains)}}} do local p=st[i]; local v=V[p[3]]; local l={{}}
  for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[6]+o*v[1],p[7]+o*v[2]}},direction=k==3 and (p[3]+8)%16 or p[3],force="player"}} end
  for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end
  local t=l[1].train; if #t.carriages~=3 then bad[#bad+1]="train "..i end
  local rec,cur={{}},1; for q,n in ipairs(order) do rec[q]={{station=n,wait_conditions={{{{type="time",ticks=rnd({dwell[0]},{dwell[1]}),compare_type="and"}}}}}}; if n==p[4] then cur=q end end
  t.schedule={{current=cur,records=rec}}; t.manual_mode=false end
rcon.print(#bad==0 and "ok" or "bad: "..table.concat(bad,"; ",1,math.min(#bad,12)))''')
def blocks(T, name):
    """The game's own block of each piece, as a partition."""
    keys = list(T.pieces); P = ','.join('{"%s",%g,%g,%d}' % k for k in keys)
    o = lua(f'''local s=game.surfaces["{name}"]; local reps,out={{}},{{}}
for i,p in ipairs{{{P}}} do local e; for _,q in pairs(s.find_entities_filtered{{name=p[1],position={{p[2],p[3]}},radius=0.1}}) do if q.direction==p[4] then e=q end end
 local b; if e then for k,r in ipairs(reps) do if r.is_rail_in_same_rail_block_as(e) then b=k break end end; if not b then reps[#reps+1]=e; b=#reps end end; out[i]=b or 0 end
rcon.print(table.concat(out,","))''')
    return dict(zip(keys, map(int, o.split(','))))
def agree(G, name):
    g = blocks(G.T, name); pairs = {(G.block[k], g[k]) for k in g}
    return len(set(g.values())), G.nblocks, 0 not in g.values() and len(pairs) == len(set(g.values())) == G.nblocks
def rest(G, t):
    """Where the train of a model state entry stands: (x, y) of its front and its heading."""
    if t[0] == 's' or t[2] == 0: return G.stops[t[1] if t[0] == 's' else t[0]].at
    a, b, k = t; seen = 0; j = None
    for j in G.joints(a, b):
        if j in G.sig:
            if seen == k: return j                       # before the next signal after k passed
            seen += 1
    raise ValueError(t)
def place(T, G, name, state):
    """Lay the track with every stop named after its module, and the trains of a model state on it."""
    build(T, name); V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}; rows = []
    for t in state:
        x, y, h = rest(G, t); v = V[h]; go = G.names[t[1]]
        rows.append('{%g,%g,%d,%d,%d,"%s"}' % (x, y, v[0], v[1], h, go))
    ren = ','.join('{%g,%g,"%s"}' % (*s.pos, n) for n, s in T.stops)
    r = lua(f'''local s=game.surfaces["{name}"]; for _,p in ipairs{{{ren}}} do s.find_entities_filtered{{type="train-stop",position={{p[1],p[2]}},radius=1}}[1].backer_name=p[3] end
local ts={{}}; for _,p in ipairs{{{','.join(rows)}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+o*p[3],p[2]+o*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=1}} end
 l[1].train.schedule={{current=1,records={{{{station=p[6],wait_conditions={{{{type="time",ticks=999999,compare_type="and"}}}}}}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end; rcon.print("ok")''')
    return r
def where():
    """{surface: [(state, name of the stop it is at or None), ...]} in the order the trains were made."""
    o = lua('''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do if s.name:find("#") then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end)
for _,t in ipairs(ts) do o[#o+1]=s.name.."|"..N[t.state].."|"..(t.station and t.station.backer_name or "") end end end rcon.print(table.concat(o,"\\n"))''')
    d = collections.defaultdict(list)
    for l in o.split('\n'):
        if '|' in l: a, b, c = l.split('|'); d[a].append((b, c or None))
    return d

def paths(T, G, name):
    """The stop-to-stop pairs a train can drive in the game: one train per stop, asked for a path to each other stop."""
    build(T, name); out = set()
    ren = ','.join('{%g,%g,"%s"}' % (*s.pos, n) for n, s in T.stops); V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}
    tr = ','.join('{%g,%g,%d,%d,%d,"%s"}' % (s.at[0], s.at[1], *V[s.at[2]], s.at[2], n) for n, s in T.stops)
    r = lua(f'''local s=game.surfaces["{name}"]; local E={{}}; for _,p in ipairs{{{ren}}} do local e=s.find_entities_filtered{{type="train-stop",position={{p[1],p[2]}},radius=1}}[1]; e.backer_name=p[3]; E[p[3]]=e end
local o={{}}; for _,p in ipairs{{{tr}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local q=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+q*p[3],p[2]+q*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 local t=l[1].train; for n,e in pairs(E) do if n~=p[6] then local R=game.train_manager.request_train_path{{train=t,goals={{{{train_stop=e}}}}}}; if R.found_path then o[#o+1]=p[6]..">"..n end end end
 for k=1,3 do l[k].destroy() end end rcon.print("P "..table.concat(o," "))''')
    return {tuple(x.split('>')) for x in r.split()[1:]}
