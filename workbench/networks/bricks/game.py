"""railkit.game: the same Track laid in Factorio, and the game's blocks held against the model's."""
import os, subprocess, sys, json, collections, time
HERE = os.path.dirname(os.path.abspath(__file__)); FOLDER = os.path.join(HERE, 'gamefolder')
def lua(text, name='q'):
    p = os.path.join(HERE, '.' + name + '.lua'); open(p, 'w').write(text)
    r = subprocess.run([sys.executable, '-m', 'fk', 'game', '--file', p, '--sim', '--folder', FOLDER], capture_output=True, text=True, timeout=100)
    if r.returncode or 'Error' in r.stdout: raise RuntimeError((r.stdout + r.stderr)[-900:])
    return r.stdout.strip()
def play(t):
    p = os.path.join(HERE, '.end.plan'); open(p, 'w').write(f'end +{t}\n')
    subprocess.run([sys.executable, '-m', 'fk', 'sim', 'play', p, '--fresh', '--record', 'k', '--folder', FOLDER], capture_output=True, text=True, timeout=300, check=True)
def clear():
    """Delete the test surfaces, a few at a time: many large ones at once outlast the game's answer time."""
    miss = 0
    while True:
        try:
            if lua('local n=0; for _,s in pairs(game.surfaces) do if s.name:find("#") and n<4 then game.delete_surface(s); n=n+1 end end rcon.print(n)') == '0': return
            play('0.05s')
        except (RuntimeError, subprocess.SubprocessError):            # still busy with the last lot
            miss += 1; time.sleep(5)
            if miss > 6: raise
def build(T, name, trains=(), dwell=(60, 400), seed=1):
    """Lay the track on a surface of its own; `trains`: the stops (by index) a train starts at. Signals, ramps, supports and
    raised rails are also asked for as if placed by hand, raised rails one by one from what already holds them up."""
    near = {(int(p.x // 32) + i, int(p.y // 32) + j) for p in T.pieces.values() for i in (-1, 0, 1) for j in (-1, 0, 1)}
    CH = ','.join('{%d,%d}' % (32 * x + 16, 32 * y + 16) for x, y in sorted(near))    # only the ground the track needs
    f = lambda ks: ','.join('{"%s",%g,%g,%d}' % k for k in ks)
    P = f(k for k in T.pieces if not k[0].startswith('elevated-')); HI = f(k for k in T.pieces if k[0].startswith('elevated-')); SU = f(('rail-support', j[0], j[1], j[2] % 8) for j in T.supports)
    S = ','.join('{"%s",%g,%g,%d,%d}' % ('rail-chain-signal' if k == 'chain' else 'rail-signal', *T.stand(j), len(j) - 3) for j, k in T.signals.items())
    ST = ','.join('{%g,%g,%d,"%s",%d,%g,%g}' % (*s.pos, s.d, s.name, s.limit, s.at[0], s.at[1]) for _, s in T.stops)
    text = f'''local s=game.create_surface("{name}",{{width=6000,height=3000}}); s.generate_with_lab_tiles=true
for _,c in ipairs{{{CH}}} do s.request_to_generate_chunks(c,0) end; s.force_generate_chunk_requests(); local bad={{}}
local M=defines.build_check_type.manual; local function hand(p) return s.can_place_entity{{name=p[1],position={{p[2],p[3]}},direction=p[4],force="player",build_check_type=M}} end
local LAY=defines.rail_layer; local function put(n,x,y,d,up) local e=s.create_entity{{name=n,position={{x,y}},direction=d,force="player",rail_layer=up and LAY.elevated or nil}}; if not e or e.position.x~=x or e.position.y~=y or (e.direction~=d and not n:find("rail",1,true)) then bad[#bad+1]=n.." "..x..","..y end; return e end
for _,p in ipairs{{{P}}} do if p[1]=="rail-ramp" and not hand(p) then bad[#bad+1]="no room for ramp "..p[2]..","..p[3] end put(p[1],p[2],p[3],p[4]) end
for _,p in ipairs{{{SU}}} do if not hand(p) then bad[#bad+1]="no room for support "..p[2]..","..p[3] end put(p[1],p[2],p[3],p[4]) end
local hi={{{HI}}}; while #hi>0 do local rest={{}}; for _,p in ipairs(hi) do if hand(p) then put(p[1],p[2],p[3],p[4]) else rest[#rest+1]=p end end
  if #rest==#hi then for _,p in ipairs(rest) do bad[#bad+1]="nothing holds "..p[1].." "..p[2]..","..p[3]; put(p[1],p[2],p[3],p[4]) end break end hi=rest end
local I=game.create_inventory(1); I[1].set_stack("blueprint")
local late={{}}; local function light(p,last) local up=p[5]==1
  if not up and not hand(p) then if not last then late[#late+1]=p return end bad[#bad+1]="no room for "..p[1].." "..p[2]..","..p[3] end
  if up then I[1].set_blueprint_entities{{{{entity_number=1,name=p[1],position={{0.5,0.5}},direction=p[4],rail_layer="elevated"}}}}; local g=I[1].build_blueprint{{surface=s,force="player",position={{p[2],p[3]}},build_mode=defines.build_mode.normal}}
    local e; if g[1] then _,e=g[1].revive() end; if not e or e.position.x~=p[2] or e.position.y~=p[3] or e.direction~=p[4] or e.rail_layer~=LAY.elevated then bad[#bad+1]="no room for raised "..p[1].." "..p[2]..","..p[3]; if e then e.destroy() end put(p[1],p[2],p[3],p[4],true) end
  else put(p[1],p[2],p[3],p[4]) end end
for _,p in ipairs{{{S}}} do light(p,false) end; for _,p in ipairs(late) do light(p,true) end; I.destroy()    -- bricks: one refused at first is tried again when the rest stand (some pairs only go in one order)
local st={{{ST}}}; for _,p in ipairs(st) do local e=put("train-stop",p[1],p[2],p[3]); e.backer_name=p[4]; e.trains_limit=p[5] end
local names={{}}; for _,p in ipairs(st) do names[p[4]]=true end; local order={{}}; for n in pairs(names) do order[#order+1]=n end; table.sort(order)
local V={{[0]={{0,1}},[4]={{-1,0}},[8]={{0,-1}},[12]={{1,0}}}}; local rnd=game.create_random_generator({seed*99991+7})
for _,i in ipairs{{{','.join(str(t+1) for t in trains)}}} do local p=st[i]; local v=V[p[3]]; local l={{}}
  for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[6]+o*v[1],p[7]+o*v[2]}},direction=k==3 and (p[3]+8)%16 or p[3],force="player"}} end
  for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end
  local t=l[1].train; if #t.carriages~=3 then bad[#bad+1]="train "..i end
  local rec,cur={{}},1; for q,n in ipairs(order) do rec[q]={{station=n,wait_conditions={{{{type="time",ticks=rnd({dwell[0]},{dwell[1]}),compare_type="and"}}}}}}; if n==p[4] then cur=q end end
  t.schedule={{current=cur,records=rec}}; t.manual_mode=false end
local r=#bad==0 and "ok" or "bad: "..table.concat(bad,"; ",1,math.min(#bad,12)); BUILT=BUILT or {{}}; BUILT["{name}"]=r; rcon.print(r)'''
    try: return lua(text)
    except (RuntimeError, subprocess.TimeoutExpired) as e:        # bricks: a very large track outlasts the game's answer time; ask later what came of it
        if 'timed out' not in str(e): raise
        for _ in range(40):
            time.sleep(6)
            try: r = lua(f'rcon.print(BUILT and BUILT["{name}"] or "")')
            except (RuntimeError, subprocess.TimeoutExpired): continue
            if r: return r
        raise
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

def governs(T, name):
    """(signals, those not in the game as asked). A signal is right if it is there, of its kind, tied only to rails that
    meet at its joint, and the game itself gives it as the signal out of every rail behind, or into every rail ahead."""
    at = collections.defaultdict(list)
    for k, p in T.pieces.items(): at[p.a].append(k); at[p.b].append(k)       # joint -> the rails driven out of there
    from kit import back; f = lambda ks: ','.join('{"%s",%g,%g,%d}' % k for k in ks)
    rows = ','.join('{{"%s",%g,%g,%d,%d},{%s},{%s}}' % ('rail-chain-signal' if k == 'chain' else 'rail-signal', *T.stand(j), len(j) - 3, f(at[j]), f(at[back(j)])) for j, k in T.signals.items())
    r = lua(f'''local s=game.surfaces["{name}"]; local bad={{}}; local n=0; local D=defines.rail_direction
local function get(k) for _,q in pairs(s.find_entities_filtered{{name=k[1],position={{k[2],k[3]}},radius=0.1}}) do if q.direction==k[4] and (not k[5] or q.rail_layer==(k[5]==1 and defines.rail_layer.elevated or defines.rail_layer.ground)) then return q end end end
for _,p in ipairs{{{rows}}} do n=n+1; local e=get(p[1]); local w=p[1][1].." "..p[1][2]..","..p[1][3]..": "
  if not e then bad[#bad+1]=w.."not there" else
    local mine,right={{}},false
    for side=2,3 do local all=true
      for _,k in ipairs(p[side]) do local q=get(k); mine[q.unit_number]=true
        if q.get_rail_segment_signal(D.front,side==3)~=e and q.get_rail_segment_signal(D.back,side==3)~=e then all=false end end
      right=right or all end
    if not right then bad[#bad+1]=w.."not the signal of its joint" end
    local c=e.get_connected_rails(); if #c==0 then bad[#bad+1]=w.."tied to no rail" end
    for _,q in pairs(c) do if not mine[q.unit_number] then bad[#bad+1]=w.."tied to "..q.name.." "..q.position.x..","..q.position.y end end end end
rcon.print("N "..n.."\\n"..table.concat(bad,"\\n"))''')
    l = r.split('\n'); return int(l[0][2:]), l[1:]
def drives(T, name, routes):
    """The rails the game takes for each route {name: joints}: from the first joint to the last, as sets of pieces, asked of
    the game's own path finder with a train standing before the first joint."""
    V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}; keys = {k: i for i, k in enumerate(T.pieces)}; out = {}
    ends = collections.defaultdict(list)
    for k, p in T.pieces.items(): ends[p.a].append(k); ends[p.b].append(k)
    rows = ','.join('{"%s",%g,%g,%d,%d,%d,{"%s",%g,%g,%d}}' % (n, js[0][0], js[0][1], *V[js[0][2]], js[0][2], *ends[js[-1][0], js[-1][1], (js[-1][2] + 8) % 16][0]) for n, js in routes.items())
    r = lua(f'''local s=game.surfaces["{name}"]; local o={{}}; local D=defines.rail_direction
local function get(k) for _,q in pairs(s.find_entities_filtered{{name=k[1],position={{k[2],k[3]}},radius=0.1}}) do if q.direction==k[4] then return q end end end
for _,p in ipairs{{{rows}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local q=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[2]+q*p[4],p[3]+q*p[5]}},direction=k==3 and (p[6]+8)%16 or p[6],force="player"}} end
 local g=get(p[7]); local best
 for _,d in pairs{{D.front,D.back}} do local R=game.train_manager.request_train_path{{train=l[1].train,goals={{{{rail=g,direction=d}}}},return_path=true}}
  if R.found_path and (not best or R.total_length<best.total_length) then best=R end end
 local t={{}}; if best then for _,q in ipairs(best.path) do t[#t+1]=q.name..","..q.position.x..","..q.position.y..","..q.direction end end
 o[#o+1]=p[1].." "..table.concat(t," "); for k=1,3 do l[k].destroy() end end rcon.print(table.concat(o,"\\n"))''')
    for l in r.split('\n'):
        w = l.split(' '); out[w[0]] = {(a, float(b), float(c), int(d)) for a, b, c, d in (x.split(',') for x in w[1:] if x)}
    return out
def watch(sample, seconds, every=0.5):
    """Run the game on and take `sample` (Lua giving one string, no handlers) every so often, by the planner's own
    repeating trigger -> [(tick, string), ...]."""
    p = os.path.join(HERE, '.sample.lua'); open(p, 'w').write('SAMPLES=SAMPLES or {}; SAMPLES[#SAMPLES+1]=game.tick.."\\t"..(function() ' + sample + ' end)()')
    lua('SAMPLES={}; rcon.print("ok")'); q = os.path.join(HERE, '.watch.plan')
    open(q, 'w').write(f'on s repeat {every}s when time >= 0s do game --file {p}\nend +{seconds}s\n')
    r = subprocess.run([sys.executable, '-m', 'fk', 'sim', 'play', q, '--fresh', '--record', 'k', '--folder', FOLDER], capture_output=True, text=True, timeout=2400)
    if r.returncode: raise RuntimeError((r.stdout + r.stderr)[-900:])
    return [(int(l.split('\t')[0]), l.split('\t')[1]) for l in lua('rcon.print(table.concat(SAMPLES or {},"\\n"))').split('\n') if l]
def put(name, rows):
    """Trains on a surface: rows of (front joint, stop to drive to). All are let go on the same tick."""
    V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}
    R = ','.join('{%g,%g,%d,%d,%d,"%s"}' % (j[0], j[1], *V[j[2]], j[2], to) for j, to in rows)
    return f'''do local s=game.surfaces["{name}"]; local ts={{}}; for _,p in ipairs{{{R}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+o*p[3],p[2]+o*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=1}} end
 l[1].train.schedule={{current=1,records={{{{station=p[6],wait_conditions={{{{type="time",ticks=9999999,compare_type="and"}}}}}}}}}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end '''
def runners(name, rows):
    """Lua for trains that run on for good: rows of (front joint, [stops in order, over and over])."""
    V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}
    R = ','.join('{%g,%g,%d,%d,%d,{%s}}' % (j[0], j[1], *V[j[2]], j[2], ','.join(f'"{a}"' for a in to)) for j, to in rows)
    return f'''do local s=game.surfaces["{name}"]; local ts={{}}; for _,p in ipairs{{{R}}} do local l={{}}
 for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+o*p[3],p[2]+o*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end
 local rec={{}}; for i,a in ipairs(p[6]) do rec[i]={{station=a}} end
 l[1].train.schedule={{current=1,records=rec}}; ts[#ts+1]=l[1].train; if #l[1].train.carriages~=3 then error("cars") end end
for _,t in ipairs(ts) do t.manual_mode=false end end '''
