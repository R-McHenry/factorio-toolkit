"""Trains through a junction per minute when it is never short of trains. Every side ends in a loop, so trains go round
for good, each over its own random list of sides; a copy has the same lists and the same start whatever the signals.
`python3.12 t_throughput.py T|4|wide [copies] [minutes] [trains]`"""
import sys, time, random, statistics as st, collections
import game, model
from junctions import *
WATCH = '''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do local h=tonumber(s.name:match("^run(%d+)#")); if h then
 local inn,stood,nop,hurt,moving,n=0,0,0,0,0,0; local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local cur={}
 for i,t in ipairs(ts) do n=n+1; local c=0; for _,w in ipairs(t.carriages) do local p=w.position; if math.abs(p.x-1)<h and math.abs(p.y-1)<h then c=c+1 end; if w.health<w.max_health then hurt=hurt+1 end end
  local z=N[t.state]; if #t.carriages~=3 then hurt=hurt+1 end; if c>0 then inn=inn+1; if z=="wait_signal" then stood=stood+1 end end; if z=="no_path" or z=="no_schedule" or z=="destination_full" then nop=nop+1 end
  if t.speed~=0 then moving=moving+1 end; cur[i]=t.schedule.current end
 o[#o+1]=s.name..";"..inn..";"..stood..";"..nop..";"..hurt..";"..moving..";"..n..";"..table.concat(cur,",") end end return table.concat(o,"|")'''
def lists(ports, trains, seed, n=80):
    """For each train the side it starts on (it waits there to go in) and the sides it then drives to, over and over."""
    r = random.Random(seed); out = []
    for i in range(trains):
        a = ports[i % len(ports)]; seq = [a]
        while len(seq) < n or seq[-1] == a: seq.append(r.choice([b for b in ports if b != seq[-1]]))
        out.append((a, seq[1:] + [a]))                              # ends on the side it began, so the round closes
    return out
def run(names, copies, minutes, trains, k=6, warm=2):
    L = layouts(); L['T all that fit'] = lambda: signalled(cross2('NES'), 'all'); L['54 wide all that fit'] = lambda: signalled(four(*LAYOUTS['54 wide']), 'all')
    game.clear(); go = []; tag = {}; bad = []
    for v, nm in enumerate(names):
        m = L[nm](); half = round(max(abs(q.out[0] - 1) for q in m.ports.values())); T = circuit(m, k).finish(); ports = [p for p in 'NESW' if p in m.ports]
        cap = 2 * k + 1; assert trains < 2 * cap, 'two sides could fill up and lock each other'
        for c in range(copies):
            s = f'run{half}#{v}c{c}'; tag[s] = (nm, c); r = game.build(T, s); bad += [r] if r != 'ok' else []; rows = []
            for i, (a, seq) in enumerate(lists(ports, trains, c)):
                q = T.net.port(f'{a}{1 + i // len(ports)}.W'); rows.append(((*q.out, q.h), seq))
            go.append(game.runners(s, rows))
        n, w = game.governs(T, s); bad += w
    for i in range(0, len(go), 8): game.lua(' '.join(go[i:i+8]) + 'rcon.print("ok")', 'go')
    game.play(f'{warm}m'); seen = game.watch(WATCH, minutes * 60, 6); got = collections.defaultdict(list); size = len(lists(ports, 1, 0)[0][1])
    look = {s: [] for s in tag}
    for _, o in seen:
        for x in o.split('|'): s, *f = x.split(';'); look[s].append(([int(y) for y in f[:6]], [int(y) for y in f[6].split(',')]))
    assert not any(x[0][2] for l in look.values() for x in l), 'a train had no path or a full stop: the run says nothing'
    span = (seen[-1][0] - seen[0][0]) / 3600; size = {s: None for s in tag}; out = {}
    for s, l in look.items():
        nm, c = tag[s]; ls = lists([p for p in 'NESW' if nm[0] != 'T' or p != 'W'], trains, c); n = 0
        for a, b in zip(l, l[1:]): n += sum((y - x) % len(q[1]) for x, y, q in zip(a[1], b[1], ls))
        got[nm].append((n / span, st.mean(x[0][0] for x in l), max(x[0][0] for x in l), sum(x[0][1] for x in l), sum(x[0][3] for x in l), sum(x[0][4] == 0 for x in l), st.mean(1 - x[0][4] / x[0][5] for x in l)))
    print(f'{copies} copies of each, {trains} trains a copy, {span:.1f} min measured after {warm} min; build {"ok" if not bad else bad[:3]}')
    for nm in names:
        v = got[nm]; r = [x[0] for x in v]; own = nm.split(' ')[0] + (' wide' if 'wide' in nm else '') + ' one block'; ref = []
        for b in dict.fromkeys(b for b in (own, names[0]) if b in got and b != nm): q = [x / y[0] for x, y in zip(r, got[b])]; ref.append(f'{st.mean(q):.2f} times {b} ({min(q):.2f}-{max(q):.2f})')
        print(f'  {nm:22} trains/min mean {st.mean(r):5.1f}  sd {st.stdev(r):4.2f}  range {min(r):.1f}-{max(r):.1f}  {", ".join(ref) or "-"}'
              f'  inside: mean {st.mean(x[1] for x in v):.2f} most {max(x[2] for x in v)}; stood inside {sum(x[3] for x in v)}, hurt {sum(x[4] for x in v)}, copies ever all still {sum(x[5] > 0 for x in v)}; share of trains standing {st.mean(x[6] for x in v):.2f}')
    return got
SETS = {'T': ['T one block', 'T signalled', 'T all that fit'], '4': ['4-way one block', '4-way all that fit', '38 wide one block', '38 wide signalled'],
        'wide': ['4-way one block', '46 wide signalled', '54 wide one block', '54 wide signalled']}
if __name__ == '__main__':
    a = sys.argv[1:]; t = time.time(); run(SETS[a[0]] if a else SETS['T'], *(int(x) for x in (a[1:] + ['8', '6', '18'][max(len(a) - 1, 0):])[:3])); print(f'  ({time.time()-t:.0f} s)')
